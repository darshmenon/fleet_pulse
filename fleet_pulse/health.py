"""Flag outlier robots in a status_export JSON-lines file. No ROS.

Per robot over the file: move_rate (ticks with a position change / ticks),
goals (at_goal ticks), max_idle (longest idle_ticks seen), weak_rate (share of
ticks with signal below WEAK_SIGNAL, only when signal is not null).

Flags:
  stuck          max_idle reached STALL_TICKS
  slow           move_rate below SLOW_FRACTION of the fleet median
  low_goal_rate  goals in the last RECENT frames (or the whole file if shorter)
                 below GOAL_FRACTION of the fleet median
  missing        robot not reported in the last MISSING_TICKS frames
  weak_signal    weak_rate above WEAK_SHARE and at least WEAK_MARGIN above the
                 fleet median (a map that is weak everywhere flags nobody)
Slow and low_goal_rate need at least 3 robots and a non-zero median, so a small
or idle fleet does not flag everyone. Usage: python3 -m fleet_pulse.health file.jsonl
"""
import json
import statistics
import sys

STALL_TICKS = 40
SLOW_FRACTION = 0.5
GOAL_FRACTION = 0.5
RECENT = 100
MISSING_TICKS = 10
WEAK_SIGNAL = 0.35
WEAK_SHARE = 0.5
WEAK_MARGIN = 0.2


def load(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def stats(frames):
    out = {}
    prev = {}
    recent_from = max(len(frames) - RECENT, 0)
    for k, fr in enumerate(frames):
        for r in fr['robots']:
            s = out.setdefault(r['id'], dict(ticks=0, moved=0, goals=0, recent=0, max_idle=0, last=0,
                                             sig=0, weak=0))
            s['ticks'] += 1
            pos = (r['x'], r['y'])
            s['moved'] += r['id'] in prev and prev[r['id']] != pos
            prev[r['id']] = pos
            s['goals'] += r['state'] == 'at_goal'
            s['recent'] += r['state'] == 'at_goal' and k >= recent_from
            s['last'] = k
            s['max_idle'] = max(s['max_idle'], r['idle_ticks'])
            if r.get('signal') is not None:
                s['sig'] += 1
                s['weak'] += r['signal'] < WEAK_SIGNAL
    return out


def health(frames):
    """Return {robot id: {'move_rate', 'goals', 'max_idle', 'flags': [...]}}."""
    st = stats(frames)
    rates = {i: s['moved'] / max(s['ticks'] - 1, 1) for i, s in st.items()}
    med_rate = statistics.median(rates.values()) if rates else 0
    med_goals = statistics.median(s['recent'] for s in st.values()) if st else 0
    big = len(st) >= 3
    weak = {i: s['weak'] / s['sig'] for i, s in st.items() if s['sig']}
    med_weak = statistics.median(weak.values()) if weak else 0
    out = {}
    for i, s in st.items():
        flags = []
        if s['last'] < len(frames) - MISSING_TICKS:
            flags.append('missing')
        if s['max_idle'] >= STALL_TICKS:
            flags.append('stuck')
        if big and med_rate > 0 and rates[i] < SLOW_FRACTION * med_rate:
            flags.append('slow')
        if big and med_goals > 0 and s['recent'] < GOAL_FRACTION * med_goals:
            flags.append('low_goal_rate')
        if i in weak and weak[i] > WEAK_SHARE and weak[i] >= med_weak + WEAK_MARGIN:
            flags.append('weak_signal')
        out[i] = {'move_rate': round(rates[i], 3), 'goals': s['goals'],
                  'max_idle': s['max_idle'], 'flags': flags}
    return out


if __name__ == '__main__':
    res = health(load(sys.argv[1]))
    for i, r in res.items():
        print(f"robot {i}: move {r['move_rate']} goals {r['goals']} "
              f"max_idle {r['max_idle']} {','.join(r['flags']) or 'ok'}")
    print('flagged:', sorted(i for i, r in res.items() if r['flags']))
