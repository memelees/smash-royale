"""The Akaneia download, against a small local server that misbehaves like real ones do."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

import prepare_akaneia

DATA = bytes(range(256)) * 4096


class Server:
    """Serves DATA after a redirect. `plan` lists what each request gets."""

    def __init__(self, *plan):
        plan, self.ranges = list(plan), []
        ranges = self.ranges

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == '/release':
                    self.send_response(302)
                    self.send_header('Location', '/asset')
                    self.end_headers()
                    return
                step = plan.pop(0) if plan else 'all'
                wanted = self.headers.get('Range')
                ranges.append(wanted)
                start = int(wanted[6:-1]) if wanted and step != 'ignore-range' else 0
                body = DATA[start:]
                if step == 'damaged':
                    body = b'x' * len(body)
                self.send_response(206 if start else 200)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                if step == 'drop':
                    body = body[:len(body) // 2]
                self.wfile.write(body)
                self.close_connection = True

            def log_message(self, *args):
                pass
        self.http = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.http.server_port}/release'

    def close(self):
        self.http.shutdown()
        self.http.server_close()


class DownloadTests(unittest.TestCase):
    def fetch(self, *plan, before=None, sha=hashlib.sha256(DATA).hexdigest()):
        server, seen = Server(*plan), []
        self.addCleanup(server.close)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        folder = Path(temporary.name) / 'downloads'
        if before is not None:
            folder.mkdir()
            (folder / (prepare_akaneia.ARCHIVE + '.part')).write_bytes(before)
        with patch.multiple(prepare_akaneia, ASSET_URL=server.url, ARCHIVE_SIZE=len(DATA), ARCHIVE_SHA256=sha), \
                patch('prepare_akaneia.time.sleep'), patch('prepare_akaneia.sys.platform', 'darwin'), patch('builtins.print'):
            try:
                path = prepare_akaneia.download(folder, seen.append)
                self.assertEqual(path.read_bytes(), DATA)
                self.assertEqual([p.name for p in folder.iterdir()], [prepare_akaneia.ARCHIVE])
                self.assertEqual(seen[-1], 1)
                self.assertEqual(prepare_akaneia.download(folder, seen.append), path)
            finally:
                self.requests = list(server.ranges)

    def test_plain_download_is_kept_for_a_retry(self):
        self.fetch('all')
        self.assertEqual(self.requests, [None])

    def test_dropped_connection_carries_on_where_it_stopped(self):
        self.fetch('drop', 'all')
        self.assertEqual(self.requests, [None, f'bytes={len(DATA) // 2}-'])

    def test_server_that_ignores_resuming_starts_over(self):
        self.fetch('ignore-range', before=DATA[:1000])
        self.assertEqual(self.requests, ['bytes=1000-'])

    def test_damaged_download_is_thrown_away_and_tried_again(self):
        self.fetch('damaged', 'all')
        self.assertEqual(self.requests, [None, None])

    def test_giving_up_explains_the_manual_way(self):
        with self.assertRaisesRegex(RuntimeError, 'releases/tag/1.0.1 and choose that file in setup'):
            self.fetch('damaged', 'damaged', 'damaged', 'damaged')


if __name__ == '__main__':
    unittest.main()
