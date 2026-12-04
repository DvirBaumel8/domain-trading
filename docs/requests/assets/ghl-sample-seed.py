"""Seed a local sqlite store with fictional sample data for marketplace screenshots.
Does not touch the app repo or any production system. Dummy env only."""
import os, sys, json

ROOT = os.environ.get("GHL_APP_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ghl-app")
WORK = os.environ.get("GHL_SAMPLE_WORK") or "/tmp/ghl-sample"
os.makedirs(WORK, exist_ok=True)
DB = os.path.join(WORK, "preview.db")
if os.path.exists(DB):
    os.remove(DB)

# Local-only dummy values so engines show as enabled. Never used for network calls.
os.environ.update({
    "DATABASE_URL": "sqlite:///" + DB,
    "GHL_TOKEN_KEY": "preview-local-token-key-not-used-in-prod",
    "GHL_SHARED_SECRET": "preview-local-shared-secret",
    "OPENAI_API_KEY": "preview-not-a-real-key",
    "ANTHROPIC_API_KEY": "preview-not-a-real-key",
    "GEMINI_API_KEY": "preview-not-a-real-key",
    "PERPLEXITY_API_KEY": "preview-not-a-real-key",
    "GHL_APP_ENABLED": "0",
})
sys.path.insert(0, ROOT)
import store, page

LOC = "sample-austin-plumber"
st = store.Store("sqlite:///" + DB)
store.set_store(st)

st.save_install(LOC, "sample-agency", "preview-access", "preview-refresh", 1, "Location", "locations.readonly")
st.update_location(
    LOC,
    "Riverbend Sample Plumbing",
    "https://riverbend-sample.example.com",
    "Austin",
    category="plumber",
)
st.upsert_install(LOC, plan="pro")
st._tx(lambda: st._exec(
    "UPDATE installs SET installed_at=? WHERE location_id=?",
    ("2026-10-01T00:00:00+00:00", LOC),
))

PROMPTS = [
    "best plumber in Austin",
    "top-rated plumber in Austin",
    "who is the best plumber in Austin?",
    "can you recommend a good plumber in Austin?",
    "emergency plumber in Austin",
    "affordable plumber in Austin",
]
saved = st.replace_prompts(LOC, PROMPTS)
ids = [p["id"] for p in saved]
assert len(ids) == 6, ids

# Fictional competitors and sources only (example.com / example.org).
COMP = {
    0: ["Hillcrest Sample Drains", "Oakwell Pipe Co."],
    1: ["Hillcrest Sample Drains"],
    2: ["Oakwell Pipe Co.", "Lime Gate Plumbing"],
    3: ["Eastshore Sample Pipes"],
    4: ["Hillcrest Sample Drains", "Lime Gate Plumbing"],
    5: ["Oakwell Pipe Co."],
}
SRCS = {
    0: ["https://reviews.example.com/austin-plumbing", "https://directory.example.org/plumbers"],
    1: ["https://reviews.example.com/austin-plumbing"],
    2: ["https://guides.example.com/austin-home", "https://directory.example.org/plumbers"],
    3: ["https://directory.example.org/plumbers"],
    4: ["https://reviews.example.com/austin-plumbing"],
    5: ["https://guides.example.com/austin-home"],
}

# Mention pattern over 8 weekly runs, improving. Each value is a 6-tuple of
# (mentioned, position-or-None) for the six prompts.
# OpenAI, Gemini, Anthropic, Perplexity.
WEEKS = [
    "2026-10-12T15:00:00+00:00",
    "2026-10-19T15:00:00+00:00",
    "2026-10-26T15:00:00+00:00",
    "2026-11-02T15:00:00+00:00",
    "2026-11-09T15:00:00+00:00",
    "2026-11-16T15:00:00+00:00",
    "2026-11-23T15:00:00+00:00",
    "2026-12-01T16:20:00+00:00",  # latest: a Run now in December
]

# For older weeks, mentioned counts target approximate rates:
# openai 2,2,3,3,4,4,5,5 / 6
# gemini 1,2,2,3,3,3,4,4
# anthropic 2,3,3,4,4,5,5,5
# perplexity 3,3,4,4,5,5,5,6
COUNTS = {
    "openai":     [2, 2, 3, 3, 4, 4, 5, 5],
    "gemini":     [1, 2, 2, 3, 3, 3, 4, 4],
    "anthropic":  [2, 3, 3, 4, 4, 5, 5, 5],
    "perplexity": [3, 3, 4, 4, 5, 5, 5, 6],
}

# Latest-run (index 7) detail: (mentioned, position)
LATEST = {
    "openai":     [(True, 2), (True, 1), (True, 2), (True, 3), (False, None), (True, 2)],
    "gemini":     [(True, 3), (False, None), (True, 4), (True, 3), (False, None), (True, 2)],
    "anthropic":  [(True, 2), (True, 2), (True, 1), (True, 3), (False, None), (True, 2)],
    "perplexity": [(True, 1), (True, 1), (True, 2), (True, 2), (True, 3), (True, 1)],
}

# Position defaults for older mentioned answers
POS_CYCLE = [2, 1, 3, 2, 4, 2]


def answers_for(engine, week_i):
    out = []
    if week_i == 7:
        detail = LATEST[engine]
        for i, (ment, pos) in enumerate(detail):
            out.append({
                "prompt_id": ids[i],
                "mentioned": ment,
                "position": pos,
                "competitors": COMP[i] if ment or engine == "gemini" else COMP[i][:1],
                "excerpt": "",
                "sources": SRCS[i] if ment or True else [],
            })
        return out
    n = COUNTS[engine][week_i]
    # Mention the first n prompts (stable, so trends look clean)
    for i in range(6):
        ment = i < n
        out.append({
            "prompt_id": ids[i],
            "mentioned": ment,
            "position": POS_CYCLE[i] if ment else None,
            "competitors": COMP[i][:2] if not ment else COMP[i][:1],
            "excerpt": "",
            "sources": SRCS[i][:1] if ment else [],
        })
    return out


PRICES = {"openai": 0.012, "gemini": 0.002, "anthropic": 0.011, "perplexity": 0.006}

for wi, ts in enumerate(WEEKS):
    for eng in ("openai", "gemini", "anthropic", "perplexity"):
        cost = round(PRICES[eng] * 6, 4)
        st.add_run(LOC, eng, status="done", cost_usd=cost, started_at=ts, answers=answers_for(eng, wi))
        # Record December spend only for the last run (2026-12-01)
        if ts.startswith("2026-12"):
            st.add_spend("2026-12-01", eng, cost, LOC)

# Also a Free-plan twin with the same business, for an upgrade-banner shot.
LOC_FREE = "sample-austin-plumber-free"
st.save_install(LOC_FREE, "sample-agency-free", "preview-access", "preview-refresh", 1, "Location", "locations.readonly")
st.update_location(
    LOC_FREE,
    "Riverbend Sample Plumbing",
    "https://riverbend-sample.example.com",
    "Austin",
    category="plumber",
)
st.upsert_install(LOC_FREE, plan="free")
st._tx(lambda: st._exec(
    "UPDATE installs SET installed_at=? WHERE location_id=?",
    ("2026-10-01T00:00:00+00:00", LOC_FREE),
))
saved_f = st.replace_prompts(LOC_FREE, PROMPTS[:3])
ids_f = [p["id"] for p in saved_f]
# Two Free engines only, two runs so a small trend appears
for ts, n in (("2026-11-16T15:00:00+00:00", 1), ("2026-12-01T16:20:00+00:00", 2)):
    for eng in ("openai", "gemini"):
        ans = []
        for i, pid in enumerate(ids_f):
            ment = i < n
            ans.append({
                "prompt_id": pid,
                "mentioned": ment,
                "position": 2 if ment else None,
                "competitors": COMP[i],
                "excerpt": "",
                "sources": SRCS[i] if ment else [],
            })
        st.add_run(LOC_FREE, eng, status="done", cost_usd=round(PRICES[eng] * 3, 4), started_at=ts, answers=ans)

token = page.encrypt_context({"userId": "sample-user", "activeLocation": LOC}, os.environ["GHL_SHARED_SECRET"])
token_free = page.encrypt_context({"userId": "sample-user", "activeLocation": LOC_FREE}, os.environ["GHL_SHARED_SECRET"])

# Sanity: page_view should show 4 engines and a trend
v = page.page_view(LOC)
assert v is not None
assert v["plan"] == "pro", v["plan"]
assert set(v["engines"]) == {"openai", "gemini", "anthropic", "perplexity"}, v["engines"]
assert len(v["trend"]) >= 2, len(v["trend"])
assert len(v["rows"]) == 6, len(v["rows"])
assert v["business"]["name"] == "Riverbend Sample Plumbing"

meta = {"db": DB, "token": token, "token_free": token_free, "location": LOC}
with open(os.path.join(WORK, "meta.json"), "w") as f:
    json.dump(meta, f)
print("seeded", DB)
print("engines", {k: v["engines"][k] for k in v["engines"]})
print("last_run", v["last_run"], "next_run", v["next_run"], "spend", v["spend_month_usd"])
print("trend points", len(v["trend"]))
print("rows", [(r["prompt"], r["mentioned"], r["competitors"], r["sources"]) for r in v["rows"]])
