"""Location isolation under concurrency (issue 268, C1): many threads reading the shared store never get another location's row."""
import threading, unittest

from tests.base import Base


class TestConcurrentReads(Base):
    def test_many_threads_never_see_another_locations_row(self):
        locs = [f"loc{i}" for i in range(4)]
        for l in locs:
            self.store.put_installer(id=l, brand=f"Brand {l}", questions=["q"])
            self.store.put_install(l, "co1", "Location", f"acc-{l}", f"ref-{l}", 9e9, "s")
        bad, errors = [], []

        def work(n):
            try:
                for i in range(1500):
                    l = locs[(i + n) % 4]
                    r, g = self.store.installer(l), self.store.get_install(l)
                    if not r or r["id"] != l or not g or g["access_enc"] != f"acc-{l}" or self.store.install_status(l) != "connected":
                        bad.append(l)
            except Exception as e:  # noqa: BLE001
                errors.append(repr(e))
        ts = [threading.Thread(target=work, args=(n,)) for n in range(8)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(errors, [])
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
