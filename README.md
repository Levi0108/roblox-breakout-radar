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
- **Per week:** the week kind is read off the platform itself, the median
  ratio of second-week to first-week daily visits across eligible games.
  The list is short in a quiet week (3 picks, only 2-4 breakouts exist),
  4 in a normal week, 10 in a viral week, and empty in a no-breakout
  week, where any pick scores 0.

## Local check

On the kit's practice snapshots, with the kit checker at 0.4 bar:
ex1 scores 1.0, and 11 of 12 practice snapshots pass (p01-p12: only p01
fails, at 0.296). Runs in about 0.08 s per snapshot, identical bytes on
repeat runs.

## License

MIT. See [LICENSE](LICENSE).
