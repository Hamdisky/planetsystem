"""
run_simulator.py
Entry-point launcher for Hamdi's Planetary Simulator.

Run with:
    python run_simulator.py
Then open http://127.0.0.1:5050 in your browser (or http://127.0.0.1:5050/phase_space_map).
"""

import importlib.util
import os
import sys
import webbrowser

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
REQ_PACKAGES_DIR = os.path.join(ROOT_DIR, "requirements", "packages")
REQ_DIR = os.path.join(ROOT_DIR, "requirements")
SIM_DIR = os.path.join(ROOT_DIR, "planet_sim")

# (import_name, pip_name, optional_local_repo_dir)
REQUIRED_PACKAGES = [
    ("numpy", "numpy", None),
    ("scipy", "scipy", None),
    ("flask", "flask", None),
    ("networkx", "networkx", "networkx"),
    ("rdflib", "rdflib", "rdflib"),
    ("z3", "z3-solver", "z3"),
    ("sympy", "sympy", None),
    ("constraint", "python-constraint", "python-constraint"),
    ("libpysal", "libpysal", "libpysal"),
    ("momepy", "momepy", "momepy"),
    ("urbansim", "urbansim", "urbansim"),
]


def _ensure_local_paths() -> None:
    if os.path.isdir(REQ_PACKAGES_DIR) and REQ_PACKAGES_DIR not in sys.path:
        sys.path.insert(0, REQ_PACKAGES_DIR)
    if SIM_DIR not in sys.path:
        sys.path.insert(0, SIM_DIR)


def _find_missing_packages() -> list[str]:
    missing: list[str] = []
    for mod_name, pip_name, local_repo in REQUIRED_PACKAGES:
        if importlib.util.find_spec(mod_name) is not None:
            continue
        if local_repo and os.path.isdir(os.path.join(REQ_DIR, local_repo)):
            continue
        missing.append(pip_name)
    return missing


def check_and_prompt_requirements() -> None:
    _ensure_local_paths()
    missing = _find_missing_packages()
    if not missing:
        return

    print("=" * 70)
    print("  Missing required Python packages:")
    print("  " + ", ".join(missing))
    print(f"  Target folder: {REQ_PACKAGES_DIR}")
    print("=" * 70)

    try:
        choice = input("Install missing packages into requirements/packages/? [Y/n]: ").strip().lower()
    except EOFError:
        choice = "n"

    if choice in ("", "y", "yes"):
        from install_requirements import install_all_requirements

        code = install_all_requirements()
        if code != 0:
            print(f"Installation failed (exit code {code}). Please run `pip install -r requirements.txt` manually.")
            sys.exit(code)
        _ensure_local_paths()
    else:
        print("Skipped installation. Install later with `python install_requirements.py` or `pip install -r requirements.txt`.")
        sys.exit(1)


if __name__ == "__main__":
    check_and_prompt_requirements()

    from planet_sim.server import app

    port = 5050
    url = f"http://127.0.0.1:{port}"
    print("=" * 70)
    print("  Hamdi's Planetary Simulator")
    print(f"  Main Dashboard : {url}")
    print(f"  3D Phase Space : {url}/phase_space_map")
    print("  Press CTRL+C to terminate the server.")
    print("=" * 70)

    try:
        webbrowser.open(url)
    except Exception:
        pass

    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
