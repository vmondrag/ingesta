#!/usr/bin/env python3
"""Diagnóstico: captura la respuesta CRUDA del RAG server para analizar
dónde están las citas/contexto y por qué citations retorna vacío.

Ejecuta 1 pregunta y guarda el response completo (headers + body) en JSON.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import requests

RAG_URL = "http://localhost:8081/v1"
COLLECTIONS = ["docs_content", "gis_metadata", "well_logs"]
TEST_QUESTION = (
    "¿Cuál fue el objeto del contrato ANH 035 de 2008 y qué métodos geofísicos "
    "se ejecutaron? Responde con citas."
)

OUT_PATH = Path("/home/user/ingesta/logs/diagnostico_citas_raw.json")


def main() -> None:
    print("=== Diagnóstico de citas RAG ===\n")

    # 1. Health check
    print("[1] Health check...")
    try:
        r = requests.get(f"{RAG_URL}/health", params={"check_dependencies": True}, timeout=30)
        r.raise_for_status()
        health = r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text
        print(f"    OK: {health}\n")
    except Exception as exc:
        print(f"    ERROR: {exc}")
        print("    El RAG server no responde. Verifica que esté corriendo.")
        sys.exit(1)

    results = {}

    # 2. Request SIN include_citations (comportamiento actual)
    print("[2] Request SIN include_citations (actual)...")
    payload_base = {
        "messages": [
            {"role": "system", "content": "Responde en español técnico con citas de fuentes."},
            {"role": "user", "content": TEST_QUESTION},
        ],
        "use_knowledge_base": True,
        "collection_names": COLLECTIONS,
        "max_tokens": 600,
        "temperature": 0.0,
    }

    try:
        t0 = time.time()
        r = requests.post(f"{RAG_URL}/chat/completions", json=payload_base, timeout=120)
        dt = time.time() - t0
        results["sin_include_citations"] = {
            "status_code": r.status_code,
            "headers": dict(r.headers),
            "content_type": r.headers.get("content-type", ""),
            "latency_sec": round(dt, 3),
            "body_raw": r.text[:8000],
            "body_parsed": None,
        }
        try:
            results["sin_include_citations"]["body_parsed"] = r.json()
        except Exception:
            pass
        print(f"    Status: {r.status_code}, Content-Type: {r.headers.get('content-type')}")
        print(f"    Latency: {dt:.2f}s")
        print(f"    Body length: {len(r.text)} chars")

        # Analizar dónde están las citas
        body = r.text
        for key in ["citations", "context", "references", "sources", "documents",
                     "annotations", "metadata", "retrieval"]:
            if key in body.lower():
                print(f"    >>> Campo '{key}' ENCONTRADO en response body")
    except Exception as exc:
        print(f"    ERROR: {exc}")
        results["sin_include_citations"] = {"error": str(exc)}

    # 3. Request CON include_citations=true
    print("\n[3] Request CON include_citations=true...")
    payload_with_citations = {**payload_base, "include_citations": True}
    try:
        t0 = time.time()
        r = requests.post(f"{RAG_URL}/chat/completions", json=payload_with_citations, timeout=120)
        dt = time.time() - t0
        results["con_include_citations"] = {
            "status_code": r.status_code,
            "headers": dict(r.headers),
            "content_type": r.headers.get("content-type", ""),
            "latency_sec": round(dt, 3),
            "body_raw": r.text[:8000],
            "body_parsed": None,
        }
        try:
            results["con_include_citations"]["body_parsed"] = r.json()
        except Exception:
            pass
        print(f"    Status: {r.status_code}")
        print(f"    Latency: {dt:.2f}s")
    except Exception as exc:
        print(f"    ERROR: {exc}")
        results["con_include_citations"] = {"error": str(exc)}

    # 4. Request CON stream=false explícito
    print("\n[4] Request CON stream=false (forzar JSON, no SSE)...")
    payload_no_stream = {**payload_base, "stream": False}
    try:
        t0 = time.time()
        r = requests.post(f"{RAG_URL}/chat/completions", json=payload_no_stream, timeout=120)
        dt = time.time() - t0
        results["stream_false"] = {
            "status_code": r.status_code,
            "headers": dict(r.headers),
            "content_type": r.headers.get("content-type", ""),
            "latency_sec": round(dt, 3),
            "body_raw": r.text[:8000],
            "body_parsed": None,
        }
        try:
            parsed = r.json()
            results["stream_false"]["body_parsed"] = parsed

            # Inspección profunda de la estructura
            print(f"    Status: {r.status_code}")
            print(f"    Top-level keys: {list(parsed.keys()) if isinstance(parsed, dict) else 'not dict'}")
            if isinstance(parsed, dict):
                for k, v in parsed.items():
                    if k == "choices" and isinstance(v, list) and v:
                        choice = v[0]
                        print(f"    choices[0] keys: {list(choice.keys()) if isinstance(choice, dict) else type(choice)}")
                        msg = choice.get("message", {})
                        if isinstance(msg, dict):
                            print(f"    choices[0].message keys: {list(msg.keys())}")
                            for mk, mv in msg.items():
                                if mk != "content":
                                    print(f"      .message.{mk}: {type(mv).__name__} = {str(mv)[:200]}")
                    elif k != "choices":
                        print(f"    {k}: {type(v).__name__} = {str(v)[:200]}")
        except Exception:
            print(f"    Body (no JSON): {r.text[:500]}")
    except Exception as exc:
        print(f"    ERROR: {exc}")
        results["stream_false"] = {"error": str(exc)}

    # 5. Request CON stream=true (SSE) para inspeccionar eventos
    print("\n[5] Request CON stream=true (SSE)...")
    payload_stream = {**payload_base, "stream": True}
    try:
        t0 = time.time()
        r = requests.post(f"{RAG_URL}/chat/completions", json=payload_stream, timeout=120)
        dt = time.time() - t0

        sse_events = []
        for raw_line in r.text.splitlines():
            line = raw_line.strip()
            if not line.startswith("data:"):
                continue
            payload_str = line[len("data:"):].strip()
            if not payload_str or payload_str == "[DONE]":
                continue
            try:
                obj = json.loads(payload_str)
                sse_events.append(obj)
            except Exception:
                sse_events.append({"_raw": payload_str[:500]})

        # Analizar último evento (a menudo contiene citas)
        results["stream_true"] = {
            "status_code": r.status_code,
            "headers": dict(r.headers),
            "latency_sec": round(dt, 3),
            "total_sse_events": len(sse_events),
            "first_event_keys": list(sse_events[0].keys()) if sse_events else [],
            "last_event_keys": list(sse_events[-1].keys()) if sse_events else [],
            "last_event": sse_events[-1] if sse_events else None,
            "events_with_citations_key": [
                i for i, e in enumerate(sse_events) if "citations" in e
            ],
            "events_with_context_key": [
                i for i, e in enumerate(sse_events) if "context" in e
            ],
            "events_with_references_key": [
                i for i, e in enumerate(sse_events) if "references" in e
            ],
        }

        print(f"    Status: {r.status_code}")
        print(f"    Total SSE events: {len(sse_events)}")
        if sse_events:
            print(f"    First event keys: {list(sse_events[0].keys())}")
            print(f"    Last event keys: {list(sse_events[-1].keys())}")
            print(f"    Events with 'citations': {results['stream_true']['events_with_citations_key']}")
            print(f"    Events with 'context': {results['stream_true']['events_with_context_key']}")
            print(f"    Events with 'references': {results['stream_true']['events_with_references_key']}")

            # Inspección profunda del último evento
            last = sse_events[-1]
            if isinstance(last, dict):
                choices = last.get("choices", [])
                if choices and isinstance(choices[0], dict):
                    ch = choices[0]
                    print(f"    Last event choices[0] keys: {list(ch.keys())}")
                    delta = ch.get("delta", {})
                    if isinstance(delta, dict) and len(delta) > 0:
                        print(f"    Last delta keys: {list(delta.keys())}")
                    msg = ch.get("message", {})
                    if isinstance(msg, dict) and len(msg) > 0:
                        print(f"    Last message keys: {list(msg.keys())}")
    except Exception as exc:
        print(f"    ERROR: {exc}")
        results["stream_true"] = {"error": str(exc)}

    # Guardar todo
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(results, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"\n=== Diagnóstico guardado en: {OUT_PATH} ===")
    print("Revisa el archivo JSON para ver la estructura completa de las respuestas.")


if __name__ == "__main__":
    main()
