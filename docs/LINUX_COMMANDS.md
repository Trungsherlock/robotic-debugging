# Linux commands cheat sheet

Practise typing these until you don't need to look them up. Examples use round 1.
Run them from the folder that contains `lab.py`.

## Files and configuration

```sh
ls -la work/round1 work/round1/runtime     # -a shows hidden (dot) files, -l shows permissions
cat work/round1/config.json
python3 -m json.tool work/round1/config.json   # pretty-print, and reports JSON syntax errors
chmod 644 <file>                            # owner read/write, everyone else read
```

Reading `ls -l` permissions: `-rw-r--r--` means the owner can read and write,
while the group and others can only read. `----------` means nobody can read it.

## Logs

```sh
tail -n 30 work/round1/robot.log
tail -f work/round1/controller.log          # follow live output; Ctrl+C to stop
grep -n 'ERROR\|Traceback' work/round1/robot.log
grep -c 'Completed' work/round1/controller.log   # count matching lines
grep -h ERROR work/round1/*.log | sort      # merge every service's errors in time order
```

## Searching code

```sh
grep -rn 'config\|calibration' work/round1/*.py
grep -n 'timeout' work/round1/robot.py
```

## Processes and network

```sh
ps aux | grep '[p]ython'      # the [p] trick hides the grep process itself
ps -p <PID>                   # is this PID alive?
ss -ltnp                      # listening TCP ports and the process that owns each
```

`run` prints the PIDs of the three services. This lab does not use `systemctl`,
`journalctl`, or SSH.

## Repeated observations

```sh
python3 lab.py status 1; sleep 2; python3 lab.py status 1    # compare two snapshots
watch -n 1 python3 lab.py status 1                            # refresh every second; Ctrl+C to stop
```
