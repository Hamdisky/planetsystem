import hashlib
import json
import os
import random
import re
import threading
import time
import zipfile
from collections import defaultdict
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

# Optional format extractors (used only if ".txt only" is unchecked)
try:
    from pypdf import PdfReader
except ImportError:
    try:
        from PyPDF2 import PdfReader
    except ImportError:
        PdfReader = None

try:
    import docx  # python-docx
except ImportError:
    docx = None

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None


SIMULATOR_ROOT = Path(__file__).resolve().parent
DEFAULT_SUBFOLDER_NAME = "prior_embeddings"

TXT_ONLY_EXTS = {".txt"}
ALL_SUPPORTED_EXTS = {".txt", ".md", ".json", ".csv", ".html", ".htm", ".mhtml", ".docx", ".epub", ".pdf"}

TRADITION_KEYWORDS = {
    "constitutional_law": [
        "constitution", "constitutional", "kelsen", "hart", "dworkin", "raz", "schmitt",
        "agamben", "roznai", "tully", "ackerman", "cooley", "story", "federalist", "sovereignty",
        "parliament", "judiciary", "precedent", "amendment", "emergency", "statute", "jurisprudence"
    ],
    "islamic_thought": [
        "islam", "islamic", "shari", "fiqh", "maqasid", "waqf", "zakat", "ummah", "khilafah",
        "mysticism", "sufi", "ghazali", "ibn", "quran", "qur'an", "revivalism", "destiny disrupted", "maslahah"
    ],
    "postcolonial_decolonial": [
        "postcolonial", "decolonial", "colonial", "imperial", "empire", "bangsamoro", "mindanao",
        "indigenous", "lumad", "edward said", "fanon", "subaltern", "plurinational", "autonomy",
        "mestizo", "revolusi", "moro", "decolonis", "periphery"
    ],
    "political_economy_inequality": [
        "piketty", "capital", "inequality", "marx", "marxist", "communism", "neoliberal",
        "acemoglu", "robinson", "turchin", "elite", "agrarian", "land", "commodity", "labor",
        "industrial", "welfare", "tax", "surplus", "class"
    ],
    "critical_surveillance_tech": [
        "surveillance", "zuboff", "algorithm", "artificial intelligence", "superintelligence",
        "bostrom", "technocracy", "fourth industrial", "automation", "media", "hegemony", "frankfurt",
        "alienation", "instrumental"
    ],
    "liberal_republican_statecraft": [
        "liberal", "locke", "rousseau", "mill", "hayek", "hobbes", "machiavelli", "rawls",
        "liberty", "republic", "democracy", "diplomacy", "greene", "dalio", "waltz", "mearsheimer",
        "rights", "contract"
    ],
    "science_cosmos_paradigms": [
        "sagan", "kuhn", "paradigm", "scientific", "cosmos", "space", "terraforming", "planet",
        "orbit", "physics", "evolution", "mind", "consciousness", "ecology", "anomaly"
    ],
}

# Interpretable structural axes in [-1.0, +1.0] (negative = left pole, positive = right pole)
STRUCTURAL_AXES_SPEC = {
    "commons_vs_enclosure": {
        "negative_label": "Commons / Trusteeship / Public Goods",
        "positive_label": "Private Property / Enclosure / Patents",
        "neg_terms": ["commons", "waqf", "zakat", "public good", "stewardship", "amanah", "collective", "redistribut"],
        "pos_terms": ["property rights", "patent", "private property", "enclosure", "capitalist", "market", "contract"],
    },
    "autonomy_vs_centralism": {
        "negative_label": "Asymmetric Autonomy / Plurinationalism / Devolution",
        "positive_label": "Centralized Sovereignty / Unitary Command",
        "neg_terms": ["autonomy", "devolution", "federalism", "plurinational", "self-determination", "subsidiarity", "local"],
        "pos_terms": ["sovereignty", "unitary", "centralized", "supreme", "state of exception", "command", "leviathan"],
    },
    "social_solidarity_vs_individualism": {
        "negative_label": "Solidarity / Ummah / Class & Ecological Embeddedness",
        "positive_label": "Individual Autonomy / Atomistic Rights",
        "neg_terms": ["solidarity", "ummah", "class", "worker", "community", "relational", "kinship", "inequality"],
        "pos_terms": ["individual", "autonomy", "liberty", "self-interest", "merit", "choice", "agency"],
    },
    "orthodoxy_vs_syncretism": {
        "negative_label": "Doctrinal Rigor / Canon / Orthodoxy",
        "positive_label": "Hybridity / Syncretism / Paradigm Shift",
        "neg_terms": ["orthodoxy", "canon", "fundamental", "pure", "dogma", "scripture", "precedent", "stare decisis"],
        "pos_terms": ["hybrid", "syncret", "paradigm", "translation", "creole", "evolution", "reform", "reinterpretation"],
    },
    "precaution_vs_acceleration": {
        "negative_label": "Ecological / Ethical Precaution & Limits",
        "positive_label": "Technological Acceleration & Frontier Expansion",
        "neg_terms": ["precaution", "limits", "ecology", "sustainability", "crisis", "harm", "restraint", "vulnerability"],
        "pos_terms": ["progress", "innovation", "expansion", "frontier", "automation", "efficiency", "terraforming"],
    },
    "institutional_order_vs_critical_rupture": {
        "negative_label": "Institutional Stability / Rule of Law / Order",
        "positive_label": "Critical Critique / Constituent Rupture / Emancipation",
        "neg_terms": ["rule of law", "stability", "order", "institution", "legality", "constitutionalism", "procedure"],
        "pos_terms": ["revolution", "hegemony", "coloniality", "emancipation", "critique", "rupture", "oppression", "constituent"],
    },
}


def format_duration(seconds: float | None) -> str:
    if seconds is None or seconds < 0 or not np.isfinite(seconds):
        return "calculating..."
    secs = int(round(seconds))
    if secs < 60:
        return f"{secs}s"
    mins, rem_secs = divmod(secs, 60)
    if mins < 60:
        return f"{mins}m {rem_secs:02d}s"
    hrs, rem_mins = divmod(mins, 60)
    return f"{hrs}h {rem_mins:02d}m"


class _FallbackTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        if data and not data.isspace():
            self.parts.append(data)

    def get_text(self) -> str:
        return " ".join(self.parts)


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def sanitize_slug(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.strip())
    return cleaned.strip("_") or "corpus_run"


def html_to_text(raw_html: str) -> str:
    if BeautifulSoup is not None:
        soup = BeautifulSoup(raw_html, "html.parser")
        for tag in soup(["script", "style"]):
            tag.decompose()
        return clean_text(soup.get_text(" "))
    parser = _FallbackTextExtractor()
    parser.feed(raw_html)
    return clean_text(parser.get_text())


def extract_text_from_file(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in {".txt", ".md", ".csv"}:
        return clean_text(path.read_text(encoding="utf-8", errors="ignore"))

    if ext == ".json":
        try:
            data = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
            return clean_text(json.dumps(data, ensure_ascii=False))
        except Exception:
            return clean_text(path.read_text(encoding="utf-8", errors="ignore"))

    if ext in {".html", ".htm", ".mhtml"}:
        return html_to_text(path.read_text(encoding="utf-8", errors="ignore"))

    if ext == ".docx":
        if docx is None:
            return ""
        doc = docx.Document(str(path))
        paragraphs = [p.text for p in doc.paragraphs if p.text]
        return clean_text("\n".join(paragraphs))

    if ext == ".epub":
        texts: list[str] = []
        try:
            with zipfile.ZipFile(path, "r") as zf:
                for name in zf.namelist():
                    if name.lower().endswith((".xhtml", ".html", ".htm")):
                        raw = zf.read(name).decode("utf-8", errors="ignore")
                        cleaned = html_to_text(raw)
                        if cleaned:
                            texts.append(cleaned)
        except Exception:
            return ""
        return clean_text("\n".join(texts))

    if ext == ".pdf":
        if PdfReader is None:
            return ""
        try:
            reader = PdfReader(str(path))
            pages = []
            for page in reader.pages:
                t = page.extract_text() or ""
                if t:
                    pages.append(t)
            return clean_text("\n".join(pages))
        except Exception:
            return ""

    return ""


def discover_corpus_files(
    root_dir: Path,
    txt_only: bool = True,
    skip_dirs: set[Path] | None = None,
    shuffle_seed: int = 42,
) -> list[Path]:
    allowed_exts = TXT_ONLY_EXTS if txt_only else ALL_SUPPORTED_EXTS
    root_resolved = root_dir.resolve()
    skip_resolved = {
        p.resolve()
        for p in (skip_dirs or set())
        if p.exists() and p.resolve() != root_resolved and root_resolved in p.resolve().parents
    }
    matched_files: list[Path] = []

    for dirpath, dirnames, filenames in os.walk(root_dir):
        current_dir = Path(dirpath).resolve()
        if any(current_dir == s or s in current_dir.parents for s in skip_resolved):
            dirnames[:] = []
            continue

        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for fname in filenames:
            p = Path(dirpath) / fname
            if p.suffix.lower() in allowed_exts:
                matched_files.append(p)

    # Deterministic shuffle so multi-folder corpora sample across directories rather than alphabetical blocks
    rng = random.Random(shuffle_seed)
    ordered = sorted(matched_files)
    rng.shuffle(ordered)
    return ordered


def infer_traditions(rel_path_str: str, chunk_text_str: str) -> list[str]:
    haystack = f"{rel_path_str.lower()} {chunk_text_str[:2000].lower()}"
    matched: list[tuple[int, str]] = []
    for tradition, keywords in TRADITION_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in haystack)
        if score >= 1:
            matched.append((score, tradition))
    matched.sort(reverse=True)
    if not matched:
        return ["general_intellectual"]
    return [t for _, t in matched[:3]]


def compute_structural_scores(rel_path_str: str, chunk_text_str: str) -> dict[str, float]:
    haystack = f"{rel_path_str.lower()} {chunk_text_str[:2500].lower()}"
    scores: dict[str, float] = {}
    for axis_name, spec in STRUCTURAL_AXES_SPEC.items():
        neg_hits = sum(1 for term in spec["neg_terms"] if term in haystack)
        pos_hits = sum(1 for term in spec["pos_terms"] if term in haystack)
        total = neg_hits + pos_hits
        if total == 0:
            scores[axis_name] = 0.0
        else:
            val = (pos_hits - neg_hits) / total
            scores[axis_name] = round(float(np.clip(val, -1.0, 1.0)), 4)
    return scores


def chunk_text(text: str, chunk_words: int = 750, overlap_words: int = 75) -> list[str]:
    words = text.split()
    if not words:
        return []
    if len(words) <= chunk_words:
        return [" ".join(words)]

    step = max(1, chunk_words - overlap_words)
    chunks: list[str] = []
    for start in range(0, len(words), step):
        piece = words[start : start + chunk_words]
        if len(piece) < 40 and chunks:
            chunks[-1] = f"{chunks[-1]} {' '.join(piece)}"
            break
        chunks.append(" ".join(piece))
        if start + chunk_words >= len(words):
            break
    return chunks


def balance_concepts_by_tradition(
    candidate_concepts: list[dict],
    max_total_chunks: int,
    seed: int = 42,
) -> list[dict]:
    """Select up to max_total_chunks balanced evenly across inferred traditions."""
    if len(candidate_concepts) <= max_total_chunks:
        return candidate_concepts

    rng = random.Random(seed)
    buckets: dict[str, list[dict]] = defaultdict(list)
    for item in candidate_concepts:
        primary_tradition = item["traditions"][0] if item.get("traditions") else "general_intellectual"
        buckets[primary_tradition].append(item)

    for items in buckets.values():
        rng.shuffle(items)

    traditions_order = sorted(buckets.keys())
    selected: list[dict] = []
    seen_ids: set[str] = set()
    cursors = {t: 0 for t in traditions_order}

    # Round-robin across traditions for broad ideological coverage
    while len(selected) < max_total_chunks:
        progressed = False
        for t in traditions_order:
            if len(selected) >= max_total_chunks:
                break
            idx = cursors[t]
            items = buckets[t]
            if idx < len(items):
                chosen = items[idx]
                cursors[t] += 1
                progressed = True
                if chosen["id"] not in seen_ids:
                    seen_ids.add(chosen["id"])
                    selected.append(chosen)
        if not progressed:
            break

    return selected


def _write_bundle(
    target_dir: Path,
    dense_vectors: np.ndarray,
    explained_variance: np.ndarray,
    concepts: list[dict],
    centroids: dict[str, list[float]],
    structural_centroids: dict[str, dict[str, float]],
    manifest: dict,
) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        target_dir / "prior_embeddings.npz",
        embeddings=dense_vectors,
        explained_variance_ratio=explained_variance,
    )
    with open(target_dir / "concepts.json", "w", encoding="utf-8") as f:
        json.dump(concepts, f, ensure_ascii=False, separators=(",", ":"))
    with open(target_dir / "tradition_centroids.json", "w", encoding="utf-8") as f:
        json.dump(centroids, f, ensure_ascii=False, indent=2)
    with open(target_dir / "structural_axes.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "axes_spec": STRUCTURAL_AXES_SPEC,
                "tradition_structural_profiles": structural_centroids,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
    with open(target_dir / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)


class PriorEmbeddingApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Prior Intellectual Embedding Builder (Balanced Ideological Substrate)")
        self.root.geometry("830x640")
        self.root.minsize(700, 510)

        default_out_dir = SIMULATOR_ROOT / DEFAULT_SUBFOLDER_NAME
        default_out_dir.mkdir(parents=True, exist_ok=True)

        self.folder_var = tk.StringVar(value="")
        self.out_var = tk.StringVar(value=str(default_out_dir))
        self.label_var = tk.StringVar(value="")
        self.chunk_size_var = tk.IntVar(value=750)
        self.max_chunks_var = tk.IntVar(value=21000)
        self.max_files_var = tk.IntVar(value=2500)
        self.dims_var = tk.IntVar(value=128)
        self.txt_only_var = tk.BooleanVar(value=True)
        self.balanced_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value=f"Ready (.txt only, balanced traditions). Target: {default_out_dir}")
        self.eta_var = tk.StringVar(value="Progress: 0.0%  |  Elapsed: 0s  |  Est. Remaining: --")
        self.progress_var = tk.DoubleVar(value=0.0)

        self._worker_thread: threading.Thread | None = None
        self._cancel_event = threading.Event()
        self._run_start_time: float | None = None
        self._smoothed_rate: float | None = None
        self._last_eta_update: float = 0.0
        self._build_ui()

    def _build_ui(self) -> None:
        pad = {"padx": 12, "pady": 6}

        # Input folder row
        frm_in = ttk.LabelFrame(self.root, text="Source Library Folder")
        frm_in.pack(fill="x", **pad)
        ttk.Entry(frm_in, textvariable=self.folder_var).pack(side="left", fill="x", expand=True, padx=(8, 6), pady=8)
        ttk.Button(frm_in, text="Browse...", command=self.choose_input_folder).pack(side="right", padx=(0, 8), pady=8)

        # Output simulator subfolder row
        frm_out = ttk.LabelFrame(self.root, text="Simulator Embeddings Subfolder (Created Automatically If Missing)")
        frm_out.pack(fill="x", **pad)
        ttk.Entry(frm_out, textvariable=self.out_var).pack(side="left", fill="x", expand=True, padx=(8, 6), pady=8)
        ttk.Button(frm_out, text="Reset to Default", command=self.reset_output_folder).pack(side="right", padx=(0, 6), pady=8)
        ttk.Button(frm_out, text="Choose...", command=self.choose_output_folder).pack(side="right", padx=(0, 4), pady=8)

        # Settings row
        frm_cfg = ttk.LabelFrame(self.root, text="Ideological Substrate & Vector Settings")
        frm_cfg.pack(fill="x", **pad)

        ttk.Label(frm_cfg, text="Run Tag:").grid(row=0, column=0, padx=(8, 4), pady=6, sticky="w")
        ttk.Entry(frm_cfg, textvariable=self.label_var, width=18).grid(
            row=0, column=1, padx=(0, 8), pady=6, sticky="we"
        )

        ttk.Label(frm_cfg, text="Chunk (w):").grid(row=0, column=2, padx=(4, 3), pady=6, sticky="w")
        ttk.Spinbox(frm_cfg, from_=200, to=2500, increment=50, width=6, textvariable=self.chunk_size_var).grid(
            row=0, column=3, padx=(0, 8), pady=6, sticky="w"
        )

        ttk.Label(frm_cfg, text="Max Files:").grid(row=0, column=4, padx=(4, 3), pady=6, sticky="w")
        ttk.Spinbox(frm_cfg, from_=100, to=100000, increment=250, width=7, textvariable=self.max_files_var).grid(
            row=0, column=5, padx=(0, 8), pady=6, sticky="w"
        )

        ttk.Label(frm_cfg, text="Max Chunks:").grid(row=0, column=6, padx=(4, 3), pady=6, sticky="w")
        ttk.Spinbox(frm_cfg, from_=1000, to=250000, increment=3000, width=7, textvariable=self.max_chunks_var).grid(
            row=0, column=7, padx=(0, 8), pady=6, sticky="w"
        )

        ttk.Label(frm_cfg, text="Dims:").grid(row=0, column=8, padx=(4, 3), pady=6, sticky="w")
        ttk.Spinbox(frm_cfg, from_=16, to=512, increment=16, width=6, textvariable=self.dims_var).grid(
            row=0, column=9, padx=(0, 8), pady=6, sticky="w"
        )

        ttk.Checkbutton(
            frm_cfg,
            text=".txt only",
            variable=self.txt_only_var,
        ).grid(row=1, column=0, padx=(8, 6), pady=(2, 8), sticky="w")

        ttk.Checkbutton(
            frm_cfg,
            text="Balanced per-tradition sampling",
            variable=self.balanced_var,
        ).grid(row=1, column=1, columnspan=3, padx=(4, 6), pady=(2, 8), sticky="w")

        self.btn_cancel = ttk.Button(frm_cfg, text="Cancel", command=self.request_cancel, state="disabled")
        self.btn_cancel.grid(row=1, column=4, columnspan=2, padx=(4, 6), pady=(2, 8), sticky="e")

        self.btn_run = ttk.Button(frm_cfg, text="Build Substrate", command=self.start_build)
        self.btn_run.grid(row=1, column=6, columnspan=4, padx=(4, 8), pady=(2, 8), sticky="e")
        frm_cfg.columnconfigure(1, weight=1)

        # Progress bar, status & ETA readout
        frm_prog = ttk.Frame(self.root)
        frm_prog.pack(fill="x", padx=12, pady=(4, 2))
        ttk.Label(frm_prog, textvariable=self.status_var).pack(anchor="w")
        self.progressbar = ttk.Progressbar(
            frm_prog, variable=self.progress_var, maximum=100.0, mode="determinate"
        )
        self.progressbar.pack(fill="x", pady=(4, 2))
        ttk.Label(frm_prog, textvariable=self.eta_var, font=("Consolas", 9)).pack(anchor="w")

        # Log output
        frm_log = ttk.LabelFrame(self.root, text="Ingestion & Substrate Log")
        frm_log.pack(fill="both", expand=True, padx=12, pady=(2, 12))
        self.log_box = scrolledtext.ScrolledText(frm_log, wrap="word", state="disabled", font=("Consolas", 9))
        self.log_box.pack(fill="both", expand=True, padx=6, pady=6)

    def log(self, msg: str) -> None:
        def _append():
            self.log_box.configure(state="normal")
            self.log_box.insert("end", msg + "\n")
            self.log_box.see("end")
            self.log_box.configure(state="disabled")

        self.root.after(0, _append)

    def set_status(self, text: str, pct: float | None = None, force_eta: bool = False) -> None:
        now = time.monotonic()
        clamped_pct: float | None = None
        eta_str: str | None = None

        if pct is not None:
            clamped_pct = max(0.0, min(100.0, float(pct)))
            if self._run_start_time is not None:
                elapsed = max(0.001, now - self._run_start_time)
                if clamped_pct >= 99.99:
                    eta_str = f"Progress: 100.0%  |  Elapsed: {format_duration(elapsed)}  |  Est. Remaining: 0s"
                elif clamped_pct > 0.0:
                    inst_rate = clamped_pct / elapsed
                    if self._smoothed_rate is None:
                        self._smoothed_rate = inst_rate
                    else:
                        self._smoothed_rate = 0.35 * inst_rate + 0.65 * self._smoothed_rate

                    if force_eta or (now - self._last_eta_update) >= 0.25:
                        self._last_eta_update = now
                        rem_pct = max(0.0, 100.0 - clamped_pct)
                        eta_secs = rem_pct / max(1e-6, self._smoothed_rate)
                        eta_str = (
                            f"Progress: {clamped_pct:5.1f}%  |  Elapsed: {format_duration(elapsed)}  |  "
                            f"Est. Remaining: ~{format_duration(eta_secs)}"
                        )
                elif force_eta:
                    eta_str = f"Progress: {clamped_pct:5.1f}%  |  Elapsed: {format_duration(elapsed)}  |  Est. Remaining: calculating..."

        def _update():
            self.status_var.set(text)
            if clamped_pct is not None:
                self.progress_var.set(clamped_pct)
            if eta_str is not None:
                self.eta_var.set(eta_str)

        self.root.after(0, _update)

    def request_cancel(self) -> None:
        if self._worker_thread and self._worker_thread.is_alive():
            self._cancel_event.set()
            self.btn_cancel.configure(state="disabled")
            self.log("[CANCEL] Stopping after current file...")

    def choose_input_folder(self) -> None:
        selected = filedialog.askdirectory(title="Select Library Folder")
        if selected:
            self.folder_var.set(selected)
            if not self.label_var.get().strip():
                self.label_var.set(sanitize_slug(Path(selected).name))

    def choose_output_folder(self) -> None:
        selected = filedialog.askdirectory(
            initialdir=str(SIMULATOR_ROOT),
            title="Select or Create Simulator Embeddings Subfolder",
        )
        if selected:
            self.out_var.set(selected)

    def reset_output_folder(self) -> None:
        default_out = SIMULATOR_ROOT / DEFAULT_SUBFOLDER_NAME
        default_out.mkdir(parents=True, exist_ok=True)
        self.out_var.set(str(default_out))
        self.set_status(f"Reset output subfolder to: {default_out}")

    def start_build(self) -> None:
        if self._worker_thread and self._worker_thread.is_alive():
            return

        src_dir = Path(self.folder_var.get().strip())
        out_dir = Path(self.out_var.get().strip() or str(SIMULATOR_ROOT / DEFAULT_SUBFOLDER_NAME))

        if not src_dir.exists() or not src_dir.is_dir():
            messagebox.showerror("Invalid Folder", "Please select a valid source library folder first.")
            return

        out_dir.mkdir(parents=True, exist_ok=True)
        raw_label = self.label_var.get().strip() or sanitize_slug(src_dir.name)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        run_tag = f"{sanitize_slug(raw_label)}_{timestamp}"

        self._cancel_event.clear()
        self._run_start_time = time.monotonic()
        self._smoothed_rate = None
        self._last_eta_update = 0.0

        self.btn_run.configure(state="disabled")
        self.btn_cancel.configure(state="normal")
        self.set_status("Discovering files...", 0.0, force_eta=True)
        self.log("--- Starting prior ideological substrate build ---")
        self.log(f"Source library: {src_dir}")
        self.log(f"Simulator subfolder: {out_dir}")
        self.log(f"Run archive tag: {run_tag}")

        self._worker_thread = threading.Thread(
            target=self._run_pipeline,
            args=(
                src_dir,
                out_dir,
                run_tag,
                int(self.chunk_size_var.get()),
                int(self.max_files_var.get()),
                int(self.max_chunks_var.get()),
                int(self.dims_var.get()),
                bool(self.txt_only_var.get()),
                bool(self.balanced_var.get()),
            ),
            daemon=True,
        )
        self._worker_thread.start()

    def _run_pipeline(
        self,
        src_dir: Path,
        out_dir: Path,
        run_tag: str,
        chunk_words: int,
        max_files: int,
        max_chunks: int,
        target_dims: int,
        txt_only: bool,
        balanced_sampling: bool,
    ) -> None:
        try:
            skip_paths = {SIMULATOR_ROOT, out_dir}
            discovered = discover_corpus_files(src_dir, txt_only=txt_only, skip_dirs=skip_paths)
            total_discovered = len(discovered)
            if total_discovered == 0:
                self.log("No matching files found.")
                self.set_status("No matching files found.", 0.0, force_eta=True)
                return

            files = discovered[: max(1, max_files)]
            num_to_read = len(files)
            file_sizes = [max(1, p.stat().st_size if p.exists() else 1) for p in files]
            total_bytes = sum(file_sizes)
            processed_bytes = 0

            # In balanced mode, collect up to ~3x max_chunks across ALL sampled files using an evenly-spaced per-file cap
            candidate_pool_cap = max_chunks * (3 if balanced_sampling else 1)
            per_file_cap = max(25, (candidate_pool_cap // max(1, num_to_read)) + 8)
            self.log(
                f"Discovered {total_discovered} files; sampling up to {num_to_read} files "
                f"(pool cap: {candidate_pool_cap}, per-file cap: {per_file_cap}, final cap: {max_chunks}, balanced={balanced_sampling})."
            )

            candidates: list[dict] = []
            files_contributed = 0
            hit_pool_cap = False

            for idx, (fpath, fsize) in enumerate(zip(files, file_sizes), start=1):
                if self._cancel_event.is_set():
                    self.log("[CANCELLED] Extraction stopped by user.")
                    self.set_status("Cancelled.", 0.0, force_eta=True)
                    return

                rel_path = str(fpath.relative_to(src_dir))
                processed_bytes += fsize
                byte_frac = processed_bytes / max(1, total_bytes)
                count_frac = idx / max(1, num_to_read)
                pct_extract = (0.70 * byte_frac + 0.30 * count_frac) * 70.0
                self.set_status(f"Reading [{idx}/{num_to_read}]: {fpath.name}", pct_extract)

                raw_text = extract_text_from_file(fpath)
                if not raw_text:
                    continue

                chunks = chunk_text(raw_text, chunk_words=chunk_words, overlap_words=min(75, chunk_words // 10))
                if not chunks:
                    continue
                files_contributed += 1
                if len(chunks) > per_file_cap:
                    # Evenly spaced across the entire book (start -> middle -> end)
                    step = (len(chunks) - 1) / max(1, per_file_cap - 1)
                    sampled_indices = sorted({int(round(i * step)) for i in range(per_file_cap)})
                    chosen_chunks = [(ci, chunks[ci]) for ci in sampled_indices]
                else:
                    chosen_chunks = list(enumerate(chunks))

                for c_idx, ch in chosen_chunks:
                    if len(candidates) >= candidate_pool_cap:
                        hit_pool_cap = True
                        break
                    traditions = infer_traditions(rel_path, ch)
                    struct_scores = compute_structural_scores(rel_path, ch)
                    cid = hashlib.sha1(f"{run_tag}::{rel_path}::{c_idx}".encode("utf-8")).hexdigest()[:12]
                    candidates.append(
                        {
                            "id": cid,
                            "run_tag": run_tag,
                            "source_file": rel_path,
                            "chunk_index": c_idx,
                            "traditions": traditions,
                            "structural_scores": struct_scores,
                            "word_count": len(ch.split()),
                            "excerpt": ch[:420],
                            "_text": ch,
                        }
                    )

                if hit_pool_cap:
                    self.log(f"Reached candidate pool cap ({candidate_pool_cap}) after {files_contributed}/{num_to_read} readable files; proceeding to selection.")
                    break

                if idx % 50 == 0 or idx == num_to_read:
                    self.log(f"Processed {idx}/{num_to_read} sampled files ({len(candidates)} candidate chunks, {files_contributed} books contributed).")

            if not candidates:
                self.log("No text could be extracted.")
                self.set_status("Extraction yielded 0 chunks.", 0.0, force_eta=True)
                return

            self.set_status("Balancing ideological traditions...", 74.0, force_eta=True)
            if balanced_sampling:
                selected = balance_concepts_by_tradition(candidates, max_total_chunks=max_chunks, seed=42)
            else:
                selected = candidates[:max_chunks]

            corpus_texts = [item.pop("_text") for item in selected]
            concepts = selected
            self.log(f"Selected {len(concepts)} concept chunks for semantic vectorization.")

            self.set_status("Vectorizing TF-IDF + SVD semantic space...", 80.0, force_eta=True)
            vectorizer = TfidfVectorizer(
                max_features=20000,
                stop_words="english",
                ngram_range=(1, 2),
                sublinear_tf=True,
            )
            tfidf_matrix = vectorizer.fit_transform(corpus_texts)

            max_possible_dims = min(target_dims, tfidf_matrix.shape[0] - 1, tfidf_matrix.shape[1] - 1)
            n_components = max(2, max_possible_dims)
            self.set_status(f"Reducing to {n_components} SVD dimensions...", 88.0, force_eta=True)

            svd = TruncatedSVD(n_components=n_components, random_state=42)
            dense_vectors = svd.fit_transform(tfidf_matrix)
            dense_vectors = normalize(dense_vectors, norm="l2", axis=1).astype(np.float32)
            explained_var = svd.explained_variance_ratio_.astype(np.float32)

            self.set_status("Computing tradition centroids & structural profiles...", 93.0, force_eta=True)
            tradition_buckets: dict[str, list[int]] = defaultdict(list)
            for i, c in enumerate(concepts):
                for t in c["traditions"]:
                    tradition_buckets[t].append(i)

            centroids: dict[str, list[float]] = {}
            structural_centroids: dict[str, dict[str, float]] = {}
            for t, idxs in tradition_buckets.items():
                vec = dense_vectors[idxs].mean(axis=0)
                norm = np.linalg.norm(vec)
                if norm > 0:
                    vec = vec / norm
                centroids[t] = vec.astype(np.float32).tolist()

                axis_means: dict[str, float] = {}
                for axis_name in STRUCTURAL_AXES_SPEC:
                    vals = [concepts[i]["structural_scores"].get(axis_name, 0.0) for i in idxs]
                    axis_means[axis_name] = round(float(np.mean(vals)) if vals else 0.0, 4)
                structural_centroids[t] = axis_means

            self.set_status("Writing simulator embedding files...", 97.0, force_eta=True)
            out_dir.mkdir(parents=True, exist_ok=True)
            run_archive_dir = out_dir / "runs" / run_tag

            manifest = {
                "active_run_tag": run_tag,
                "source_dir": str(src_dir),
                "simulator_root": str(SIMULATOR_ROOT),
                "created_at": datetime.now().isoformat(),
                "txt_only": txt_only,
                "balanced_sampling": balanced_sampling,
                "num_files_discovered": total_discovered,
                "num_files_sampled": num_to_read,
                "num_concepts": len(concepts),
                "max_chunks_cap": max_chunks,
                "dimensions": n_components,
                "chunk_words": chunk_words,
                "structural_axes": list(STRUCTURAL_AXES_SPEC.keys()),
                "tradition_counts": {k: len(v) for k, v in tradition_buckets.items()},
                "archive_path": str(run_archive_dir),
            }

            _write_bundle(
                out_dir, dense_vectors, explained_var, concepts, centroids, structural_centroids, manifest
            )
            _write_bundle(
                run_archive_dir, dense_vectors, explained_var, concepts, centroids, structural_centroids, manifest
            )

            index_path = out_dir / "runs_index.json"
            runs_history: list[dict] = []
            if index_path.exists():
                try:
                    existing = json.loads(index_path.read_text(encoding="utf-8"))
                    if isinstance(existing, list):
                        runs_history = existing
                except Exception:
                    runs_history = []
            runs_history.append(manifest)
            with open(index_path, "w", encoding="utf-8") as f:
                json.dump(runs_history, f, ensure_ascii=False, indent=2)

            total_elapsed = time.monotonic() - (self._run_start_time or time.monotonic())
            self.set_status(
                f"Done in {format_duration(total_elapsed)}. Saved {len(concepts)} vectors ({n_components} dims) to {out_dir.name}/",
                100.0,
                force_eta=True,
            )
            self.log(f"Completed in {format_duration(total_elapsed)}.")
            self.log(f"Active bundle updated -> {out_dir}")
            self.log(f"Archived run copy -> {run_archive_dir}")
            self.log(f"Traditions mapped: {', '.join(f'{k} ({len(v)})' for k, v in tradition_buckets.items())}")

            def _done_dialog():
                messagebox.showinfo(
                    "Ideological Substrate Ready",
                    f"Built {len(concepts)} balanced concept vectors ({n_components} dims) in {format_duration(total_elapsed)}.\n\nSaved to:\n{out_dir}",
                )

            self.root.after(0, _done_dialog)

        except Exception as exc:
            self.log(f"[ERROR] {exc}")
            self.set_status("Error during substrate build.", 0.0, force_eta=True)
            self.root.after(0, lambda e=exc: messagebox.showerror("Build Error", str(e)))
        finally:
            self.root.after(0, self._reset_buttons)

    def _reset_buttons(self) -> None:
        self.btn_run.configure(state="normal")
        self.btn_cancel.configure(state="disabled")


if __name__ == "__main__":
    app_root = tk.Tk()
    PriorEmbeddingApp(app_root)
    app_root.mainloop()