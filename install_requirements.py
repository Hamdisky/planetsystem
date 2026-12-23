"""
install_requirements.py
Installs all Python dependencies from requirements.txt into a single local
`requirements/packages/` folder (100% torch-free).

Usage:
    python install_requirements.py
"""

from __future__ import annotations

import os
import subprocess
import sys


def install_all_requirements(
    requirements_file: str | None = None,
    target_dir: str | None = None,
    upgrade: bool = False,
) -> int:
    """Install every package listed in requirements.txt into `requirements/packages/`."""
    root_dir = os.path.dirname(os.path.abspath(__file__))
    req_path = requirements_file or os.path.join(root_dir, "requirements.txt")
    dest_dir = target_dir or os.path.join(root_dir, "requirements", "packages")

    if not os.path.isfile(req_path):
        raise FileNotFoundError(f"requirements file not found: {req_path}")

    os.makedirs(dest_dir, exist_ok=True)
    cmd = [sys.executable, "-m", "pip", "install", "--target", dest_dir, "-r", req_path]
    if upgrade:
        cmd.append("--upgrade")

    print(f"[install_requirements] Installing from {req_path} -> {dest_dir}")
    result = subprocess.run(cmd)
    if result.returncode == 0:
        print(f"[install_requirements] Done! All packages installed in: {dest_dir}")
    else:
        print(f"[install_requirements] pip exited with code {result.returncode}", file=sys.stderr)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(install_all_requirements(upgrade="--upgrade" in sys.argv))
