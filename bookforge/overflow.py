"""Headless-Chrome page overflow verification.

The skeleton's inline JS logs `[bookforge] page N overflows by Xpx` to the
console for every fixed page whose content exceeds the page height. This
module runs Chrome headless against the HTML file, captures those console
lines from stderr, and reports them.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import List, Optional, Tuple

_MAC_CHROME_PATHS = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]

_OVERFLOW_RE = re.compile(r"\[bookforge\] page (\d+) overflows by (\d+)px")


def find_chrome() -> Optional[str]:
    """Locate a Chrome/Chromium binary. Env CHROME_BIN wins."""
    env = os.environ.get("CHROME_BIN")
    if env and Path(env).exists():
        return env
    for p in _MAC_CHROME_PATHS:
        if Path(p).exists():
            return p
    for name in ("google-chrome", "google-chrome-stable", "chromium",
                 "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def parse_overflows(text: str) -> List[Tuple[int, int]]:
    """Extract (page, px) pairs from Chrome console/stderr output."""
    return [(int(m.group(1)), int(m.group(2)))
            for m in _OVERFLOW_RE.finditer(text)]


def run_chrome_capture(cmd: List[str], sentinel: Path, log_path: Path,
                       timeout: int = 90, grace: float = 2.0) -> str:
    """Run Chrome, streaming output to a log FILE (never pipes).

    Chrome under some harnesses finishes its work but does not exit
    promptly; we treat "sentinel file exists and is stable" as success and
    terminate Chrome ourselves. Returns the captured log text.
    """
    with open(log_path, "w", encoding="utf-8", errors="replace") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL)
        deadline = time.time() + timeout
        try:
            while time.time() < deadline:
                if proc.poll() is not None:
                    break
                if sentinel.exists() and sentinel.stat().st_size > 0:
                    time.sleep(grace)  # let console logs flush
                    proc.terminate()
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                    break
                time.sleep(0.25)
            else:
                proc.kill()
                raise TimeoutError(
                    f"chrome did not produce {sentinel.name} within {timeout}s")
        finally:
            if proc.poll() is None:
                proc.kill()
    return log_path.read_text(encoding="utf-8", errors="replace")


def run_check(html_path: str, chrome: Optional[str] = None,
              timeout: int = 90) -> List[Tuple[int, int]]:
    """Render the file headlessly and return list of overflowing pages.

    Raises FileNotFoundError if no Chrome binary is available and
    TimeoutError if Chrome never renders.
    """
    chrome = chrome or find_chrome()
    if not chrome:
        raise FileNotFoundError(
            "Chrome/Chromium not found. Set CHROME_BIN or install Google Chrome.")
    src = Path(html_path).resolve()
    if not src.exists():
        raise FileNotFoundError(f"html not found: {src}")

    # NOTE: create the throwaway profile NEXT TO the html file, not in
    # $TMPDIR — sandboxed environments (e.g. agent harnesses) often allow
    # writes near the workspace but hang Chrome on /var/folders profiles.
    with tempfile.TemporaryDirectory(prefix=".bookforge-",
                                     dir=str(src.parent)) as td:
        pdf_out = Path(td) / "probe.pdf"
        cmd = [
            chrome, "--headless=new", "--disable-gpu",
            "--no-first-run", "--no-default-browser-check",
            f"--user-data-dir={td}/profile",
            "--enable-logging=stderr", "--virtual-time-budget=5000",
            f"--print-to-pdf={pdf_out}",
            src.as_uri(),
        ]
        log = run_chrome_capture(cmd, pdf_out, Path(td) / "chrome.log",
                                 timeout=timeout)
        return parse_overflows(log)


def format_report(overflows: List[Tuple[int, int]]) -> str:
    if not overflows:
        return "✅ overflow: 0 pages — all pages fit."
    lines = [f"❌ overflow: {len(overflows)} page(s)"]
    for page, px in overflows:
        mm = px * 25.4 / 96.0
        lines.append(f"  - page {page}: +{px}px (≈{mm:.0f}mm) を削る必要あり")
    return "\n".join(lines)
