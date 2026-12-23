"""Telemetry line format and a validator. No dependencies.

One JSON object per line:
  {"t": int,
   "robots": [{"id": int, "x": int, "y": int, "goal": [x, y], "idle_ticks": int,
               "state": "moving|waiting|stalled|at_goal", "signal": float|null}],
   "summary": {"goals_reached": int, "stalled": int, "collisions": int, "weak_ticks": int}}
"""
STATES = {'moving', 'waiting', 'stalled', 'at_goal'}
ROBOT_KEYS = {'id', 'x', 'y', 'goal', 'idle_ticks', 'state', 'signal'}
SUMMARY_KEYS = {'goals_reached', 'stalled', 'collisions', 'weak_ticks'}


def problems(frame):
    """List of strings describing what is wrong with one frame (empty if fine)."""
    out = []
    if not isinstance(frame.get('t'), int):
        out.append('t is not an int')
    for r in frame.get('robots', []):
        if set(r) != ROBOT_KEYS:
            out.append(f"robot {r.get('id')}: keys {sorted(set(r) ^ ROBOT_KEYS)} differ")
        elif r['state'] not in STATES:
            out.append(f"robot {r['id']}: bad state {r['state']}")
    if 'robots' not in frame:
        out.append('no robots')
    if set(frame.get('summary', {})) != SUMMARY_KEYS:
        out.append('summary keys differ')
    return out
