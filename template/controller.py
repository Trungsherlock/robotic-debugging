"""Local-only mock motion controller; does not connect to any real robot."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import logging
import time
from common import ROOT, RUNTIME, configure_logging, read_json, write_json

MOTION_TIME_S = 0.1


class Handler(BaseHTTPRequestHandler):
    def send_json(self, code, value):
        data = json.dumps(value).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def authorized(self):
        if self.headers.get('X-Lab-Token') != self.server.token:
            self.send_json(403, {'error': 'Invalid lab token'})
            return False
        return True

    def do_GET(self):
        if not self.authorized():
            return
        if self.path != '/health':
            self.send_json(404, {'error': 'Unknown endpoint'})
            return
        cfg = read_json(ROOT / 'config.json')
        self.send_json(200, {
            'ready': True, 'safety_clear': cfg['safety']['zone_clear'],
            'completed_cycles': self.server.completed,
            'last_cycle_at': self.server.last_cycle_at,
            'workspace_x_m': [0.0, 0.6]})

    def do_POST(self):
        if not self.authorized():
            return
        if self.path != '/api/cycle':
            logging.error('Rejected route=%s: expected POST /api/cycle', self.path)
            self.send_json(404, {'error': 'Unknown route; controller accepts POST /api/cycle'})
            return
        try:
            n = int(self.headers.get('Content-Length', '0'))
            body = json.loads(self.rfile.read(n))
            cfg = read_json(ROOT / 'config.json')
            if cfg['safety']['zone_clear'] is not True:
                self.send_json(409, {'error': 'Safety zone occupied; motion inhibited'})
                return
            x = body['target_x_m']
            if not isinstance(x, (int, float)) or not 0.0 <= x <= 0.6:
                logging.error('Rejected target_x_m=%r; valid workspace is 0.0..0.6 metres', x)
                self.send_json(422, {'error': 'target_x_m must be within 0.0..0.6 metres'})
                return
        except (ValueError, KeyError, TypeError) as error:
            self.send_json(400, {'error': str(error)})
            return
        time.sleep(MOTION_TIME_S)  # simulated arm motion
        self.server.completed += 1
        self.server.last_cycle_at = time.time()
        logging.info('Completed simulated cycle=%s target_x_m=%.3f', self.server.completed, x)
        self.send_json(200, {'completed_cycles': self.server.completed})

    def log_message(self, *_):
        pass


def main():
    configure_logging('controller')
    session = read_json(RUNTIME / 'session.json')
    server = HTTPServer(('127.0.0.1', 0), Handler)
    server.token = session['token']
    server.completed = 0
    server.last_cycle_at = None
    write_json(RUNTIME / 'controller_endpoint.json', {
        'port': server.server_address[1], 'token': server.token})
    logging.info('Controller listening on 127.0.0.1:%s; motion time per cycle=%.2fs',
                 server.server_address[1], MOTION_TIME_S)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
