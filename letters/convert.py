"""Word file in, PDF out. Runs alone in its own container (`Dockerfile.convert`): no secrets, no orders, no way out to the internet.
A file from a stranger is opened by LibreOffice here, so that nothing worth stealing is next to it."""
import argparse, pathlib, subprocess, tempfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX, SECONDS = 5_000_000, 45
_ONE = threading.Lock()


def pdf(docx):
    """The PDF, or b'' when the file cannot be opened."""
    with _ONE, tempfile.TemporaryDirectory() as d:
        (pathlib.Path(d) / "in.docx").write_bytes(docx)
        try:
            subprocess.run(["soffice", f"-env:UserInstallation=file://{d}/profile", "--headless", "--norestore", "--convert-to", "pdf:writer_pdf_Export", "--outdir", d, f"{d}/in.docx"],
                           capture_output=True, timeout=SECONDS, check=True, env={"HOME": d, "PATH": "/usr/local/bin:/usr/bin:/bin"})
            return (pathlib.Path(d) / "in.pdf").read_bytes()
        except (subprocess.SubprocessError, OSError):
            return b""


class Handler(BaseHTTPRequestHandler):
    timeout = 30

    def log_message(self, *a):
        pass

    def answer(self, status, body=b""):
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.answer(200)

    def do_POST(self):
        size = self.headers.get("Content-Length", "")
        if not size.isdigit() or int(size) > MAX:
            self.close_connection = True
            return self.answer(413)
        out = pdf(self.rfile.read(int(size)))
        self.answer(200 if out else 422, out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8097)
    a = p.parse_args()
    ThreadingHTTPServer((a.host, a.port), Handler).serve_forever()
