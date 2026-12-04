# Robot debugging practice

Eight practice rounds for an early-career robotics support interview. Each round
starts a small simulated robot cell with a camera, a robot application, and a motion
controller. Something is broken. Find the cause, make a small fix, and verify that
the cell recovers.

These are original practice exercises, not Tutor Intelligence interview questions.

## Documents

| File | Purpose | Read it... |
|---|---|---|
| [README.md](README.md) | Setup and how to run the lab | First |
| [docs/SCENARIO.md](docs/SCENARIO.md) | The story: your role, the customer site, who opens tickets | Once, before round 1 |
| [docs/ASSIGNMENTS.md](docs/ASSIGNMENTS.md) | The 8 rounds, the rules, what to hand in | Before each round |
| [docs/SYSTEM_OVERVIEW.md](docs/SYSTEM_OVERVIEW.md) | How the system is supposed to work | During a round (allowed) |
| [docs/LINUX_COMMANDS.md](docs/LINUX_COMMANDS.md) | Command cheat sheet for investigating | During a round (allowed) |
| [docs/INTERVIEWER_GUIDE.md](docs/INTERVIEWER_GUIDE.md) | Hints and answers | **Only when stuck. Spoilers.** |

**Do not read `lab.py` or `template/`, and do not `diff` against `template/`.**
They are the exercise harness and they reveal the answers.

## Requirements

- Python 3.10 or newer. No pip packages, ROS, Docker, or physical robot.
- Everything runs locally. The controller listens only on 127.0.0.1.
- Works on Windows, macOS, and Linux. **Linux or WSL is recommended**, because the
  interview is at the Linux command line.

**WSL users:** copy the folder into your Linux home first. Files under `/mnt/c`
ignore `chmod`, so round 7 will not behave correctly there:

```sh
cp -r /mnt/c/Users/<you>/projects/robot_debugging_practice ~/
cd ~/robot_debugging_practice
```

## How to run a round

Run every command from the folder that contains `lab.py`. Use `python3` instead of
`python` where needed (Windows can use `py`). The examples use round 1.

**Terminal 1: start the round and leave it running.**

```sh
python lab.py init 1      # create work/round1/ (only once per round)
python lab.py run 1       # start camera, controller, robot
```

**Terminal 2: investigate.**

```sh
python lab.py status 1             # processes, controller health, latest sensor/robot state
python lab.py logs 1 robot         # last 25 lines; also: controller, camera
python lab.py logs 1 robot --tail 100
```

Your editable files are in `work/round1/`: start with `INCIDENT.md`. Edit only
that round's source or config, never `template/` or `lab.py`.

**After a change:** press Ctrl+C in Terminal 1, then `python lab.py run 1` again.
Restarting keeps your edits but **replaces the log files**, so copy down any evidence first.

**Verify:**

```sh
python lab.py check 1
```

The checker watches the cell for 3 seconds. A process that is merely running does
not pass: the camera must publish fresh data and the controller must confirm work.
Exit code 0 means recovered, 1 means not recovered, and 2 means a setup error.

**Start a round over:** `python lab.py reset 1`. The old attempt is kept in a
timestamped backup folder.

Only one round can run at a time. Stop the current one before starting another.
