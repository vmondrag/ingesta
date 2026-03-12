#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

DEFAULT_QUESTIONS = [
    "Cual es el sistema de referencia espacial (CRS) reportado para Bloques.shp en Figura1?",
    "Cuantas entidades (featureCount) tiene Bloques.shp y cual es su tipo geometrico?",
    "Cuales son los campos de atributos principales listados para Bloques.shp?",
    "Cual es el extent reportado para Bloques.shp (xmin, ymin, xmax, ymax)?",
    "Cual es la compania, el pozo, el campo y el UWI/API para CANO NEGRO 1?",
    "Cual es el rango de profundidad MD (inicio y fin) y el paso de muestreo de CANO NEGRO 1?",
    "Cual es el valor nulo y cuantas curvas se reportan para CANO NEGRO 1?",
    "Enumera al menos 10 curvas del pozo CANO NEGRO 1 con sus unidades.",
    "Que nombres de pozos aparecen en la carpeta LAS Files de INF_VALLE_LUNAR segun la metadata ingestada?",
    "Segun la metadata de LAS de Valle Lunar, en que pais y provincia/estado estan ubicados los pozos?",
]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Ejecuta preguntas GIS/LAS contra rag-server y guarda respuestas con citas."
    )
    p.add_argument(
        "--rag-url",
        default="http://localhost:8081/v1",
        help="Base URL del rag-server con /v1.",
    )
    p.add_argument(
        "--collections",
        default="gis_metadata,well_logs",
        help="Colecciones separadas por coma.",
    )
    p.add_argument(
        "--questions-file",
        default="/home/user/ingesta/questions/gis_las_10.txt",
        help="Archivo de preguntas (una por linea).",
    )
    p.add_argument(
        "--max-questions",
        type=int,
        default=0,
        help="Maximo de preguntas a ejecutar (0 = todas).",
    )
    p.add_argument(
        "--max-tokens",
        type=int,
        default=450,
        help="Max tokens por respuesta.",
    )
    p.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        help="Temperatura de la respuesta.",
    )
    p.add_argument(
        "--timeout",
        type=int,
        default=240,
        help="Timeout HTTP en segundos por pregunta.",
    )
    p.add_argument(
        "--output-json",
        default="",
        help="Ruta de salida JSON (opcional).",
    )
    p.add_argument(
        "--output-md",
        default="",
        help="Ruta de salida Markdown (opcional).",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Solo imprime preguntas, no consulta el RAG.",
    )
    return p.parse_args()


def load_questions(path: Path) -> List[str]:
    if not path.exists():
        return DEFAULT_QUESTIONS
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    out = []
    for line in lines:
        q = line.strip()
        if not q or q.startswith("#"):
            continue
        out.append(q)
    return out or DEFAULT_QUESTIONS


def check_health(base_url: str, timeout: int) -> None:
    url = f"{base_url}/health"
    r = requests.get(url, params={"check_dependencies": True}, timeout=timeout)
    r.raise_for_status()


def parse_event_stream(body: str) -> Tuple[str, Optional[Dict[str, Any]]]:
    parts: List[str] = []
    citations: Optional[Dict[str, Any]] = None

    for raw in body.splitlines():
        line = raw.strip()
        if not line.startswith("data:"):
            continue
        payload = line[len("data:") :].strip()
        if not payload or payload == "[DONE]":
            continue
        try:
            obj = json.loads(payload)
        except Exception:
            continue

        choices = obj.get("choices") or []
        if choices:
            delta = choices[0].get("delta") or {}
            if isinstance(delta.get("content"), str):
                parts.append(delta["content"])

            msg = choices[0].get("message") or {}
            if isinstance(msg.get("content"), str) and not parts:
                parts.append(msg["content"])

        c = obj.get("citations")
        if isinstance(c, dict):
            citations = c

    return "".join(parts).strip(), citations


def parse_response(resp: requests.Response) -> Tuple[str, Optional[Dict[str, Any]]]:
    ctype = (resp.headers.get("content-type") or "").lower()
    text = resp.text or ""

    if "text/event-stream" in ctype or text.lstrip().startswith("data:"):
        answer, citations = parse_event_stream(text)
        return answer, citations

    data = resp.json()
    answer = ""
    citations: Optional[Dict[str, Any]] = None

    choices = data.get("choices") or []
    if choices:
        msg = choices[0].get("message") or {}
        if isinstance(msg.get("content"), str):
            answer = msg["content"].strip()

    c = data.get("citations")
    if isinstance(c, dict):
        citations = c

    return answer, citations


def ask_rag(
    base_url: str,
    collections: List[str],
    question: str,
    max_tokens: int,
    temperature: float,
    timeout: int,
) -> Tuple[str, Optional[Dict[str, Any]], float]:
    payload = {
        "messages": [
            {
                "role": "system",
                "content": (
                    "Responde en espanol usando solo la base de conocimiento indicada. "
                    "Si no hay evidencia suficiente, dilo explicitamente."
                ),
            },
            {"role": "user", "content": question},
        ],
        "use_knowledge_base": True,
        "collection_names": collections,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }

    t0 = time.time()
    r = requests.post(f"{base_url}/chat/completions", json=payload, timeout=timeout)
    r.raise_for_status()
    answer, citations = parse_response(r)
    dt = time.time() - t0
    return answer, citations, dt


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


def ensure_out_paths(args: argparse.Namespace) -> Tuple[Path, Path]:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    json_path = Path(args.output_json) if args.output_json else Path(f"/home/user/ingesta/logs/preguntas_gis_las_{stamp}.json")
    md_path = Path(args.output_md) if args.output_md else Path(f"/home/user/ingesta/logs/preguntas_gis_las_{stamp}.md")
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    return json_path, md_path


def write_markdown(path: Path, rows: List[Dict[str, Any]], collections: List[str]) -> None:
    lines: List[str] = []
    lines.append("# Resultados de preguntas GIS/LAS")
    lines.append("")
    lines.append(f"Colecciones: {', '.join(collections)}")
    lines.append("")

    for row in rows:
        lines.append(f"## {row['index']}. {row['question']}")
        lines.append("")
        lines.append(f"- latencia_sec: {row['latency_sec']}")
        lines.append(f"- citas: {row['citations_count']}")
        if row.get("error"):
            lines.append(f"- error: {row['error']}")
            lines.append("")
        else:
            lines.append("")
            lines.append(row.get("answer", ""))
            lines.append("")

    path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    collections = [c.strip() for c in args.collections.split(",") if c.strip()]
    questions = load_questions(Path(args.questions_file))

    if args.max_questions > 0:
        questions = questions[: args.max_questions]

    if not questions:
        raise RuntimeError("No hay preguntas para ejecutar.")

    print(f"RAG URL: {args.rag_url}")
    print(f"Colecciones: {collections}")
    print(f"Preguntas: {len(questions)}")

    if args.dry_run:
        for i, q in enumerate(questions, start=1):
            print(f"[{i}] {q}")
        return

    check_health(args.rag_url, timeout=min(args.timeout, 30))

    rows: List[Dict[str, Any]] = []
    ok = 0
    fail = 0

    for i, q in enumerate(questions, start=1):
        print(f"[{i}/{len(questions)}] Pregunta: {q}")
        try:
            answer, cites, dt = ask_rag(
                base_url=args.rag_url,
                collections=collections,
                question=q,
                max_tokens=args.max_tokens,
                temperature=args.temperature,
                timeout=args.timeout,
            )
            ccount = citations_count(cites)
            print(f"  -> OK ({dt:.2f}s, citas={ccount})")
            rows.append(
                {
                    "index": i,
                    "question": q,
                    "answer": answer,
                    "citations_count": ccount,
                    "citations": cites or {},
                    "latency_sec": round(dt, 3),
                    "error": "",
                }
            )
            ok += 1
        except Exception as exc:
            print(f"  -> ERROR: {exc}")
            rows.append(
                {
                    "index": i,
                    "question": q,
                    "answer": "",
                    "citations_count": 0,
                    "citations": {},
                    "latency_sec": 0,
                    "error": str(exc),
                }
            )
            fail += 1

    json_path, md_path = ensure_out_paths(args)
    json_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    write_markdown(md_path, rows, collections)

    print("Resumen:")
    print(f"  OK: {ok}")
    print(f"  ERROR: {fail}")
    print(f"  JSON: {json_path}")
    print(f"  MD: {md_path}")


if __name__ == "__main__":
    main()
