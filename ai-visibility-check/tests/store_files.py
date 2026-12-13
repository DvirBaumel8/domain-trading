"""Test helper, not a test module: look at what the order store holds, the same call for the local-folder store and (with
AVC_STORE=sqlite, see test_store_rerun.py) the SQLite store. `root` is the local folder the file store uses; SQLite ignores it."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "site"))


def sqlite_mode():
    return os.environ.get("AVC_STORE") == "sqlite"


def _rows(sql, args=()):
    import store_sqlite
    return store_sqlite.connection().execute(sql, args).fetchall()


def listdir(root, folder):
    """Sorted names directly under `folder`, [] when there are none."""
    if not sqlite_mode():
        d = os.path.join(root, folder)
        return sorted(os.listdir(d)) if os.path.isdir(d) else []
    return [r[0].rsplit("/", 1)[1] for r in _rows("SELECT path FROM kv WHERE folder=? ORDER BY path", (folder,))]


def isfile(root, rel):
    if not sqlite_mode():
        return os.path.isfile(os.path.join(root, rel))
    return bool(_rows("SELECT 1 FROM kv WHERE path=?", (rel,)))


def exists(root, rel):
    """A file, or a folder that holds at least one file."""
    if not sqlite_mode():
        return os.path.exists(os.path.join(root, rel))
    return bool(_rows("SELECT 1 FROM kv WHERE path=? OR path LIKE ?", (rel, rel.rstrip("/") + "/%")))


def read(root, rel, binary=False):
    if not sqlite_mode():
        with open(os.path.join(root, rel), "rb" if binary else "r", **({} if binary else {"encoding": "utf-8"})) as f:
            return f.read()
    r = _rows("SELECT body FROM kv WHERE path=?", (rel,))
    if not r:
        raise FileNotFoundError(rel)
    return r[0][0].encode("utf-8") if binary else r[0][0]


def all_files(root):
    """[(relative path, bytes)] of everything stored."""
    if not sqlite_mode():
        out = []
        for dp, _, names in os.walk(root):
            for n in names:
                p = os.path.join(dp, n)
                with open(p, "rb") as f:
                    out.append((os.path.relpath(p, root), f.read()))
        return sorted(out)
    return [(p, b.encode("utf-8")) for p, b in _rows("SELECT path, body FROM kv ORDER BY path")]
