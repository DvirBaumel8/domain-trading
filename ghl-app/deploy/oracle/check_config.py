#!/usr/bin/env python3
"""Check the merged compose config of GHL App 1 (JSON on stdin, from `docker compose ... config --format json`).

Prints only the checked facts, never an env value (compose inlines env_file values). Exit 0 all ok, 1 a FAIL.
Usage: docker compose -p ghl -f ... -f ... config --format json | python3 check_config.py <repo dir>
"""
import json, os, sys


def checks(c, repo):
    app = c.get("services", {}).get("app", {})
    env = app.get("environment") or {}
    url = env.get("DATABASE_URL") or ""
    vols = [f"{v.get('source')}:{v.get('target')}" for v in app.get("volumes", [])]
    ports = [f"{p.get('host_ip', '0.0.0.0')}:{p.get('published')}->{p.get('target')}" for p in app.get("ports", [])]
    build = app.get("build") or {}
    ctx = build.get("context", "")
    return [
        ("services", sorted(c.get("services", {})), "app" in c.get("services", {})),
        ("DATABASE_URL", url if url.startswith("sqlite") else f"NOT SQLITE ({url.split(':')[0] or 'unset'})",
         url == "sqlite:////data/ghl-app.db"),
        ("GHL_TOKEN_KEY set", bool(env.get("GHL_TOKEN_KEY")), bool(env.get("GHL_TOKEN_KEY"))),
        ("GHL_CRON_SECRET set", bool(env.get("GHL_CRON_SECRET")), bool(env.get("GHL_CRON_SECRET"))),
        ("volumes", vols, "ghl-data:/data" in vols),
        ("build", f"{ctx} {build.get('dockerfile')}",
         os.path.realpath(ctx) == os.path.realpath(repo) and build.get("dockerfile") == "ghl-app/Dockerfile"),
        ("ports", ports, ports == ["127.0.0.1:8080->8080"]),
        ("depends_on", sorted(app.get("depends_on") or {}), not app.get("depends_on")),
    ]


def main(argv=None, stdin=sys.stdin, out=sys.stdout):
    argv = sys.argv[1:] if argv is None else argv
    bad = 0
    for name, value, ok in checks(json.load(stdin), argv[0] if argv else "/opt/ghl/repo"):
        bad += not ok
        out.write(("ok   " if ok else "FAIL ") + f"{name}: {value}\n")
    out.write("config: ok\n" if not bad else f"config: {bad} FAIL\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
