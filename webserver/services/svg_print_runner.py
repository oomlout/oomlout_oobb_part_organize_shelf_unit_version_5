from __future__ import annotations

import subprocess
from pathlib import Path


def convert_svg_to_pdf(command: list[str], pdf_path: Path, cwd: Path) -> None:
    """Run the configured Inkscape conversion and verify it produced a PDF."""
    subprocess.run(command, cwd=cwd, check=True, timeout=45, capture_output=True)
    if not pdf_path.is_file() or pdf_path.stat().st_size == 0:
        raise OSError("Inkscape did not create a PDF.")
