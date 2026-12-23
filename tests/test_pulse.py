import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from fleet_pulse.health import health, load  # noqa: E402
from fleet_pulse.schema import problems  # noqa: E402

SAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sample', 'fleet.jsonl')


def frames(n, plans):
    return [{'t': t, 'robots': [dict(zip(('x', 'y', 'idle_ticks', 'state', 'signal'), f(t)),
                                      id=i, goal=[0, 0]) for i, f in plans.items()],
             'summary': {}} for t in range(n)]


def ok(i):
    return lambda t: (t, i, 0, 'at_goal' if t % 10 == 9 else 'moving', None)


class TestPulse(unittest.TestCase):
    def test_sample_is_valid_and_flags_the_two_injected_faults(self):
        fr = load(SAMPLE)
        self.assertEqual([p for f in fr for p in problems(f)], [])
        res = health(fr)
        self.assertIn('stuck', res[3]['flags'])
        self.assertIn('missing', res[5]['flags'])
        self.assertEqual([i for i in res if i not in (3, 5) and res[i]['flags']], [])

    def test_validator_catches_bad_state_and_missing_keys(self):
        bad = {'t': 1, 'robots': [{'id': 0, 'x': 0, 'y': 0, 'goal': [0, 0], 'idle_ticks': 0,
                                    'state': 'lost', 'signal': None}],
               'summary': {'goals_reached': 0, 'stalled': 0, 'collisions': 0, 'weak_ticks': 0}}
        self.assertTrue(any('bad state' in p for p in problems(bad)))
        self.assertTrue(problems({'t': 1}))

    def test_slow_recent_goal_rate_and_dropout(self):
        plans = {i: ok(i) for i in range(3)}
        plans[3] = lambda t: (t, 3, 0, 'at_goal' if t % 10 == 9 and t < 60 else 'moving', None)
        fr = frames(200, plans)
        self.assertEqual(health(fr)[3]['flags'], ['low_goal_rate'])
        for f in fr[100:]:
            f['robots'] = [r for r in f['robots'] if r['id'] != 2]
        self.assertIn('missing', health(fr)[2]['flags'])

    def test_small_fleet_not_flagged_for_relative_metrics(self):
        res = health(frames(50, {0: ok(0), 1: lambda t: (1, 1, 5, 'waiting', None)}))
        self.assertEqual(res[1]['flags'], [])

    def test_weak_signal_only_when_outlier(self):
        weak = lambda t: (t, 0, 0, 'moving', 0.1)  # noqa: E731
        res = health(frames(50, {i: weak for i in range(4)}))
        self.assertTrue(all('weak_signal' not in r['flags'] for r in res.values()))


if __name__ == '__main__':
    unittest.main()
