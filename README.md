# fleet_pulse

Spot outlier robots in a fleet from a JSON-lines telemetry file. No dependencies beyond Python 3.

`fleet_pulse/schema.py` documents the line format and validates it. `fleet_pulse/health.py` reads a file and flags robots as `stuck`, `slow`, `low_goal_rate` (last 100 frames), `missing` (absent from the last 10 frames) or `weak_signal`.

```bash
python3 -m fleet_pulse.health sample/fleet.jsonl
python3 -m pytest -q tests
```

The sample file is made up: 6 robots, one stuck from tick 60 and one that stops reporting at tick 150. Checked on that and on frames from a grid simulation, not on a live fleet.

## Credits

Ideas came from open source ROS 2 observability work: [ROSscope](https://discourse.openrobotics.org/t/rosscope-open-source-observability-platform-for-ros-2-fleets-v0-1-0/55338), [ros2_medkit](https://github.com/selfpatch/ros2_medkit) and [Canonical's ROSCon 2025 observability demo](https://ubuntu.com/blog/roscon-2025). Built by [darshmenon](https://github.com/darshmenon).
