#!/usr/bin/env python3
"""Pruebas NIM avanzadas - Contrato 535/2018 (v3 Experto Geofisico)

Aerogravimetria/Aeromagnetometria - Valle Medio del Magdalena
ANH - Sander Geophysics Ltd.

Basado en consulta_nim_avanzadas_060_v3.py con:
- MATRIX experto para 20 preguntas de geofisica aerotransportada (gravimetria/magnetometria)
- 4 preguntas sobre imagenes (mapas anomalias, mapas magneticos, perfiles 2D, mapas gradiente)
- Fix de citas SSE (conserva primeras citas no-vacias)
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

DEFAULT_QUESTIONS_FILE = "/home/user/ingesta/questions/nim_avanzadas_535_expert_v3.txt"
DEFAULT_RAG_URL = "http://localhost:8081/v1"
DEFAULT_COLLECTIONS = "docs_content_pilot_20260217_003101"

MATRIX: List[Dict[str, Any]] = [
    {
        "id": 1,
        "capability": "OBL-AERO-01",
        "criterion": "Extrae objeto contractual, metodos aerogravimetria/aeromagnetometria, cuenca Valle Medio del Magdalena, Sander Geophysics.",
        "keywords": ["535", "sander", "geophysics", "aerogravimetria", "aeromagnetometria", "valle medio", "magdalena", "anh"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 50,
    },
    {
        "id": 2,
        "capability": "OBL-AERO-02/EQP",
        "criterion": "Aeronave modelo, matricula, motor, equipos geofisicos instalados a bordo.",
        "keywords": ["aeronave", "modelo", "matricula", "motor", "gravimetro", "magnetometro", "gps"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 50,
    },
    {
        "id": 3,
        "capability": "OBL-AERO-03/GRAV",
        "criterion": "Gravimetro aerotransportado modelo, componentes inerciales FX FY FZ, sistema de referencia.",
        "keywords": ["gravimetro", "inercial", "fx", "fy", "fz", "referencia", "acelerometro"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 50,
    },
    {
        "id": 4,
        "capability": "OBL-AERO-04/MAG",
        "criterion": "Magnetometro Geometrics G-822A, numero de sensores, montaje en aeronave.",
        "keywords": ["geometrics", "g-822a", "magnetometro", "sensor", "cesio", "montaje"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 40,
    },
    {
        "id": 5,
        "capability": "OBL-AERO-05/VOL",
        "criterion": "Kilometros de lineas de vuelo planificados, vuelos de produccion, aeropuerto de operacion.",
        "keywords": ["kilometro", "linea", "vuelo", "produccion", "aeropuerto", "planific"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 40,
    },
    {
        "id": 6,
        "capability": "OBL-AERO-06/CORR",
        "criterion": "Correcciones gravimetricas: Eotvos, aire libre, Bouguer simple, Bouguer completa, densidad utilizada.",
        "keywords": ["eotvos", "aire libre", "bouguer", "densidad", "correccion", "simple", "completa"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 60,
    },
    {
        "id": 7,
        "capability": "OBL-AERO-07/MAG-PROC",
        "criterion": "Transformaciones campo magnetico: reduccion al polo, reduccion al ecuador, derivadas verticales, gradiente horizontal total.",
        "keywords": ["reduccion", "polo", "ecuador", "derivada", "vertical", "gradiente", "horizontal"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 60,
    },
    {
        "id": 8,
        "capability": "OBL-AERO-08/EULER",
        "criterion": "Deconvolucion de Euler y Euler Extendida para estimar profundidades de fuentes magneticas y gravimetricas.",
        "keywords": ["euler", "deconvolucion", "profundidad", "fuente", "magnetica", "indice", "estructural"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 60,
    },
    {
        "id": 9,
        "capability": "OBL-AERO-09/MOD2D",
        "criterion": "Software GM-SYS modelamiento 2D, numero de transectas o perfiles modelados, nombres de transectas.",
        "keywords": ["gm-sys", "modelamiento", "2d", "transecta", "perfil", "densidad", "susceptibilidad"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 50,
    },
    {
        "id": 10,
        "capability": "OBL-AERO-10/INTERP",
        "criterion": "Tres dominios o ventanas estructurales identificados en Valle Medio del Magdalena, caracteristicas gravimetricas y magneticas.",
        "keywords": ["dominio", "ventana", "estructural", "gravimetric", "magnetic", "basamento"],
        "min_citations": 1,
        "min_coverage": 50,
        "min_words": 60,
    },
    {
        "id": 11,
        "capability": "OBL-AERO-11/IMG",
        "criterion": "Mapas de Anomalia de Bouguer Completa (ABT): patrones regionales, residuales, relacion geologia basamento.",
        "keywords": ["bouguer", "anomalia", "regional", "residual", "mapa", "basamento", "patron"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 50,
    },
    {
        "id": 12,
        "capability": "OBL-AERO-12/IMG",
        "criterion": "Mapa Intensidad Magnetica Total Reducida al Polo (IMTRP): cuerpos magneticos, profundidad basamento cristalino.",
        "keywords": ["intensidad", "magnetica", "reducida", "polo", "basamento", "cristalino", "mapa"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 50,
    },
    {
        "id": 13,
        "capability": "OBL-AERO-13/IMG",
        "criterion": "Perfiles/transectas modelamiento 2D gravimetrico-magnetico: unidades geologicas, densidades, susceptibilidades asignadas.",
        "keywords": ["perfil", "transecta", "modelamiento", "densidad", "susceptibilidad", "unidad", "geologica"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 60,
    },
    {
        "id": 14,
        "capability": "OBL-AERO-14/IMG",
        "criterion": "Mapas gradiente horizontal total y derivada vertical: contactos y limites entre bloques geologicos.",
        "keywords": ["gradiente", "horizontal", "derivada", "vertical", "contacto", "limite", "bloque"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 50,
    },
    {
        "id": 15,
        "capability": "OBL-AERO-15/COORD",
        "criterion": "Sistema de coordenadas WGS-84, MAGNA-SIRGAS, modelo de geoide para elevaciones.",
        "keywords": ["wgs-84", "magna", "sirgas", "geoide", "coordenada", "datum", "elevacion"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 40,
    },
    {
        "id": 16,
        "capability": "OBL-AERO-16/DATA",
        "criterion": "Columnas bases de datos magneticas y gravimetricas, formatos entregados Geosoft GDB, ASCII XYZ.",
        "keywords": ["columna", "base de datos", "geosoft", "gdb", "ascii", "xyz", "formato"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 50,
    },
    {
        "id": 17,
        "capability": "OBL-AERO-17/INV3D",
        "criterion": "Inversion 3D datos gravimetricos, pozos utilizados como restricciones (constraints) del modelo.",
        "keywords": ["inversion", "3d", "gravimetric", "pozo", "restriccion", "constraint", "modelo"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 60,
    },
    {
        "id": 18,
        "capability": "OBL-AERO-18/PROD",
        "criterion": "Productos cartograficos finales: tipos de mapas, escalas, formatos PDF, TIF ArcGIS, Geosoft MAP.",
        "keywords": ["mapa", "escala", "pdf", "tif", "arcgis", "geosoft", "cartografico"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 40,
    },
    {
        "id": 19,
        "capability": "OBL-AERO-19/DIURNA",
        "criterion": "Correccion diurna del campo magnetico, estacion base de referencia para monitoreo.",
        "keywords": ["diurna", "correccion", "estacion", "base", "referencia", "monitoreo", "magnetico"],
        "min_citations": 1,
        "min_coverage": 33,
        "min_words": 40,
    },
    {
        "id": 20,
        "capability": "OBL-AERO-20/CONCL",
        "criterion": "Conclusiones interpretacion integrada gravimetrica-magnetica: estructura basamento, potencial hidrocarburifero Valle Medio del Magdalena.",
        "keywords": ["conclusion", "basamento", "estructura", "potencial", "hidrocarburifero", "magdalena", "integracion"],
        "min_citations": 1,
        "min_coverage": 42,
        "min_words": 80,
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
        description="Ejecuta set de preguntas avanzadas contra LLM NIM RAG - Contrato 535/2018 (v3 experto)."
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


def extract_citations_from_response(data: dict) -> Optional[Dict[str, Any]]:
    c = data.get("citations")
    if isinstance(c, dict):
        total = c.get("total_results", 0)
        results = c.get("results", [])
        if isinstance(total, int) and total > 0 and isinstance(results, list) and results:
            for r in results:
                if isinstance(r, dict) and "document_name" in r and "source" not in r:
                    r["source"] = r["document_name"]
            return c
    if isinstance(c, list) and len(c) > 0:
        return {"total_results": len(c), "results": c}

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
        ann = msg.get("annotations")
        if isinstance(ann, list) and ann:
            return {"total_results": len(ann), "results": ann}
        refs = msg.get("references")
        if isinstance(refs, list) and refs:
            return {"total_results": len(refs), "results": refs}

    ctx = data.get("context")
    if isinstance(ctx, list) and ctx:
        return {"total_results": len(ctx), "results": ctx}
    if isinstance(ctx, dict):
        results = ctx.get("results") or ctx.get("documents") or []
        if results:
            return {"total_results": len(results), "results": results}

    for key in ("references", "sources", "documents"):
        val = data.get(key)
        if isinstance(val, list) and val:
            return {"total_results": len(val), "results": val}

    return None


def extract_inline_citations(answer: str) -> Dict[str, Any]:
    results: List[Dict[str, str]] = []
    seen: set = set()

    pattern_numbered = re.compile(
        r'\[(\d+)\]\s*([^\[\]\n]+?\.(?:pdf|txt|content|md|xlsx|csv|shp)[^\[\]\n]*)',
        re.IGNORECASE,
    )
    for m in pattern_numbered.finditer(answer):
        source = m.group(2).strip().rstrip(")")
        if source not in seen:
            seen.add(source)
            results.append({"source": source, "type": "inline_numbered"})

    pattern_file = re.compile(
        r'(?:\"|\*\*|`)?([A-Za-z0-9_\-\s]+\.(?:pdf|txt|content|md|xlsx|csv|shp)(?:\.content)?)\b',
        re.IGNORECASE,
    )
    for m in pattern_file.finditer(answer):
        source = m.group(1).strip()
        if source not in seen and len(source) > 5:
            seen.add(source)
            results.append({"source": source, "type": "inline_filename"})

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


def parse_event_stream(body: str) -> Tuple[str, Optional[Dict[str, Any]], Optional[dict]]:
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

        if citations is None or citations.get("total_results", 0) == 0:
            found = extract_citations_from_response(obj)
            if found and found.get("total_results", 0) > 0:
                citations = found

    return "".join(parts).strip(), citations, first_event


def parse_response(resp: requests.Response) -> Tuple[str, Optional[Dict[str, Any]], Optional[dict]]:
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
    payload = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        "use_knowledge_base": True,
        "collection_names": collections,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": False,
        "include_citations": True,
    }

    t0 = time.time()
    r = requests.post(f"{base_url}/chat/completions", json=payload, timeout=timeout)
    r.raise_for_status()
    answer, citations, raw = parse_response(r)
    dt = time.time() - t0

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
    json_path = Path(args.output_json) if args.output_json else Path(f"/home/user/ingesta/logs/nim_avanzadas_535_v3_{stamp}.json")
    md_path = Path(args.output_md) if args.output_md else Path(f"/home/user/ingesta/logs/nim_avanzadas_535_v3_{stamp}.md")
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    return json_path, md_path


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
    lines.append("# Resultado Pruebas NIM Avanzadas v3 (Experto Geofisico) - Contrato 535/2018")
    lines.append("# Aerogravimetria/Aeromagnetometria - Valle Medio del Magdalena - Sander Geophysics")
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
    print(f"Version: v3_expert_535 (Contrato 535/2018 - Aerogravimetria/Aeromagnetometria)")
    print()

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
        "version": "v3_expert_535",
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
    print("Resumen v3 Experto (Contrato 535/2018 - Aerogravimetria/Aeromagnetometria):")
    print(f"  Total: {len(rows)}")
    print(f"  Aprobadas: {passed}")
    print(f"  Reprobadas: {len(rows) - passed}")
    print(f"  Duracion total lote (s): {round(run_duration_sec, 3)}")
    print(f"  Duracion promedio respuesta (s): {dur_avg}")
    print(f"  JSON: {json_path}")
    print(f"  MD: {md_path}")


if __name__ == "__main__":
    main()
