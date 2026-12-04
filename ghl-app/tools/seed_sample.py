"""Seed a local sqlite store with a fictional sample business for screenshots and tests.

Riverbend Sample Plumbing (Austin), Pro plan, 8 weekly runs on 4 engines, 6 prompts, plus a Free-plan twin.
Dummy keys only, no network: nothing here calls an engine. Based on docs/requests/assets/ghl-sample-seed.py.

    python tools/seed_sample.py [WORK_DIR]      # default: a new temp folder; prints the meta.json path
"""
import json, os, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

SECRET = "preview-local-shared-secret"
# Local-only dummy values so the engines show as enabled. Never sent anywhere.
ENV = {
    "GHL_TOKEN_KEY": "preview-local-token-key-not-used-in-prod",
    "GHL_SHARED_SECRET": SECRET,
    "OPENAI_API_KEY": "preview-not-a-real-key",
    "ANTHROPIC_API_KEY": "preview-not-a-real-key",
    "GEMINI_API_KEY": "preview-not-a-real-key",
    "PERPLEXITY_API_KEY": "preview-not-a-real-key",
    "GHL_APP_ENABLED": "0",
}
LOC, LOC_FREE = "sample-austin-plumber", "sample-austin-plumber-free"
NAME, SITE, CITY = "Riverbend Sample Plumbing", "https://riverbend-sample.example.com", "Austin"
ENGINES = ("openai", "gemini", "anthropic", "perplexity")
PROMPTS = [
    "best plumber in Austin",
    "top-rated plumber in Austin",
    "who is the best plumber in Austin?",
    "can you recommend a good plumber in Austin?",
    "emergency plumber in Austin",
    "affordable plumber in Austin",
]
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
WEEKS = [
    "2026-10-12T15:00:00+00:00", "2026-10-19T15:00:00+00:00", "2026-10-26T15:00:00+00:00",
    "2026-11-02T15:00:00+00:00", "2026-11-09T15:00:00+00:00", "2026-11-16T15:00:00+00:00",
    "2026-11-23T15:00:00+00:00", "2026-12-01T16:20:00+00:00",
]
# Mentioned prompts (of 6) per week, improving.
COUNTS = {
    "openai":     [2, 2, 3, 3, 4, 4, 5, 5],
    "gemini":     [1, 2, 2, 3, 3, 3, 4, 4],
    "anthropic":  [2, 3, 3, 4, 4, 5, 5, 5],
    "perplexity": [3, 3, 4, 4, 5, 5, 5, 6],
}
# Latest run: (mentioned, position, list_size) per prompt. list_size is only known for new answers.
LATEST = {
    "openai":     [(True, 2, 5), (True, 1, 4), (True, 2, 5), (True, 3, 6), (False, None, 4), (True, 2, 5)],
    "gemini":     [(True, 3, 5), (False, None, 3), (True, 4, 6), (True, 3, 5), (False, None, 4), (True, 2, 4)],
    "anthropic":  [(True, 2, 5), (True, 2, 4), (True, 1, 5), (True, 3, 5), (False, None, 3), (True, 2, 5)],
    "perplexity": [(True, 1, 5), (True, 1, 5), (True, 2, 6), (True, 2, 5), (True, 3, 5), (True, 1, 4)],
}
POS_CYCLE = [2, 1, 3, 2, 4, 2]
PRICES = {"openai": 0.012, "gemini": 0.002, "anthropic": 0.011, "perplexity": 0.006}


def _answers(engine, week_i, ids):
    out = []
    for i, pid in enumerate(ids):
        if week_i == len(WEEKS) - 1:
            ment, pos, size = LATEST[engine][i]
            comps = COMP[i] if ment or engine == "gemini" else COMP[i][:1]
            out.append({"prompt_id": pid, "mentioned": ment, "position": pos, "list_size": size,
                        "competitors": comps, "excerpt": "", "sources": SRCS[i]})
        else:                                       # older rows: no list_size, as for answers stored before it existed
            ment = i < COUNTS[engine][week_i]
            out.append({"prompt_id": pid, "mentioned": ment, "position": POS_CYCLE[i] if ment else None,
                        "competitors": COMP[i][:1] if ment else COMP[i][:2], "excerpt": "",
                        "sources": SRCS[i][:1] if ment else []})
    return out


def _install(st, loc, agency, plan):
    st.save_install(loc, agency, "preview-access", "preview-refresh", 1, "Location", "locations.readonly")
    st.update_location(loc, NAME, SITE, CITY, category="plumber")
    st.upsert_install(loc, plan=plan)
    st._tx(lambda: st._exec("UPDATE installs SET installed_at=? WHERE location_id=?", ("2026-10-01T00:00:00+00:00", loc)))


def seed(work_dir):
    """Create work_dir/preview.db, set the dummy env, make it the shared store. Returns meta (db, tokens, locations)."""
    import store, page
    os.makedirs(work_dir, exist_ok=True)
    db = os.path.join(work_dir, "preview.db")
    if os.path.exists(db):
        os.remove(db)
    os.environ.update(ENV, DATABASE_URL="sqlite:///" + db)
    st = store.Store("sqlite:///" + db)
    store.set_store(st)

    _install(st, LOC, "sample-agency", "pro")
    ids = [p["id"] for p in st.replace_prompts(LOC, PROMPTS)]
    for wi, ts in enumerate(WEEKS):
        for eng in ENGINES:
            cost = round(PRICES[eng] * len(ids), 4)
            st.add_run(LOC, eng, status="done", cost_usd=cost, started_at=ts, answers=_answers(eng, wi, ids))
            if ts.startswith("2026-12"):
                st.add_spend("2026-12-01", eng, cost, LOC)

    # Free-plan twin of the same business, for an upgrade-banner shot: two engines, three prompts, two runs.
    _install(st, LOC_FREE, "sample-agency-free", "free")
    ids_f = [p["id"] for p in st.replace_prompts(LOC_FREE, PROMPTS[:3])]
    for ts, n in (("2026-11-16T15:00:00+00:00", 1), ("2026-12-01T16:20:00+00:00", 2)):
        for eng in ("openai", "gemini"):
            ans = [{"prompt_id": pid, "mentioned": i < n, "position": 2 if i < n else None, "list_size": 3 if i < n else None,
                    "competitors": COMP[i], "excerpt": "", "sources": SRCS[i] if i < n else []} for i, pid in enumerate(ids_f)]
            st.add_run(LOC_FREE, eng, status="done", cost_usd=round(PRICES[eng] * 3, 4), started_at=ts, answers=ans)

    meta = {"db": db, "location": LOC, "location_free": LOC_FREE,
            "token": page.encrypt_context({"userId": "sample-user", "activeLocation": LOC}, SECRET),
            "token_free": page.encrypt_context({"userId": "sample-user", "activeLocation": LOC_FREE}, SECRET)}
    with open(os.path.join(work_dir, "meta.json"), "w") as f:
        json.dump(meta, f)
    return meta


if __name__ == "__main__":
    work = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="sample-")
    m = seed(work)
    print("seeded", m["db"])
    print("meta", os.path.join(work, "meta.json"))
