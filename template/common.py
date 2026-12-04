"""Small shared helpers. No third-party packages are required."""
import json
import logging
import os
from pathlib import Path
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / 'runtime'


def read_json(path):
    for attempt in range(50):
        try:
            with open(path, encoding='utf-8') as stream:
                return json.load(stream)
        except PermissionError:
            # Windows: the file may be mid-replace by another process. Retry briefly.
            # On Linux, a real permission problem still fails after the retries.
            if attempt == 49 or os.name != 'nt':
                raise
            time.sleep(0.01)


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=path.stem + '_', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, indent=2)
        # Windows refuses to replace a file another process has open; retry briefly.
        for attempt in range(50):
            try:
                os.replace(name, path)
                break
            except PermissionError:
                if attempt == 49:
                    raise
                time.sleep(0.01)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def configure_logging(name):
    logging.Formatter.converter = time.gmtime
    logging.basicConfig(level=logging.INFO,
                        format='%(asctime)sZ ' + name + ' %(levelname)s %(message)s',
                        datefmt='%Y-%m-%dT%H:%M:%S', force=True)


def controller_request(path='/health', payload=None, timeout=1):
    endpoint = read_json(RUNTIME / 'controller_endpoint.json')
    data = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(
        'http://127.0.0.1:' + str(endpoint['port']) + path, data=data,
        headers={'Content-Type': 'application/json', 'X-Lab-Token': endpoint['token']})
    # Ignore machine proxy settings: this lab only talks to its loopback server.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=timeout) as response:
        return json.load(response)
