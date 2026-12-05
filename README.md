# Two_floor_rebuild — Nine Floors v7 game and PatchGuard v2 checker

A three-floor platformer (Nine Floors v7) written in Python with pygame, together
with the checker (PatchGuard v2) that judges patches to it.

The checker runs outside the game. It replays two fixed input scripts, compares the
final state with recorded digests, and then runs 16 check families (meta, data, spec,
time, cons, cap, det, gold, cp, crumb, door, boss, carry, move, spring, combo).

## Layout

```
game/rules.py          simulation, no pygame import
game/data/level.json   all level numbers (three floors, boss, gates, crumble slabs)
game/main.py           window, camera and input (outside the checker)
game/tests/            38 unit tests (the gate)
checker/probe.py       the checker: 16 families, JSON verdict
checker/faults.py      36 tuning defects, 8 held-out, 5 blind, 6 refactors
checker/experiment.py  five policies (B0, B1, B2, B3, Ours) on 56 cases
checker/harness.py     copy tree, apply patch, replay, digest
checker/golden.json    recorded replay digests
report_assets/         figures, results.json and the scripts that draw them
```

## Run the game

```bash
pip install -r requirements.txt
cd game && python main.py
```

Controls: arrow keys or A/D to move, space or up to jump. Three floors: rooftops,
the works, the skyline, with a three-phase boss on the last floor.

## Run the tests and the checker

```bash
cd game && python -m unittest discover -s tests -t .   # 38 unit tests
cd .. && python checker/probe.py . --scenario all      # full verdict, JSON
python checker/experiment.py                           # 5 policies on 56 cases
```

XIE Taoyu, 3230773, MScCT, Lingnan University, CDT501 Section 3.
