#!/usr/bin/env python3
"""Pruebas NIM avanzadas - Contrato 035/2008 (v3 - Evaluación Experto Geólogo)

Versión v3: 20 preguntas formuladas por experto geólogo basadas en análisis
directo de los documentos fuente del contrato ANH-035-2008:
- Informe Final de Interpretación (151-2-InterpReport-Cordillera.pdf)
- Data Processing Report (151-2-ANH-Cordillera-DR-Printable.pdf)
- Contrato (CONTRATO 35 DE 2008.pdf)
- ECO (Estudio de Conveniencia y Oportunidad)
- Productos GIS (shapefiles)

Cada pregunta mapea a obligaciones contractuales específicas y tiene
keywords verificables extraídos directamente de los documentos.
"""
from __future__ import annotations

import argparse
import json
import re
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

DEFAULT_QUESTIONS_FILE = "/home/user/ingesta/questions/nim_avanzadas_035_expert_v3.txt"
DEFAULT_RAG_URL = "http://localhost:8081/v1"
DEFAULT_COLLECTIONS = "docs_content,gis_metadata,well_logs"

MATRIX: List[Dict[str, Any]] = [
    {
        "id": 1,
        "capability": "OBL-IA-01",
        "criterion": "Extrae objeto contractual, cobertura km y grilla. Verifica: 9570 km, 5x10 km, Carson.",
        "keywords": ["9570", "9.570", "5 x 10", "carson", "aerogravimetr", "aeromagnet", "soapaga", "cordillera oriental"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 50,
    },
    {
        "id": 2,
        "capability": "OBL-IA-01/02",
        "criterion": "Reporta km reales adquiridos (10305.1 grav, 12794.3 mag), altitud 5185m, Twin Otter.",
        "keywords": ["10305", "12794", "5185", "twin otter", "aerogravimetr"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 40,
    },
    {
        "id": 3,
        "capability": "OBL-IA-01",
        "criterion": "Periodo agosto 2008 - enero 2009. Autor: Victor Graterol.",
        "keywords": ["agosto", "2008", "enero", "2009", "graterol", "carson"],
        "min_citations": 1,
        "min_coverage": 60,
        "min_words": 30,
    },
    {
        "id": 4,
        "capability": "OBL-IA-02",
        "criterion": "Marco geologico: Proterozoico metamorfico, Paleozoico plataforma, Cretacico transgresion marina.",
        "keywords": ["proterozoico", "metamorf", "paleozoico", "cretac", "transgresion", "cundinamarca"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 60,
    },
    {
        "id": 5,
        "capability": "OBL-IA-02/05",
        "criterion": "Tres subcuencas con espesores: Muisca 8500-10500m, Sub-Andino 5500-6500m, VMM.",
        "keywords": ["muisca", "sub-andino", "valle medio del magdalena", "8500", "10500", "6500", "basamento"],
        "min_citations": 1,
        "min_coverage": 55,
        "min_words": 80,
    },
    {
        "id": 6,
        "capability": "OBL-IA-03/05",
        "criterion": "Rift invertido Muisca: anomalia Bouguer negativa, eje NE somero, fallas normales invertidas, compartimientos.",
        "keywords": ["rift", "invert", "bouguer", "negativa", "noreste", "falla normal", "compartimiento", "terciario tardio"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 80,
    },
    {
        "id": 7,
        "capability": "OBL-IA-02/05",
        "criterion": "Figuras 9-12: Regional Ctrl -> Residual Ctrl -> Inversion 3D -> Interpretacion Estructural.",
        "keywords": ["figura 9", "figura 10", "figura 11", "figura 12", "regional controlado", "residual controlado", "inversion 3d", "basamento pre-cretacico"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 60,
    },
    {
        "id": 8,
        "capability": "OBL-IA-05",
        "criterion": "Contraste -0.20 g/cc, puntos control de pozos/sismica/geologia superficie, prismas verticales.",
        "keywords": ["-0.20", "0.20", "control", "pozo", "sismica", "prisma", "residual controlado", "regional"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 70,
    },
    {
        "id": 9,
        "capability": "OBL-IA-02/05",
        "criterion": "Anomalia negativa NE = sub-andino/semigraben. Campos Cusiana y Cupiagua en bordes.",
        "keywords": ["bouguer", "negativa", "noreste", "sub-andino", "semigraben", "cusiana", "cupiagua"],
        "min_citations": 1,
        "min_coverage": 55,
        "min_words": 60,
    },
    {
        "id": 10,
        "capability": "OBL-IA-02",
        "criterion": "Siete zonas estructurales: Faja Plegada Llanos, Quetame, Cocuy, Sabana Bogota, etc.",
        "keywords": ["faja plegada", "llanos", "quetame", "cocuy", "sabana de bogota", "thin-skinned", "pop-up"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 80,
    },
    {
        "id": 11,
        "capability": "OBL-IA-05",
        "criterion": "Euler SI=0.0: soluciones someras = escamas, profundas = fallas invertidas alineadas NS-NE.",
        "keywords": ["euler", "contacto magnetico", "somera", "profund", "falla invertida", "figura 19", "figura 20"],
        "min_citations": 1,
        "min_coverage": 45,
        "min_words": 50,
    },
    {
        "id": 12,
        "capability": "OBL-IA-01/05",
        "criterion": "Clausula 1.2.4.1.1.2: Inversion 3D, modelaje 2D/2.5D minimo 5 perfiles, Error Medio Cuadratico.",
        "keywords": ["inversion", "3d", "modelaje", "2d", "2.5d", "cinco", "5", "perfiles", "error medio cuadratico"],
        "min_citations": 1,
        "min_coverage": 45,
        "min_words": 60,
    },
    {
        "id": 13,
        "capability": "OBL-IA-02/05",
        "criterion": "Servita-Chameza-Tamara: fallas normales Jurasico, inversion Mioceno, desplaz. 5-8 km, levant. 10-20 km.",
        "keywords": ["servita", "chameza", "tamara", "falla normal", "jurasico", "mioceno", "5", "8", "10", "20"],
        "min_citations": 1,
        "min_coverage": 45,
        "min_words": 60,
    },
    {
        "id": 14,
        "capability": "OBL-IA-02",
        "criterion": "Cinturones Subachoque, Rio Frio, Checua-Lenguazaque, Sisga. Diapiros Zipaquira, Nemocon.",
        "keywords": ["subachoque", "checua", "lenguazaque", "sisga", "zipaquira", "nemocon", "diapiro", "sal"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 50,
    },
    {
        "id": 15,
        "capability": "OBL-IA-01/05",
        "criterion": "Parametros: Bouguer 2.50 y 2.67 g/cc, TCOR, IGRF, inclinacion +28, declinacion -5.",
        "keywords": ["2.50", "2.67", "bouguer", "correccion", "terreno", "igrf", "procesamiento"],
        "min_citations": 1,
        "min_coverage": 45,
        "min_words": 50,
    },
    {
        "id": 16,
        "capability": "OBL-IA-03/06",
        "criterion": "Objetivos: altos basamento, fallas inversas angulo bajo-medio, Guadalupe, Carbonera.",
        "keywords": ["alto estructural", "falla inversa", "angulo bajo", "guadalupe", "carbonera", "anticlinal", "entrampamiento"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 60,
    },
    {
        "id": 17,
        "capability": "OBL-IA-07",
        "criterion": "Productos GIS: TOPEBASINVFINALSB.shp, RESIDCONTR.shp, IMTRPMC.shp con descripcion.",
        "keywords": ["topebasinv", "residcontr", "imtrpmc", "shp", "shapefile", "gis", "basamento", "euler"],
        "min_citations": 1,
        "min_coverage": 45,
        "min_words": 50,
    },
    {
        "id": 18,
        "capability": "OBL-IA-01",
        "criterion": "ECO: justificacion tecnica ANH, malla 5x10 km, sector Soapaga.",
        "keywords": ["eco", "conveniencia", "oportunidad", "anh", "soapaga", "5 x 10", "aerogravimetr"],
        "min_citations": 1,
        "min_coverage": 45,
        "min_words": 40,
    },
    {
        "id": 19,
        "capability": "OBL-IA-05",
        "criterion": "IGRF: Inclinacion +28 grados, Declinacion -5 grados, reduccion al Polo necesaria.",
        "keywords": ["inclinacion", "28", "declinacion", "-5", "reduccion al polo", "imtrp", "magnetica"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 40,
    },
    {
        "id": 20,
        "capability": "OBL-IA-03/06",
        "criterion": "Tres zonas prospectivas con evidencia geofisica, tipo trampa, formacion objetivo.",
        "keywords": ["prospectiv", "trampa", "formacion", "guadalupe", "carbonera", "falla", "anticlinal", "incertidumbre"],
        "min_citations": 1,
        "min_coverage": 45,
        "min_words": 100,
    },
]


UNCERTAINTY_MARKERS = [
    "no hay evidencia",
    "no se encontro",
    "insuficiente",
    "no disponible",
    "no se puede",
    "incertidumbre",
]


SYSTEM_PROMPT_DEFAULT = (
    "Responde en español técnico, con base exclusiva en la base de conocimiento del RAG. "
    "Incluye trazabilidad de fuentes/citas cuando exista evidencia. "
    "Al final de tu respuesta, lista las fuentes utilizadas con su nombre de archivo. "
    "Si no hay evidencia suficiente, dilo explícitamente."
)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Ejecuta set de preguntas avanzadas contra LLM NIM RAG (v2 con fix de citas)."
    )
    p.add_argument("--rag-url", default=DEFAULT_RAG_URL, help="Base URL del rag-server con /v1")
    p.add_argument("--collections", default=DEFAULT_COLLECTIONS, help="Colecciones separadas por coma")
    p.add_argument("--questions-file", default=DEFAULT_QUESTIONS_FILE, help="Archivo de preguntas (1 por linea)")
    p.add_argument("--max-questions", type=int, default=0, help="Maximo de preguntas (0=todas)")
    p.add_argument("--max-tokens", type=int, default=900, help="Max tokens por respuesta")
    p.add_argument("--temperature", type=float, default=0.0, help="Temperatura")
    p.add_argument("--timeout", type=int, default=300, help="Timeout HTTP por pregunta")
    p.add_argument("--pass-threshold", type=float, default=70.0, help="Umbral de aprobacion score_total")
    p.add_argument("--system-prompt", default=SYSTEM_PROMPT_DEFAULT, help="Prompt de sistema")
    p.add_argument("--output-json", default="", help="Ruta JSON de salida")
    p.add_argument("--output-md", default="", help="Ruta MD de salida")
    p.add_argument(
        "--matrix-md-out",
        default="",
        help="Si se define, escribe tambien la matriz pregunta-capacidad-criterio en Markdown",
    )
    p.add_argument("--dry-run", action="store_true", help="No consulta RAG; solo imprime preguntas")
    p.add_argument("--save-raw", action="store_true", help="Guarda raw responses en JSON para depuracion")
    return p.parse_args()


def normalize_text(text: str) -> str:
    t = text.lower().strip()
    t = unicodedata.normalize("NFD", t)
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    t = re.sub(r"[^a-z0-9\s\-_/.:]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def load_questions(path: Path) -> List[str]:
    if not path.exists():
        raise FileNotFoundError(f"No existe archivo de preguntas: {path}")
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    out: List[str] = []
    for line in lines:
        q = line.strip()
        if not q or q.startswith("#"):
            continue
        out.append(q)
    if not out:
        raise RuntimeError(f"No hay preguntas validas en: {path}")
    return out


def check_health(base_url: str, timeout: int) -> None:
    r = requests.get(f"{base_url}/health", params={"check_dependencies": True}, timeout=timeout)
    r.raise_for_status()


# ---------------------------------------------------------------------------
# Extracción de citas: múltiples estrategias
# ---------------------------------------------------------------------------

def extract_citations_from_response(data: dict) -> Optional[Dict[str, Any]]:
    """Busca citas en múltiples ubicaciones posibles del response JSON.

    El formato NVIDIA NIM RAG retorna citations con campos:
    document_id, content, document_name, document_type, score, metadata
    """

    # 1. Top-level citations (formato NVIDIA NIM RAG)
    c = data.get("citations")
    if isinstance(c, dict):
        total = c.get("total_results", 0)
        results = c.get("results", [])
        if isinstance(total, int) and total > 0 and isinstance(results, list) and results:
            # Normalizar: agregar campo "source" desde "document_name" para compat
            for r in results:
                if isinstance(r, dict) and "document_name" in r and "source" not in r:
                    r["source"] = r["document_name"]
            return c
    if isinstance(c, list) and len(c) > 0:
        return {"total_results": len(c), "results": c}

    # 2. choices[0].message.context (NVIDIA NIM RAG frecuente)
    choices = data.get("choices") or []
    if choices:
        msg = choices[0].get("message") or {}
        ctx = msg.get("context")
        if isinstance(ctx, list) and ctx:
            return {"total_results": len(ctx), "results": ctx}
        if isinstance(ctx, dict) and ctx:
            results = ctx.get("results") or ctx.get("documents") or ctx.get("chunks") or []
            if results:
                return {"total_results": len(results), "results": results}

        # 3. choices[0].message.annotations
        ann = msg.get("annotations")
        if isinstance(ann, list) and ann:
            return {"total_results": len(ann), "results": ann}

        # 4. choices[0].message.references
        refs = msg.get("references")
        if isinstance(refs, list) and refs:
            return {"total_results": len(refs), "results": refs}

    # 5. Top-level context
    ctx = data.get("context")
    if isinstance(ctx, list) and ctx:
        return {"total_results": len(ctx), "results": ctx}
    if isinstance(ctx, dict):
        results = ctx.get("results") or ctx.get("documents") or []
        if results:
            return {"total_results": len(results), "results": results}

    # 6. Top-level references / sources
    for key in ("references", "sources", "documents"):
        val = data.get(key)
        if isinstance(val, list) and val:
            return {"total_results": len(val), "results": val}

    return None


def extract_inline_citations(answer: str) -> Dict[str, Any]:
    """Extrae citas inline del texto generado por el LLM.

    Busca patrones como:
    - [1], [2], [3] seguidos de nombres de archivo
    - Nombres de archivo .pdf, .txt, .content explícitos en el texto
    - Secciones "Fuentes:", "Referencias:", "Citas:" al final
    """
    results: List[Dict[str, str]] = []
    seen: set = set()

    # Patrón 1: Referencias numeradas con nombre de archivo
    # Ejemplo: [1] CONTRATO 35 DE 2008.pdf.content (CLAUSULA PRIMERA)
    pattern_numbered = re.compile(
        r'\[(\d+)\]\s*([^\[\]\n]+?\.(?:pdf|txt|content|md|xlsx|csv|shp)[^\[\]\n]*)',
        re.IGNORECASE,
    )
    for m in pattern_numbered.finditer(answer):
        source = m.group(2).strip().rstrip(")")
        if source not in seen:
            seen.add(source)
            results.append({"source": source, "type": "inline_numbered"})

    # Patrón 2: Nombres de archivo sueltos mencionados como fuente
    pattern_file = re.compile(
        r'(?:\"|\*\*|`)?([A-Za-z0-9_\-\s]+\.(?:pdf|txt|content|md|xlsx|csv|shp)(?:\.content)?)\b',
        re.IGNORECASE,
    )
    for m in pattern_file.finditer(answer):
        source = m.group(1).strip()
        if source not in seen and len(source) > 5:
            seen.add(source)
            results.append({"source": source, "type": "inline_filename"})

    # Patrón 3: Marcadores [1], [2] sin archivo (contar cuántos distintos)
    ref_numbers = set(re.findall(r'\[(\d+)\]', answer))

    if not results and ref_numbers:
        for num in sorted(ref_numbers, key=int):
            ref_key = f"[{num}]"
            if ref_key not in seen:
                seen.add(ref_key)
                results.append({"source": f"referencia_inline_{num}", "type": "inline_marker"})

    return {
        "total_results": len(results),
        "results": results,
        "extraction_method": "inline_fallback",
    }


# ---------------------------------------------------------------------------
# Parsing de respuestas
# ---------------------------------------------------------------------------

def parse_event_stream(body: str) -> Tuple[str, Optional[Dict[str, Any]], Optional[dict]]:
    """Parse SSE stream. Retorna (answer, citations, first_event_with_data).

    BUG FIX v2: El RAG server (NVIDIA NIM) envía las citas SOLO en el primer
    evento SSE con total_results > 0. Los eventos posteriores traen
    citations={"total_results":0,"results":[]}.  El script v1 sobrescribía
    con cada evento, quedándose siempre con el último (vacío).
    Ahora conservamos las PRIMERAS citas no-vacías encontradas.
    """
    parts: List[str] = []
    citations: Optional[Dict[str, Any]] = None
    first_event: Optional[dict] = None

    for raw in body.splitlines():
        line = raw.strip()
        if not line.startswith("data:"):
            continue
        payload = line[len("data:"):].strip()
        if not payload or payload == "[DONE]":
            continue
        try:
            obj = json.loads(payload)
        except Exception:
            continue

        if first_event is None:
            first_event = obj

        choices = obj.get("choices") or []
        if choices:
            delta = choices[0].get("delta") or {}
            if isinstance(delta.get("content"), str):
                parts.append(delta["content"])

            msg = choices[0].get("message") or {}
            if isinstance(msg.get("content"), str) and not parts:
                parts.append(msg["content"])

        # Conservar PRIMERAS citas no-vacías (no sobrescribir con vacías)
        if citations is None or citations.get("total_results", 0) == 0:
            found = extract_citations_from_response(obj)
            if found and found.get("total_results", 0) > 0:
                citations = found

    return "".join(parts).strip(), citations, first_event


def parse_response(resp: requests.Response) -> Tuple[str, Optional[Dict[str, Any]], Optional[dict]]:
    """Parse response (JSON o SSE). Retorna (answer, citations, raw_data)."""
    ctype = (resp.headers.get("content-type") or "").lower()
    text = resp.text or ""

    if "text/event-stream" in ctype or text.lstrip().startswith("data:"):
        return parse_event_stream(text)

    data = resp.json()
    answer = ""
    citations: Optional[Dict[str, Any]] = None

    choices = data.get("choices") or []
    if choices:
        msg = choices[0].get("message") or {}
        if isinstance(msg.get("content"), str):
            answer = msg["content"].strip()

    citations = extract_citations_from_response(data)

    return answer, citations, data


def ask_rag(
    base_url: str,
    collections: List[str],
    question: str,
    max_tokens: int,
    temperature: float,
    timeout: int,
    system_prompt: str,
) -> Tuple[str, Optional[Dict[str, Any]], float, Optional[dict]]:
    """Consulta al RAG y retorna (answer, citations, latency, raw_response)."""
    payload = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        "use_knowledge_base": True,
        "collection_names": collections,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": False,           # Forzar JSON para obtener citas
        "include_citations": True,  # Solicitar citas explícitamente
    }

    t0 = time.time()
    r = requests.post(f"{base_url}/chat/completions", json=payload, timeout=timeout)
    r.raise_for_status()
    answer, citations, raw = parse_response(r)
    dt = time.time() - t0

    # Fallback: si no hay citas del server, extraer inline del texto
    if not citations or citations.get("total_results", 0) == 0:
        inline = extract_inline_citations(answer)
        if inline["total_results"] > 0:
            citations = inline

    return answer, citations, dt, raw


def citations_count(citations: Optional[Dict[str, Any]]) -> int:
    if not citations:
        return 0
    results = citations.get("results")
    if isinstance(results, list):
        return len(results)
    total = citations.get("total_results")
    if isinstance(total, int):
        return total
    return 0


def keyword_coverage_score(answer: str, keywords: List[str]) -> float:
    if not keywords:
        return 100.0
    ans = normalize_text(answer)
    matched = 0
    for kw in keywords:
        if normalize_text(kw) in ans:
            matched += 1
    return round(100.0 * matched / len(keywords), 2)


def citas_score(citations: int, min_citations: int) -> float:
    if min_citations <= 0:
        return 100.0 if citations > 0 else 70.0
    score = min(100.0, (100.0 * citations) / float(min_citations))
    return round(score, 2)


def riesgo_alucinacion_score(answer: str, citations: int) -> float:
    ans = normalize_text(answer)
    words = len(ans.split())
    has_uncertainty = any(marker in ans for marker in UNCERTAINTY_MARKERS)

    if citations <= 0:
        risk = 72.0
    elif citations == 1:
        risk = 45.0
    else:
        risk = 28.0

    if has_uncertainty:
        risk -= 12.0
    if words > 240 and citations == 0:
        risk += 16.0
    if words < 18 and not has_uncertainty:
        risk += 10.0

    return round(max(0.0, min(100.0, risk)), 2)


def completitud_score(answer: str, min_words: int, coverage: float) -> float:
    words = len(normalize_text(answer).split())
    if min_words <= 0:
        length_score = 100.0
    else:
        length_score = min(100.0, (100.0 * words) / float(min_words))
    out = 0.6 * length_score + 0.4 * coverage
    return round(max(0.0, min(100.0, out)), 2)


def exactitud_score(coverage: float, citas: float, riesgo_alucinacion: float) -> float:
    out = 0.50 * coverage + 0.30 * citas + 0.20 * (100.0 - riesgo_alucinacion)
    return round(max(0.0, min(100.0, out)), 2)


def score_total(
    exactitud: float,
    citas: float,
    cobertura: float,
    riesgo_alucinacion: float,
    completitud: float,
) -> float:
    out = (
        0.30 * exactitud
        + 0.20 * citas
        + 0.20 * cobertura
        + 0.15 * (100.0 - riesgo_alucinacion)
        + 0.15 * completitud
    )
    return round(max(0.0, min(100.0, out)), 2)


def ensure_out_paths(args: argparse.Namespace) -> Tuple[Path, Path]:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    json_path = Path(args.output_json) if args.output_json else Path(f"/home/user/ingesta/logs/nim_avanzadas_035_v3_{stamp}.json")
    md_path = Path(args.output_md) if args.output_md else Path(f"/home/user/ingesta/logs/nim_avanzadas_035_v3_{stamp}.md")
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    return json_path, md_path


def to_matrix_md(path: Path, questions: List[str]) -> None:
    lines: List[str] = []
    lines.append("# Matriz de Pruebas NIM Avanzadas v3 (Experto Geólogo) - Contrato 035/2008")
    lines.append("")
    lines.append("| # | Pregunta | Capacidad evaluada | Criterio de aceptacion |")
    lines.append("|---|----------|--------------------|------------------------|")
    for i, q in enumerate(questions, start=1):
        meta = MATRIX[i - 1] if i - 1 < len(MATRIX) else {"capability": "N/A", "criterion": "N/A"}
        q_clean = q.replace("|", "\\|")
        c_clean = str(meta.get("criterion", "")).replace("|", "\\|")
        lines.append(f"| {i} | {q_clean} | {meta.get('capability', 'N/A')} | {c_clean} |")

    lines.append("")
    lines.append("## Mejoras v2")
    lines.append("")
    lines.append("- Extracción de citas en múltiples ubicaciones del response (context, annotations, references)")
    lines.append("- Fallback: extracción de citas inline del texto generado")
    lines.append("- Parámetros include_citations=true y stream=false en request")
    lines.append("- 2 preguntas adicionales (21: procesamiento grav/mag, 22: cronoestratigrafía)")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")


def safe_excerpt(text: str, max_len: int = 220) -> str:
    t = " ".join(text.split())
    if len(t) <= max_len:
        return t
    return t[: max_len - 3] + "..."


def write_run_markdown(
    path: Path,
    rows: List[Dict[str, Any]],
    collections: List[str],
    rag_url: str,
    pass_threshold: float,
    run_started_utc: str,
    run_finished_utc: str,
    run_duration_sec: float,
) -> None:
    total = len(rows)
    ok = sum(1 for r in rows if not r.get("error"))
    fail = total - ok
    passed = sum(1 for r in rows if r.get("pass") is True)

    durations = [float(r.get("duracion_respuesta_sec", r.get("latency_sec", 0.0))) for r in rows if not r.get("error")]
    if durations:
        dur_avg = round(sum(durations) / len(durations), 3)
        dur_min = round(min(durations), 3)
        dur_max = round(max(durations), 3)
    else:
        dur_avg = 0.0
        dur_min = 0.0
        dur_max = 0.0

    def avg(key: str) -> float:
        vals = [float(r.get(key, 0.0)) for r in rows if not r.get("error")]
        if not vals:
            return 0.0
        return round(sum(vals) / len(vals), 2)

    lines: List[str] = []
    lines.append("# Resultado Pruebas NIM Avanzadas v3 (Experto Geólogo) - Contrato 035/2008")
    lines.append("")
    lines.append(f"- rag_url: `{rag_url}`")
    lines.append(f"- colecciones: `{', '.join(collections)}`")
    lines.append(f"- inicio_utc: `{run_started_utc}`")
    lines.append(f"- fin_utc: `{run_finished_utc}`")
    lines.append(f"- duracion_total_lote_sec: {round(run_duration_sec, 3)}")
    lines.append(f"- duracion_promedio_respuesta_sec: {dur_avg}")
    lines.append(f"- duracion_min_respuesta_sec: {dur_min}")
    lines.append(f"- duracion_max_respuesta_sec: {dur_max}")
    lines.append(f"- preguntas: {total}")
    lines.append(f"- ejecutadas_ok: {ok}")
    lines.append(f"- ejecutadas_error: {fail}")
    lines.append(f"- aprobadas: {passed}")
    lines.append(f"- umbral_aprobacion: {pass_threshold}")
    lines.append("")
    lines.append("## Promedios automaticos")
    lines.append("")
    lines.append(f"- exactitud_auto: {avg('exactitud_auto')}")
    lines.append(f"- citas_auto: {avg('citas_auto')}")
    lines.append(f"- cobertura_auto: {avg('cobertura_auto')}")
    lines.append(f"- riesgo_alucinacion_auto: {avg('riesgo_alucinacion_auto')}")
    lines.append(f"- completitud_auto: {avg('completitud_auto')}")
    lines.append(f"- score_total_auto: {avg('score_total_auto')}")
    lines.append("")

    lines.append("## Matriz de resultados")
    lines.append("")
    lines.append(
        "| # | Capacidad | Score | Exactitud | Citas | Cobertura | Riesgo Aluc. | Completitud | Dur(s) | Citas n | Método citas | Pass |"
    )
    lines.append("|---|-----------|-------|-----------|-------|-----------|----|-------------|--------|---------|-------------|------|")

    for r in rows:
        cite_method = ""
        cites_data = r.get("citations") or {}
        if isinstance(cites_data, dict):
            cite_method = cites_data.get("extraction_method", "server")
        lines.append(
            f"| {r['index']} | {r.get('capability','N/A')} | {r.get('score_total_auto',0)} | "
            f"{r.get('exactitud_auto',0)} | {r.get('citas_auto',0)} | {r.get('cobertura_auto',0)} | "
            f"{r.get('riesgo_alucinacion_auto',0)} | {r.get('completitud_auto',0)} | "
            f"{r.get('duracion_respuesta_sec', r.get('latency_sec', 0))} | "
            f"{r.get('citations_count',0)} | {cite_method} | {r.get('pass', False)} |"
        )

    lines.append("")
    lines.append("## Detalle por pregunta")
    lines.append("")

    for r in rows:
        lines.append(f"### {r['index']}. {r['question']}")
        lines.append("")
        lines.append(f"- capacidad: {r.get('capability', 'N/A')}")
        lines.append(f"- criterio_aceptacion: {r.get('criterion', 'N/A')}")
        lines.append(f"- duracion_respuesta_sec: {r.get('duracion_respuesta_sec', r.get('latency_sec', 0))}")
        lines.append(f"- citas: {r.get('citations_count', 0)}")
        cite_method = ""
        cites_data = r.get("citations") or {}
        if isinstance(cites_data, dict):
            cite_method = cites_data.get("extraction_method", "server")
        lines.append(f"- metodo_citas: {cite_method}")
        lines.append(f"- score_total_auto: {r.get('score_total_auto', 0)}")
        lines.append(f"- pass: {r.get('pass', False)}")
        if r.get("error"):
            lines.append(f"- error: {r['error']}")
            lines.append("")
            continue

        lines.append("")
        lines.append("Respuesta:")
        lines.append("")
        lines.append(r.get("answer", ""))
        lines.append("")

        cites = (r.get("citations") or {}).get("results")
        if isinstance(cites, list) and cites:
            lines.append("Citas encontradas:")
            lines.append("")
            for c in cites[:10]:
                if isinstance(c, dict):
                    title = c.get("source") or c.get("title") or c.get("file") or c.get("document_name") or "sin_fuente"
                    score = c.get("score")
                    excerpt = c.get("content") or c.get("text") or c.get("chunk") or ""
                    ctype = c.get("type", "")
                    if isinstance(score, (float, int)):
                        lines.append(f"- [{ctype}] {title} (score={round(float(score), 4)}): {safe_excerpt(str(excerpt))}")
                    else:
                        lines.append(f"- [{ctype}] {title}: {safe_excerpt(str(excerpt))}")
                else:
                    lines.append(f"- {str(c)[:200]}")
            lines.append("")

    path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    collections = [c.strip() for c in args.collections.split(",") if c.strip()]
    questions = load_questions(Path(args.questions_file))
    run_started_ts = time.time()
    run_started_utc = datetime.now(timezone.utc).isoformat()

    if args.max_questions > 0:
        questions = questions[: args.max_questions]

    if len(questions) > len(MATRIX):
        raise RuntimeError(f"Hay {len(questions)} preguntas y solo {len(MATRIX)} filas de matriz definidas.")

    print(f"RAG URL: {args.rag_url}")
    print(f"Colecciones: {collections}")
    print(f"Preguntas: {len(questions)}")
    print(f"Version: v3 (Experto Geólogo - 20 preguntas basadas en documentos fuente)")
    print()

    if args.matrix_md_out:
        to_matrix_md(Path(args.matrix_md_out), questions)
        print(f"Matriz escrita en: {args.matrix_md_out}")

    if args.dry_run:
        for i, q in enumerate(questions, start=1):
            meta = MATRIX[i - 1]
            print(f"[{i}] {q}")
            print(f"    capability={meta['capability']}")
            print(f"    criterion={meta['criterion']}")
        return

    check_health(args.rag_url, timeout=min(args.timeout, 30))

    rows: List[Dict[str, Any]] = []
    raw_responses: List[Optional[dict]] = []

    for i, q in enumerate(questions, start=1):
        meta = MATRIX[i - 1]
        print(f"[{i}/{len(questions)}] {q}")
        try:
            answer, cites, dt, raw = ask_rag(
                base_url=args.rag_url,
                collections=collections,
                question=q,
                max_tokens=args.max_tokens,
                temperature=args.temperature,
                timeout=args.timeout,
                system_prompt=args.system_prompt,
            )
            raw_responses.append(raw)
            ccount = citations_count(cites)
            cite_method = ""
            if isinstance(cites, dict):
                cite_method = cites.get("extraction_method", "server")
            cobertura = keyword_coverage_score(answer, meta.get("keywords", []))
            citas = citas_score(ccount, int(meta.get("min_citations", 0)))
            riesgo = riesgo_alucinacion_score(answer, ccount)
            completitud = completitud_score(answer, int(meta.get("min_words", 60)), cobertura)
            exactitud = exactitud_score(cobertura, citas, riesgo)
            total = score_total(exactitud, citas, cobertura, riesgo, completitud)
            passed = (
                total >= float(args.pass_threshold)
                and cobertura >= float(meta.get("min_coverage", 40))
                and ccount >= int(meta.get("min_citations", 0))
            )

            print(
                f"  -> OK ({dt:.2f}s, citas={ccount}[{cite_method}], score={total}, "
                f"cobertura={cobertura}, riesgo={riesgo}, pass={passed})"
            )

            rows.append(
                {
                    "index": i,
                    "question": q,
                    "capability": meta.get("capability", "N/A"),
                    "criterion": meta.get("criterion", "N/A"),
                    "answer": answer,
                    "citations_count": ccount,
                    "citations": cites or {},
                    "latency_sec": round(dt, 3),
                    "duracion_respuesta_sec": round(dt, 3),
                    "exactitud_auto": exactitud,
                    "citas_auto": citas,
                    "cobertura_auto": cobertura,
                    "riesgo_alucinacion_auto": riesgo,
                    "completitud_auto": completitud,
                    "score_total_auto": total,
                    "pass": passed,
                    "error": "",
                }
            )
        except Exception as exc:
            print(f"  -> ERROR: {exc}")
            raw_responses.append(None)
            rows.append(
                {
                    "index": i,
                    "question": q,
                    "capability": meta.get("capability", "N/A"),
                    "criterion": meta.get("criterion", "N/A"),
                    "answer": "",
                    "citations_count": 0,
                    "citations": {},
                    "latency_sec": 0,
                    "duracion_respuesta_sec": 0,
                    "exactitud_auto": 0.0,
                    "citas_auto": 0.0,
                    "cobertura_auto": 0.0,
                    "riesgo_alucinacion_auto": 100.0,
                    "completitud_auto": 0.0,
                    "score_total_auto": 0.0,
                    "pass": False,
                    "error": str(exc),
                }
            )

    json_path, md_path = ensure_out_paths(args)
    run_finished_ts = time.time()
    run_finished_utc = datetime.now(timezone.utc).isoformat()
    run_duration_sec = run_finished_ts - run_started_ts

    durations = [float(r.get("duracion_respuesta_sec", 0.0)) for r in rows if not r.get("error")]
    if durations:
        dur_avg = round(sum(durations) / len(durations), 3)
        dur_min = round(min(durations), 3)
        dur_max = round(max(durations), 3)
    else:
        dur_avg = 0.0
        dur_min = 0.0
        dur_max = 0.0

    json_payload: Dict[str, Any] = {
        "version": "v3_expert",
        "summary": {
            "rag_url": args.rag_url,
            "collections": collections,
            "inicio_utc": run_started_utc,
            "fin_utc": run_finished_utc,
            "duracion_total_lote_sec": round(run_duration_sec, 3),
            "duracion_promedio_respuesta_sec": dur_avg,
            "duracion_min_respuesta_sec": dur_min,
            "duracion_max_respuesta_sec": dur_max,
            "preguntas_total": len(rows),
            "preguntas_aprobadas": sum(1 for r in rows if r.get("pass")),
            "preguntas_reprobadas": sum(1 for r in rows if not r.get("pass")),
            "umbral_aprobacion": float(args.pass_threshold),
        },
        "results": rows,
    }

    json_path.write_text(json.dumps(json_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_run_markdown(
        md_path,
        rows,
        collections,
        args.rag_url,
        float(args.pass_threshold),
        run_started_utc,
        run_finished_utc,
        run_duration_sec,
    )

    # Guardar raw responses si se pidió
    if args.save_raw:
        raw_path = json_path.with_name(json_path.stem + "_raw.json")
        raw_path.write_text(
            json.dumps(raw_responses, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        print(f"  Raw responses: {raw_path}")

    passed = sum(1 for r in rows if r.get("pass"))
    print()
    print("=" * 60)
    print("Resumen v3 (Experto Geólogo):")
    print(f"  Total: {len(rows)}")
    print(f"  Aprobadas: {passed}")
    print(f"  Reprobadas: {len(rows) - passed}")
    print(f"  Duracion total lote (s): {round(run_duration_sec, 3)}")
    print(f"  Duracion promedio respuesta (s): {dur_avg}")
    print(f"  Duracion min respuesta (s): {dur_min}")
    print(f"  Duracion max respuesta (s): {dur_max}")
    print(f"  JSON: {json_path}")
    print(f"  MD: {md_path}")


if __name__ == "__main__":
    main()
