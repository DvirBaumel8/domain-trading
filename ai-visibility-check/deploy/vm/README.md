# VM image file

`Dockerfile` here is the file the AVC image is built from on the VM. It is a copy of `/opt/avc/Dockerfile`.

- The build context on the VM is `/opt/avc`, with this repo checked out at `/opt/avc/repo`. That is why the `COPY` paths start with `repo/`.
- `/opt/avc/compose.yml` builds it with `build: {context: ., dockerfile: Dockerfile}`.
- When deploying, Gavriel copies this file to `/opt/avc/Dockerfile` before the build, and builds with `docker compose build --build-arg GIT_SHA=$(git -C /opt/avc/repo rev-parse --short HEAD)`, so the loopback `/health/full` shows `git_sha` and QA can compare it with `origin/main`. Without the arg it shows `"unknown"`.
- The image also holds the shared logging helper: `COPY repo/libs/py/opslog /app/opslog` (every error and alert line is one JSON line on stderr through it; the site and the engine put `/app` on their import path when `opslog` is there; without the line the container exits at start with `No module named 'opslog'`). Copy this Dockerfile to `/opt/avc/Dockerfile` as for `aicore`.
- The image also holds the shared AI client: `COPY repo/libs/py/aicore /app/aicore` (the engine puts `/app` on its import path when `aicore` is there; in a checkout it finds `<repo>/libs/py`). The build context and the build command are unchanged, because `/opt/avc/repo` is a full checkout; the only deploy step is to copy this Dockerfile to `/opt/avc/Dockerfile` as always (an old copy builds an image where the engine cannot import `aicore` and the container exits at start).
- `/data` is the named volume `avc-data`. A `/data/run` made in the image is hidden by that volume. So `/data/run` on the volume must be owned by uid 10001 (it already is). The `mkdir`/`chown` for `/data/run` in the image only helps a fresh volume.
- `/app/site/data` is in the image, so its `chown avc` applies on every build. It is the fallback when `AVC_RUN_DIR` is unset.
- `tests/test_vm_dockerfile.py` reads this file. CI does no docker build.
