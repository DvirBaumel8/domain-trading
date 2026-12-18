"""Copy the old GHL App 1 Postgres data (0b36de36, migrations 1-3) into a new SQLite file for `main`, then verify.

Step 1, on the VM, read-only (psql inside the old db container):
    docker exec -i ghl-db-1 psql -X -q -At -v ON_ERROR_STOP=1 -U ghl -d ghl < tools/pg_export.sql > export.jsonl
Step 2, inside the new app image (it has `store.py` and `cryptography`), with GHL_TOKEN_KEY in the env:
    python3 tools/pg_to_sqlite.py --source export.jsonl --target /data/ghl-app.db [--replace] [--expect-active-pro N]

The target is created by store.Store (migrations 1-6, as the app expects), rows are copied with ids unchanged,
`mentioned` true/false becomes 1/0, token ciphertext is copied byte for byte. It is written to `<target>.partial`
and moved into place only after every check passes. Output: one JSON line per check, counts and hashes only
(never a token, ciphertext, business name or key). Exit 0 all checks pass, 1 a check failed, 2 bad input or refused.
"""
import argparse, hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import store  # noqa: E402

# Tables copied, in order. webhooks_seen and the unused v1.1 tables stay empty.
TABLES = ("installs", "company_tokens", "prompts", "runs", "answers", "spend", "run_claims")
SOURCE_VERSIONS = {1, 2, 3}          # what 0b36de36 can have; 1 and 2 are required (company_tokens, run_claims)
TARGET_VERSIONS = [v for v, _ in store.MIGRATIONS]
REAL_COLS = {("runs", "cost_usd"), ("spend", "usd")}
BOOL_COLS = {("answers", "mentioned")}
SEQ_TABLES = ("prompts", "runs")
TOKEN_TABLES = {"installs": "location_id", "company_tokens": "company_id"}


class Fail(Exception):
    """Bad input or a refusal (exit 2)."""


def emit(out, **kw):
    out.write(json.dumps(kw, sort_keys=True) + "\n")
    out.flush()


def read_export(path):
    """Parse the JSON lines from pg_export.sql. Returns (rows per table, schema versions, sequences)."""
    rows = {t: [] for t in TABLES}
    versions, seqs, ended = [], {}, False
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                table, row = rec["table"], rec["row"]
            except (ValueError, KeyError, TypeError):
                raise Fail(f"export line {n} is not a table row")
            if ended:
                raise Fail(f"export line {n} comes after the end marker")
            if table == "_end":
                ended = True
            elif table == "_sequence":
                seqs[row["name"]] = int(row["value"] or 0)
            elif table == "schema_migrations":
                versions.append(int(row["version"]))
            elif table in rows:
                rows[table].append(row)
            else:
                raise Fail(f"export line {n}: unknown table")
    if not ended:
        raise Fail("export has no end marker (cut short?)")
    if len(set(versions)) != len(versions) or not {1, 2} <= set(versions) or not set(versions) <= SOURCE_VERSIONS:
        raise Fail(f"source schema versions {sorted(versions)} are not the 0b36de36 schema (1-3)")
    return rows, sorted(versions), seqs


def target_columns(conn, table):
    return [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]


def check_columns(conn, rows, versions):
    """Every source column must exist in the target; a target column may be missing only if it is answers.list_size
    and the source never ran migration 3."""
    out = {}
    for table in TABLES:
        cols = target_columns(conn, table)
        src_cols = set()
        for r in rows[table]:
            src_cols |= set(r)
        extra = src_cols - set(cols)
        if extra:
            raise Fail(f"{table}: source has columns the target does not: {sorted(extra)}")
        if rows[table]:
            missing = set(cols) - src_cols
            allowed = {"list_size"} if (table == "answers" and 3 not in versions) else set()
            if missing - allowed:
                raise Fail(f"{table}: source rows lack columns: {sorted(missing - allowed)}")
        out[table] = cols
    return out


def norm(table, col, v):
    if v is None:
        return None
    if (table, col) in BOOL_COLS:
        return 1 if v in (True, 1, "t", "true") else 0
    if (table, col) in REAL_COLS:
        return float(v)
    return v


def canon(table, cols, row):
    return json.dumps({c: norm(table, c, row.get(c)) for c in cols}, sort_keys=True, ensure_ascii=False)


def table_hash(table, cols, rows):
    h = hashlib.sha256()
    for line in sorted(canon(table, cols, r) for r in rows):
        h.update(line.encode() + b"\n")
    return h.hexdigest()


def read_target(conn, table, cols):
    cur = conn.execute(f"SELECT {', '.join(cols)} FROM {table}")
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def copy(conn, rows, cols, seqs):
    with conn:
        for table in TABLES:
            for r in rows[table]:
                use = [c for c in cols[table] if c in r]
                conn.execute(f"INSERT INTO {table} ({', '.join(use)}) VALUES ({', '.join('?' * len(use))})",
                             [norm(table, c, r[c]) for c in use])
        for table in SEQ_TABLES:
            top = max([seqs.get(table, 0)] + [int(r["id"]) for r in rows[table]])
            if top:
                conn.execute("DELETE FROM sqlite_sequence WHERE name=?", (table,))
                conn.execute("INSERT INTO sqlite_sequence (name, seq) VALUES (?, ?)", (table, top))


def token_digest(blob):
    plain = store.decrypt(blob)
    return None if plain is None else hashlib.sha256(plain.encode()).hexdigest()


def verify(conn, rows, cols, seqs, expect_active_pro, out):
    ok = True

    def check(name, good, **kw):
        nonlocal ok
        ok = ok and good
        emit(out, check=name, ok=bool(good), **kw)

    target = {t: read_target(conn, t, cols[t]) for t in TABLES}
    for t in TABLES:
        check("rows", len(rows[t]) == len(target[t]), table=t, source=len(rows[t]), target=len(target[t]))
        hs, ht = table_hash(t, cols[t], rows[t]), table_hash(t, cols[t], target[t])
        check("content_hash", hs == ht, table=t, source=hs[:16], target=ht[:16])

    for t, pk in TOKEN_TABLES.items():
        by_key = {r[pk]: r for r in target[t]}
        checked, bad = 0, 0
        for r in rows[t]:
            tr = by_key.get(r[pk], {})
            for col in ("access_token_enc", "refresh_token_enc"):
                if r.get(col) is None and tr.get(col) is None:
                    continue
                checked += 1
                try:
                    same = token_digest(r.get(col)) == token_digest(tr.get(col))
                except store.StoreError as e:
                    emit(out, check="token_decrypt", ok=False, table=t, error=e.code)
                    same = False
                bad += 0 if same else 1
        check("tokens", bad == 0, table=t, checked=checked, mismatched=bad)

    for t in SEQ_TABLES:
        seq = conn.execute("SELECT seq FROM sqlite_sequence WHERE name=?", (t,)).fetchone()
        top = max([seqs.get(t, 0)] + [int(r["id"]) for r in rows[t]])
        check("sequence", (seq[0] if seq else 0) == top, table=t, seq=seq[0] if seq else 0, expected=top)

    versions = [r[0] for r in conn.execute("SELECT version FROM schema_migrations ORDER BY version")]
    check("schema_versions", versions == TARGET_VERSIONS, versions=versions)
    integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
    check("integrity", integrity == "ok", result=integrity)
    fk = conn.execute("PRAGMA foreign_key_check").fetchall()
    check("foreign_keys", not fk, problems=len(fk))

    def orphans(tables):
        runs = {r["id"] for r in tables["runs"]}
        prompts = {r["id"] for r in tables["prompts"]}
        return sum(1 for a in tables["answers"] if a["run_id"] not in runs or a["prompt_id"] not in prompts)
    so, to = orphans(rows), orphans(target)
    check("orphan_answers", so == to, source=so, target=to)

    empty = [t for t in ("webhooks_seen",) + store.V11_TABLES
             if conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]]
    check("new_tables_empty", not empty, nonempty=empty)

    active_pro = sum(1 for r in target["installs"] if r.get("status") == "active" and r.get("plan") == "pro")
    check("active_pro_installs", expect_active_pro is None or active_pro == expect_active_pro,
          count=active_pro, expected=expect_active_pro)
    return ok


def _file_sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def run(source, target, replace=False, expect_active_pro=None, out=sys.stdout):
    if not os.environ.get(store.KEY_ENV):
        raise Fail(f"{store.KEY_ENV} is not set; the token check needs it")
    if os.path.exists(target) and os.path.getsize(target) > 0 and not replace:
        raise Fail("target exists and is not empty; pass --replace to write over it")
    rows, versions, seqs = read_export(source)
    emit(out, check="source", ok=True, versions=versions, rows={t: len(rows[t]) for t in TABLES})
    partial = target + ".partial"
    for p in (partial, partial + "-journal"):
        if os.path.exists(p):
            os.remove(p)
    s = store.Store("sqlite:///" + partial)          # migrations 1-6 exactly as the app runs them
    ok = False
    try:
        cols = check_columns(s.conn, rows, versions)
        copy(s.conn, rows, cols, seqs)
        ok = verify(s.conn, rows, cols, seqs, expect_active_pro, out)
    finally:
        s.close()
        if not ok:
            os.remove(partial)
    if not ok:
        emit(out, result="fail")
        return 1
    os.replace(partial, target)
    emit(out, result="ok", target_sha256=_file_sha(target))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", required=True, help="JSON lines from tools/pg_export.sql")
    ap.add_argument("--target", required=True, help="SQLite file to create, e.g. /data/ghl-app.db")
    ap.add_argument("--replace", action="store_true", help="write over an existing non-empty target")
    ap.add_argument("--expect-active-pro", type=int, default=None, help="fail unless exactly N installs are active and pro")
    a = ap.parse_args(argv)
    try:
        return run(a.source, a.target, a.replace, a.expect_active_pro)
    except Fail as e:
        emit(sys.stdout, result="refused", reason=str(e))
        return 2
    except OSError as e:
        emit(sys.stdout, result="refused", reason=f"cannot read or write a file: {e.strerror}")
        return 2
    except store.StoreError as e:
        emit(sys.stdout, result="fail", error=e.code)
        return 1


if __name__ == "__main__":
    sys.exit(main())
