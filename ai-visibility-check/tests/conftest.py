"""Suite-wide guard: no test may write into the repo's site/data. The only runtime writer is server.save_line
(the referral-hit log); any path under the real data dir is redirected to a temp dir. Tests that set
server.DATA to their own temp dir are unaffected."""
import os, sys, tempfile
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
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
