"""Run one Apify actor locally in the sandbox: clean environment, netguard on PYTHONPATH, local storage in $QA_STATE/actors/<name>.

    run_actor(name, input_dict, timeout=120) -> dict(returncode, out, items, kv, log)
`items` = dataset rows, `kv` = key-value store records (INPUT excluded). Only qa/env/actors.env variables plus PATH/HOME and
QA-computed ones reach the actor, so no key from the developer's shell can leak in.
"""
import glob, json, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qa


def run_actor(name, inp, timeout=120):
    st = qa.state_dir()
    root = os.path.join(st, "actors", name)
    shutil.rmtree(root, ignore_errors=True)
    kv = os.path.join(root, "key_value_stores", "default")
    os.makedirs(kv)
    json.dump(inp, open(os.path.join(kv, "INPUT.json"), "w"))
    env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "TMPDIR": os.path.join(st, "tmp"), "LANG": "C.UTF-8",
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUNBUFFERED": "1", "QA_STATE": st, "QA_SERVICE": "actor:" + name,
           "QA_FAKE_HOST": "127.0.0.1", "QA_FAKE_PORT": "8900", "PYTHONPATH": os.path.join(qa.QA, "netguard"),
           "APIFY_LOCAL_STORAGE_DIR": root, "APIFY_HEADLESS": "1", "APIFY_DISABLE_OUTDATED_WARNING": "1", "CRAWLEE_PURGE_ON_START": "0"}
    env.update({k: v for k, v in qa.read_env("actors").items() if v})
    t0 = time.time()
    try:
        p = subprocess.run([os.path.join(qa.QA, ".venv", "bin", "python"), "-m", "src"], cwd=os.path.join(qa.ROOT, "apify-actors", name),
                           env=env, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
        rc, out = p.returncode, (p.stdout + p.stderr)
    except subprocess.TimeoutExpired as e:
        rc, out = -9, "TIMEOUT after %ss\n%s" % (timeout, (e.stdout or b"")[-2000:] if isinstance(e.stdout, str) else "")
    items = []
    for f in sorted(glob.glob(os.path.join(root, "datasets", "default", "*.json"))):
        if os.path.basename(f).startswith("__"):
            continue
        try:
            items.append(json.load(open(f)))
        except ValueError:
            pass
    recs = {}
    for f in glob.glob(os.path.join(kv, "*.json")):
        b = os.path.basename(f)[:-5]
        if b != "INPUT" and not b.startswith("__"):
            try:
                recs[b] = json.load(open(f))
            except ValueError:
                pass
    return {"returncode": rc, "out": out, "items": items, "kv": recs, "seconds": round(time.time() - t0, 1), "root": root}


if __name__ == "__main__":
    r = run_actor(sys.argv[1], json.loads(sys.argv[2]))
    print(r["out"][-3000:]); print(r["returncode"], len(r["items"]), list(r["kv"]))
