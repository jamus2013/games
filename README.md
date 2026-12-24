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
