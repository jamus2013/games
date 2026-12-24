#!/usr/bin/env python3
"""Pharkle for the terminal.

Any number of players share one keyboard and take turns. Each roll is drawn as
ASCII dice numbered by position. Type the positions of the dice you want to set
aside (for example "1 3 4"), then either roll the rest or bank your points.

    python3 pharkle.py                      asks for player count and names
    python3 pharkle.py -n 3                 3 players, asks for names
    python3 pharkle.py --names Ann Bo Cy    names given up front
    python3 pharkle.py --help               all options

At any prompt: '?' shows the rules, 'q' quits.
"""

from __future__ import annotations

import argparse
import random
import re
import sys
from collections import Counter
from dataclasses import dataclass

# --------------------------------------------------------------------------
# Scoring table (the common "standard" Pharkle rules - tweak to taste)
# --------------------------------------------------------------------------
SINGLE_SCORES = {1: 100, 5: 50}
KIND_SCORES = {4: 1000, 5: 2000, 6: 3000}  # four / five / six of a kind, any face
STRAIGHT = 1500       # 1-2-3-4-5-6
THREE_PAIRS = 1500    # also counts four of a kind + a pair
TWO_TRIPLETS = 2500


def triple_score(face: int) -> int:
    """Three of a kind: three 1s score 300; other faces score face x 100."""
    return 300 if face == 1 else face * 100


def _group_score(face: int, count: int) -> int | None:
    """Best score for `count` dice that all show `face`; None if they can't all score."""
    if count >= 3:
        flat = triple_score(face) if count == 3 else KIND_SCORES[count]
        if face in SINGLE_SCORES:  # e.g. four 1s = three 1s + a single 1 if that's better
            flat = max(flat, triple_score(face) + (count - 3) * SINGLE_SCORES[face])
        return flat
    if face in SINGLE_SCORES:
        return count * SINGLE_SCORES[face]
    return None


def score_selection(dice: list[int]) -> int | None:
    """Score of the dice you want to keep. Every die must contribute, else None."""
    if not dice:
        return None
    counts = Counter(dice)
    candidates = []

    parts = [_group_score(face, c) for face, c in counts.items()]
    if all(p is not None for p in parts):
        candidates.append(sum(parts))

    if len(dice) == 6:
        shape = sorted(counts.values())
        if shape == [1] * 6:
            candidates.append(STRAIGHT)
        elif shape in ([2, 2, 2], [2, 4]):
            candidates.append(THREE_PAIRS)
        elif shape == [3, 3]:
            candidates.append(TWO_TRIPLETS)

    return max(candidates) if candidates else None


def is_pharkle(dice: list[int]) -> bool:
    """True if no subset of this roll scores anything."""
    counts = Counter(dice)
    if 1 in counts or 5 in counts:
        return False
    if any(c >= 3 for c in counts.values()):
        return False
    if len(dice) == 6 and sorted(counts.values()) in ([1] * 6, [2, 2, 2]):
        return False
    return True


# --------------------------------------------------------------------------
# Dice drawing
# --------------------------------------------------------------------------
PIPS = {
    1: ("   ", " o ", "   "),
    2: ("o  ", "   ", "  o"),
    3: ("o  ", " o ", "  o"),
    4: ("o o", "   ", "o o"),
    5: ("o o", " o ", "o o"),
    6: ("o o", "o o", "o o"),
}


def render_dice(values: list[int], ascii_only: bool = False, labels: bool = True) -> str:
    """Draw dice side by side with their position numbers underneath."""
    if ascii_only:
        pip, h, v, tl, tr, bl, br = "o", "-", "|", "+", "+", "+", "+"
    else:
        pip, h, v, tl, tr, bl, br = "●", "─", "│", "┌", "┐", "└", "┘"

    width = 7  # inner width of a die
    rows: list[list[str]] = [[] for _ in range(5)]
    for val in values:
        rows[0].append(tl + h * width + tr)
        for i, pattern in enumerate(PIPS[val], start=1):
            cells = " ".join(pip if ch == "o" else " " for ch in pattern)
            rows[i].append(f"{v} {cells} {v}")
        rows[4].append(bl + h * width + br)

    lines = ["    " + "  ".join(r) for r in rows]
    if labels:
        tags = ["    " + "  ".join(f"[{i}]".center(width + 2) for i in range(1, len(values) + 1))]
        lines += tags
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Game state
# --------------------------------------------------------------------------
@dataclass
class Config:
    target: int = 10000
    opening: int = 500       # points needed in one turn before your first bank counts
    ascii_only: bool = False


@dataclass
class Player:
    name: str
    score: int = 0
    on_board: bool = False


class QuitGame(Exception):
    pass


_help_cfg = Config()


def rules_text(cfg: Config) -> str:
    opening = (
        f"You need {cfg.opening}+ points in a single turn before your first bank counts."
        if cfg.opening
        else "No opening score needed."
    )
    return f"""
  ----------------------------- PHARKLE RULES ------------------------------
  Scoring (every die you keep must be part of a scoring set):
    Single 1 ............ {SINGLE_SCORES[1]:>4}     Single 5 ............ {SINGLE_SCORES[5]:>4}
    Three 1s ............ {triple_score(1):>4}     Three 2s..6s ........ face x 100
    Four of a kind ...... {KIND_SCORES[4]:>4}     Five of a kind ...... {KIND_SCORES[5]:>4}
    Six of a kind ....... {KIND_SCORES[6]:>4}     Straight 1-6 ........ {STRAIGHT:>4}
    Three pairs ......... {THREE_PAIRS:>4}     Two triplets ........ {TWO_TRIPLETS:>4}
    (four of a kind + a pair counts as three pairs)

  Turn: roll six dice and set aside at least one scoring die or combo.
    Then bank your turn total, or roll the dice you have left.
    A roll with no scoring dice is a PHARKLE - you lose the whole turn's points.
  Hot dice: if all six dice score, you may roll all six again.
  {opening}
  First to {cfg.target} triggers the final round: everyone else gets one last turn.
  Highest score after that wins.

  Type die positions to keep (e.g. "1 3 4" or "134").  '?' = rules, 'q' = quit.
  --------------------------------------------------------------------------
"""


def ask(prompt: str) -> str:
    """input() wrapper: '?' prints rules, 'q'/Ctrl-C/Ctrl-D quits."""
    while True:
        try:
            text = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            raise QuitGame
        low = text.lower()
        if low in ("q", "quit", "exit"):
            raise QuitGame
        if low in ("?", "help", "rules"):
            print(rules_text(_help_cfg))
            continue
        return text


def parse_positions(text: str, n: int) -> list[int]:
    if not text or re.search(r"[^\d\s,]", text):
        raise ValueError('Enter die positions such as "1 3 4".')
    positions = sorted({int(d) for d in re.findall(r"\d", text)})
    bad = [p for p in positions if not 1 <= p <= n]
    if bad:
        raise ValueError(f"No die at position {', '.join(map(str, bad))} - choose from 1-{n}.")
    return positions


def choose_dice(roll: list[int]) -> tuple[list[int], int]:
    """Ask which dice to keep until the selection is valid. Returns (dice, points)."""
    n = len(roll)
    while True:
        text = ask(f"  Keep which dice? (positions 1-{n}): ")
        try:
            positions = parse_positions(text, n)
        except ValueError as err:
            print(f"  ! {err}")
            continue
        chosen = [roll[p - 1] for p in positions]
        pts = score_selection(chosen)
        if pts is None:
            print(f"  ! {' '.join(map(str, chosen))} doesn't work: every die you keep must be "
                  "part of a scoring combo. Try again.")
            continue
        return chosen, pts


def ask_roll_or_bank(turn_score: int, dice_left: int) -> str:
    noun = "die" if dice_left == 1 else "dice"
    while True:
        choice = ask(f"  [R]oll {dice_left} {noun}, or [B]ank {turn_score}? ").lower()
        if choice in ("r", "roll"):
            return "roll"
        if choice in ("b", "bank"):
            return "bank"
        print("  ! Type R to roll or B to bank.")


def play_turn(player: Player, cfg: Config, rng: random.Random) -> int:
    """Play one full turn. Returns the points to bank (0 on a Pharkle)."""
    turn_score = 0
    dice_left = 6
    set_aside: list[int] = []

    while True:
        roll = [rng.randint(1, 6) for _ in range(dice_left)]
        noun = "die" if dice_left == 1 else "dice"
        print()
        print(f"  Set aside dice (turn total {turn_score}):")
        if set_aside:
            print(render_dice(set_aside, cfg.ascii_only, labels=False))
        else:
            print("  (none)")
        print("  " + "-" * 60)
        print(f"  {player.name} rolls {dice_left} {noun}:\n")
        print(render_dice(roll, cfg.ascii_only))
        print()

        if is_pharkle(roll):
            lost = f" and loses {turn_score} points" if turn_score else ""
            print(f"  *** PHARKLE! No scoring dice - {player.name} busts{lost}. ***")
            return 0

        chosen, pts = choose_dice(roll)
        turn_score += pts
        set_aside.extend(chosen)
        dice_left -= len(chosen)
        print(f"  Kept {' '.join(map(str, chosen))} for {pts}.  Turn total: {turn_score}")

        if dice_left == 0:
            print("  HOT DICE! All six scored - you get a fresh set of six.")
            dice_left = 6
            set_aside = []

        if player.on_board or turn_score >= cfg.opening:
            if ask_roll_or_bank(turn_score, dice_left) == "bank":
                return turn_score
        else:
            print(f"  Not on the board yet: your first bank needs {cfg.opening} "
                  f"(you have {turn_score}), so you must roll on.")
            ask(f"  Press Enter to roll {dice_left} {'die' if dice_left == 1 else 'dice'}... ")


def print_scoreboard(players: list[Player], cfg: Config, current: int | None = None) -> None:
    width = max(len(p.name) for p in players)
    print("\n  SCOREBOARD")
    for i, p in enumerate(players):
        marker = ">" if i == current else " "
        note = "" if p.on_board or not cfg.opening else f"  (needs {cfg.opening} to get on board)"
        print(f"  {marker} {p.name:<{width}}  {p.score:>6}{note}")


def print_winner(players: list[Player]) -> None:
    best = max(p.score for p in players)
    winners = [p.name for p in players if p.score == best]
    print("\n" + "=" * 60)
    if len(winners) == 1:
        print(f"  {winners[0]} wins with {best} points!")
    else:
        print(f"  It's a tie at {best} between {' and '.join(winners)}!")
    print("=" * 60)


def play_game(players: list[Player], cfg: Config, rng: random.Random) -> None:
    final_trigger: int | None = None
    idx = 0
    while True:
        if final_trigger is not None and idx == final_trigger:
            break
        player = players[idx]

        print("\n" + "=" * 60)
        print(f"  {player.name}'s turn" + ("   (FINAL ROUND)" if final_trigger is not None else ""))
        print("=" * 60)
        print_scoreboard(players, cfg, idx)

        banked = play_turn(player, cfg, rng)
        if banked:
            player.score += banked
            player.on_board = True
            print(f"\n  {player.name} banks {banked} and now has {player.score}.")

        if final_trigger is None and player.score >= cfg.target:
            final_trigger = idx
            if len(players) > 1:
                print(f"\n  {player.name} has reached {cfg.target}! "
                      "Everyone else gets one final turn.")
        idx = (idx + 1) % len(players)

    print_scoreboard(players, cfg)
    print_winner(players)


# --------------------------------------------------------------------------
# Setup / CLI
# --------------------------------------------------------------------------
def supports_unicode() -> bool:
    enc = sys.stdout.encoding or "ascii"
    try:
        "●┌─┐│└┘".encode(enc)
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def prompt_player_count() -> int:
    while True:
        text = ask("How many players? ")
        if text.isdigit() and int(text) >= 1:
            return int(text)
        print("  ! Enter a whole number, 1 or more.")


def main(argv: list[str] | None = None) -> None:
    global _help_cfg
    parser = argparse.ArgumentParser(description="Pharkle dice game for N players in the terminal.")
    parser.add_argument("-n", "--players", type=int, help="number of players")
    parser.add_argument("--names", nargs="+", metavar="NAME", help="player names (sets N if -n is omitted)")
    parser.add_argument("--target", type=int, default=10000, help="winning score (default 10000)")
    parser.add_argument("--opening", type=int, default=500,
                        help="points needed in one turn to get on the board; 0 disables (default 500)")
    parser.add_argument("--ascii", action="store_true", help="draw dice with plain ASCII characters")
    parser.add_argument("--seed", type=int, help="seed the dice for a repeatable game")
    args = parser.parse_args(argv)

    if args.players is not None and args.players < 1:
        parser.error("--players must be at least 1")
    if args.names and args.players and len(args.names) != args.players:
        parser.error("number of --names must match --players")

    cfg = Config(
        target=args.target,
        opening=args.opening,
        ascii_only=args.ascii or not supports_unicode(),
    )
    _help_cfg = cfg
    rng = random.Random(args.seed)
    players: list[Player] = []

    try:
        print("\n  P H A R K L E   (type ? at any prompt for rules, q to quit)\n")
        if args.names:
            players = [Player(n) for n in args.names]
        else:
            n = args.players or prompt_player_count()
            for i in range(1, n + 1):
                name = ask(f"  Name for player {i} [Player {i}]: ") or f"Player {i}"
                players.append(Player(name))
        play_game(players, cfg, rng)
    except QuitGame:
        if players:
            print("\n  Game abandoned. Standings so far:")
            print_scoreboard(players, cfg)
        print()


if __name__ == "__main__":
    main()
