"""Chess Master: serves the app and bridges it to the native Stockfish engine.

The page sends UCI commands via POST /cmd and reads engine output from GET /events (Server-Sent Events).
The server exits by itself once the app window has been closed.
"""
import os, queue, subprocess, threading, time, webbrowser
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(HERE, 'engine', 'stockfish.exe')

sf = subprocess.Popen([ENGINE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1,
                      cwd=os.path.dirname(ENGINE), creationflags=subprocess.CREATE_NO_WINDOW)
clients, lock = set(), threading.Lock()
last_seen = time.time()


def pump():
    for line in sf.stdout:
        with lock:
            for q in clients:
                q.put(line.rstrip())


threading.Thread(target=pump, daemon=True).start()


class Handler(SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'  # keep-alive: no new connection per engine command

    def __init__(self, *a, **k):
        super().__init__(*a, directory=HERE, **k)

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def do_POST(self):
        if self.path != '/cmd':
            return self.send_error(404)
        body = self.rfile.read(int(self.headers.get('Content-Length', 0))).decode()
        sf.stdin.write(body.strip() + '\n')
        sf.stdin.flush()
        self.send_response(204)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_GET(self):
        if self.path != '/events':
            return super().do_GET()
        global last_seen
        q = queue.Queue()
        with lock:
            clients.add(q)
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Connection', 'close')  # streamed until the window closes, no length
        self.end_headers()
        try:
            while True:
                try:
                    lines = [q.get(timeout=2)]
                    while not q.empty() and len(lines) < 200:
                        lines.append(q.get_nowait())
                    self.wfile.write(''.join(f'data: {l}\n\n' for l in lines).encode())
                except queue.Empty:
                    self.wfile.write(b': ping\n\n')  # detects a closed window
                self.wfile.flush()
        except OSError:
            pass
        finally:
            with lock:
                clients.discard(q)
            last_seen = time.time()


def watchdog(server):
    started = time.time()
    while True:
        time.sleep(2)
        with lock:
            busy = bool(clients)
        if busy or time.time() - started < 60 or time.time() - last_seen < 8:  # 8s grace covers page reloads
            continue
        sf.kill()
        server.shutdown()
        return


server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
url = f'http://127.0.0.1:{server.server_address[1]}/'
threading.Thread(target=watchdog, args=(server,), daemon=True).start()
edge = os.path.expandvars(r'%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe')
if os.environ.get('CHESS_NO_WINDOW'):  # headless test run
    print(url, flush=True)
elif os.path.exists(edge):
    subprocess.Popen([edge, f'--app={url}', '--user-data-dir=' + os.path.expandvars(r'%LOCALAPPDATA%\ChessMaster'),
                      '--window-size=1400,880', '--no-first-run'])
else:
    webbrowser.open(url)
server.serve_forever()
