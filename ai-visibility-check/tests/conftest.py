"""Suite-wide guard: no test may write into the repo's site/data. The only runtime writer is server.save_line
(the referral-hit log); any path under the real data dir is redirected to a temp dir. Tests that set
server.DATA to their own temp dir are unaffected."""
import os, sys, tempfile
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
# The older tests cover the free check, which is kept behind AVC_FREE_CHECK=1; test_paid_only.py covers the live default (off).
os.environ["AVC_FREE_CHECK"] = "1"
sys.path.insert(0, HERE)
import page_pins  # noqa: E402,F401  (sets the placeholder contact env, the same one scripts/record_pins.py records with)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "site"))


@pytest.fixture(autouse=True, scope="session")
def _no_writes_into_repo_data():
    import server
    real = os.path.realpath(os.path.join(os.path.dirname(HERE), "site", "data"))
    orig = server.save_line
    with tempfile.TemporaryDirectory() as tmp:
        def guarded(path, obj):
            rp = os.path.realpath(path)
            if rp == real or rp.startswith(real + os.sep):
                path = os.path.join(tmp, os.path.relpath(rp, real))
            return orig(path, obj)
        server.save_line = guarded
        try:
            yield
        finally:
            server.save_line = orig


@pytest.fixture(autouse=True)
def _fresh_token_route_limits():
    """The token-route limiter and the unknown-token cache are per process; every test starts with them empty."""
    import server
    server.reset_token_limits()
    yield


@pytest.fixture(autouse=True)
def _sqlite_store_rerun(tmp_path, monkeypatch):
    """AVC_STORE=sqlite in the environment (tests/test_store_rerun.py sets it): every test gets its own empty database file.
    A test that points server.LOCAL_ORDERS at its own temp folder (many do, in setUp) gets a database inside that folder, so a
    fresh folder is a fresh store, as it is for the local-folder store."""
    if os.environ.get("AVC_STORE") != "sqlite":
        yield
        return
    import server, store_sqlite
    monkeypatch.setenv("AVC_DB_PATH", str(tmp_path / "avc.sqlite"))
    start = server.LOCAL_ORDERS
    monkeypatch.setattr(store_sqlite, "db_path", lambda: str(tmp_path / "avc.sqlite") if server.LOCAL_ORDERS == start
                        else os.path.join(server.LOCAL_ORDERS, "avc.sqlite"))
    yield
    store_sqlite.close_all()
