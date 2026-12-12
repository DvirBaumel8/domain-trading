#!/usr/bin/env python3
"""AVC $0 test mode: walk one whole order the way a customer does (signed payment webhook, intake, run, report, email).

  AIVIS_TEST_MODE=1 AVC_TEST_INBOX=test-inbox@example.com \\
    python3 ai-visibility-check/scripts/testmode_order.py --out DIR [--case synthetic-dental-often]

Writes DIR/result.json (also printed), DIR/report.html, DIR/report.pdf, the .eml in DIR/outbox (unless AVC_OUTBOX_DIR is
set), a local store in DIR/store and DIR/alerts.log. Exit 0 only if the order is `ready` and delivery is `outbox` or
`sent`. No network, no paid provider, no AI call; the only sockets are on 127.0.0.1. Never set AIVIS_TEST_MODE on the
production server.
"""
import argparse
import http.client
import json
import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, "..", "site"))
sys.path.insert(0, SITE)
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
sys.path.insert(0, HERE)

EXTERNAL = ("ORDERS_REPO", "ORDERS_GITHUB_TOKEN", "ALERT_GITHUB_TOKEN", "ORDER_ALERT_WEBHOOK_URL")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True)
    ap.add_argument("--case", default=None, help="a golden case id (default: synthetic-dental-often, or cln-01 for --type accuracy)")
    ap.add_argument("--type", choices=("base", "accuracy"), default="base",
                    help="accuracy: the R1 AI Accuracy Audit with scripted answers (sets AVC_ACCURACY=1 for this process only)")
    args = ap.parse_args(argv)
    args.case = args.case or ("cln-01" if args.type == "accuracy" else "synthetic-dental-often")
    if os.environ.get("AIVIS_TEST_MODE") != "1":
        print("refused: set AIVIS_TEST_MODE=1 (never on the production server)", file=sys.stderr)
        return 2
    if not os.environ.get("AVC_TEST_INBOX", "").strip():
        print("refused: set AVC_TEST_INBOX", file=sys.stderr)
        return 2
    saved_env = dict(os.environ)
    try:
        return _run(args)
    finally:
        os.environ.clear()
        os.environ.update(saved_env)


def _run(args):
    out = os.path.abspath(args.out)
    store_dir = os.path.join(out, "store")
    os.makedirs(store_dir, exist_ok=True)
    for k in EXTERNAL:                                  # no external channel in this process
        os.environ.pop(k, None)
    import testmode
    try:
        (testmode.get_accuracy_case if args.type == "accuracy" else testmode.get_case)(args.case)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    secret = testmode.new_secret()                      # random per run; never printed
    os.environ.update({"ORDERS_LOCAL_DIR": store_dir, "POLAR_WEBHOOK_SECRET": secret, "AIVIS_BUYER_EMAIL": "1"})
    os.environ.setdefault("AVC_OUTBOX_DIR", os.path.join(out, "outbox"))
    if args.type == "accuracy":     # this process only (the environment is restored at the end); a random id, never a real product
        import uuid
        os.environ.update({"AVC_ACCURACY": "1", "AIVIS_ACCURACY_PRODUCT": str(uuid.uuid4())})
    import delivery
    import server
    saved = (server.LOCAL_ORDERS, server.alert, delivery.LOCAL_ORIGIN)
    server.LOCAL_ORDERS = store_dir

    def alert(text):
        with open(os.path.join(out, "alerts.log"), "a", encoding="utf-8") as f:
            f.write(server.redact(text) + "\n")
        return False
    server.alert = alert
    httpd = thread = None
    try:
        httpd = server.http.server.ThreadingHTTPServer(("127.0.0.1", 0), server.H)     # loopback only
        thread = threading.Thread(target=lambda: httpd.serve_forever(poll_interval=0.05), daemon=True)
        thread.start()
        port = httpd.server_address[1]
        origin = f"http://127.0.0.1:{port}"
        delivery.LOCAL_ORIGIN = origin

        def call(method, path, body=None, headers=None):
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
            c.request(method, path, body=body, headers=headers or {})
            r = c.getresponse()
            return r.status, r.read()

        def post_intake(d):
            code, raw = call("POST", "/api/intake-accuracy" if args.type == "accuracy" else "/api/intake", json.dumps(d).encode(),
                             {"Content-Type": "application/json"})
            if code != 200:
                raise RuntimeError(f"intake refused ({code})")
            return json.loads(raw)

        def post_webhook(body, headers):
            code, raw = call("POST", "/api/polar/webhook", body, {"Content-Type": "application/json", **headers})
            return code, json.loads(raw or b"{}")

        def fetch(path):
            code, raw = call("GET", path)
            return raw if code == 200 else None
        flow = testmode.run_accuracy_flow if args.type == "accuracy" else testmode.run_flow
        res = flow(server.Store(), args.case, origin, post_intake, post_webhook, fetch, secret, out)
    finally:
        if httpd is not None:
            httpd.shutdown()
            httpd.server_close()
            thread.join(timeout=5)
        server.LOCAL_ORDERS, server.alert, delivery.LOCAL_ORIGIN = saved
    with open(os.path.join(out, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
        f.write("\n")
    print(json.dumps(res, indent=1))
    return 0 if testmode.success(res) else 1


if __name__ == "__main__":
    sys.exit(main())
