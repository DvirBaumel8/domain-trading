"""Do the tests really guard the money? Breaks one small thing at a time in a copy of our code, and lists every break that no test notices.
    python3 letters/quality/mutants.py [files, service.py vendors.py]        about five minutes for each file, so run it in the background; once a month, and after a change of how money moves
    python3 letters/quality/mutants.py service.py:310 vendors.py:109         only these lines, after a test was added"""
import ast
import concurrent.futures as futures
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading

HERE = pathlib.Path(__file__).resolve().parent.parent
TESTS = ("tests.test_letters.SeveralAddresses", "tests.test_letters.Flow", "tests.test_letters.Vendors", "tests.test_letters.Upload", "tests.test_letters.Web")
SWAP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}


def breaks(source):
    """(line, what was changed, the whole file with this one change)."""
    count = sum(1 for _ in ast.walk(ast.parse(source)))
    for n in range(count):
        tree = ast.parse(source)
        node = next(x for i, x in enumerate(ast.walk(tree)) if i == n)
        what = ""
        if isinstance(node, ast.Compare) and type(node.ops[0]) in SWAP:
            before = ast.unparse(node)
            node.ops[0] = SWAP[type(node.ops[0])]()
            what = f"{before}  ->  {ast.unparse(node)}"
        elif isinstance(node, ast.BoolOp):
            before = ast.unparse(node)
            node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
            what = f"{before}  ->  {ast.unparse(node)}"
        elif isinstance(node, ast.If) and isinstance(node.test, ast.UnaryOp) and isinstance(node.test.op, ast.Not):
            before = ast.unparse(node.test)
            node.test = node.test.operand
            what = f"if {before}  ->  if {ast.unparse(node.test)}"
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and "log(" not in ast.unparse(node):
            what = f"left out: {ast.unparse(node)}"
            node.value = ast.Constant(None)
        if what:
            yield node.lineno, what[:170], ast.unparse(tree)


def main(files):
    root = pathlib.Path(tempfile.mkdtemp())
    local = threading.local()

    def copy():
        if not hasattr(local, "at"):
            local.at = pathlib.Path(tempfile.mkdtemp(dir=root)) / "letters"
            shutil.copytree(HERE, local.at, ignore=shutil.ignore_patterns("__pycache__", "clips", "*.sqlite3", "proofs"))
            (local.at.parent / "libs").symlink_to(HERE.parent / "libs")
        return local.at

    def noticed(job):
        file, (line, what, text) = job
        at = copy()
        (at / file).write_text(text)
        try:
            done = subprocess.run([sys.executable, "-W", "ignore", "-B", "-m", "unittest", "-f", *TESTS], cwd=at, capture_output=True, timeout=40).returncode
        except subprocess.TimeoutExpired:
            done = 1
        finally:
            shutil.copy(HERE / file, at / file)
        return bool(done), f"{file}:{line}  {what}"
    try:
        jobs = [(f, b) for f, _, line in (x.partition(":") for x in files) for b in breaks((HERE / f).read_text()) if line in ("", str(b[0]))]
        with futures.ThreadPoolExecutor(os.cpu_count() or 2) as pool:
            all_ = list(pool.map(noticed, jobs))
    finally:
        shutil.rmtree(root)
    for _, what in [r for r in all_ if not r[0]]:
        print(what)
    print(f"{len(all_)} breaks, {sum(r[0] for r in all_)} noticed by a test")


if __name__ == "__main__":
    main(sys.argv[1:] or ["service.py", "vendors.py"])
