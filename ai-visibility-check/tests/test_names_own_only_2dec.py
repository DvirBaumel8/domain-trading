"""Bug 2 (2 Dec 2026): FREE-4b4c61bb (Lakeshore Law and Mediation, Spring Lake, MI) came back named_in=1 with an empty
names list and empty_note "The AI did not name any businesses in its answers." (raw/lakeshore.json). No network."""
import os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_free_check as tfc
from aivis import names as names_mod


class OwnBusinessOnly(unittest.TestCase):
    def test_named_with_no_other_names_has_a_consistent_message(self):
        s = names_mod.aggregate([[("Lakeshore Law and Mediation", None)]], "Lakeshore Law and Mediation",
                                "Spring Lake, MI", "none")
        self.assertEqual((s["named_in"], s["names"], s["distinct"]), (1, [], 0))
        self.assertNotEqual(s["empty_note"], names_mod.EMPTY_NOTE)
        self.assertIn("only your business", s["empty_note"].lower())

    def test_never_named_and_did_not_name_anyone_at_once(self):
        for spelling in ("Lakeshore Law and Mediation", "Lakeshore Law & Mediation, PLLC"):
            s = names_mod.aggregate([[(spelling, None)]], "Lakeshore Law and Mediation", "Spring Lake, MI", "none")
            self.assertEqual(s["named_in"], 1)
            self.assertNotIn("did not name any businesses", s["empty_note"])
            self.assertNotIn("did not name any businesses", names_mod.to_html(s))

    def test_not_named_and_nothing_named_keeps_the_old_note(self):
        s = names_mod.aggregate([[]], "Lakeshore Law and Mediation", "Spring Lake, MI", "none")
        self.assertEqual((s["named_in"], s["empty_note"]), (0, names_mod.EMPTY_NOTE))


class EndToEnd(tfc.Base):
    def test_free_job_with_only_the_target_named(self):
        r, _ = self.free(["1. **Zed Co**"])              # tfc.free() runs business="Zed Co"
        self.assertEqual((r["status"], r["names"]["named_in"], r["names"]["names"]), ("done", 1, []))
        self.assertNotIn("did not name any businesses", r["names"]["empty_note"])


if __name__ == "__main__":
    unittest.main()
