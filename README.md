# games
Fun stuff

## Pharkle

Play the terminal version with Python 3:

```sh
python3 pharkle.py
```

The game asks how many people are playing and for their names. You can also
provide them on the command line:

```sh
python3 pharkle.py -n 3
python3 pharkle.py --names Ann Bo Cy
```

### How to play

Players take turns rolling six dice. Each roll shows numbered positions. Enter
the position numbers of at least one scoring die or combination to set aside,
for example `1 3 4` or `134`. Every die in your selection must score. After
keeping dice, choose to roll the remaining dice or bank your turn total.

Scoring:

- A single 1 is worth 100 points; a single 5 is worth 50.
- Three 1s score 300; three of any other face score face value × 100. Four,
  five, and six of a kind score 1,000, 2,000, and 3,000 respectively.
- A straight (1–6) scores 1,500; three pairs (including four of a kind plus a
  pair) score 1,500; two triplets score 2,500.

By default, you must score at least 500 points in a single turn before your
first bank counts and puts you on the board. If you roll and none of the dice
can score, you Pharkle: you lose all points accumulated during that turn. If all
six dice score, you get hot dice and may roll all six again.

The first player to reach 10,000 points starts the final round, in which every
other player gets one last turn. The highest score wins.

At any prompt, enter `?` for the rules or `q` to quit. Ctrl-C and Ctrl-D also
quit. Use `--help` to see all options, including `--target` to change the
winning score, `--opening` to change the opening requirement (set it to `0` to
disable), `--ascii` for plain-text dice, and `--seed` for repeatable rolls.

### Strategy simulation

Run `python3 simulate_pharkle_strategy.py` to simulate single-player games up to
10,000 points. Edit `pharkle_strategy.json` to set the number of games and the
minimum number of dice that must remain to continue rolling (2–6). After the
simulator sets aside its chosen scoring dice, it rerolls if the remaining dice
count is at least this threshold; otherwise, it banks the turn. For example,
with a threshold of `3`, it rerolls with 3 or more dice left and banks with 1
or 2 left. Hot dice reset the available count to six. Before the first bank
meets the 500-point opening requirement, it must continue rolling regardless
of the threshold. A value of `1` is rejected because it would never bank.

The simulator selects the scoring subset with the highest points, breaking
ties by keeping fewer dice. It displays simulation progress and reports
per-game average and median turns and Pharkles, with histograms of both
distributions.

Set `keep_single_one_instead_of_three_ones` to `true` to keep at most one 1 when
a roll contains exactly three 1s, rather than taking them as three of a kind.
Use `--config path/to/file.json` to load a different settings file.
