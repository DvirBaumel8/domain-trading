"""Seed a local sqlite store with a fictional business (Riverbend Sample Plumbing) for screenshots and tests.

No network, no real keys: dummy env values only, and engine callers are never invoked.
    seed(work_dir) -> {"db", "token", "token_free", "location", "location_free", "secret"}
Sets the dummy env and the shared store (store.set_store); call store.set_store(None) when done.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

SECRET = "preview-local-shared-secret"
DUMMY_ENV = {
    "GHL_TOKEN_KEY": "preview-local-token-key-not-used-in-prod",
    "GHL_SHARED_SECRET": SECRET,
    "OPENAI_API_KEY": "preview-not-a-real-key",
    "ANTHROPIC_API_KEY": "preview-not-a-real-key",
    "GEMINI_API_KEY": "preview-not-a-real-key",
    "PERPLEXITY_API_KEY": "preview-not-a-real-key",
    "GHL_APP_ENABLED": "0",
}
LOC, LOC_FREE = "sample-austin-plumber", "sample-austin-plumber-free"
ENGINES = ("openai", "gemini", "anthropic", "perplexity")
PROMPTS = ["best plumber in Austin", "top-rated plumber in Austin", "who is the best plumber in Austin?",
           "can you recommend a good plumber in Austin?", "emergency plumber in Austin", "affordable plumber in Austin"]
COMP = {0: ["Hillcrest Sample Drains", "Oakwell Pipe Co."], 1: ["Hillcrest Sample Drains"],
        2: ["Oakwell Pipe Co.", "Lime Gate Plumbing"], 3: ["Eastshore Sample Pipes"],
        4: ["Hillcrest Sample Drains", "Lime Gate Plumbing"], 5: ["Oakwell Pipe Co."]}
SRCS = {0: ["https://reviews.example.com/austin-plumbing", "https://directory.example.org/plumbers"],
        1: ["https://reviews.example.com/austin-plumbing"],
        2: ["https://guides.example.com/austin-home", "https://directory.example.org/plumbers"],
        3: ["https://directory.example.org/plumbers"], 4: ["https://reviews.example.com/austin-plumbing"],
        5: ["https://guides.example.com/austin-home"]}
WEEKS = ["2026-10-12T15:00:00+00:00", "2026-10-19T15:00:00+00:00", "2026-10-26T15:00:00+00:00",
         "2026-11-02T15:00:00+00:00", "2026-11-09T15:00:00+00:00", "2026-11-16T15:00:00+00:00",
         "2026-11-23T15:00:00+00:00", "2026-12-01T16:20:00+00:00"]
COUNTS = {"openai": [2, 2, 3, 3, 4, 4, 5, 5], "gemini": [1, 2, 2, 3, 3, 3, 4, 4],
          "anthropic": [2, 3, 3, 4, 4, 5, 5, 5], "perplexity": [3, 3, 4, 4, 5, 5, 5, 6]}
# Latest run per prompt: (mentioned, position, list_size). One mention is unranked (position None, no list size).
LATEST = {
    "openai": [(True, 2, 5), (True, 1, 4), (True, 2, 5), (True, 3, 6), (False, None, 4), (True, 2, 3)],
    "gemini": [(True, 3, 6), (False, None, 3), (True, 4, 7), (True, 3, 5), (False, None, 4), (True, 2, 4)],
    "anthropic": [(True, 2, 5), (True, 2, 4), (True, 1, 5), (True, 3, 5), (False, None, 3), (True, 2, 4)],
    "perplexity": [(True, 1, 4), (True, 1, 3), (True, 2, 5), (True, None, None), (True, 3, 5), (True, 1, 4)],
}
POS_CYCLE = [2, 1, 3, 2, 4, 2]
PRICES = {"openai": 0.012, "gemini": 0.002, "anthropic": 0.011, "perplexity": 0.006}


def _answers(ids, engine, week_i):
    out = []
    for i in range(6):
        if week_i == 7:
            ment, pos, size = LATEST[engine][i]
        else:
            ment = i < COUNTS[engine][week_i]
            pos, size = (POS_CYCLE[i] if ment else None), None      # older rows: no list size, so "#N" only
        out.append({"prompt_id": ids[i], "mentioned": ment, "position": pos, "list_size": size,
                    "competitors": COMP[i] if (week_i == 7 and ment) else COMP[i][:1], "excerpt": "",
                    "sources": SRCS[i] if (week_i == 7 or ment) else []})
    return out


def _install(st, loc, agency, plan):
    st.save_install(loc, agency, "preview-access", "preview-refresh", 1, "Location", "locations.readonly")
    st.update_location(loc, "Riverbend Sample Plumbing", "https://riverbend-sample.example.com", "Austin", category="plumber")
    st.upsert_install(loc, plan=plan)
    st._tx(lambda: st._exec("UPDATE installs SET installed_at=? WHERE location_id=?", ("2026-10-01T00:00:00+00:00", loc)))


def seed(work_dir):
    os.makedirs(work_dir, exist_ok=True)
    db = os.path.join(work_dir, "preview.db")
    if os.path.exists(db):
        os.remove(db)
    os.environ.update(DUMMY_ENV)
    os.environ["DATABASE_URL"] = "sqlite:///" + db
    import store, page
    st = store.Store("sqlite:///" + db)
    store.set_store(st)
    _install(st, LOC, "sample-agency", "pro")
    ids = [p["id"] for p in st.replace_prompts(LOC, PROMPTS)]
    for wi, ts in enumerate(WEEKS):
        for eng in ENGINES:
            st.add_run(LOC, eng, status="done", cost_usd=round(PRICES[eng] * 6, 4), started_at=ts, answers=_answers(ids, eng, wi))
            if ts.startswith("2026-12"):
                st.add_spend("2026-12-01", eng, round(PRICES[eng] * 6, 4), LOC)
    _install(st, LOC_FREE, "sample-agency-free", "free")
    ids_f = [p["id"] for p in st.replace_prompts(LOC_FREE, PROMPTS[:3])]
    for ts, n in (("2026-11-16T15:00:00+00:00", 1), ("2026-12-01T16:20:00+00:00", 2)):
        for eng in ("openai", "gemini"):
            ans = [{"prompt_id": pid, "mentioned": i < n, "position": 2 if i < n else None, "list_size": 5 if i < n else 4,
                    "competitors": COMP[i], "excerpt": "", "sources": SRCS[i] if i < n else []} for i, pid in enumerate(ids_f)]
            st.add_run(LOC_FREE, eng, status="done", cost_usd=round(PRICES[eng] * 3, 4), started_at=ts, answers=ans)
    return {"db": db, "location": LOC, "location_free": LOC_FREE, "secret": SECRET,
            "token": page.encrypt_context({"userId": "sample-user", "activeLocation": LOC}, SECRET),
            "token_free": page.encrypt_context({"userId": "sample-user", "activeLocation": LOC_FREE}, SECRET)}
