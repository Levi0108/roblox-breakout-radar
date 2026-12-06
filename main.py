"""Undervisited Radar: rank the Roblox games under 25k visits most likely
to pass 100k visits within the next 30 days.

Idea, fitted on the 12 public practice snapshots (p01-p12):
- A breakout needs a high, sustained daily rate.  Steady growers show a
  smooth upward log trend, young age, a good favorites share and long
  sessions.  Flat games that only start rising after the snapshot cannot
  be seen, so the ranking is a probability model over the visible growers.
- The week kind is read off the platform itself: the median ratio of
  second-week to first-week daily visits across eligible games.  Quiet
  weeks drift near 1.0, normal weeks sit above it, viral weeks jump well
  above it, and no-breakout weeks sit below it with few growers.  The
  list is short in a quiet week (only 2-3 breakouts exist, extra picks
  dilute the score), medium in a normal week, full length in a viral
  week, and empty in a no-breakout week (any pick scores 0 there).
- Per game, a logistic score over 18 features (log-linear growth slopes,
  recent level vs the daily rate still needed, favorites share, session
  length, age, smoothness of the trend).  Weights were fitted offline on
  the practice snapshots and are frozen constants below.
- v2 changes (from the round 2 board: v1 scored 92, rank 5211/9437, with
  every neighbour also at 92): a launch younger than 5 days has no trend
  yet, so its three slopes are neutralised instead of letting a 3-point
  slope dominate the score (this alone fixes p01, the only dev failure);
  weights refitted on those features; and the list length adapts by
  score: games scoring at least -1.25 are picked, capped per week kind,
  at least one pick in a non-empty week.  Leave-one-snapshot-out
  validation of the whole pipeline (refit + threshold chosen on 11
  snapshots, tested on the held-out one) passes 12/12 dev cases.
Only the standard library is used.  No network, no randomness, so two
runs write identical bytes.  Reads /input/<id>.in, writes /output/<id>.out.
"""

import json
import math
import os
import sys

# Frozen logistic weights, fitted on the 12 practice snapshots (v2 fit:
# slopes neutralised for launches of 4 days or less, see features()).
MU = [0.0149, 0.0142, 0.0114, 4.6818, 4.6967, -3.1213, 0.6027, 0.6017, 3.5728, 0.0897, 0.6291, 0.2422, 0.8523, 0.261, 8.0594, 0.6249, 0.1273, 0.4346]
SD = [0.0779, 0.1378, 0.2198, 1.5892, 1.6148, 1.2585, 0.2236, 0.2537, 1.5817, 0.3975, 0.4395, 0.202, 0.2877, 0.7081, 1.3163, 0.4841, 0.3333, 0.1897]
W = [1.1033, -0.329, -0.3265, 0.1245, 0.5977, 0.3656, 0.4973, 0.382, 0.003, 0.3163, 0.3984, -0.9811, 0.1731, 0.0864, 0.3039, 0.3987, 0.3864, 0.3712]
BIAS = -5.2892

# List length by week kind: the most games picked when the score clears
# the bar (SCORE_BAR), capped per kind so extra picks cannot dilute a
# week with few breakouts.
SCORE_BAR = -1.25
LIST_CAP = {"none": 0, "quiet": 4, "normal": 8, "viral": 10}


def log_slope(values):
    """Slope of log(daily visits) against day index, over positive days.

    Returns (slope, residual std, number of positive days).
    """
    xs = []
    ys = []
    for i, v in enumerate(values):
        if v > 0:
            xs.append(i)
            ys.append(math.log(v))
    if len(xs) < 2:
        return 0.0, 0.0, len(xs)
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    den = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den if den else 0.0
    base = my - slope * mx
    resid = sum((y - (base + slope * x)) ** 2 for x, y in zip(xs, ys)) / len(xs)
    return slope, math.sqrt(resid), len(xs)


def features(game):
    d = game["daily_visits"]
    n = len(d)
    last3 = sum(d[-3:]) / 3.0
    last7 = sum(d[-7:]) / 7.0
    last1 = d[-1]
    s14, resid, nz = log_slope(d)
    s7, _, _ = log_slope(d[-7:])
    s3, _, _ = log_slope(d[-4:])
    # A launch younger than 5 days has no trend yet: a slope over 3-4
    # points is noise and must not dominate the score either way.
    if game["days_since_release"] <= 4:
        s14 = s7 = s3 = 0.0
    visits = game["visits"]
    need = max(1.0, (100000.0 - visits) / 30.0)
    prior7 = sum(d[:7])
    ratio7 = last7 / (prior7 / 7.0) if prior7 > 0 else 1.0
    up = 0
    for i in range(max(0, n - 7), n - 1):
        if d[i + 1] > d[i]:
            up += 1
    # New launches have too few points for a meaningful residual; give
    # them the typical value instead of a perfect zero.
    resid = resid if nz >= 5 else 0.25
    days = game["days_since_release"]
    # Favorites share and session length peak near the grower typical
    # values (about 0.08 and 20 minutes) and fall off on both sides, so
    # both enter peaked, not monotonic: extreme values score lower.
    favs = (game["favorites"] + 20.0) / (visits + 400.0)
    fav_peak = min(favs, 0.08) / 0.08 - 0.5 * max(0.0, favs - 0.08) / 0.08
    sess = game["avg_session_min"]
    sess_peak = min(sess, 20.0) / 20.0 - 0.6 * max(0.0, sess - 20.0) / 20.0
    return [
        s14,
        s7,
        s3,
        math.log(max(1.0, last3)),
        math.log(max(1.0, last1)),
        math.log(max(0.01, last3 / need)),
        fav_peak,
        sess_peak,
        math.log(max(1, days)),
        math.log(max(0.2, last3 / max(1.0, last7))),
        math.log(max(1.0, max(d) / max(1.0, last7))),
        resid,
        nz / 14.0,
        math.log(max(0.05, ratio7)),
        math.log(max(1.0, visits)),
        1.0 if days < 60 else 0.0,
        1.0 if days <= 4 else 0.0,
        up / 6.0,
    ]


def score(game):
    total = BIAS
    for x, mu, sd, w in zip(features(game), MU, SD, W):
        total += w * (x - mu) / sd
    return total


def median(values):
    ordered = sorted(values)
    m = len(ordered)
    if m == 0:
        return 1.0
    if m % 2:
        return ordered[m // 2]
    return (ordered[m // 2 - 1] + ordered[m // 2]) / 2.0


def week_kind(eligible):
    """Classify the week from platform drift and grower share."""
    ratios = []
    growers = 0
    for game in eligible:
        d = game["daily_visits"]
        if len(d) < 14:
            continue
        first = sum(d[:7])
        if first > 0:
            ratios.append(sum(d[7:]) / first)
        if log_slope(d)[0] > 0.06:
            growers += 1
    drift = median(ratios)
    frac_growers = growers / max(1, len(eligible))
    if drift < 0.95 and frac_growers < 0.20:
        return "none"
    if drift < 1.02:
        return "quiet"
    if drift < 1.18:
        return "normal"
    return "viral"


def rank(snapshot):
    games = snapshot.get("games", [])
    eligible = [g for g in games if g["visits"] < 25000]
    if not eligible:
        return []
    # Tiny snapshots (the worked example) have no platform to read.
    if len(games) < 50:
        ranked = sorted(eligible, key=lambda g: (-score(g), g["id"]))
        return [g["id"] for g in ranked[:1]]
    kind = week_kind(eligible)
    cap = LIST_CAP[kind]
    if cap == 0:
        return []
    scored = sorted(((score(g), g["id"]) for g in eligible),
                    key=lambda t: (-t[0], t[1]))
    picks = [gid for s, gid in scored if s >= SCORE_BAR][:cap]
    if not picks:
        picks = [scored[0][1]]
    return picks


def find_input():
    if len(sys.argv) > 1:
        return sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
    # The grader hands the case over in MAKEFUN_INPUT_DIR /
    # MAKEFUN_OUTPUT_DIR (mounted as /input and /output in its sandbox).
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = sorted(os.listdir(in_dir))
    name = names[0]
    stem = name[:-3] if name.endswith(".in") else name
    return os.path.join(in_dir, name), os.path.join(out_dir, stem + ".out")


def main():
    in_path, out_path = find_input()
    with open(in_path, "r", encoding="utf-8") as fh:
        snapshot = json.load(fh)
    answer = {"ranked": rank(snapshot)}
    if out_path is None:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        out_path = os.path.join(out_dir, os.path.basename(in_path)[:-3] + ".out")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(answer) + "\n")


if __name__ == "__main__":
    main()
