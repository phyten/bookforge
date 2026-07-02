"""Chrome print-to-pdf export."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Optional

from .overflow import find_chrome, run_chrome_capture


def to_pdf(html_path: str, out_pdf: Optional[str] = None,
           chrome: Optional[str] = None, timeout: int = 180) -> str:
    """Render HTML to PDF via headless Chrome. Returns the PDF path."""
    chrome = chrome or find_chrome()
    if not chrome:
        raise FileNotFoundError(
            "Chrome/Chromium not found. Set CHROME_BIN or install Google Chrome.")
    src = Path(html_path).resolve()
    if not src.exists():
        raise FileNotFoundError(f"html not found: {src}")
    out = Path(out_pdf) if out_pdf else src.with_suffix(".pdf")
    out.parent.mkdir(parents=True, exist_ok=True)

    # throwaway profile lives next to the html (see overflow.py NOTE)
    with tempfile.TemporaryDirectory(prefix=".bookforge-",
                                     dir=str(src.parent)) as td:
        cmd = [
            chrome, "--headless=new", "--disable-gpu",
            "--no-first-run", "--no-default-browser-check",
            f"--user-data-dir={td}/profile",
            "--no-pdf-header-footer", "--virtual-time-budget=8000",
            f"--print-to-pdf={out}",
            src.as_uri(),
        ]
        run_chrome_capture(cmd, out, Path(td) / "chrome.log", timeout=timeout,
                           grace=1.0)
        if not out.exists() or out.stat().st_size == 0:
            raise RuntimeError("pdf generation failed — see chrome log")
    return str(out)
