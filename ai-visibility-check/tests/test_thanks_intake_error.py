"""CR-avc-thanks-intake-error-preview-mode-2026-12-19 (sweep A1): a paid buyer's intake error never says "Preview mode".

The inline script of site/thanks.html runs under node with a fake browser and a fake fetch: no network.
"""
import json, os, re, shutil, subprocess, unittest

SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")
RETRY = "Could not send. Please try again, or contact support."


def page():
    with open(os.path.join(SITE, "thanks.html")) as f:
        return f.read()


def inline_script():
    return [s for s in re.findall(r"<script>(.*?)</script>", page(), re.S) if "/api/intake" in s][0]


class Static(unittest.TestCase):
    def test_no_preview_wording_on_the_paid_page(self):
        self.assertNotIn("Preview mode", page())
        self.assertNotIn("not connected", page())


@unittest.skipUnless(shutil.which("node"), "node not installed")
class IntakeErrors(unittest.TestCase):
    HARNESS = r"""
const scen = JSON.parse(process.argv[3]); let handler; const msg = {textContent: "", innerHTML: ""};
global.window = {AIVIS_CONFIG: {apiBase: ""}};
global.FormData = function(){ return {entries: () => [["business", "Acme"]][Symbol.iterator]()}; };
global.document = {getElementById: id => id === "intake" ? {addEventListener: (n, f) => { handler = f; }} : msg};
global.fetch = () => scen.network ? Promise.reject(new TypeError("Failed to fetch")) :
  Promise.resolve({ok: scen.status < 400, status: scen.status,
                   json: () => scen.html ? Promise.reject(new SyntaxError("Unexpected token <")) : Promise.resolve(scen.body)});
new Function(process.argv[2])();
handler({preventDefault(){}, target: {}}).then(() => console.log(JSON.stringify(msg)));
"""

    def run_js(self, **scen):
        r = subprocess.run(["node", "-e", self.HARNESS, "-", inline_script(), json.dumps(scen)],
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_server_error_text_is_shown_as_is(self):
        o = self.run_js(status=400, body={"error": "That email doesn't look right."})
        self.assertEqual(o["textContent"], "That email doesn't look right.")
        o = self.run_js(status=500, body={"error": "Something went wrong."})
        self.assertEqual(o["textContent"], "Something went wrong.")

    def test_network_failure_shows_the_retry_line(self):
        self.assertEqual(self.run_js(network=True)["textContent"], RETRY)

    def test_error_without_server_text_shows_the_retry_line(self):
        self.assertEqual(self.run_js(status=502, html=True)["textContent"], RETRY)
        self.assertEqual(self.run_js(status=429, body={})["textContent"], RETRY)

    def test_success_still_links_the_status_page(self):
        o = self.run_js(status=200, body={"status": "received", "order_id": "A1", "status_url": "/status/tok"})
        self.assertIn("Order A1", o["innerHTML"]); self.assertIn("/status/tok", o["innerHTML"])
        self.assertEqual(o["textContent"], "")


if __name__ == "__main__":
    unittest.main()
