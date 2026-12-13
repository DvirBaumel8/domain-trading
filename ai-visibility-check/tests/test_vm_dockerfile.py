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

    def test_image_holds_aicore_where_the_engine_finds_it(self):
        with open(PATH, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("COPY repo/libs/py/aicore /app/aicore\n", text)
        self.assertLess(text.index("COPY repo/ai-visibility-check/ /app/"), text.index("COPY repo/libs/py/aicore /app/aicore"))

    def test_image_holds_opslog_beside_aicore(self):
        with open(PATH, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("COPY repo/libs/py/opslog /app/opslog\n", text)
        self.assertLess(text.index("COPY repo/ai-visibility-check/ /app/"), text.index("COPY repo/libs/py/opslog /app/opslog"))

    def test_image_has_the_openssl_program_for_the_encrypted_db_backup(self):
        with open(PATH, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("command -v openssl", text)
        self.assertLess(text.index("command -v openssl"), text.index("USER avc"))

    def test_engine_imports_aicore_from_the_image_layout_without_libs(self):
        """/app/engine/aivis + /app/aicore and no <repo>/libs: the layout the Dockerfile builds."""
        import shutil, subprocess, sys, tempfile
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
        with tempfile.TemporaryDirectory() as app:
            shutil.copytree(os.path.join(root, "libs", "py", "aicore"), os.path.join(app, "aicore"),
                            ignore=shutil.ignore_patterns("tests", "__pycache__"))
            shutil.copytree(os.path.join(root, "libs", "py", "opslog"), os.path.join(app, "opslog"),
                            ignore=shutil.ignore_patterns("tests", "__pycache__"))
            os.makedirs(os.path.join(app, "engine", "aivis"))
            shutil.copy(os.path.join(root, "ai-visibility-check", "engine", "aivis", "__init__.py"),
                        os.path.join(app, "engine", "aivis", "__init__.py"))
            code = "import aivis, aicore.client as c; print(c.is_priced('openai', 'gpt-6.2-sol'))"
            out = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); %s" % (os.path.join(app, "engine"), code)],
                                 capture_output=True, text=True, timeout=30)
            self.assertEqual((out.returncode, out.stdout.strip()), (0, "True"), out.stderr)

    def test_engine_imports_aicore_from_a_checkout(self):
        import aivis, aicore.client as c   # noqa: F401
        self.assertTrue(c.is_priced("anthropic", "claude-sonnet-5-5"))


if __name__ == "__main__":
    unittest.main()
