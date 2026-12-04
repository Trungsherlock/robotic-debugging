"""Mock camera. Publishes one timestamped detection per frame."""
import logging
import time
from common import ROOT, RUNTIME, configure_logging, read_json, write_json


def main():
    configure_logging('camera')
    fps = read_json(ROOT / 'config.json')['camera']['fps']
    sequence = 0
    logging.info('Camera publisher started; fps=%s', fps)
    while True:
        captured_at = time.time()
        sequence += 1
        write_json(RUNTIME / 'sensor.json', {
            'sequence': sequence, 'captured_at': captured_at,
            'object_present': True, 'connected': True})
        if sequence % 20 == 0:
            logging.info('Published frame=%s captured_at=%.3f', sequence, captured_at)
        if sequence % 37 == 0:
            logging.warning('Auto-exposure adjusted; mean brightness=0.%d', 40 + sequence % 17)
        time.sleep(1.0 / fps)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
