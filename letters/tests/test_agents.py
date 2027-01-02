"""The door for AI assistants: MCP, plain HTTP and the files that lead to them, on a real local server with demo vendors."""
import base64, http.client, json, os, pathlib, re, sys, threading, time, unittest
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agents
import app
import companies
import config
import letter
import limits
import mcp
import stats
from tests.test_letters import own_pdf

ME = {"name": "Dana Miller", "street": "12 Oak St", "city": "Austin", "state": "TX", "zip": "78701"}
GYM = {"name": "Example Gym", "street": "500 Main St", "unit": "Suite 4", "city": "Dallas", "state": "TX", "zip": "75201"}
OWN = {"from": ME, "to": GYM, "mail": "certified", "body": "Dear manager,\n\nPlease end my membership.\n\nDana Miller"}


class Base(unittest.TestCase):
    ENV = {"LETTERS_DB": ":memory:", "LETTERS_BASE_URL": "https://letters.example", "LETTERS_BRAND": "Example Letters"}

    def setUp(self):
        cfg = config.Config(self.ENV)
        self.svc = app.build(cfg)
        handler = type("H", (app.Handler,), {"svc": self.svc, "seen": app.watch(cfg), "limits": limits.Limits()})
        self.seen, self.server = handler.seen, ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()

    def tearDown(self):
        self.server.shutdown(); self.server.server_close()

    def ask(self, method, path, body=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=20)
        c.request(method, path, body if isinstance(body, (bytes, type(None))) else json.dumps(body), {"Content-Type": "application/json", **headers})
        r = c.getresponse()
        raw = r.read()
        c.close()
        return r.status, raw

    def rpc(self, method, params=None, **more):
        status, raw = self.ask("POST", "/mcp", {"jsonrpc": "2.0", "id": 7, "method": method, "params": params or {}, **more})
        return status, json.loads(raw) if raw else None

    def tool(self, name, args=None):
        status, out = self.rpc("tools/call", {"name": name, "arguments": args or {}})
        self.assertEqual((status, out["id"]), (200, 7))
        self.assertEqual(json.loads(out["result"]["content"][0]["text"]), out["result"]["structuredContent"])
        return out["result"]["structuredContent"], out["result"]["isError"]


class Protocol(Base):
    def test_a_part_inside_a_word_is_not_a_find(self):
        cfg = config.Config(self.ENV)
        self.assertEqual(agents.find(cfg, "test")["ready_letters"], [])             # not "Contest a parking ticket" (seen 1 Jan 2027)
        self.assertEqual(agents.find(cfg, "contest ticket")["ready_letters"][0]["letter"], "ticket")
        self.assertIn("resign", [x["letter"] for x in agents.find(cfg, "resign")["ready_letters"]])         # the start of "resignation" still counts

    def test_handshake_and_mistakes(self):
        for v in mcp.VERSIONS:
            self.assertEqual(self.rpc("initialize", {"protocolVersion": v})[1]["result"]["protocolVersion"], v)
        out = self.rpc("initialize", {"protocolVersion": "1999-01-01", "clientInfo": {"name": "claude-ai", "version": "1"}})[1]["result"]
        self.assertEqual((out["protocolVersion"], out["serverInfo"]["name"]), (mcp.VERSIONS[0], "example-letters"))
        self.assertEqual(self.ask("POST", "/mcp", {"jsonrpc": "2.0", "method": "notifications/initialized"}), (202, b""))
        self.assertEqual(self.rpc("ping")[1]["result"], {})
        self.assertEqual(self.rpc("nothing")[1]["error"]["code"], -32601)
        self.assertEqual(self.rpc("tools/call", {"name": "pay"})[1]["error"]["code"], -32602)
        self.assertEqual(self.ask("GET", "/mcp")[0], 405)
        for bad, code in ((b"{", -32700), (b"[1]", -32600), (b"\xff", -32700), (b"[" * 9000, -32700)):
            status, raw = self.ask("POST", "/mcp", bad)
            self.assertEqual((status, json.loads(raw)["error"]["code"]), (400, code))
        self.assertEqual(self.seen.report(1, {})["assistants"]["only_connected"], {"claude-ai": 1})

    def test_every_tool_says_what_it_takes_and_none_pays(self):
        tools = self.rpc("tools/list")[1]["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], ["get_prices_and_rules", "find_letter", "create_letter", "get_letter_status", "tell_us_why_not"])
        for t in tools:
            self.assertFalse(t["inputSchema"]["additionalProperties"], t["name"])
            self.assertFalse(t["annotations"]["destructiveHint"])
        self.assertEqual([t["name"] for t in tools if not t["annotations"]["readOnlyHint"]], ["create_letter", "tell_us_why_not"])

    def test_another_website_cannot_use_a_visitors_browser(self):
        self.assertEqual(self.ask("POST", "/mcp", {}, **{"Sec-Fetch-Site": "cross-site"})[0], 403)


class Letters(Base):
    def test_from_a_question_to_a_mailed_letter(self):
        made, bad = self.tool("create_letter", OWN)
        self.assertFalse(bad, made)
        self.assertEqual((made["price_usd"], made["mail"], made["pages"]), (config.prices("any")["certified"] / 100, "USPS Certified Mail", 1))
        self.assertEqual(made["to"], ["Example Gym", "500 Main St", "Suite 4", "Dallas, TX 75201"])
        self.assertIn("Please end my membership.", made["text"])
        page = made["review_and_pay_url"].removeprefix("https://letters.example")
        self.assertIn(b"Read it before it goes", self.ask("GET", page, **{"User-Agent": "Mozilla/5.0 (Windows NT 10.0) Chrome/143.0 Safari/537.36"})[1])
        self.assertEqual(self.ask("GET", page + "/letter.pdf")[1][:5], b"%PDF-")
        self.assertEqual(self.tool("get_letter_status", {"letter_url": made["review_and_pay_url"]})[0]["paid"], False)
        self.ask("POST", page + "/pay", b"way=card")
        self.ask("GET", page + "/paid")
        now, _ = self.tool("get_letter_status", {"letter_url": made["review_and_pay_url"]})
        self.assertEqual((now["status"], now["paid"]), ("mailed", True))
        report = self.seen.report(1, {})["assistants"]
        self.assertEqual((report["did"]["create_letter"], report["did"]["get_letter_status"], report["did"]["paid"]), (1, 2, 1))
        self.assertEqual({s["step"]: s["count"] for s in report["funnel"]}, {"read_for_a_person": 0, "asked": 1, "prepared": 1, "opened": 1, "pay_clicked": 1, "paid": 1})

    def test_we_learn_why_an_assistant_did_not_send_and_keep_no_detail(self):
        self.tool("find_letter", {"about": "Zebra 4111 Dana@example.com"})
        self.tool("create_letter", {"letter": "nothing", "from": {}, "to": {}, "mail": "certified"})
        self.assertFalse(self.tool("tell_us_why_not", {"reason": "price", "letter": "deposit"})[1])
        self.assertTrue(self.tool("tell_us_why_not", {"reason": "Dana Miller said no"})[1])
        for agent in ("Mozilla/5.0 (compatible; ChatGPT-User/1.0; +https://openai.com/bot)", "letterheron-check"):
            self.ask("GET", "/cancel/gym", None, **{"User-Agent": agent})
        for _ in range(100):                            # the server answers first and counts after it
            r = self.seen.report(1, {})["assistants"]
            if r["reads"]:
                break
            time.sleep(.05)
        self.assertEqual(r["searches"], [{"words": "zebra", "times": 1, "found": ""}])
        self.assertEqual(r["why_not"], [{"words": "price", "letter": "deposit", "times": 1}])
        self.assertIn({"what": "create_letter_problem", "words": "unknown_letter, letter", "times": 1}, r["problems"])
        self.assertEqual(r["reads"], [{"what": "read_for_a_person", "who": "ChatGPT-User", "letter": "/cancel/gym", "times": 1}])
        self.assertEqual(len(r["talks"]), 1)
        hello = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "some-directory", "version": "1"}}}
        self.ask("POST", "/mcp", hello, **{"User-Agent": "another-program/1"})
        r = self.seen.report(1, {})["assistants"]
        self.assertEqual((r["only_connected"], "some-directory" in r["programs"]), ({"some-directory": 1}, False))
        self.assertNotIn("Miller", json.dumps(r))
        self.assertIn("ChatGPT-User", stats.page("X", self.seen.report(1, {})))

    def test_a_company_letter_uses_the_companys_own_address(self):
        found, _ = self.tool("find_letter", {"about": "cancel my LA Fitness membership"})
        first = found["ready_letters"][0]
        self.assertEqual((first["letter"], first["to"]["street"]), ("company-la-fitness", "PO Box 54170"))
        self.assertEqual(first["source"], companies.COMPANIES["la-fitness"]["source"])
        made, bad = self.tool("create_letter", {"letter": first["letter"], "from": ME, "to": first["to"], "mail": "certified", "details": {"account": "A-1"}})
        self.assertFalse(bad, made)
        self.assertTrue(any("A-1" in line for line in made["text"]))

    def test_a_company_that_takes_no_letter_is_said(self):
        found, _ = self.tool("find_letter", {"about": "SiriusXM"})
        self.assertEqual([x["company"] for x in found["companies_that_take_no_letter"]], ["SiriusXM"])
        self.assertIn("would not help", found["next_step"])

    def test_every_company_and_every_letter_is_found_by_its_name(self):
        for slug, c in companies.COMPANIES.items():
            self.assertIn(f"company-{slug}", [x["letter"] for x in agents.find(self.svc.cfg, c["name"])["ready_letters"]], c["name"])
        for name, *_ in companies.NO_LETTER:
            self.assertIn(name, [x["company"] for x in agents.find(self.svc.cfg, name)["companies_that_take_no_letter"]])
        for words in ("security deposit", "landlord repair", "quit my job", "medical records"):
            self.assertTrue(agents.find(self.svc.cfg, words)["ready_letters"], words)
        self.assertEqual(agents.find(self.svc.cfg, "the of a")["ready_letters"], [])

    def test_own_file(self):
        made, bad = self.tool("create_letter", {**OWN, "body": "", "files": [base64.b64encode(own_pdf(3)).decode()]})
        self.assertFalse(bad, made)
        self.assertEqual((made["pages"], made["price_usd"]), (3, (config.prices("upload")["certified"] + 2 * config.EXTRA_PAGE) / 100))
        for files in (["***"], [base64.b64encode(b"hello").decode()], [7], "x"):
            out, bad = self.tool("create_letter", {**OWN, "files": files})
            self.assertTrue(bad and "files" in out["fields"], (files, out))

    def test_mistakes_come_back_in_the_assistants_own_words(self):
        for change, field in (({"mail": "pigeon"}, "mail"), ({"to": {**GYM, "zip": "1"}}, "to.zip"), ({"from": {**ME, "street": ""}}, "from.street"), ({"body": ""}, "body"), ({"body": "word " * 500}, "body"),
                              ({"to": None}, "to"), ({"to": {**GYM, "city": 5}}, "to.city"), ({"letter": "love"}, "letter"), ({"details": []}, "body"), ({"letter": "upload"}, "files")):
            out, bad = self.tool("create_letter", {**OWN, **change})
            if field == "body" and change == {"details": []}:
                self.assertFalse(bad)
                continue
            self.assertTrue(bad, change)
            self.assertIn(field, out["fields"], (change, out))
        for given in ("", "https://letters.example/order/" + "a" * 32, 5):
            self.assertTrue(self.tool("get_letter_status", {"letter_url": given})[1])

    def test_no_stranger_reads_another_letter(self):
        made, _ = self.tool("create_letter", OWN)
        oid = self.svc.store.in_status("draft")[0]["id"]
        self.assertNotIn(oid, json.dumps(made))
        self.assertTrue(self.tool("get_letter_status", {"letter_url": oid})[1])

    def test_a_flood_of_assistants_leaves_room_for_people(self):
        self.assertLess(limits.ASSISTANTS_DRAFTS[0], self.svc.cfg.hourly_drafts)
        most = limits.ASSISTANT_DRAFTS[0]
        for i in range(most):
            self.server.RequestHandlerClass.limits.ok("draft-assistant", "127.0.0.1", limits.ASSISTANT_DRAFTS)
        out, bad = self.tool("create_letter", OWN)
        self.assertTrue(bad and "hour" in out["problem"])
        self.assertEqual(self.ask("POST", "/letter", b"to_name=A")[0], 422)         # a person still gets the form


class PlainHttp(Base):
    def test_the_same_over_http(self):
        self.assertEqual(json.loads(self.ask("GET", "/api/info")[1])["each_extra_page_of_a_file_usd"], config.EXTRA_PAGE / 100)
        self.assertEqual(json.loads(self.ask("GET", "/api/letters?about=la+fitness")[1])["ready_letters"][0]["letter"], "company-la-fitness")
        status, raw = self.ask("POST", "/api/letters", OWN)
        self.assertEqual(status, 200)
        code = json.loads(raw)["review_and_pay_url"].rpartition("/")[2]
        self.assertEqual(json.loads(self.ask("GET", "/api/letters/" + code)[1])["status"], "draft")

    def test_asking_without_words_gives_the_whole_list_and_is_no_problem(self):
        for raw in (self.ask("GET", "/api/letters")[1], self.ask("GET", "/api/letters?about=")[1]):
            out = json.loads(raw)
            self.assertEqual({x["letter"] for x in out["all_ready_letters"]}, set(letter.open_kinds(self.svc.cfg)) - {"any", "upload"})
            self.assertTrue(all(x["title"] and x["page"].startswith(self.svc.cfg.base_url + "/") for x in out["all_ready_letters"]))
            self.assertIn("SiriusXM", out["companies_that_take_no_letter"])
        for _ in range(100):                            # the server answers first and counts after it
            r = self.seen.report(1, {})["assistants"]
            if r["did"].get("find_letter") == 2:
                break
            time.sleep(.05)
        self.assertEqual((r["did"].get("find_letter"), r["searches"], r["problems"]), (2, [], []))

    def test_errors_have_one_shape(self):
        for method, path, body, status, code in (("POST", "/api/feedback", {"reason": "x"}, 400, "check_details"), ("POST", "/api/letters", b"[]", 400, "not_json"), ("POST", "/api/letters", b"no", 400, "not_json"),
                                                 ("GET", "/api/letters/" + "b" * 32, None, 404, "not_found"), ("GET", "/api/other", None, 404, "not_found"), ("POST", "/api/letters", {**OWN, "letter": "x"}, 400, "unknown_letter")):
            got, raw = self.ask(method, path, body)
            error = json.loads(raw)["error"]
            self.assertEqual((got, error["code"], set(error)), (status, code, {"code", "message", "details"}), path)


class Found(Base):
    def test_every_file_leads_to_the_same_door(self):
        for path in (*app.FOUND, "/skill.md", "/assistants", "/agent.js"):
            status, raw = self.ask("GET", path)
            self.assertEqual(status, 200, path)
            if path != "/agent.js":
                self.assertIn(b"https://letters.example", raw, path)
            for url in re.findall(rb'https://letters\.example(/[^"\s<>`#?)]*)', raw):
                self.assertIn(self.ask("GET", url.decode())[0], (200, 400, 405), (path, url)) if url != b"/llms.txt" else None
        spec = json.loads(self.ask("GET", "/openapi.json")[1])
        self.assertEqual(sorted(op["operationId"] for p in spec["paths"].values() for op in p.values()), sorted(t["name"] for t in agents.tools()))
        card = json.loads(self.ask("GET", "/.well-known/poppy.json")[1])
        self.assertEqual((card["protocol_version"], card["organization"]["domain"]), ("1.0", "letters.example"))

    def test_the_catalog_names_one_server_and_its_card_matches_the_registry(self):
        entry = json.loads(self.ask("GET", "/.well-known/ai-catalog.json")[1])["entries"][0]
        self.assertEqual((entry["identifier"], entry["type"], "data" in entry), ("urn:air:letters.example:letters:mcp", "application/mcp-server-card+json", False))
        card = json.loads(self.ask("GET", entry["url"].removeprefix("https://letters.example"))[1])
        own = json.loads((pathlib.Path(agents.__file__).parent / "server.json").read_text())
        self.assertEqual((card["name"], card["version"], card["description"]), (own["name"], own["version"], own["description"]))
        self.assertRegex(card["name"], r"^[a-zA-Z0-9.-]+/[a-zA-Z0-9._-]+$")
        self.assertLessEqual(len(card["description"]), 100)

    def test_the_registry_proof_is_a_public_key_and_nothing_else(self):
        status, raw = self.ask("GET", "/.well-known/mcp-registry-auth")
        self.assertEqual(status, 200)
        self.assertEqual(len(base64.b64decode(re.fullmatch(rb"v=MCPv1; k=ed25519; p=([A-Za-z0-9+/]{43}=)\n", raw)[1])), 32)

    def test_the_example_in_the_instructions_works(self):
        example = json.loads(agents.skill(self.svc.cfg).split("```json\n")[1].split("```")[0])
        self.assertFalse(self.tool("create_letter", example)[1])

    def test_the_link_in_the_instructions_uses_real_fields(self):
        link = agents.skill(self.svc.cfg).split("/letter#")[1].split("`")[0]
        names = {part.partition("=")[0] for part in link.replace("...", "").split("&")}
        self.assertLessEqual(names, {*letter.FIELDS, "service"})


if __name__ == "__main__":
    unittest.main()
