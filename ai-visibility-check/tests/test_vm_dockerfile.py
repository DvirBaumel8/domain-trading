"""deploy/vm/Dockerfile keeps the run-time folders writable for the app user. Reads the file only; no docker build."""
import os, unittest

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "deploy", "vm", "Dockerfile")


class VmDockerfile(unittest.TestCase):
    def test_user_and_chown_come_before_user_line(self):
        with open(PATH, encoding="utf-8") as f:
            text = f.read()
        cut = text.index("USER avc")
        before = text[:cut]
        self.assertIn("useradd -r -u 10001 avc", before)
        self.assertIn("chown avc /app/site/data", before)
        self.assertIn("mkdir -p /data/run && chown avc /data/run", before)


if __name__ == "__main__":
    unittest.main()
