"""Launcher and read-only diagnostics for a small robot debugging interview lab."""
import argparse
from collections import deque
import importlib.util
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time
import urllib.error

BASE = Path(__file__).resolve().parent
TEMPLATE = BASE / 'template'
spec = importlib.util.spec_from_file_location('lab_common', TEMPLATE / 'common.py')
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)

BRIEFS = {
    '1': 'The robot dashboard is online, but no boxes are being processed.',
    '2': 'The robot briefly works and then stops. The camera frame counter keeps increasing.',
    '3': 'After a job-settings update, the robot application will not stay running.',
    '4': 'The robot application starts, but every requested movement is rejected.',
    # Harder rounds: no single log line names the cause.
    '5': ('The customer says throughput dropped sharply this week. The robot is running '
          'and the dashboard shows no faults.'),
    '6': ('After a power outage at the site, the robot application exits right after it '
          'starts. Camera and controller look fine.'),
    '7': ('A technician replaced the camera and installed its calibration file. Since then '
          'the robot does no work. Technician note: new camera x-offset measured at 40 mm.'),
    '8': 'After a network-tuning change, the robot application reports an error on every cycle.'}

# Full tickets written into INCIDENT.md. See docs/SCENARIO.md for the setting.
TICKETS = {
    '1': ('Dana Okafor, site operator (morning shift)', 'Monday 06:10', 'High',
          "Came in this morning and the cell dashboard is green, but the arm isn't picking "
          "anything. Boxes are piling up on the conveyor. We restarted the robot app twice and "
          "nothing changed. Customer IT installed an update for the new controller software "
          "on Friday afternoon. Could it be the conveyor sensor? It was dusty last week."),
    '2': ('Luis Ferreira, site operator (night shift)', 'Wednesday 23:40', 'High',
          "Every time we restart the cell it picks a few boxes, then just stops. No alarm. "
          "The camera's frame number on the screen keeps going up, so the camera is fine. "
          "The camera vendor pushed a software patch to the camera module yesterday."),
    '3': ('Priya Raman, customer process engineer', 'Tuesday 14:05', 'Medium',
          "We switched to a new product today, so I updated the box weight in the job "
          "settings. Since then the robot application won't stay running: it starts and "
          "quits. The new boxes are heavier than the old ones. Maybe they're too heavy for "
          "the gripper?"),
    '4': ('Marcus Bell, systems integrator', 'Thursday 09:30', 'High',
          "The robot app is running and trying to move, but the controller rejects every "
          "move. A contractor tidied up the robot application code last week. The drop-off "
          "position hasn't changed. Can you just raise the controller's workspace limit a "
          "bit so it accepts the moves? We need the line running."),
    '5': ('Grace Liu, operations manager', 'Friday 16:20', 'Medium',
          "Output from this cell is way down. We normally do about 7,000 boxes an hour, and "
          "this week it's been closer to 1,800. There are no alarms, and the arm looks like "
          "it's working, just slowly with lots of waiting. Customer IT did routine "
          "maintenance on the cell PC last weekend. The floor team thinks the arm is wearing out."),
    '6': ('Sam Novak, night-shift lead', 'Sunday 02:45', 'Critical',
          "A storm knocked the building's power out at about 02:00. When it came back, the "
          "camera and controller started normally, but the robot application quits about a "
          "second after starting. We power-cycled the cell PC twice and it's the same. "
          "Could the power surge have damaged something?"),
    '7': ('Ana Costa, field technician', 'Wednesday 11:15', 'High',
          "Replaced camera CAM-A1093 (cracked lens) with the new model, CAM-B2207. Installed "
          "the calibration file that came with the new camera, using the vendor's install "
          "tool from a USB stick. I measured the new camera's x-offset at 40 mm. The robot "
          "app runs but the arm does nothing. Maybe the new camera is defective?"),
    '8': ('Omar Haddad, customer IT', 'Tuesday 08:50', 'High',
          "Our network team did some tuning on the cell PC last night as part of a site-wide "
          "latency project. This morning the robot application logs an error on every "
          "cycle. Probably the network switch in that area. Should we replace it?")}


def unused_pid():
    """A PID that is not currently running (Linux); any number elsewhere."""
    for pid in range(48000, 60000, 7):
        if not Path('/proc', str(pid)).exists():
            return pid
    return 48213


def patch(path, old, new):
    text = path.read_text(encoding='utf-8')
    if old not in text:
        raise ValueError('Template changed; cannot prepare round from ' + path.name)
    path.write_text(text.replace(old, new), encoding='utf-8')


def case_folder(number):
    return BASE / 'work' / ('round' + number)


def set_paths(folder):
    common.ROOT = folder
    common.RUNTIME = folder / 'runtime'


def read_session(folder):
    try:
        value = common.read_json(folder / 'runtime' / 'session.json')
        return value if time.time() - value['heartbeat'] < 4 else None
    except (OSError, ValueError, KeyError):
        return None


def init_case(number, reset=False):
    folder = case_folder(number)
    if read_session(folder):
        raise ValueError('Stop the running round with Ctrl+C before initializing it.')
    if folder.exists():
        if not reset:
            raise ValueError('Round already exists. Run it, or use reset to keep a backup and start again.')
        backup = folder.with_name(folder.name + '_backup_' + str(time.time_ns()))
        folder.rename(backup)
        print('Previous work preserved in', backup.name)
    folder.mkdir(parents=True)
    for source in TEMPLATE.glob('*.py'):
        shutil.copy2(source, folder / source.name)
    cfg = {
        'controller': {'cycle_path': '/api/cycle', 'timeout_s': 1.0},
        'camera': {'fps': 4, 'max_age_s': 2.0},
        'job': {'box_mass_kg': 2.0, 'target_x_mm': 250.0},
        'tool': {'payload_limit_kg': 5.0},
        'safety': {'zone_clear': True}}
    if number == '1':
        cfg['controller']['cycle_path'] = '/api/move'
    elif number == '2':
        path = folder / 'camera.py'
        text = path.read_text(encoding='utf-8')
        text = text.replace('    sequence = 0\n', '    sequence = 0\n    captured_at = time.time()\n')
        text = text.replace('        captured_at = time.time()\n', '')
        path.write_text(text, encoding='utf-8')
    elif number == '3':
        cfg['job']['box_mass_kg'] = '2.0'
    elif number == '4':
        path = folder / 'robot.py'
        path.write_text(path.read_text(encoding='utf-8').replace(
            "cfg['job']['target_x_mm'] / 1000.0", "cfg['job']['target_x_mm']"), encoding='utf-8')
    elif number == '5':
        cfg['camera']['fps'] = 0.5
    elif number == '6':
        robot = folder / 'robot.py'
        patch(robot, 'import logging\n', 'import atexit\nimport logging\nimport os\n')
        patch(robot, "    configure_logging('robot')\n",
              "    configure_logging('robot')\n"
              "    lock = RUNTIME / '.robot.lock'\n"
              "    if lock.exists():\n"
              "        logging.error('Startup aborted: another robot instance appears to be running')\n"
              "        raise SystemExit(1)\n"
              "    lock.parent.mkdir(exist_ok=True)\n"
              "    lock.write_text(str(os.getpid()), encoding='utf-8')\n"
              "    atexit.register(lock.unlink, missing_ok=True)\n")
        (folder / 'runtime').mkdir()
        (folder / 'runtime' / '.robot.lock').write_text(str(unused_pid()), encoding='utf-8')
    elif number == '7':
        patch(folder / 'robot.py',
              "                target_x_m = cfg['job']['target_x_mm'] / 1000.0\n",
              "                calibration = read_json(ROOT / 'calibration.json')\n"
              "                target_x_m = (cfg['job']['target_x_mm'] +\n"
              "                              calibration['offset_x_mm']) / 1000.0\n")
        common.write_json(folder / 'calibration_old_camera.json',
                          {'camera_serial': 'CAM-A1093', 'offset_x_mm': 35.0})
        calibration = folder / 'calibration.json'
        common.write_json(calibration, {'camera_serial': 'CAM-B2207', 'offset_x_m': 0.04})
        if os.name == 'posix':
            os.chmod(calibration, 0)
        else:
            print('Note: the file-permission part of round 7 only appears on Linux/WSL.')
    elif number == '8':
        cfg['controller']['timeout_s'] = 0.05
    common.write_json(folder / 'config.json', cfg)
    reporter, opened, priority, message = TICKETS[number]
    (folder / 'INCIDENT.md').write_text(
        '# Ticket HL-' + str(1040 + int(number)) + ' (round ' + number + ')\n\n'
        '**Summary:** ' + BRIEFS[number] + '\n\n'
        '| Site | Reported by | Opened | Priority |\n|---|---|---|---|\n'
        '| Harbor Lane Distribution, packing line 3 | ' + reporter + ' | ' + opened +
        ' | ' + priority + ' |\n\n'
        '> ' + message + '\n\n'
        '---\n\nYour task: find the root cause, make the smallest safe fix, and verify with\n'
        '`python lab.py check ' + number + '`. Then write the five-point write-up and a short\n'
        'reply to the reporter (docs/ASSIGNMENTS.md, docs/SCENARIO.md).\n'
        'System facts: docs/SYSTEM_OVERVIEW.md.\n',
        encoding='utf-8')
    print('Prepared', folder)
    print(BRIEFS[number])
    print('Next: python lab.py run', number)


def run_case(number):
    folder = case_folder(number)
    if not folder.exists():
        raise ValueError('First run: python lab.py init ' + number)
    if read_session(folder):
        raise ValueError('This round is already running.')
    runtime = folder / 'runtime'
    runtime.mkdir(exist_ok=True)
    for name in ['controller_endpoint.json', 'sensor.json', 'robot_state.json']:
        path = runtime / name
        if path.exists():
            path.unlink()
    session = {'token': secrets.token_hex(16), 'launcher_pid': os.getpid(),
               'heartbeat': time.time(), 'processes': {}}
    common.write_json(runtime / 'session.json', session)
    processes, logs = {}, []
    try:
        for service in ['controller', 'camera', 'robot']:
            stream = open(folder / (service + '.log'), 'w', encoding='utf-8')
            logs.append(stream)
            process = subprocess.Popen([sys.executable, '-u', str(folder / (service + '.py'))],
                                       cwd=str(folder), stdout=stream, stderr=subprocess.STDOUT)
            processes[service] = process
            print(service + ' PID=' + str(process.pid), flush=True)
        print('\nRound ' + number + ': ' + BRIEFS[number], flush=True)
        print('Keep this terminal open. Use another terminal to investigate.', flush=True)
        print('Files: ' + str(folder), flush=True)
        print('Stop with Ctrl+C. Restarting preserves source/config; log files are replaced.', flush=True)
        reported = set()
        while True:
            session['heartbeat'] = time.time()
            session['processes'] = {name: {'pid': p.pid, 'exit_code': p.poll()}
                                    for name, p in processes.items()}
            common.write_json(runtime / 'session.json', session)
            for name, process in processes.items():
                if process.poll() is not None and name not in reported:
                    print(name + ' exited; inspect ' + name + '.log', flush=True)
                    reported.add(name)
            time.sleep(0.25)
    except KeyboardInterrupt:
        print('\nStopping round...', flush=True)
    finally:
        for process in processes.values():
            if process.poll() is None:
                process.terminate()
        for process in processes.values():
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        for stream in logs:
            stream.close()
        session['heartbeat'] = 0
        common.write_json(runtime / 'session.json', session)


def status_case(number):
    folder = case_folder(number)
    set_paths(folder)
    session = read_session(folder)
    if not session:
        print('Round is not running, or the launcher heartbeat is stale.')
        return
    print('Processes (from the live launcher):')
    for name, state in session['processes'].items():
        print(' ', name, 'PID=' + str(state['pid']),
              'running' if state['exit_code'] is None else 'EXITED ' + str(state['exit_code']))
    try:
        print('Controller:', json.dumps(common.controller_request()))
    except Exception as error:
        print('Controller check failed:', error)
    for name in ['sensor', 'robot_state']:
        try:
            data = common.read_json(folder / 'runtime' / (name + '.json'))
            if name == 'sensor':
                data['age_seconds'] = round(time.time() - data['captured_at'], 2)
            print(name + ':', json.dumps(data))
        except (OSError, ValueError) as error:
            print(name + ': unavailable:', error)


def check_case(number):
    folder = case_folder(number)
    set_paths(folder)
    checks = {}
    session = read_session(folder)
    checks['Live launcher and all three services running'] = bool(
        session and len(session['processes']) == 3 and
        all(p['exit_code'] is None for p in session['processes'].values()))
    try:
        before = common.controller_request()
        first_frame = common.read_json(folder / 'runtime' / 'sensor.json')['sequence']
        print('Observing operation for 3 seconds...', flush=True)
        time.sleep(3)
        after = common.controller_request()
        sensor = common.read_json(folder / 'runtime' / 'sensor.json')
        state = common.read_json(folder / 'runtime' / 'robot_state.json')
        latest_session = read_session(folder)
        checks['Live launcher and all three services running'] = bool(
            latest_session and len(latest_session['processes']) == 3 and
            all(p['exit_code'] is None for p in latest_session['processes'].values()))
        age = time.time() - sensor['captured_at']
        checks['Controller ready and safety zone clear'] = after['ready'] and after['safety_clear'] is True
        checks['Camera advances and its timestamp is fresh'] = (
            sensor['sequence'] > first_frame and -0.5 <= age < 1.0)
        checks['At least 5 controller-confirmed cycles during observation'] = (
            after['completed_cycles'] - before['completed_cycles'] >= 5)
        checks['Robot reports recent successful work'] = (
            time.time() - state.get('last_success_at', 0) < 1.0 and
            time.time() - state['updated_at'] < 1.0)
    except Exception as error:
        checks['Operational checks completed'] = False
        print('Could not finish observation:', error)
    for label, passed in checks.items():
        print(('PASS ' if passed else 'FAIL ') + label)
    passed = bool(checks) and all(checks.values())
    print('RECOVERED' if passed else 'NOT RECOVERED - continue investigating')
    return 0 if passed else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['init', 'run', 'status', 'logs', 'check', 'reset'])
    parser.add_argument('round', choices=list(BRIEFS))
    parser.add_argument('service', nargs='?', choices=['camera', 'controller', 'robot'])
    parser.add_argument('--tail', type=int, default=25)
    args = parser.parse_args()
    try:
        if args.command in ['init', 'reset']:
            init_case(args.round, reset=args.command == 'reset')
        elif args.command == 'run':
            run_case(args.round)
        elif args.command == 'status':
            status_case(args.round)
        elif args.command == 'check':
            return check_case(args.round)
        else:
            if not args.service:
                raise ValueError('Choose a service, for example: python lab.py logs 1 robot')
            path = case_folder(args.round) / (args.service + '.log')
            with open(path, encoding='utf-8') as stream:
                print(''.join(deque(stream, maxlen=max(1, args.tail))))
    except (OSError, ValueError) as error:
        print('Error:', error, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
