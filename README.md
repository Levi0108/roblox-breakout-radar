# Undervisited Radar: Rank the Next Roblox Breakout

[![make.fun](https://make.fun/badge.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![competition](https://make.fun/badge-competition.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Entry for the [Undervisited Radar make.fun bounty](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4): rank the Roblox games under 25,000 visits most likely to pass 100,000 visits within the next 30 days.

## How it works

`main.py` (Python 3.13, standard library only, no network, deterministic)
reads one snapshot from `/input/<id>.in` and writes `{"ranked": [...]}` to
`/output/<id>.out`.

- **Per game:** a logistic score over 18 features fitted on the 12 public
  practice snapshots: log-linear growth slopes (14-day, 7-day, 4-day),
  recent daily level versus the daily rate still needed to reach 100k,
  favorites share and session length (both peaked near the typical grower
  values, about 0.08 and 20 minutes), age, and smoothness of the trend.
  Young, smooth, steady growers score highest; one-day spikes and old
  flat games score low.
- **Young launches:** a game released 4 days ago or less has no trend
  yet, so its three growth slopes are neutralised instead of letting a
  slope over 3-4 points dominate the score either way.
- **Per week:** the week kind is read off the platform itself, the median
  ratio of second-week to first-week daily visits across eligible games.
  Games scoring at least -1.25 are picked, capped per kind (quiet 4,
  normal 8, viral 10, at least one pick), and the list is empty in a
  no-breakout week, where any pick scores 0.

## Local check

On the kit's practice snapshots, with the kit checker at 0.4 bar:
ex1 scores 1.0, and all 12 practice snapshots pass (p01 0.613, p02
0.613, p03 0.704, p04 0.553, p05 0.637, p06 0.624, p07 0.722, p08 0.801,
p09 0.649, p10-p12 1.0). Leave-one-snapshot-out validation of the whole
pipeline (refit + threshold chosen on 11 snapshots, tested on the
held-out one) also passes 12/12. Runs in about 0.08 s per snapshot,
identical bytes on repeat runs.

Round 2 board: v1 scored 92, rank 5211/9437. v2 fixes p01 (the only dev
failure of v1) and adapts the list length by score.

## License

MIT. See [LICENSE](LICENSE).
