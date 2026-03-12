#!/usr/bin/env python3
"""Interpret PDF pages with images using Ollama Cloud VLLM models.

Reads a list of vision-required PDFs, renders key pages to images,
sends them to Ollama Cloud API (OpenAI-compatible) for multimodal
interpretation, and produces structured JSON output compatible with
prepare_visual_interpretation_manifest.py.

Supported models (via Ollama Cloud):
  - qwen3-vl:235b-cloud     (best for figures/maps)
  - qwen3.5:397b-cloud      (best for long documents)
  - kimi-k2.5:cloud          (best for agentic/contract analysis)

Requires:
  - pip install requests Pillow pymupdf
  - .env with OLLAMA_BASE_URL, OLLAMA_API_KEY, OLLAMA_MODEL
"""
from __future__ import annotations

import argparse
import base64
import csv
import json
import os
import re
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

try:
    from PIL import Image
except ImportError:
    Image = None

import requests

# Ensure print output is flushed immediately (critical for nohup/background runs)
sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------

DEFAULT_BASE_URL = "https://ollama.com/v1"
DEFAULT_MODEL = "qwen3-vl:235b-cloud"
DEFAULT_DPI = 200  # Balance quality vs token cost
MAX_IMAGE_DIMENSION = 2048  # Resize if larger
DEFAULT_MAX_TOKENS = 4096
DEFAULT_TEMPERATURE = 0.1

# Page selection keywords (title patterns that indicate key pages)
PAGE_SELECTION_KEYWORDS = [
    r"(?:figura|figure)\s*\d",
    r"(?:tabla|table)\s*\d",
    r"(?:mapa|map)\s+",
    r"(?:seccion|sección|section)\s+",
    r"(?:perfil|profile)\s+",
    r"(?:lamina|lámina)\s+",
    r"(?:grafica|gráfica|graph)\s+",
    r"(?:columna\s+estratigr)",
    r"(?:interpretacion|interpretación)",
    r"(?:resultado|result)",
    r"(?:conclusion|conclusión)",
    r"(?:resumen|abstract|summary)",
]

CONTRACT_SYSTEM_PROMPT = """You are a contract analysis expert for the Agencia Nacional de Hidrocarburos (ANH) of Colombia.
Analyze the provided contract document page image and extract structured information.

For each page, provide:
1. The document type (minuta, otrosi, resolucion, cesion, acta, informe)
2. Parties involved (operator, contractor, authority)
3. Contract object and obligations
4. Contractual area (coordinates, block code, size)
5. Key dates (signature, start, end, extensions)
6. Modifications (addenda, assignments, extensions, suspensions)
7. Financial values with currency
8. Contract status

Respond in valid JSON following this exact schema:
{
  "page": <page_number>,
  "document_type": "<minuta|otrosi|resolucion|cesion|acta|informe|poliza|otro>",
  "parties": [{"role": "<operador|contratista|autoridad>", "name": "<name>"}],
  "contract_object": "<description of the object if present>",
  "obligations": ["<obligation 1>", "<obligation 2>"],
  "area": {"name": "<name>", "block_code": "<code>", "size_km2": <number or null>, "coordinates": "<if present>"},
  "dates": {"signature": "<date>", "start": "<date>", "end": "<date>"},
  "modifications": [{"type": "<otrosi|cesion|prorroga|suspension>", "description": "<desc>"}],
  "values": [{"concept": "<concept>", "amount": "<amount>", "currency": "<COP|USD>"}],
  "status": "<vigente|terminado|suspendido|liquidado|desconocido>",
  "extracted_facts": ["<fact 1>", "<fact 2>"],
  "confidence": <float 0.0-1.0>
}

Important:
- Always respond in Spanish
- Extract ALL monetary values with their currency
- Reference entities by their formal names
- If you cannot read part of the image, set confidence lower accordingly"""

CONTRACT_PAGE_KEYWORDS = [
    r"(?:clausula|cláusula)\s*\d",
    r"(?:obligacion|obligación)",
    r"(?:objeto)\s+(?:del|contractual)",
    r"(?:area|área)\s+(?:del|contractual)",
    r"(?:coordenadas|coordenada)",
    r"(?:vigencia|duración|duracion)",
    r"(?:valor|precio|monto)",
    r"(?:otrosi|otrosí)\s*\d*",
    r"(?:cesion|cesión)",
    r"(?:prorroga|prórroga)",
    r"(?:liquidacion|liquidación)",
    r"(?:firma|suscripcion|suscripción)",
    r"(?:poliza|póliza)",
    r"(?:resolucion|resolución)\s*\d",
]

SYSTEM_PROMPT = """You are a geoscience document analyst specializing in oil & gas exploration for ANH Colombia.
Analyze the provided document page image and extract structured information.

For each page, provide:
1. A concise technical summary of what the page shows
2. All extracted factual information (geological formations, coordinates, measurements)
3. Numeric values with units (depths, thicknesses, densities, velocities, etc.)
4. Geoscience entities (formation names, basin names, well names, structural features)
5. A confidence score (0.0-1.0) based on image clarity and content certainty

Respond in valid JSON following this exact schema:
{
  "page": <page_number>,
  "figure_id": "<figure/table ID if visible, else empty string>",
  "summary": "<technical summary in Spanish>",
  "extracted_facts": ["<fact 1>", "<fact 2>", ...],
  "numeric_values": [{"name": "<parameter>", "value": <number>, "unit": "<unit>"}],
  "geoscience_entities": ["<entity 1>", "<entity 2>", ...],
  "confidence": <float 0.0-1.0>
}

Important:
- Always respond in Spanish for summaries and facts
- Include units for ALL numeric values
- Reference geological formations by their formal names
- If the page is mostly text without figures, still extract key technical content
- If you cannot read part of the image clearly, set confidence lower accordingly"""


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Interpret PDF pages with Ollama Cloud VLLM models."
    )
    p.add_argument(
        "--input-list",
        required=True,
        help="Text file with one PDF path per line, or CSV with source_path column.",
    )
    p.add_argument(
        "--output-dir",
        default="/home/user/ingesta/analysis_vllm",
        help="Output directory for JSON interpretation files.",
    )
    p.add_argument(
        "--env-file",
        default="/home/user/ingesta/.env",
        help="Path to .env file with Ollama credentials.",
    )
    p.add_argument(
        "--base-url",
        default="",
        help="Override OLLAMA_BASE_URL.",
    )
    p.add_argument(
        "--api-key",
        default="",
        help="Override OLLAMA_API_KEY.",
    )
    p.add_argument(
        "--model",
        default="",
        help="Override OLLAMA_MODEL (e.g., qwen3-vl:235b-cloud, qwen3.5:397b-cloud, kimi-k2.5:cloud).",
    )
    p.add_argument(
        "--dpi",
        type=int,
        default=DEFAULT_DPI,
        help=f"DPI for PDF-to-image rendering (default: {DEFAULT_DPI}).",
    )
    p.add_argument(
        "--max-pages-per-doc",
        type=int,
        default=30,
        help="Max pages to process per document (0=all candidate pages).",
    )
    p.add_argument(
        "--max-tokens",
        type=int,
        default=DEFAULT_MAX_TOKENS,
        help="Max output tokens per VLLM request.",
    )
    p.add_argument(
        "--temperature",
        type=float,
        default=DEFAULT_TEMPERATURE,
        help="Temperature for VLLM generation.",
    )
    p.add_argument(
        "--contract-id",
        default="",
        help="Contract ID to embed in output JSON.",
    )
    p.add_argument(
        "--domain",
        default="",
        help="Domain to embed in output JSON.",
    )
    p.add_argument(
        "--contract-name",
        default="",
        help="Contract name to embed in output JSON.",
    )
    p.add_argument(
        "--select-pages",
        default="auto",
        choices=["auto", "all", "first_last", "sampled"],
        help="Page selection strategy: auto (keyword heuristic), all, first_last, sampled.",
    )
    p.add_argument(
        "--sample-every-n",
        type=int,
        default=10,
        help="For sampled strategy, process every Nth page.",
    )
    p.add_argument(
        "--max-docs",
        type=int,
        default=0,
        help="Max documents to process (0=all).",
    )
    p.add_argument(
        "--retry-count",
        type=int,
        default=2,
        help="Number of retries on API failure.",
    )
    p.add_argument(
        "--retry-delay",
        type=float,
        default=5.0,
        help="Delay between retries in seconds.",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="List pages to process without calling API.",
    )
    p.add_argument(
        "--verbose",
        action="store_true",
        help="Print detailed progress.",
    )
    p.add_argument(
        "--contract-mode",
        action="store_true",
        help="Use contract-specific prompts and page selection for ADM/ documents.",
    )
    p.add_argument(
        "--resume",
        action="store_true",
        help="Skip PDFs that already have output JSON in output-dir (resume interrupted run).",
    )
    return p.parse_args()


def load_env(env_path: str) -> Dict[str, str]:
    """Parse simple KEY=VALUE .env file."""
    env: Dict[str, str] = {}
    p = Path(env_path)
    if not p.exists():
        return env
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        env[key.strip()] = value.strip()
    return env


def load_input_list(path: str) -> List[str]:
    """Load PDF paths from a text file or CSV.

    Supports:
      - Plain text: one PDF path per line
      - CSV with 'original_pdf_path' column (from find_key_pdfs.py)
      - CSV with 'source_path' column (legacy)
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Input list not found: {path}")

    text = p.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines:
        return []

    header = lines[0]

    # Detect CSV by checking for known column names
    if "original_pdf_path" in header or "source_path" in header:
        paths = []
        for row in csv.DictReader(lines):
            # Prefer original_pdf_path (points to real PDF in RepositorioGG)
            sp = (row.get("original_pdf_path") or row.get("source_path", "")).strip()
            if sp:
                paths.append(sp)
        return paths

    # Plain text: one path per line
    return [
        line.strip() for line in lines
        if line.strip() and not line.strip().startswith("#")
    ]


def infer_contract_id(pdf_path: str) -> str:
    """Extract contract_id from path like ORGANIZADO_060_2005_CT_ANH_..."""
    m = re.search(r"(\d{2,7})_(\d{4})", Path(pdf_path).parts[-1] if "/" not in pdf_path else pdf_path)
    if not m:
        # Try parent directory
        for part in reversed(Path(pdf_path).parts):
            m2 = re.search(r"ORGANIZADO_(\d{2,7}_\d{4})", part, re.IGNORECASE)
            if m2:
                return m2.group(1)
            m3 = re.search(r"(\d{2,7})_(\d{4})", part)
            if m3:
                return f"{m3.group(1)}_{m3.group(2)}"
    if m:
        return f"{m.group(1)}_{m.group(2)}"
    return "UNKNOWN"


def render_pdf_page(pdf_path: str, page_num: int, dpi: int) -> Optional[str]:
    """Render a PDF page to base64-encoded PNG image."""
    if fitz is None:
        raise ImportError("PyMuPDF (fitz) is required: pip install pymupdf")

    doc = fitz.open(pdf_path)
    if page_num >= len(doc):
        doc.close()
        return None

    page = doc[page_num]
    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat)

    img_bytes = pix.tobytes("png")
    doc.close()

    # Resize if too large
    if Image is not None:
        img = Image.open(BytesIO(img_bytes))
        w, h = img.size
        if max(w, h) > MAX_IMAGE_DIMENSION:
            ratio = MAX_IMAGE_DIMENSION / max(w, h)
            new_w = int(w * ratio)
            new_h = int(h * ratio)
            img = img.resize((new_w, new_h), Image.LANCZOS)
            buf = BytesIO()
            img.save(buf, format="PNG", optimize=True)
            img_bytes = buf.getvalue()

    return base64.b64encode(img_bytes).decode("ascii")


def get_page_text(pdf_path: str, page_num: int) -> str:
    """Extract raw text from a page for keyword analysis."""
    if fitz is None:
        return ""
    doc = fitz.open(pdf_path)
    if page_num >= len(doc):
        doc.close()
        return ""
    text = doc[page_num].get_text()
    doc.close()
    return text


def select_candidate_pages(
    pdf_path: str,
    strategy: str,
    max_pages: int,
    sample_every_n: int,
) -> List[int]:
    """Select which pages to send to the VLLM for interpretation."""
    if fitz is None:
        raise ImportError("PyMuPDF (fitz) is required: pip install pymupdf")

    doc = fitz.open(pdf_path)
    total_pages = len(doc)

    if total_pages == 0:
        doc.close()
        return []

    candidates: List[int] = []

    if strategy == "all":
        candidates = list(range(total_pages))

    elif strategy == "first_last":
        candidates = [0]
        if total_pages > 1:
            candidates.append(total_pages - 1)
        # Add middle page
        if total_pages > 2:
            candidates.append(total_pages // 2)

    elif strategy == "sampled":
        candidates = list(range(0, total_pages, sample_every_n))
        # Always include last page
        if (total_pages - 1) not in candidates:
            candidates.append(total_pages - 1)

    elif strategy == "auto":
        # Heuristic: select pages with figures, tables, maps
        scored_pages: List[Tuple[int, int]] = []
        for i in range(total_pages):
            text = doc[i].get_text().lower()
            page_score = 0
            for pattern in PAGE_SELECTION_KEYWORDS:
                if re.search(pattern, text, re.IGNORECASE):
                    page_score += 1

            # Also check for images on the page
            image_list = doc[i].get_images(full=True)
            if image_list:
                page_score += 2

            # Low text density = likely scanned image
            if len(text.strip()) < 200 and image_list:
                page_score += 3

            scored_pages.append((i, page_score))

        # Always include first and last
        always_include = {0, total_pages - 1}

        # Sort by score descending, pick top candidates
        scored_pages.sort(key=lambda x: x[1], reverse=True)
        for page_num, score in scored_pages:
            if score > 0:
                always_include.add(page_num)

        candidates = sorted(always_include)

        # If we got too few candidates (e.g., no keywords found), sample
        if len(candidates) < 3 and total_pages > 5:
            for i in range(0, total_pages, max(total_pages // 10, 1)):
                candidates.append(i)
            candidates = sorted(set(candidates))

    doc.close()

    # Apply max pages limit
    if max_pages > 0 and len(candidates) > max_pages:
        candidates = candidates[:max_pages]

    return candidates


def select_contract_candidate_pages(
    pdf_path: str,
    max_pages: int,
) -> List[int]:
    """Select pages relevant for contractual documents (clauses, signatures, tables)."""
    if fitz is None:
        raise ImportError("PyMuPDF (fitz) is required: pip install pymupdf")

    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    if total_pages == 0:
        doc.close()
        return []

    scored_pages: List[Tuple[int, int]] = []
    for i in range(total_pages):
        text = doc[i].get_text().lower()
        page_score = 0
        for pattern in CONTRACT_PAGE_KEYWORDS:
            if re.search(pattern, text, re.IGNORECASE):
                page_score += 1
        # Tables with values
        if re.search(r"\$\s*[\d,\.]+", text):
            page_score += 2
        # Signature pages
        if re.search(r"firma|suscri|notari", text):
            page_score += 1
        scored_pages.append((i, page_score))

    doc.close()

    # Always include first and last page
    always_include = {0, total_pages - 1}
    scored_pages.sort(key=lambda x: x[1], reverse=True)
    for page_num, score in scored_pages:
        if score > 0:
            always_include.add(page_num)

    candidates = sorted(always_include)
    if max_pages > 0 and len(candidates) > max_pages:
        candidates = candidates[:max_pages]
    return candidates


def call_ollama_vision(
    base_url: str,
    api_key: str,
    model: str,
    image_b64: str,
    page_num: int,
    pdf_name: str,
    max_tokens: int,
    temperature: float,
    retry_count: int,
    retry_delay: float,
    contract_mode: bool = False,
) -> Dict[str, Any]:
    """Call Ollama Cloud API (OpenAI-compatible) with an image."""
    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    if contract_mode:
        system_prompt = CONTRACT_SYSTEM_PROMPT
        user_prompt = (
            f"Analiza esta página ({page_num + 1}) del documento contractual '{pdf_name}'. "
            f"Extrae información contractual: partes, objeto, obligaciones, área, fechas, valores. "
            f"Responde en JSON válido con el schema indicado."
        )
    else:
        system_prompt = SYSTEM_PROMPT
        user_prompt = (
            f"Analiza esta página ({page_num + 1}) del documento PDF '{pdf_name}'. "
            f"Extrae toda la información técnica geociéntifica relevante. "
            f"Responde en JSON válido con el schema indicado."
        )

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{image_b64}",
                        },
                    },
                ],
            },
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "response_format": {"type": "json_object"},
    }

    last_error = None
    for attempt in range(retry_count + 1):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=300)
            if resp.status_code == 429:
                # Rate limited
                wait = retry_delay * (attempt + 1) * 2
                print(f"    [RATE_LIMIT] Waiting {wait:.0f}s...")
                time.sleep(wait)
                continue

            resp.raise_for_status()
            data = resp.json()

            # Extract content from OpenAI-compatible response
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            if not content:
                return {"error": "Empty response from model", "raw": data}

            # Parse JSON response
            try:
                result = json.loads(content)
                result["page"] = page_num + 1  # Ensure 1-indexed
                return result
            except json.JSONDecodeError:
                # Try to extract JSON from markdown code block
                json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
                if json_match:
                    result = json.loads(json_match.group(1))
                    result["page"] = page_num + 1
                    return result
                return {
                    "page": page_num + 1,
                    "summary": content,
                    "extracted_facts": [],
                    "numeric_values": [],
                    "geoscience_entities": [],
                    "confidence": 0.3,
                    "parse_warning": "Response was not valid JSON",
                }

        except requests.exceptions.RequestException as e:
            last_error = str(e)
            if attempt < retry_count:
                time.sleep(retry_delay * (attempt + 1))
                continue

    return {
        "page": page_num + 1,
        "error": f"API call failed after {retry_count + 1} attempts: {last_error}",
        "summary": "",
        "extracted_facts": [],
        "numeric_values": [],
        "geoscience_entities": [],
        "confidence": 0.0,
    }


def process_pdf(
    pdf_path: str,
    *,
    base_url: str,
    api_key: str,
    model: str,
    dpi: int,
    max_pages: int,
    max_tokens: int,
    temperature: float,
    select_pages: str,
    sample_every_n: int,
    contract_id: str,
    contract_name: str,
    domain: str,
    retry_count: int,
    retry_delay: float,
    dry_run: bool,
    verbose: bool,
    contract_mode: bool = False,
) -> Dict[str, Any]:
    """Process a single PDF through the VLLM pipeline."""
    pdf_name = Path(pdf_path).name

    # Infer contract info from path if not provided
    if not contract_id:
        contract_id = infer_contract_id(pdf_path)
    if not contract_name:
        for part in Path(pdf_path).parts:
            if part.startswith("ORGANIZADO_") or part in ("CBM", "GIS"):
                contract_name = part
                break

    # Select candidate pages (contract mode uses specialized keywords)
    if contract_mode:
        candidates = select_contract_candidate_pages(pdf_path, max_pages)
    else:
        candidates = select_candidate_pages(pdf_path, select_pages, max_pages, sample_every_n)

    result = {
        "contract_id": contract_id,
        "contract": contract_name,
        "domain": domain,
        "source_path": pdf_path,
        "source_doc": pdf_name,
        "provider": model,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "dpi": dpi,
        "total_pages_in_pdf": 0,
        "pages_processed": len(candidates),
        "page_selection_strategy": select_pages,
        "pages": [],
    }

    if fitz is not None:
        doc = fitz.open(pdf_path)
        result["total_pages_in_pdf"] = len(doc)
        doc.close()

    if dry_run:
        result["pages"] = [{"page": p + 1, "status": "dry_run"} for p in candidates]
        return result

    print(f"  Processing {len(candidates)} pages from {pdf_name} ({result['total_pages_in_pdf']} total)")

    for i, page_num in enumerate(candidates):
        if verbose:
            print(f"    Page {page_num + 1}/{result['total_pages_in_pdf']} ({i + 1}/{len(candidates)})")

        # Render page to image
        try:
            image_b64 = render_pdf_page(pdf_path, page_num, dpi)
        except Exception as e:
            result["pages"].append({
                "page": page_num + 1,
                "error": f"Render failed: {e}",
                "confidence": 0.0,
            })
            continue

        if image_b64 is None:
            continue

        # Call VLLM
        page_result = call_ollama_vision(
            base_url=base_url,
            api_key=api_key,
            model=model,
            image_b64=image_b64,
            page_num=page_num,
            pdf_name=pdf_name,
            max_tokens=max_tokens,
            temperature=temperature,
            retry_count=retry_count,
            retry_delay=retry_delay,
            contract_mode=contract_mode,
        )
        result["pages"].append(page_result)

        if verbose and page_result.get("summary"):
            print(f"      Summary: {page_result['summary'][:80]}...")

        # Small delay to avoid rate limits
        time.sleep(0.5)

    return result


def main() -> None:
    args = parse_args()

    # Load environment
    env = load_env(args.env_file)
    base_url = args.base_url or env.get("OLLAMA_BASE_URL", DEFAULT_BASE_URL)
    api_key = args.api_key or env.get("OLLAMA_API_KEY", "")
    model = args.model or env.get("OLLAMA_MODEL", DEFAULT_MODEL)

    if not api_key:
        print("ERROR: No API key found. Set OLLAMA_API_KEY in .env or use --api-key.", file=sys.stderr)
        sys.exit(1)

    print(f"Ollama Cloud VLLM Interpreter")
    print(f"  Base URL: {base_url}")
    print(f"  Model: {model}")
    print(f"  DPI: {args.dpi}")
    print(f"  Page selection: {args.select_pages}")
    print(f"  Max pages/doc: {args.max_pages_per_doc}")

    # Load PDF list
    pdf_paths = load_input_list(args.input_list)
    if args.max_docs > 0:
        pdf_paths = pdf_paths[:args.max_docs]
    print(f"  Documents to process: {len(pdf_paths)}")
    print(f"  Resume mode: {args.resume}")

    # Ensure output directory
    out_dir = Path(args.output_dir)
    if not args.dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)

    # Build set of already-processed document stems for resume mode
    already_done: set = set()
    if args.resume and out_dir.exists():
        for json_file in out_dir.rglob("*.json"):
            if json_file.name.startswith("vllm_run_summary"):
                continue
            # JSON filenames are: {doc_stem}_{model}_{ts}.json
            # Extract doc_stem by removing the last two _-separated parts
            parts = json_file.stem.rsplit("_", 2)
            if len(parts) >= 3:
                # Reconstruct doc_stem (may itself contain underscores)
                # Pattern: {stem}_{model_part}_{timestamp}
                # But model part can have underscores too (e.g. kimi-k2.5_cloud)
                # Safer: match against the original PDF stem
                already_done.add(json_file.stem)  # full stem for fallback
            # Also store by prefix before the model name for matching
            already_done.add(json_file.stem)
        print(f"  Resume: found {len(already_done)} existing JSON outputs")

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    all_results: List[Dict[str, Any]] = []
    success = 0
    errors = 0
    skipped = 0

    for idx, pdf_path in enumerate(pdf_paths, 1):
        doc_stem = Path(pdf_path).stem
        print(f"\n[{idx}/{len(pdf_paths)}] {Path(pdf_path).name}")

        # Resume: skip if any JSON with this doc stem prefix exists
        if args.resume and already_done:
            matching = [s for s in already_done if s.startswith(doc_stem + "_")]
            if matching:
                print(f"  SKIP (resume): already processed ({len(matching)} JSON(s) found)")
                skipped += 1
                continue

        if not Path(pdf_path).exists():
            print(f"  SKIP: file not found")
            errors += 1
            continue

        try:
            result = process_pdf(
                pdf_path,
                base_url=base_url,
                api_key=api_key,
                model=model,
                dpi=args.dpi,
                max_pages=args.max_pages_per_doc,
                max_tokens=args.max_tokens,
                temperature=args.temperature,
                select_pages=args.select_pages,
                sample_every_n=args.sample_every_n,
                contract_id=args.contract_id,
                contract_name=args.contract_name,
                domain=args.domain,
                retry_count=args.retry_count,
                retry_delay=args.retry_delay,
                dry_run=args.dry_run,
                verbose=args.verbose,
                contract_mode=args.contract_mode,
            )
            all_results.append(result)

            # Write per-document JSON
            if not args.dry_run:
                doc_name = Path(pdf_path).stem
                cid = result.get("contract_id", "UNKNOWN")
                out_file = out_dir / cid / f"{doc_name}_{model.replace(':', '_')}_{ts}.json"
                out_file.parent.mkdir(parents=True, exist_ok=True)
                out_file.write_text(
                    json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )

            pages_ok = sum(
                1 for p in result.get("pages", [])
                if p.get("confidence", 0) > 0 or p.get("summary")
            )
            print(f"  Pages interpreted: {pages_ok}/{result.get('pages_processed', 0)}")
            success += 1

        except Exception as e:
            print(f"  ERROR: {e}")
            errors += 1

    # Write consolidated summary
    if not args.dry_run and all_results:
        summary_path = out_dir / f"vllm_run_summary_{ts}.json"
        summary = {
            "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "model": model,
            "base_url": base_url,
            "config": {
                "dpi": args.dpi,
                "max_pages_per_doc": args.max_pages_per_doc,
                "page_selection": args.select_pages,
                "max_tokens": args.max_tokens,
                "temperature": args.temperature,
            },
            "stats": {
                "documents_processed": success,
                "documents_failed": errors,
                "total_pages_interpreted": sum(
                    len(r.get("pages", [])) for r in all_results
                ),
            },
            "documents": [
                {
                    "source_path": r["source_path"],
                    "contract_id": r["contract_id"],
                    "pages_processed": r["pages_processed"],
                    "total_pages": r["total_pages_in_pdf"],
                }
                for r in all_results
            ],
        }
        summary_path.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"\nSummary: {summary_path}")

    print(f"\nDone. Success: {success}, Errors: {errors}, Skipped (resume): {skipped}")
    if args.dry_run:
        print("[DRY-RUN] No API calls were made.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted", file=sys.stderr)
        raise
