"""CR-avc-paid-quality-r3 R3-5: AVC_RUN_DIR (E1 to E3). Offline, loopback only."""
import io, json, os, contextlib, tempfile, unittest
import track_base as tb
import server, track


class RunDir(tb.TrackCase):
    def setUp(self):
        super().setUp()
        self.run = os.path.join(self.tmp, "run")
        self.data = os.path.join(self.tmp, "site-data")
        os.makedirs(self.data)
        self._data = server.DATA
        server.DATA = self.data
        track.data_dir = lambda: server.run_dir()      # what server.py sets at import
        os.environ.pop("AVC_RUN_DIR", None)

    def tearDown(self):
        server.DATA = self._data
        super().tearDown()

    def test_e1_files_go_to_the_run_dir_and_nothing_under_data(self):
        os.environ["AVC_RUN_DIR"] = self.run
        self.raw("GET", "/?ref=e01")
        track.flush()
        self.assertTrue(os.path.isfile(os.path.join(self.run, "track.sqlite3")))
        with open(os.path.join(self.run, "ref-hits.jsonl")) as f:
            self.assertEqual([json.loads(x)["ref"] for x in f], ["e01"])
        self.assertEqual(os.listdir(self.data), [])

    def test_e2_unset_keeps_today_paths(self):
        self.assertEqual(server.run_dir(), self.data)
        self.raw("GET", "/?ref=e01")
        track.flush()
        self.assertTrue(os.path.isfile(os.path.join(self.data, "track.sqlite3")))
        self.assertTrue(os.path.isfile(os.path.join(self.data, "ref-hits.jsonl")))

    def test_e3_unwritable_folder_does_not_crash(self):
        blocker = os.path.join(self.tmp, "file")
        open(blocker, "w").close()
        os.environ["AVC_RUN_DIR"] = os.path.join(blocker, "run")      # cannot be created
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            server.check_run_dir()
        lines = [x for x in err.getvalue().splitlines() if "run dir not writable" in x]
        self.assertEqual(len(lines), 1)
        self.assertNotIn(self.tmp, lines[0])                          # folder name only
        self.assertIs(server.health()["run_dir_writable"], False)
        st, data, _ = self.raw("GET", "/health")
        self.assertEqual(st, 200)
        self.assertIs(json.loads(data)["run_dir_writable"], False)
        self.assertEqual(self.raw("GET", "/")[0], 200)

    def test_health_has_no_new_key_when_the_folder_is_writable(self):
        os.environ["AVC_RUN_DIR"] = self.run
        self.assertNotIn("run_dir_writable", server.health())


if __name__ == "__main__":
    unittest.main()
