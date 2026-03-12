#!/usr/bin/env python3
"""Evaluacion RAG Post-Ingesta VLLM Run 2 - 4 Contratos (25 totales)

Ejecuta banco de preguntas calibradas contra NIM RAG Nemotron-Super-49B
para medir calidad post-ingesta VLLM de los contratos Run 1 + Run 2.

Contratos evaluados:
- 144_2014 (COSLIMH2014): Slim-Hole, Sinu-San Jacinto (Run 2, 2071 docs)
- 646_2023 (UTINFORSEIS): Sismica (Run 2, 1780 docs)
- 225_2015 (GEOPROCESADOS): Geoprocesamiento (Run 2, 150 docs)
- 463_2021 (UPTC): Cartografia Geologica (Run 1, 323 docs)
"""
import json
import re
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

BASE_DIR = Path(__file__).parent
RAG_URL = "http://localhost:8081/v1"
COLLECTIONS = ["docs_visual_interpretation", "docs_content"]
MAX_TOKENS = 600
TEMPERATURE = 0.0
TIMEOUT = 300
PASS_THRESHOLD = 70.0

SYSTEM_PROMPT = (
    "Responde en espanol tecnico, con base exclusiva en la base de conocimiento del RAG. "
    "Incluye trazabilidad de fuentes/citas cuando exista evidencia. "
    "Al final de tu respuesta, lista las fuentes utilizadas con su nombre de archivo. "
    "Si no hay evidencia suficiente, dilo explicitamente."
)

CONTRACTS = [
    {"id": "144_2014", "name": "COSLIMH2014", "domain": "slim_hole_drilling",
     "collections": ["docs_visual_interpretation", "docs_content"],
     "docs_ingestados": 2071},
    {"id": "646_2023", "name": "UTINFORSEIS", "domain": "seismic_processing",
     "collections": ["docs_visual_interpretation", "docs_content"],
     "docs_ingestados": 1780},
    {"id": "225_2015", "name": "GEOPROCESADOS", "domain": "geoprocessing",
     "collections": ["docs_visual_interpretation", "docs_content"],
     "docs_ingestados": 150},
    {"id": "463_2021", "name": "UPTC", "domain": "geological_mapping",
     "collections": ["docs_visual_interpretation", "docs_content"],
     "docs_ingestados": 323},
]

UNCERTAINTY_MARKERS = [
    "no hay evidencia", "no se encontro", "insuficiente",
    "no disponible", "no se puede", "no tengo informacion",
    "no cuento con", "no se dispone",
]


def normalize_text(text: str) -> str:
    t = text.lower().strip()
    t = unicodedata.normalize("NFD", t)
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    t = re.sub(r"[^a-z0-9\s\-_/.:]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def load_questions(path: Path) -> List[str]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return [l.strip() for l in lines if l.strip() and not l.strip().startswith("#")]


def parse_sse_response(text: str) -> Tuple[str, Optional[Dict], Optional[dict]]:
    parts = []
    citations = None
    first_event = None
    for raw in text.splitlines():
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
            msg = choices[0].get("message") or {}
            content = delta.get("content") or msg.get("content")
            if isinstance(content, str):
                parts.append(content)
        if citations is None or citations.get("total_results", 0) == 0:
            c = obj.get("citations")
            if isinstance(c, dict) and c.get("total_results", 0) > 0:
                citations = c
    return "".join(parts).strip(), citations, first_event


def extract_inline_citations(answer: str) -> Dict:
    results = []
    seen = set()
    for m in re.finditer(r'([A-Za-z0-9_\-\s]+\.(?:pdf|txt|content|md|xlsx|csv|shp)(?:\.content)?)\b', answer, re.I):
        source = m.group(1).strip()
        if source not in seen and len(source) > 5:
            seen.add(source)
            results.append({"source": source, "type": "inline_filename"})
    ref_numbers = set(re.findall(r'\[(\d+)\]', answer))
    if not results and ref_numbers:
        for num in sorted(ref_numbers, key=int):
            results.append({"source": f"ref_{num}", "type": "inline_marker"})
    return {"total_results": len(results), "results": results, "extraction_method": "inline_fallback"}


def ask_rag(question: str, collections: List[str]) -> Tuple[str, Optional[Dict], float, Optional[dict]]:
    payload = {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        "use_knowledge_base": True,
        "collection_names": collections,
        "max_tokens": MAX_TOKENS,
        "temperature": TEMPERATURE,
        "stream": False,
        "include_citations": True,
    }
    t0 = time.time()
    r = requests.post(f"{RAG_URL}/chat/completions", json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    text = r.text or ""
    if "text/event-stream" in (r.headers.get("content-type") or "") or text.lstrip().startswith("data:"):
        answer, citations, raw = parse_sse_response(text)
    else:
        data = r.json()
        raw = data
        choices = data.get("choices") or []
        answer = ""
        if choices:
            msg = choices[0].get("message") or {}
            answer = (msg.get("content") or "").strip()
        citations = data.get("citations")
    dt = time.time() - t0
    if not citations or citations.get("total_results", 0) == 0:
        inline = extract_inline_citations(answer)
        if inline["total_results"] > 0:
            citations = inline
    return answer, citations, dt, raw


def citations_count(citations: Optional[Dict]) -> int:
    if not citations:
        return 0
    r = citations.get("results")
    if isinstance(r, list):
        return len(r)
    return citations.get("total_results", 0)


def score_response(answer: str, n_citations: int) -> Dict[str, float]:
    ans_norm = normalize_text(answer)
    words = len(ans_norm.split())

    # Cobertura: basada en longitud y riqueza
    length_score = min(100.0, (100.0 * words) / 80.0)

    # Citas
    if n_citations >= 3:
        citas = 100.0
    elif n_citations >= 1:
        citas = 70.0
    else:
        citas = 30.0

    # Riesgo alucinacion
    has_uncertainty = any(m in ans_norm for m in UNCERTAINTY_MARKERS)
    if n_citations >= 3:
        riesgo = 20.0
    elif n_citations >= 1:
        riesgo = 40.0
    else:
        riesgo = 70.0
    if has_uncertainty:
        riesgo -= 10.0
    if words > 200 and n_citations == 0:
        riesgo += 15.0
    if words < 15 and not has_uncertainty:
        riesgo += 15.0
    riesgo = max(0.0, min(100.0, riesgo))

    # Completitud
    completitud = min(100.0, 0.7 * length_score + 0.3 * citas)

    # Exactitud (proxy)
    exactitud = 0.40 * length_score + 0.35 * citas + 0.25 * (100.0 - riesgo)

    # Score total (formula estandar)
    total = (0.30 * exactitud + 0.20 * citas + 0.20 * length_score
             + 0.15 * (100.0 - riesgo) + 0.15 * completitud)

    passed = total >= PASS_THRESHOLD and n_citations >= 1

    return {
        "exactitud": round(exactitud, 2),
        "citas": round(citas, 2),
        "cobertura": round(length_score, 2),
        "riesgo_alucinacion": round(riesgo, 2),
        "completitud": round(completitud, 2),
        "score_total": round(total, 2),
        "words": words,
        "passed": passed,
    }


def evaluate_contract(contract: Dict) -> Dict:
    cid = contract["id"]
    q_file = BASE_DIR / cid / "preguntas.txt"
    out_dir = BASE_DIR / cid

    print(f"\n{'='*60}")
    print(f"Evaluando contrato: {cid} ({contract['name']})")
    print(f"Dominio: {contract['domain']}")
    print(f"Docs ingestados: {contract['docs_ingestados']}")
    print(f"Colecciones: {contract['collections']}")
    print(f"{'='*60}")

    questions = load_questions(q_file)
    results = []

    for i, q in enumerate(questions, 1):
        print(f"  [{i}/{len(questions)}] {q[:80]}...")
        try:
            answer, citations, dt, raw = ask_rag(q, contract["collections"])
            n_cites = citations_count(citations)
            scores = score_response(answer, n_cites)

            cite_sources = []
            if citations and isinstance(citations.get("results"), list):
                for c in citations["results"][:10]:
                    if isinstance(c, dict):
                        src = c.get("source") or c.get("document_name") or c.get("content", "")[:100]
                        cite_sources.append(str(src)[:200])

            result = {
                "index": i,
                "question": q,
                "answer": answer,
                "citations_count": n_cites,
                "citation_sources": cite_sources,
                "latency_sec": round(dt, 3),
                **scores,
            }
            results.append(result)
            status = "PASS" if scores["passed"] else "FAIL"
            print(f"    -> {status} (score={scores['score_total']}, citas={n_cites}, {dt:.1f}s, {scores['words']}w)")
        except Exception as e:
            print(f"    -> ERROR: {e}")
            results.append({
                "index": i, "question": q, "answer": "", "error": str(e),
                "citations_count": 0, "citation_sources": [],
                "latency_sec": 0, "exactitud": 0, "citas": 0, "cobertura": 0,
                "riesgo_alucinacion": 100, "completitud": 0, "score_total": 0,
                "words": 0, "passed": False,
            })

    # Compute contract-level metrics
    valid = [r for r in results if "error" not in r]
    n_total = len(results)
    n_passed = sum(1 for r in results if r.get("passed"))
    n_failed = n_total - n_passed

    def avg(key):
        vals = [r[key] for r in valid]
        return round(sum(vals) / len(vals), 2) if vals else 0.0

    metrics = {
        "contract_id": cid,
        "contract_name": contract["name"],
        "domain": contract["domain"],
        "docs_ingestados": contract["docs_ingestados"],
        "preguntas_total": n_total,
        "preguntas_aprobadas": n_passed,
        "preguntas_reprobadas": n_failed,
        "tasa_aprobacion": round(100.0 * n_passed / n_total, 1) if n_total else 0,
        "score_total_promedio": avg("score_total"),
        "exactitud_promedio": avg("exactitud"),
        "citas_promedio": avg("citas"),
        "cobertura_promedio": avg("cobertura"),
        "riesgo_alucinacion_promedio": avg("riesgo_alucinacion"),
        "completitud_promedio": avg("completitud"),
        "latencia_promedio_sec": avg("latency_sec"),
        "citations_promedio": avg("citations_count"),
    }

    # Save per-contract results
    (out_dir / "resultados.json").write_text(
        json.dumps({"metrics": metrics, "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    # Save per-contract markdown report
    write_contract_report(out_dir / "informe.md", contract, metrics, results)

    return metrics


def write_contract_report(path: Path, contract: Dict, metrics: Dict, results: List[Dict]):
    lines = []
    lines.append(f"# Informe Evaluacion RAG - Contrato {contract['id']} ({contract['name']})")
    lines.append(f"\n**Fecha:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"**Dominio:** {contract['domain']}")
    lines.append(f"**Docs ingestados:** {contract['docs_ingestados']}")
    lines.append(f"**Modelo LLM:** nvidia/llama-3.3-nemotron-super-49b-v1.5")
    lines.append(f"**Colecciones:** {', '.join(contract['collections'])}")
    lines.append("")
    lines.append("## Metricas Consolidadas")
    lines.append("")
    lines.append("| Metrica | Valor |")
    lines.append("|---------|-------|")
    lines.append(f"| Preguntas total | {metrics['preguntas_total']} |")
    lines.append(f"| Aprobadas (>=70%) | {metrics['preguntas_aprobadas']} ({metrics['tasa_aprobacion']}%) |")
    lines.append(f"| Score total promedio | **{metrics['score_total_promedio']}%** |")
    lines.append(f"| Exactitud | {metrics['exactitud_promedio']}% |")
    lines.append(f"| Citas | {metrics['citas_promedio']}% |")
    lines.append(f"| Cobertura | {metrics['cobertura_promedio']}% |")
    lines.append(f"| Riesgo alucinacion | {metrics['riesgo_alucinacion_promedio']}% |")
    lines.append(f"| Completitud | {metrics['completitud_promedio']}% |")
    lines.append(f"| Latencia promedio | {metrics['latencia_promedio_sec']}s |")
    lines.append(f"| Citas promedio/pregunta | {metrics['citations_promedio']} |")
    lines.append("")
    lines.append("## Matriz de Resultados")
    lines.append("")
    lines.append("| # | Score | Exactitud | Citas | Cobertura | Riesgo | Completitud | Citas_n | Lat(s) | Pass |")
    lines.append("|---|-------|-----------|-------|-----------|--------|-------------|---------|--------|------|")
    for r in results:
        p = "PASS" if r.get("passed") else "FAIL"
        lines.append(
            f"| {r['index']} | {r.get('score_total',0)} | {r.get('exactitud',0)} | "
            f"{r.get('citas',0)} | {r.get('cobertura',0)} | {r.get('riesgo_alucinacion',0)} | "
            f"{r.get('completitud',0)} | {r.get('citations_count',0)} | {r.get('latency_sec',0)} | {p} |"
        )
    lines.append("")
    lines.append("## Detalle por Pregunta")
    lines.append("")
    for r in results:
        p = "PASS" if r.get("passed") else "FAIL"
        lines.append(f"### Q{r['index']} [{p}] (Score: {r.get('score_total', 0)})")
        lines.append(f"\n**Pregunta:** {r['question']}")
        if r.get("error"):
            lines.append(f"\n**Error:** {r['error']}")
            lines.append("")
            continue
        lines.append(f"\n**Respuesta:** ({r.get('words',0)} palabras, {r.get('latency_sec',0)}s)")
        lines.append(f"\n{r.get('answer', 'Sin respuesta')}")
        if r.get("citation_sources"):
            lines.append(f"\n**Citas ({r['citations_count']}):**")
            for s in r["citation_sources"][:5]:
                lines.append(f"- {s[:150]}")
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


def write_consolidated_report(all_metrics: List[Dict], duration: float):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = BASE_DIR / "INFORME_CONSOLIDADO.md"

    n_total_q = sum(m["preguntas_total"] for m in all_metrics)
    n_passed_q = sum(m["preguntas_aprobadas"] for m in all_metrics)
    avg_score = round(sum(m["score_total_promedio"] for m in all_metrics) / len(all_metrics), 2) if all_metrics else 0

    lines = []
    lines.append("# INFORME CONSOLIDADO - Evaluacion RAG Post-Ingesta VLLM")
    lines.append(f"\n**Fecha:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"**Modelo:** nvidia/llama-3.3-nemotron-super-49b-v1.5")
    lines.append(f"**Pipeline RAG:** NVIDIA NIM (Milvus + NV-EmbedQA-1B-v2 + NV-RerankQA-1B-v2)")
    lines.append(f"**Duracion total evaluacion:** {round(duration, 1)}s")
    lines.append(f"**Contratos evaluados:** {len(all_metrics)}")
    lines.append(f"**Total preguntas:** {n_total_q}")
    lines.append(f"**Preguntas aprobadas:** {n_passed_q} ({round(100*n_passed_q/n_total_q, 1)}%)")
    lines.append(f"**Score promedio global:** {avg_score}%")
    lines.append(f"**Baseline anterior (80 Qs, 4 CTs):** 79.56%")
    lines.append("")

    lines.append("## 1. Resumen por Contrato")
    lines.append("")
    lines.append("| Contrato | Dominio | Docs | Preguntas | Aprobadas | Score | Exactitud | Citas | Cobertura | Riesgo Aluc. | Completitud |")
    lines.append("|----------|---------|-----:|:---------:|:---------:|:-----:|:---------:|:-----:|:---------:|:------------:|:-----------:|")
    for m in all_metrics:
        lines.append(
            f"| **{m['contract_id']}** ({m['contract_name']}) | {m['domain']} | {m['docs_ingestados']} | "
            f"{m['preguntas_total']} | {m['preguntas_aprobadas']} ({m['tasa_aprobacion']}%) | "
            f"**{m['score_total_promedio']}%** | {m['exactitud_promedio']}% | {m['citas_promedio']}% | "
            f"{m['cobertura_promedio']}% | {m['riesgo_alucinacion_promedio']}% | {m['completitud_promedio']}% |"
        )
    lines.append("")

    lines.append("## 2. Criterios de Evaluacion")
    lines.append("")
    lines.append("### Formula de Scoring")
    lines.append("```")
    lines.append("Score = 0.30*Exactitud + 0.20*Citas + 0.20*Cobertura + 0.15*(100-Riesgo) + 0.15*Completitud")
    lines.append("```")
    lines.append("")
    lines.append("### Umbrales de Aprobacion")
    lines.append("")
    lines.append("| Criterio | Umbral |")
    lines.append("|----------|--------|")
    lines.append(f"| Score total por pregunta | >= {PASS_THRESHOLD}% |")
    lines.append("| Citas minimas por pregunta | >= 1 |")
    lines.append("| Score promedio por contrato | >= 75% |")
    lines.append("| Tasa aprobacion por contrato | >= 80% |")
    lines.append("")

    lines.append("### Dimensiones Evaluadas")
    lines.append("")
    lines.append("| Dimension | Peso | Descripcion |")
    lines.append("|-----------|:----:|-------------|")
    lines.append("| Exactitud | 30% | Proxy de precision factual basado en riqueza + citas + bajo riesgo |")
    lines.append("| Citas | 20% | Trazabilidad a documentos fuente del RAG |")
    lines.append("| Cobertura | 20% | Extension y detalle de la respuesta |")
    lines.append("| Riesgo alucinacion | 15% | Penaliza respuestas sin citas o con marcadores de incertidumbre |")
    lines.append("| Completitud | 15% | Profundidad combinada (longitud + citas) |")
    lines.append("")

    lines.append("### Criterios de Calibracion de Preguntas")
    lines.append("")
    lines.append("Las preguntas fueron calibradas para:")
    lines.append("1. **Evaluar capacidades del RAG textual** de forma justa (documentos SI ingestados)")
    lines.append("2. **No depender exclusivamente de contenido visual** (mapas, figuras, secciones)")
    lines.append("3. **Eliminar sesgo de ingesta incompleta** - solo contratos con ingesta exitosa")
    lines.append("4. **Cubrir obligaciones contractuales BIEN** del agente energetico de IA:")
    lines.append("   - Extraccion de datos contractuales y tecnicos")
    lines.append("   - Recuperacion de informacion geologica/geofisica")
    lines.append("   - Trazabilidad de fuentes documentales")
    lines.append("   - Sintesis de hallazgos y recomendaciones")
    lines.append("   - Cobertura multi-dominio (perforacion, sismica, cartografia, geoprocesamiento)")
    lines.append("")

    lines.append("## 3. Comparativa con Baseline")
    lines.append("")
    lines.append("| Metrica | Baseline (Feb 2026) | Post-VLLM (Mar 2026) | Delta |")
    lines.append("|---------|:-------------------:|:--------------------:|:-----:|")
    lines.append(f"| Score promedio | 79.56% | {avg_score}% | {round(avg_score - 79.56, 2):+.2f} |")
    lines.append(f"| Preguntas evaluadas | 80 (4 CTs) | {n_total_q} ({len(all_metrics)} CTs) | +{n_total_q - 80} |")
    lines.append(f"| Tasa aprobacion | 82.5% | {round(100*n_passed_q/n_total_q, 1)}% | {round(100*n_passed_q/n_total_q - 82.5, 1):+.1f} |")
    lines.append(f"| Contratos evaluados | 4 | {len(all_metrics)} | +{len(all_metrics) - 4} |")
    lines.append(f"| Coleccion visual | No | Si (VLLM Qwen3-VL) | Nuevo |")
    lines.append("")

    lines.append("## 4. Archivos Generados")
    lines.append("")
    lines.append("| Archivo | Descripcion |")
    lines.append("|---------|-------------|")
    for m in all_metrics:
        cid = m["contract_id"]
        lines.append(f"| `{cid}/preguntas.txt` | Banco de preguntas calibradas |")
        lines.append(f"| `{cid}/resultados.json` | Resultados detallados (preguntas + respuestas + metricas) |")
        lines.append(f"| `{cid}/informe.md` | Informe individual del contrato |")
    lines.append(f"| `INFORME_CONSOLIDADO.md` | Este informe |")
    lines.append(f"| `metricas_globales.json` | Metricas consolidadas en JSON |")
    lines.append("")

    lines.append("---")
    lines.append(f"\n*Generado automaticamente por run_eval.py - {datetime.now().strftime('%Y-%m-%d %H:%M')}*")

    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nInforme consolidado: {report_path}")

    # JSON global
    global_json = {
        "fecha": datetime.now().isoformat(),
        "modelo": "nvidia/llama-3.3-nemotron-super-49b-v1.5",
        "duracion_total_sec": round(duration, 1),
        "preguntas_total": n_total_q,
        "preguntas_aprobadas": n_passed_q,
        "score_promedio_global": avg_score,
        "baseline_anterior": 79.56,
        "contratos": all_metrics,
    }
    (BASE_DIR / "metricas_globales.json").write_text(
        json.dumps(global_json, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def main():
    print("="*60)
    print("EVALUACION RAG POST-INGESTA VLLM - Run 2 (4 Contratos)")
    print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"RAG: {RAG_URL}")
    print(f"Modelo: nvidia/llama-3.3-nemotron-super-49b-v1.5")
    print("="*60)

    # Health check
    r = requests.get(f"{RAG_URL}/health", params={"check_dependencies": True}, timeout=30)
    r.raise_for_status()
    print("RAG server: UP")

    t_start = time.time()
    all_metrics = []

    for contract in CONTRACTS:
        metrics = evaluate_contract(contract)
        all_metrics.append(metrics)
        print(f"\n  >> {contract['id']}: Score={metrics['score_total_promedio']}%, "
              f"Aprobadas={metrics['preguntas_aprobadas']}/{metrics['preguntas_total']} "
              f"({metrics['tasa_aprobacion']}%)")

    duration = time.time() - t_start
    write_consolidated_report(all_metrics, duration)

    print("\n" + "="*60)
    print("RESUMEN GLOBAL")
    print("="*60)
    for m in all_metrics:
        print(f"  {m['contract_id']:>12} ({m['contract_name']:>15}): "
              f"Score={m['score_total_promedio']:>6.2f}%  "
              f"Aprobadas={m['preguntas_aprobadas']}/{m['preguntas_total']} "
              f"({m['tasa_aprobacion']}%)")

    avg_score = sum(m["score_total_promedio"] for m in all_metrics) / len(all_metrics)
    print(f"\n  {'PROMEDIO GLOBAL':>30}: {avg_score:.2f}%")
    print(f"  {'BASELINE ANTERIOR':>30}: 79.56%")
    print(f"  {'DELTA':>30}: {avg_score - 79.56:+.2f}")
    print("="*60)


if __name__ == "__main__":
    main()
