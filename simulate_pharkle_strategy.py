#!/usr/bin/env python3
"""Simulate a single-player Pharkle strategy across many games."""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pharkle

TARGET_SCORE = 10_000
CONFIG_PATH = Path(__file__).with_name("pharkle_strategy.json")


@dataclass(frozen=True)
class Settings:
    games: int
    min_dice_to_reroll: int
    keep_single_one_instead_of_three_ones: bool


def load_settings(path: Path) -> Settings:
    try:
        with path.open(encoding="utf-8") as config_file:
            data: Any = json.load(config_file)
    except OSError as err:
        raise SystemExit(f"Could not read config file {path}: {err}") from err
    except json.JSONDecodeError as err:
        raise SystemExit(f"Invalid JSON in config file {path}: {err}") from err

    if not isinstance(data, dict):
        raise SystemExit("Config must be a JSON object.")

    required = {
        "games",
        "min_dice_to_reroll",
        "keep_single_one_instead_of_three_ones",
    }
    missing = required - data.keys()
    unknown = data.keys() - required
    if missing:
        raise SystemExit(f"Missing config key(s): {', '.join(sorted(missing))}.")
    if unknown:
        raise SystemExit(f"Unknown config key(s): {', '.join(sorted(unknown))}.")

    games = data["games"]
    if type(games) is not int or games < 1:
        raise SystemExit("'games' must be a positive integer.")

    minimum = data["min_dice_to_reroll"]
    if type(minimum) is not int or not 2 <= minimum <= 6:
        raise SystemExit(
            "'min_dice_to_reroll' must be an integer from 2 to 6; "
            "a minimum of 1 would never bank a turn."
        )

    keep_single = data["keep_single_one_instead_of_three_ones"]
    if type(keep_single) is not bool:
        raise SystemExit("'keep_single_one_instead_of_three_ones' must be true or false.")

    return Settings(games, minimum, keep_single)


def choose_scoring_dice(roll: list[int], keep_single_one: bool) -> tuple[int, int]:
    """Return (dice kept, points), maximizing score and then dice left to reroll."""
    best_count = 0
    best_points = -1
    ones_on_roll = roll.count(1)

    for mask in range(1, 1 << len(roll)):
        selection = [die for index, die in enumerate(roll) if mask & (1 << index)]
        if keep_single_one and ones_on_roll == 3 and selection.count(1) > 1:
            continue

        points = pharkle.score_selection(selection)
        if points is None:
            continue
        if points > best_points or (points == best_points and len(selection) < best_count):
            best_count = len(selection)
            best_points = points

    if best_points < 0:
        raise RuntimeError(f"No scoring selection found for roll {roll}.")
    return best_count, best_points


def play_game(rng: random.Random, settings: Settings) -> tuple[int, int]:
    """Return (turns to reach the target, Pharkles in the game)."""
    score = 0
    on_board = False
    turns = 0
    pharkles = 0

    while score < TARGET_SCORE:
        turns += 1
        turn_score = 0
        dice_to_roll = 6

        while True:
            roll = [rng.randint(1, 6) for _ in range(dice_to_roll)]
            if pharkle.is_pharkle(roll):
                pharkles += 1
                break

            kept_count, points = choose_scoring_dice(
                roll, settings.keep_single_one_instead_of_three_ones
            )
            turn_score += points
            dice_to_roll -= kept_count
            if dice_to_roll == 0:
                dice_to_roll = 6

            if not on_board and turn_score < pharkle.Config().opening:
                continue
            if dice_to_roll >= settings.min_dice_to_reroll:
                continue

            score += turn_score
            on_board = True
            break

    return turns, pharkles


def report_progress(completed: int, total: int) -> None:
    if sys.stderr.isatty():
        width = 30
        filled = completed * width // total
        bar = "#" * filled + "-" * (width - filled)
        ending = "\n" if completed == total else "\r"
        print(f"Games [{bar}] {completed}/{total}", end=ending, file=sys.stderr, flush=True)
    else:
        interval = max(1, total // 100)
        if completed % interval == 0 or completed == total:
            print(f"Games completed: {completed}/{total}", file=sys.stderr, flush=True)


def print_histogram(title: str, values: list[int]) -> None:
    minimum = min(values)
    maximum = max(values)
    bin_count = min(10, maximum - minimum + 1)
    bin_width = math.ceil((maximum - minimum + 1) / bin_count)
    ranges = [
        (start, min(start + bin_width - 1, maximum))
        for start in range(minimum, maximum + 1, bin_width)
    ]
    counts = [
        sum(start <= value <= end for value in values)
        for start, end in ranges
    ]
    max_count = max(counts)

    print(f"\n{title} distribution (games per range):")
    for (start, end), count in zip(ranges, counts):
        label = f"{start}" if start == end else f"{start}-{end}"
        bar_length = max(1, round(count / max_count * 30)) if count else 0
        print(f"  {label:>9} | {'#' * bar_length} {count}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate an automatic Pharkle strategy.")
    parser.add_argument(
        "--config",
        type=Path,
        default=CONFIG_PATH,
        help=f"JSON settings file (default: {CONFIG_PATH.name})",
    )
    args = parser.parse_args()
    settings = load_settings(args.config)
    rng = random.Random()

    turns_per_game = []
    pharkles_per_game = []
    for completed in range(1, settings.games + 1):
        turns, pharkles = play_game(rng, settings)
        turns_per_game.append(turns)
        pharkles_per_game.append(pharkles)
        report_progress(completed, settings.games)

    print(f"Games simulated: {settings.games}")
    print(f"Average turns to reach {TARGET_SCORE}: "
          f"{statistics.fmean(turns_per_game):.2f} per game")
    print(f"Median turns to reach {TARGET_SCORE}: "
          f"{statistics.median(turns_per_game):.2f} per game")
    print(f"Average Pharkles: {statistics.fmean(pharkles_per_game):.2f} per game")
    print(f"Median Pharkles: {statistics.median(pharkles_per_game):.2f} per game")
    print_histogram("Turns to reach target", turns_per_game)
    print_histogram("Pharkles per game", pharkles_per_game)


if __name__ == "__main__":
    main()
