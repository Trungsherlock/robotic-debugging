# System overview

This is the short system briefing an interviewer would give you before a round.
You can keep it open while you debug.

## Components

```
camera.py ──writes──> runtime/sensor.json ──read by──> robot.py ──HTTP POST──> controller.py
                                                          │                         │
                                     config.json ─────────┤                         │
                            (calibration.json, round 7) ──┘          reads config.json (safety)
```

| Process | Role | Log |
|---|---|---|
| `camera.py` | Publishes a detection frame to `runtime/sensor.json` | `camera.log` |
| `robot.py` | Reads each new frame and asks the controller to run a pick-and-place cycle | `robot.log` |
| `controller.py` | Mock motion controller: validates and "executes" cycles | `controller.log` |

All three are ordinary Python processes started by `lab.py run`. They are not
systemd services.

## Expected behaviour

- The camera publishes at **4 fps**, about every 0.25 s.
- Each frame has a `sequence` number and a `captured_at` time in Unix seconds.
- The robot rejects frames older than `camera.max_age_s` (2.0 s).
- Each cycle takes the controller about **0.1 s** of simulated arm motion.
- Normal throughput is roughly **2 controller-confirmed cycles per second**.

## Controller API

- The address and a local token are in `runtime/controller_endpoint.json`. The
  port changes on every start.
- `GET /health` returns readiness, safety status, and `completed_cycles`.
- `POST /api/cycle` with body `{"target_x_m": <float>}`.
  - `target_x_m` is in **metres**. The valid range is 0.0 to 0.6.
  - Returns 404 for an unknown route, 409 if the safety zone is occupied, and 422
    if the target is out of range.
- The controller independently enforces the mock safety-zone condition.

## Configuration and units

| Value | Where | Unit |
|---|---|---|
| `job.target_x_mm` | `config.json` | millimetres |
| `job.box_mass_kg`, `tool.payload_limit_kg` | `config.json` | kilograms (numbers) |
| `camera.fps` | `config.json` | frames per second |
| `camera.max_age_s` | `config.json` | seconds |
| `controller.timeout_s` | `config.json` | seconds the robot waits for a reply |
| `offset_x_mm` | `calibration.json` (when used) | millimetres, added to the job target |

Restart after any change to Python source or configuration.

## Limits of the simulation

These files simulate data flow and failures. They do not model real dynamics,
calibration, electrical measurements, or real robotics tools.
