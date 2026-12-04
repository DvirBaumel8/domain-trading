"""Bonus MP4: frames drawn by the same code as the PNG, piped to ffmpeg."""

import shutil
import subprocess

FPS = 30
GROW_S = 12
HOLD_S = 2


def have_ffmpeg():
    return shutil.which("ffmpeg") is not None


def render_video(path, build, nweeks):
    """build(reveal) -> Canvas. Returns (ok, note, final_canvas)."""
    w, h = 1600, 900
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
           "-movflags", "+faststart", str(path)]
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        return False, f"ffmpeg could not start: {e}", None
    grow = FPS * GROW_S
    final = None
    try:
        for i in range(1, grow + 1):
            reveal = nweeks if i == grow else nweeks * i / grow
            cv = build(reveal)
            proc.stdin.write(cv.final().tobytes())
            final = cv
        raw = final.final().tobytes()
        for _ in range(FPS * HOLD_S):
            proc.stdin.write(raw)
        proc.stdin.close()
    except BrokenPipeError:
        proc.wait()
        return False, "ffmpeg closed the pipe early", None
    if proc.wait() != 0:
        return False, "ffmpeg failed", None
    return True, "", final
