"""CR-avc-free-check-appjs-error-a1b-2026-12-19 (sweep A1b): a free-check error never says "Preview mode".

site/assets/app.js runs under node with a fake browser and a fake fetch: no network.
"""
import json, os, re, shutil, subprocess, unittest

SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")
APP_JS = os.path.join(SITE, "assets", "app.js")
RETRY = "Could not run the check. Please try again, or contact support."
DOWN = "The free check is temporarily unavailable. Please try again later."


class Static(unittest.TestCase):
    def test_no_preview_wording_in_the_script_or_the_pages(self):
        for name in ("assets/app.js", "index.html", "faq.html", "more.html", "thanks.html"):
            with open(os.path.join(SITE, name)) as f:
                self.assertNotIn("Preview mode", f.read(), name)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class FreeCheckErrors(unittest.TestCase):
    HARNESS = r"""
const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8"), scen = JSON.parse(process.argv[3]);
let handler; const out = {className: "", innerHTML: ""};
global.window = {AIVIS_CONFIG: {apiBase: ""}};
global.sessionStorage = {getItem: () => null, setItem(){}};
global.MutationObserver = function(){ return {observe(){}}; };
global.FormData = function(){ return {entries: () => [["business", "Acme"]][Symbol.iterator]()}; };
global.document = {querySelectorAll: () => [], createElement: () => ({}),
  getElementById: id => id === "checkform" ? {addEventListener: (n, f) => { handler = f; }} : id === "result" ? out : null};
global.fetch = () => scen.network ? Promise.reject(new TypeError("Failed to fetch")) :
  Promise.resolve({ok: scen.status < 400, status: scen.status,
                   json: () => scen.html ? Promise.reject(new SyntaxError("Unexpected token <")) : Promise.resolve(scen.body)});
new Function(src)();
handler({preventDefault(){}}).then(() => console.log(JSON.stringify(out)));
"""

    def shown(self, **scen):
        r = subprocess.run(["node", "-e", self.HARNESS, "-", APP_JS, json.dumps(scen)], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        html = json.loads(r.stdout)["innerHTML"]
        self.assertNotIn("Preview mode", html)
        return re.sub(r"<[^>]+>", "", html)

    def test_bad_input_and_busy_show_the_server_text(self):
        self.assertEqual(self.shown(status=400, body={"error": "That email doesn't look right."}), "That email doesn&#39;t look right.")
        self.assertEqual(self.shown(status=429, body={"error": "Too many checks right now, try again in a few minutes."}),
                         "Too many checks right now, try again in a few minutes.")

    def test_server_error_with_and_without_text(self):
        self.assertEqual(self.shown(status=500, body={"error": "Something went wrong."}), "Something went wrong.")
        self.assertEqual(self.shown(status=500, html=True), RETRY)
        self.assertEqual(self.shown(status=500, body={}), RETRY)

    def test_network_failure(self):
        self.assertEqual(self.shown(network=True), RETRY)

    def test_503_is_unchanged(self):
        self.assertEqual(self.shown(status=503, body={"error": "Daily limit reached."}), "Daily limit reached.")
        self.assertEqual(self.shown(status=503, body={}), DOWN)

    def test_server_text_is_escaped(self):
        self.assertEqual(self.shown(status=400, body={"error": "<img src=x onerror=alert(1)>"}), "&lt;img src=x onerror=alert(1)&gt;")


if __name__ == "__main__":
    unittest.main()
