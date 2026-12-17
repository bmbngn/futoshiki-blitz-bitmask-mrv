# Futoshiki bitmask closure + hidden singles + MRV: 31-puzzle practice file in ~45ms whole-run, 57/57 generated minimal-clue grids solved

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![make.fun rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/bmbngn/futoshiki-blitz-bitmask-mrv/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![make.fun reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/bmbngn/futoshiki-blitz-bitmask-mrv/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

A single-file Python program (`main.py`, standard library only) that reads
one batch of Futoshiki puzzles from `/input/<id>.in` and writes the solved
grids to `/output/<id>.out` (`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`
override the directories for local grading).

Each cell's candidates are one int bitmask. One queue-driven closure runs
three deduction rules to a fixed point: singletons clear their row/column
peers, inequalities trim bounds through chains of empty cells (full arc
consistency for a strict inequality), and hidden singles force a value
that fits in only one cell of a row or column. Search branches on the
fewest-candidates cell, ties broken by dynamic degree, values tried
most-constraining first. On 57 self-generated minimal-clue puzzles
(sizes 6–8, clues removed while the solution stayed unique) hidden
singles cut search nodes roughly tenfold versus singleton+inequality
propagation alone, and the ordering roughly halved them again; all 57
solved in about 45ms in-process locally. The public practice file
(31 puzzles) runs in about 45ms whole-run including Python start,
against the 1.9s per-test cap.

## Run

```sh
python3 -P -s main.py   # reads /input/<id>.in, writes /output/<id>.out
```

## License

MIT — see `LICENSE`.
