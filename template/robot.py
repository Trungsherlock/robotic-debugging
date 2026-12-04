"""Mock robot application. It consumes camera detections and requests cycles."""
import logging
import time
import urllib.error
from common import ROOT, RUNTIME, configure_logging, controller_request, read_json, write_json


def main():
    configure_logging('robot')
    cfg = read_json(ROOT / 'config.json')
    box_mass_kg = cfg['job']['box_mass_kg']
    if box_mass_kg > cfg['tool']['payload_limit_kg']:
        raise ValueError('Job exceeds the tool payload limit')
    logging.info('Application started; job_mass=%r kg', box_mass_kg)
    last_sequence = None
    last_success_at = 0
    while True:
        phase, detail = 'waiting', ''
        try:
            cfg = read_json(ROOT / 'config.json')
            sensor = read_json(RUNTIME / 'sensor.json')
            age = time.time() - sensor['captured_at']
            if not sensor['connected']:
                raise ValueError('Camera disconnected')
            if age < -0.5 or age > cfg['camera']['max_age_s']:
                raise ValueError('Stale or invalid camera timestamp: age=%.2fs' % age)
            if sensor['sequence'] == last_sequence:
                phase, detail = 'waiting', 'Waiting for another camera frame'
            else:
                target_x_m = cfg['job']['target_x_mm'] / 1000.0
                result = controller_request(cfg['controller']['cycle_path'],
                                            {'target_x_m': target_x_m},
                                            timeout=cfg['controller']['timeout_s'])
                last_sequence = sensor['sequence']
                last_success_at = time.time()
                phase = 'working'
                detail = 'Completed cycle ' + str(result['completed_cycles'])
                logging.info('%s', detail)
        except urllib.error.HTTPError as error:
            phase, detail = 'blocked', 'Controller HTTP %s: %s' % (
                error.code, error.read().decode())
            logging.error('%s', detail)
        except (OSError, ValueError, KeyError) as error:
            phase, detail = 'blocked', str(error)
            logging.error('%s', detail)
        write_json(RUNTIME / 'robot_state.json', {
            'phase': phase, 'detail': detail, 'updated_at': time.time(),
            'last_success_at': last_success_at})
        time.sleep(0.3)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
