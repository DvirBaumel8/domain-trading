"""Render the seeded sample in-app page to static HTML you can open locally and screenshot.

    python3 tools/render_sample.py [out_dir]      (default: /tmp/ghl-sample-render)
Writes page-pro.html and page-free.html next to page.css, page.js and the logos (links rewritten to relative
paths). No network, no real keys, no server: the handler is called directly. Needs only the standard library.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import seed_sample  # noqa: E402


class _Req:
    def __init__(self, token):
        self.query, self.body, self.headers = {"context": [token]}, b"", {}


def render(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    import page, store
    with tempfile.TemporaryDirectory() as work:
        meta = seed_sample.seed(work)
        try:
            for name, tok in (("page-pro.html", meta["token"]), ("page-free.html", meta["token_free"])):
                status, resp = page.handle_page(_Req(tok))
                assert status == 200, status
                with open(os.path.join(out_dir, name), "w", encoding="utf-8") as f:
                    f.write(resp.body.decode().replace('"/page/static/', '"').replace("<script src=\"page.js\"></script>", ""))
        finally:
            st = store.get_store()
            store.set_store(None)
            st.close()
    for f in ("page.css", "logo-64.png", "logo-512.png"):
        shutil.copy(os.path.join(page.STATIC, f), out_dir)
    return [os.path.join(out_dir, n) for n in ("page-pro.html", "page-free.html")]


if __name__ == "__main__":
    for p in render(sys.argv[1] if len(sys.argv) > 1 else "/tmp/ghl-sample-render"):
        print(p)
