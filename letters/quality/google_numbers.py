"""What people searched when Google showed us, where we stood, and how often they came. Read only. Runs daily in `.github/workflows/google-numbers.yml`.
    python3 letters/quality/google_numbers.py OUT_DIR      writes OUT_DIR/DATE.json (numbers by day, search and page; no person is in them)
No key: GitHub signs who we are, Google changes that for one hour of read access (set up once by `deploy/google/setup.sh`)."""
import datetime
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
SITE, API = "sc-domain:letterheron.com", "https://www.googleapis.com/webmasters/v3/sites"
READ_ONLY = "https://www.googleapis.com/auth/webmasters.readonly"
DAYS, MOST = 28, 1000


def call(url, body=None, token=None):
    headers = {"Accept": "application/json"} | ({"Content-Type": "application/json"} if body is not None else {}) | ({"Authorization": f"Bearer {token}"} if token else {})
    request = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as err:            # the host and the number only: an answer may repeat what we sent
        raise SystemExit(f"{urllib.parse.urlsplit(url).netloc} answered {err.code}") from None


def enter(number, project, ask=call, env=os.environ):
    """One hour of read access, from GitHub's signature."""
    door = f"//iam.googleapis.com/projects/{number}/locations/global/workloadIdentityPools/github/providers/github"
    signed = ask(f"{env['ACTIONS_ID_TOKEN_REQUEST_URL']}&audience={urllib.parse.quote('https:' + door, safe='')}", token=env["ACTIONS_ID_TOKEN_REQUEST_TOKEN"])["value"]
    passed = ask("https://sts.googleapis.com/v1/token", {"audience": door, "grantType": "urn:ietf:params:oauth:grant-type:token-exchange", "requestedTokenType": "urn:ietf:params:oauth:token-type:access_token",
                                                        "scope": "https://www.googleapis.com/auth/cloud-platform", "subjectTokenType": "urn:ietf:params:oauth:token-type:jwt", "subjectToken": signed})["access_token"]
    reader = f"reader@{project}.iam.gserviceaccount.com"
    return ask(f"https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/{reader}:generateAccessToken", {"scope": [READ_ONLY], "lifetime": "3600s"}, passed)["accessToken"]


def numbers(token, today, ask=call):
    site = f"{API}/{urllib.parse.quote(SITE, safe='')}"
    span = {"startDate": (today - datetime.timedelta(days=DAYS)).isoformat(), "endDate": today.isoformat(), "dataState": "all", "rowLimit": MOST}

    def rows(*by):
        got = ask(f"{site}/searchAnalytics/query", span | {"dimensions": list(by)}, token).get("rows", [])
        return [dict(zip(by, r["keys"])) | {"shown": int(r["impressions"]), "came": int(r["clicks"]), "place": round(r["position"], 1)} for r in got]
    maps = [{k: m.get(k) for k in ("path", "lastSubmitted", "lastDownloaded", "isPending", "errors", "warnings", "contents")} for m in ask(f"{site}/sitemaps", token=token).get("sitemap", [])]
    return {"from": span["startDate"], "to": span["endDate"], "days": rows("date"), "searches": rows("query"), "pages": rows("page"), "countries": rows("country"), "site_maps": maps}


def main(out):
    door = json.loads((HERE / "google.json").read_text())
    if not door["number"]:
        print("not connected yet: deploy/google/setup.sh")
        return
    today = datetime.datetime.now(datetime.timezone.utc).date()
    token = enter(door["number"], door["project"])
    seen = [s["siteUrl"] for s in call(API, token=token).get("siteEntry", [])]
    if SITE not in seen:
        sys.exit(f"Google let us in, but the reader is not a user of {SITE} in Search Console yet (sites it sees: {len(seen)})")
    got = numbers(token, today)
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{today}.json").write_text(json.dumps(got, indent=1) + "\n")
    print(f"shown {sum(d['shown'] for d in got['days'])}, came {sum(d['came'] for d in got['days'])}, searches {len(got['searches'])}, pages {len(got['pages'])}")


if __name__ == "__main__":
    main(sys.argv[1])
