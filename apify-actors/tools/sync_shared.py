"""Write the vendored copies of apify-actors/shared/ into each actor's src/ (actors.toml), or --check for drift.

Each actor still ships a self-contained folder to Apify: the copies are committed, nothing changes on the Apify side.
"""
from __future__ import annotations
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_registry(root: Path = ROOT) -> list[dict]:
    return tomllib.loads((root / "actors.toml").read_text())["actor"]


def sync(root: Path = ROOT, check: bool = False) -> list[str]:
    """Return the copies that differ from shared/ (written unless check)."""
    changed = []
    for a in load_registry(root):
        for dest, src in (a.get("vendored") or {}).items():
            want = (root / "shared" / src).read_bytes()
            path = root / a["name"] / "src" / dest
            if not path.exists() or path.read_bytes() != want:
                changed.append(f"{a['name']}/src/{dest}")
                if not check:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(want)
    return changed


def main(argv: list[str]) -> int:
    check = "--check" in argv
    changed = sync(check=check)
    for c in changed:
        print(("DRIFT " if check else "wrote ") + c)
    if check and changed:
        print("run: python apify-actors/tools/sync_shared.py")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
