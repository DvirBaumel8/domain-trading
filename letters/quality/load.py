"""Many visitors at once on our own demo server, for ten seconds: no page may fail and none may be slow. Never against the live site.
    python3 letters/quality/load.py [visitors at once, 40]"""
import collections
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request

HERE, PORT = pathlib.Path(__file__).resolve().parent.parent, 8949
BASE, SECONDS, SLOW = f"http://127.0.0.1:{PORT}", 10, 1.0
PAGES = ("/", "/cancel", "/cancel-policies", "/letter", "/upload", "/cancel/gym", "/home/repair-request", "/prices", "/style.css", "/form.js", "/zip/78701", "/health")
ORDER = {"to_name": "A", "to_line1": "1 Main St", "to_city": "Austin", "to_state": "TX", "to_zip": "78701", "from_name": "B", "from_line1": "2 Main St", "from_city": "Austin", "from_state": "TX", "from_zip": "78701", "body": "Hello", "service": "first_class"}


def main(visitors):
    env = {**os.environ, "LETTERS_OFFER": "plain", "LETTERS_BRAND": "Letter Heron", "LETTERS_CONTACT": "help@example.com", "LETTERS_BASE_URL": BASE, "LETTERS_DB": tempfile.mkdtemp() + "/l.db"}
    server = subprocess.Popen([sys.executable, "app.py", "--port", str(PORT)], cwd=HERE, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    took, wrong, lock = [], collections.Counter(), threading.Lock()

    def ask(path, data=None):
        began = time.monotonic()
        try:
            with urllib.request.urlopen(BASE + path, data=data, timeout=15) as r:
                r.read()
                bad = "" if r.status == 200 else str(r.status)
        except OSError as e:
            bad = str(getattr(e, "code", "") or type(e).__name__)
        with lock:
            took.append(time.monotonic() - began)
            if bad:
                wrong[f"{path}: {bad}"] += 1

    def visit(n, until):
        i = n
        if n < 30:                                       # thirty of them write a letter in the same second
            ask("/letter", urllib.parse.urlencode(ORDER).encode())
        while time.monotonic() < until:
            ask(PAGES[i % len(PAGES)])
            i += 1
    try:
        for _ in range(40):
            try:
                urllib.request.urlopen(BASE + "/health", timeout=2).read()
                break
            except OSError:
                time.sleep(.25)
        crowd = [threading.Thread(target=visit, args=(n, time.monotonic() + SECONDS)) for n in range(visitors)]
        for t in crowd:
            t.start()
        for t in crowd:
            t.join()
    finally:
        server.terminate()
        server.wait(20)
    took.sort()
    late = took[int(len(took) * .95)]
    print(f"{visitors} visitors at once, {len(took)} answers, {len(took) / SECONDS:.0f} a second, 95 of 100 within {late * 1000:.0f} ms, {sum(wrong.values())} failed")
    for what, times in wrong.most_common(8):
        print(f"{what} ({times} times)")
    if late > SLOW:
        print(f"too slow: 95 of 100 answers must come within {SLOW} s")
    return 1 if wrong or late > SLOW else 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 40))
