"""Codex $imagegen wrapper — sync run or background job.

Rules distilled from real-world verification (2026-04):
- Invoke `codex exec --full-auto -` with the prompt on stdin.
- The FIRST LINE of the prompt must literally start with `$imagegen `.
- Never mention model names (gpt-image-*) — Codex rejects them.
- Success requires the output PNG to exist AND be non-empty.

From Claude Code, prefer launching this in a background Bash and continuing
other work; from Codex itself, skip this wrapper and use the native
$imagegen skill directly.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import time
import uuid
from pathlib import Path
from typing import List, Optional

JOBS_DIR = Path.home() / ".bookforge" / "img-jobs"


def build_prompt(prompt: str, out_path: str, size: str = "1024x1024") -> str:
    """Compose the codex stdin payload. First line MUST start with $imagegen."""
    out_abs = str(Path(out_path).resolve())
    return (
        f"$imagegen {prompt.strip()}\n\n"
        f"保存先: {out_abs}\n"
        f"サイズ: {size}\n"
        f"ファイル形式: PNG\n"
        f"保存後、最終ファイルパスとバイト数を 1 行で報告\n"
    )


def build_command() -> List[str]:
    return ["codex", "exec", "--full-auto", "-"]


def run(prompt: str, out_path: str, size: str = "1024x1024",
        cwd: Optional[str] = None, timeout: int = 600) -> dict:
    """Synchronous generation. Returns {ok, out, bytes, log_tail}."""
    out = Path(out_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = build_prompt(prompt, str(out), size)
    proc = subprocess.run(
        build_command(), input=payload, capture_output=True, text=True,
        cwd=cwd or str(out.parent), timeout=timeout)
    ok = out.exists() and out.stat().st_size > 0
    return {
        "ok": ok,
        "out": str(out),
        "bytes": out.stat().st_size if ok else 0,
        "returncode": proc.returncode,
        "log_tail": (proc.stdout or "")[-500:] + (proc.stderr or "")[-300:],
    }


def launch_background(prompt: str, out_path: str, size: str = "1024x1024",
                      cwd: Optional[str] = None) -> dict:
    """Start a detached generation job. Returns job descriptor."""
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    job_id = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    out = Path(out_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    log_path = JOBS_DIR / f"{job_id}.log"
    payload = build_prompt(prompt, str(out), size)

    with open(log_path, "w", encoding="utf-8") as log:
        proc = subprocess.Popen(
            build_command(), stdin=subprocess.PIPE, stdout=log,
            stderr=subprocess.STDOUT, text=True,
            cwd=cwd or str(out.parent), start_new_session=True)
        proc.stdin.write(payload)
        proc.stdin.close()

    job = {"id": job_id, "pid": proc.pid, "out": str(out),
           "log": str(log_path), "prompt": prompt[:200], "size": size,
           "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
    (JOBS_DIR / f"{job_id}.json").write_text(
        json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")
    return job


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False
    except OSError:
        return False


def job_status(job_id: Optional[str] = None) -> List[dict]:
    """Status of one job (by id) or all jobs, newest first."""
    if not JOBS_DIR.exists():
        return []
    files = sorted(JOBS_DIR.glob("*.json"), reverse=True)
    out: List[dict] = []
    for f in files:
        job = json.loads(f.read_text(encoding="utf-8"))
        if job_id and job["id"] != job_id:
            continue
        p = Path(job["out"])
        done = p.exists() and p.stat().st_size > 0
        running = _pid_alive(job["pid"]) and not done
        job["state"] = "done" if done else ("running" if running else "failed")
        job["bytes"] = p.stat().st_size if done else 0
        out.append(job)
    return out


def kill_job(job_id: str) -> bool:
    for job in job_status(job_id):
        if job["state"] == "running":
            try:
                os.killpg(os.getpgid(job["pid"]), signal.SIGTERM)
            except OSError:
                os.kill(job["pid"], signal.SIGTERM)
            return True
    return False
