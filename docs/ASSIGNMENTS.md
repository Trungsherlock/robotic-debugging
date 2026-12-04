# Assignments

Each round is a support ticket from Harbor Lane Distribution (see
[SCENARIO.md](SCENARIO.md)). For each one: reproduce the symptom, find the root
cause, make the smallest fix, and prove the cell recovered. The full ticket, with
who reported it and what changed, is in `work/roundN/INCIDENT.md` after `init`.
For how to start and stop rounds, see the [README](../README.md).

## The rounds

### Warm-up: the cause is visible in one log line

| Round | Ticket | Suggested time |
|---|---|---|
| 1 | The dashboard is online, but no boxes are processed. | 20 min |
| 2 | The robot works briefly, then stops. The camera frame counter keeps increasing. | 20 min |
| 3 | After a job-settings update, the robot application will not stay running. | 20 min |
| 4 | The application starts, but every requested movement is rejected. | 20 min |

### Harder: no single line names the cause

These rounds can include red herrings, problems with no error messages, or a
second problem that appears after you fix the first.

| Round | Ticket | Suggested time |
|---|---|---|
| 5 | Throughput dropped sharply this week. The robot is running, and no faults are shown. | 45 min |
| 6 | After a power outage, the robot application exits right after starting. | 45 min |
| 7 | After a camera replacement, the robot does no work. Technician measured the new x-offset at 40 mm. | 45 min |
| 8 | After a network-tuning change, the robot reports an error on every cycle. | 45 min |

**Interview simulation:** pick a round you haven't seen, set a 45-minute timer,
share your screen with a friend or record yourself, and explain your investigation
out loud the whole time.

## Rules

1. Edit only files in `work/roundN/`. Do not edit `lab.py` or `template/`.
2. Make the **smallest** fix that addresses the root cause. Don't rewrite the system.
3. **Never** relax a safety check, timing check, or controller limit to make a
   symptom go away. In a real cell, that is how people get hurt.
4. Restart after every source or config change.
5. Not every WARNING or ERROR line is the cause. Every service logs a few harmless
   lines, especially in the first second after startup. Decide which lines matter
   and explain why.
6. References: [SYSTEM_OVERVIEW.md](SYSTEM_OVERVIEW.md), [LINUX_COMMANDS.md](LINUX_COMMANDS.md),
   and `--help` / `man` are always allowed. Agree on anything else (web search, AI)
   before a timed mock.
7. Open [INTERVIEWER_GUIDE.md](INTERVIEWER_GUIDE.md) only when you are stuck for
   more than 10 minutes, and read only the next hint.

## What to hand in

After each round, write five short points. In an interview, saying these out loud
is the deliverable.

1. **Symptom:** the expected behaviour and what you actually observed.
2. **Evidence:** the relevant log lines, state, or config values, with timestamps.
3. **Root cause:** what you found, and which other explanations you ruled out and how.
4. **Fix:** the smallest change you made, and why it is safe.
5. **Verification:** the `check` result, and anything you are still unsure about or
   would watch afterwards.

Then write a 3–4 sentence plain-language reply to the person who opened the ticket.
[SCENARIO.md](SCENARIO.md) has an example.

Template:

```md
## Round N
- Symptom:
- Evidence:
- Root cause:
- Ruled out:
- Fix:
- Verification:
- Follow-up / prevention:
- Reply to reporter:
```

## Progress tracker

| Round | Date | Time taken | Hints used | Recovered? |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |
| 4 | | | | |
| 5 | | | | |
| 6 | | | | |
| 7 | | | | |
| 8 | | | | |
