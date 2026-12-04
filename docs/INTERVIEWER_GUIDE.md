# Interviewer guide: SPOILERS

Close this file during a round. If you are stuck for more than 10 minutes, read
only the next hint for that round, then close the file again.

What a strong candidate does in any round:

- Restates the symptom and asks what "working" looks like before touching anything.
- Checks the basics first: are all processes running (`status`, `ps`)? Is data fresh?
- Reads logs from **every** service, not only the one that looks broken.
- Says each hypothesis aloud and names the evidence that would confirm or rule it out.
- Makes the smallest fix, restarts, runs `check`, and says what is still uncertain.
- Never disables a safety or timing check to make the symptom go away.

---

## Round 1: wrong route

1. Is the robot's request reaching the controller? Read `controller.log`.
2. Compare the route the controller expects with the one the robot sends.

**Cause:** `config.json` has `controller.cycle_path` set to `/api/move`. The controller only accepts `/api/cycle`.
**Fix:** change the config value back to `/api/cycle`.

## Round 2: frozen camera timestamp

1. The sequence number increases. Does `captured_at` also change? Run `status` twice.
2. Where in `camera.py` is `captured_at` assigned?

**Cause:** `captured_at` is set once, before the loop. After `max_age_s` (2 s) every frame looks stale.
**Fix:** move `captured_at = time.time()` back inside the loop.
**Talking point:** a counter that moves is not proof the data is fresh. Real systems
hit this with frozen camera drivers or replayed buffers.

## Round 3: string in config

1. Did the robot process exit? What is the last thing in `robot.log`?
2. The traceback compares two values. What types are they?

**Cause:** `box_mass_kg` is `"2.0"`, a string, so comparing it with a float raises a TypeError at startup.
**Fix:** change it to `2.0`. Better: validate the config types at load time.

## Round 4: units (mm sent as m)

1. Which value does the controller reject, and what range does it accept?
2. What units is the config value in, and what units does the API expect?

**Cause:** `robot.py` sends `target_x_mm` (250) as `target_x_m`.
**Fix:** divide by 1000. Do **not** widen the controller limit.

---

## Round 5: low camera frame rate (no errors)

1. Measure throughput: run `status` twice, a few seconds apart, and compare `completed_cycles`.
   The contract says about 2 per second.
2. What is the robot waiting for? See `robot_state.json`: `detail` is usually
   "Waiting for another camera frame".
3. How fast is the camera actually publishing? Compare frame numbers over time, or
   read the camera's startup log line.

**Cause:** `camera.fps` is `0.5` instead of `4`. The robot is healthy but starved of frames.
**Fix:** set `fps` back to 4 and restart.
**Red herrings:** "Auto-exposure adjusted" warnings are harmless. You may also see an
occasional "Stale camera timestamp" error: it is a *side effect* of slow frames
(frames can be up to 2 s old), not a separate bug.
**Talking point:** "no errors" doesn't mean healthy. Measure the rate and compare it
with the expected rate.

## Round 6: stale lock file after a power loss

1. `status` shows the robot EXITED. What did it log just before exiting?
2. How does the robot decide that another instance is running? Run `grep -n lock robot.py`.
3. The lock file starts with a dot. Use `ls -la`. Which PID does it contain? Is that
   process alive (`ps -p <pid>`)?

**Cause:** the power loss left `runtime/.robot.lock` behind, and the PID in it is
not running. The robot only checks whether the file exists, not whether its owner is alive.
**Fix:** confirm that no robot process is running, then remove the lock and restart.
**Extra credit:** propose a code fix: check whether the PID is alive before
refusing to start, or use an OS-level lock such as `fcntl.flock` that is released
automatically when the process dies.
**What not to do:** delete the lock *without first checking* that no other robot
instance is running. Two instances controlling one arm is dangerous.

## Round 7: two layers (permissions, then calibration schema/units)

1. What does `robot.log` say? Look at `ls -l calibration.json`.
2. After fixing permissions, the error changes to just `'offset_x_mm'`. What kind
   of Python exception prints only a key name?
3. Compare the new file with `calibration_old_camera.json`, the contract in the
   system overview (docs/SYSTEM_OVERVIEW.md), and the technician's note.

**Cause, layer 1:** `calibration.json` has mode `000`, so nobody can read it. Fix with `chmod 644`.
**Cause, layer 2:** the new file uses `offset_x_m: 0.04` (metres). The robot expects
`offset_x_mm` (millimetres).
**Fix:** `"offset_x_mm": 40.0`, which matches the technician's 40 mm measurement.
Do not reuse 35.0 from the old camera.
**Red herring:** a "No such file or directory" error for `sensor.json` or
`controller_endpoint.json` in the first second is a startup race. It resolves on its own.
**Talking points:** expect the next problem to appear once the first one is fixed.
On Linux, `sudo` would hide the permission problem rather than fix it.

## Round 8: client timeout shorter than the motion time

1. The robot says every cycle failed. What does the **controller** log say about
   the same moments?
2. `status`: is `completed_cycles` increasing even though the robot is blocked?
3. How long does a cycle take (controller startup line / system overview)? How long does the
   robot wait (`config.json`)?

**Cause:** `controller.timeout_s` is `0.05`, but a cycle takes about 0.1 s. The
controller completes every move. The robot gives up waiting, treats the cycle as
failed, and sends the same frame again.
**Fix:** set `timeout_s` back to `1.0`. Do not reduce the controller's motion time.
**Note:** `check` passes the "controller-confirmed cycles" line but fails "robot reports
success". That contradiction is the clue.
**Talking point:** in a real cell, this retry means **duplicate picks**. The arm
moves twice for one box. Discuss idempotency: send a request ID so the controller
can reject duplicates. Always compare both sides of a connection.
