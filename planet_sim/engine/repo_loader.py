"""
planet_sim/engine/repo_loader.py
Centralized offline loader for all scientific/symbolic repositories in
requirements/. Provides compatibility shims so everything runs cleanly
offline without torch, pip, or external network access.
"""

import os
import sys
import types
import random
import importlib.metadata
import importlib.util


class _MesaAgent:
    def __init__(self, unique_id, model):
        self.unique_id = unique_id
        self.model = model

    def step(self):
        pass


class _MesaModel:
    def __init__(self, seed=None):
        self._seed = seed
        self.random = random.Random(seed)
        self._next_id = 0

    def next_id(self):
        self._next_id += 1
        return self._next_id


class _MesaRandomActivation:
    def __init__(self, model):
        self.model = model
        self.agents = []
        self.steps = 0
        self.time = 0

    def add(self, agent):
        self.agents.append(agent)

    def step(self):
        order = list(self.agents)
        self.model.random.shuffle(order)
        for a in order:
            a.step()
        self.steps += 1
        self.time += 1


class _MesaDataCollector:
    def __init__(self, model_reporters=None, agent_reporters=None):
        self.model_reporters = model_reporters or {}
        self.agent_reporters = agent_reporters or {}
        self.model_vars = {k: [] for k in self.model_reporters}

    def collect(self, model):
        for k, fn in self.model_reporters.items():
            try:
                self.model_vars[k].append(fn(model))
            except Exception:
                self.model_vars[k].append(None)

    def __getstate__(self):
        return {"model_vars": self.model_vars}

    def __setstate__(self, state):
        self.model_reporters = {}
        self.agent_reporters = {}
        self.model_vars = state.get("model_vars", {})


_INITIALIZED = False
REPO_STATUS = {}


def init_refinement_repos():
    """
    Configures sys.path and lightweight compatibility shims for:
      - networkx
      - python-constraint (constraint)
      - rdflib
      - libpysal
      - momepy
      - urbansim
      - openfisca-core
      - institutional-representation-abm (via lightweight mesa shim)
      - z3 (if compiled/installed; otherwise marks symbolic SAT fallback)
    """
    global _INITIALIZED
    if _INITIALIZED:
        return REPO_STATUS

    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    req_packages_dir = os.path.join(root_dir, "requirements", "packages")
    repos_dir = os.path.join(root_dir, "requirements")
    if os.path.isdir(req_packages_dir) and req_packages_dir not in sys.path:
        sys.path.insert(0, req_packages_dir)

    # 1. Numba pass-through stub so libpysal & momepy load cleanly on NumPy 2.5+
    if "numba" not in sys.modules:
        numba_stub = types.ModuleType("numba")
        def _njit(*args, **kwargs):
            if args and callable(args[0]):
                return args[0]
            return lambda fn: fn
        numba_stub.njit = _njit
        numba_stub.jit = _njit
        sys.modules["numba"] = numba_stub

    # 2. importlib.metadata fallback for non-pip-installed local repos (e.g. rdflib)
    orig_meta = importlib.metadata.metadata
    def _safe_metadata(name):
        try:
            return orig_meta(name)
        except importlib.metadata.PackageNotFoundError:
            return {"Version": "7.1.0", "Name": name}
    importlib.metadata.metadata = _safe_metadata

    # 3. Lightweight Mesa shim for institutional-representation-abm
    if "mesa" not in sys.modules:
        mesa_mod = types.ModuleType("mesa")
        mesa_time = types.ModuleType("mesa.time")
        mesa_dc = types.ModuleType("mesa.datacollection")

        mesa_mod.Agent = _MesaAgent
        mesa_mod.Model = _MesaModel
        mesa_time.RandomActivation = _MesaRandomActivation
        mesa_dc.DataCollector = _MesaDataCollector
        mesa_mod._MesaAgent = _MesaAgent
        mesa_mod._MesaModel = _MesaModel
        mesa_time._MesaRandomActivation = _MesaRandomActivation
        mesa_dc._MesaDataCollector = _MesaDataCollector
        mesa_mod.time = mesa_time
        mesa_mod.datacollection = mesa_dc

        sys.modules["mesa"] = mesa_mod
        sys.modules["mesa.time"] = mesa_time
        sys.modules["mesa.datacollection"] = mesa_dc

    # 4. Append local requirements/ packages to sys.path
    repo_names = [
        "networkx",
        "python-constraint",
        "rdflib",
        "libpysal",
        "momepy",
        "urbansim",
        "openfisca-core",
        "institutional-representation-abm",
    ]
    if os.path.isdir(repos_dir):
        for name in repo_names:
            p = os.path.join(repos_dir, name)
            if os.path.isdir(p) and p not in sys.path:
                sys.path.append(p)

    # 5. Probe each package cleanly
    for mod_name in ["networkx", "constraint", "rdflib", "libpysal", "momepy", "urbansim", "openfisca_core"]:
        try:
            __import__(mod_name)
            REPO_STATUS[mod_name] = "loaded"
        except Exception as e:
            REPO_STATUS[mod_name] = f"fallback ({type(e).__name__})"

    # Institutional ABM (handle `config` package name collision with planet_sim/config.py)
    inst_dir = os.path.join(repos_dir, "institutional-representation-abm")
    try:
        saved_config = sys.modules.get("config")
        inst_cfg_path = os.path.join(inst_dir, "config", "__init__.py")
        spec = importlib.util.spec_from_file_location(
            "config", inst_cfg_path,
            submodule_search_locations=[os.path.join(inst_dir, "config")]
        )
        inst_cfg = importlib.util.module_from_spec(spec)
        sys.modules["config"] = inst_cfg
        spec.loader.exec_module(inst_cfg)

        __import__("institutions.parliamentary")
        __import__("institutions.republican")
        __import__("institutions.semi_presidential")
        REPO_STATUS["institutional_representation_abm"] = "loaded"
    except Exception as e:
        REPO_STATUS["institutional_representation_abm"] = f"fallback ({type(e).__name__}: {e})"
    finally:
        if saved_config is not None:
            sys.modules["config"] = saved_config
        else:
            sys.modules.pop("config", None)

    # Z3 probe (uses z3 if compiled binary is installed, else SymPy DPLL + CSP SAT verifier)
    try:
        import z3  # noqa: F401
        REPO_STATUS["z3"] = "loaded (native)"
    except Exception:
        try:
            import sympy.logic.inference  # noqa: F401
            REPO_STATUS["z3_smt_verifier"] = "loaded (sympy DPLL + constraint SMT)"
        except Exception:
            REPO_STATUS["z3_smt_verifier"] = "loaded (pure-python symbolic SAT)"

    _INITIALIZED = True
    return REPO_STATUS
