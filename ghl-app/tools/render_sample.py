"""Render the in-app page for the seeded sample business to local HTML files, for screenshots.

Seeds a temp sqlite store (tools/seed_sample.py), renders GET /page?context=... for the Pro sample and the
Free twin, and writes OUT_DIR/sample-pro.html, OUT_DIR/sample-free.html and OUT_DIR/static/ (css and logos).
The script tag is dropped: the page is already fully rendered. No real key, no network.

    python tools/render_sample.py [OUT_DIR]     # default: a new temp folder (printed)
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import seed_sample  # noqa: E402

STATIC_FILES = ("page.css", "logo-64.png", "logo-512.png")


class _Req:
    def __init__(self, query):
        self.query, self.body, self.headers = {k: [v] for k, v in query.items()}, b"", {}


def render(token):
    """The full GET /page HTML for a context token, as the app sends it."""
    import page
    status, r = page.handle_page(_Req({"context": token}))
    assert status == 200, status
    return r.body.decode()


def main(out_dir):
    import page
    work = tempfile.mkdtemp(prefix="sample-")
    try:
        meta = seed_sample.seed(work)
        os.makedirs(os.path.join(out_dir, "static"), exist_ok=True)
        for name in STATIC_FILES:
            shutil.copy(os.path.join(page.STATIC, name), os.path.join(out_dir, "static", name))
        written = []
        for label, tok in (("pro", meta["token"]), ("free", meta["token_free"])):
            html = render(tok).replace('<script src="/page/static/page.js"></script>', "").replace("/page/static/", "static/")
            path = os.path.join(out_dir, f"sample-{label}.html")
            with open(path, "w", encoding="utf-8") as f:
                f.write(html)
            written.append(path)
        return written
    finally:
        import store
        store.set_store(None)
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    for p in main(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="sample-render-")):
        print("wrote", p)
