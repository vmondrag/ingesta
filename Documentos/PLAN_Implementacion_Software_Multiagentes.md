# Plan de Implementacion de Software Multiagentes para Ingesta RAG

Fecha: 2026-02-17
Base tecnica: `ingesta/PLAN_Ingesta_Multiagentes_Especializados.md`
Infraestructura: `RAG_Servcios_Puertos.md`

## 1. Objetivo

Implementar un sistema de ingesta multiagente por dominio geocientifico, con:
- Clasificacion automatica de contratos.
- Staging y manifiestos por contrato.
- Ingesta con metadatos `contract_id` y `domain`.
- Validacion automatica por dominio.
- Orquestacion de piloto (8 contratos) y batch (26 directorios).

## 2. Estado actual confirmado

Ya existe:
- Pipeline funcional single-contract en `ingesta/scripts/generate_staging.py` e `ingesta/scripts/ingest_from_manifest.py`.
- Scripts operativos de ejecucion total en `ingesta/scripts/run_ingesta_contenido_total.sh` y `ingesta/scripts/nohup_ingesta_total.sh`.
- Stack RAG levantado y saludable (`rag-server`, `ingestor-server`, NIM LLM/embeddings/reranker, Milvus, MinIO).

Falta implementar:
- Multi-contrato real.
- Clasificador de dominio.
- Normalizador Tier 2.
- Orquestador por agentes.
- Validador de calidad RAG por dominio.

## 3. Decision de despliegue LLM (Ollama local + cloud)

Recomendacion: **arquitectura hibrida local+cloud**.

Reglas:
- Local (primario): tareas de alto volumen y baja criticidad (clasificacion, normalizacion, ingesta, validacion rapida).
- Cloud (secundario): validaciones exigentes, preguntas complejas y fallback cuando local falle o quede saturado.
- Failover: si local excede latencia o error-rate, enrutar temporalmente a cloud.

Ventajas:
- Menor costo operacional en lotes grandes.
- Mejor resiliencia (continuidad ante caidas locales).
- Mejor calidad cuando se requiere razonamiento mas profundo.

Politica de seguridad:
- No guardar API keys en Markdown ni en Git.
- Mover `OLLAMA_API_KEY` a `.env`/secret manager y rotar la clave actual.

## 4. Arquitectura de software a implementar

## 4.1 Componentes nuevos
- `ingesta/scripts/classify_contracts.py`
- `ingesta/scripts/normalize_tier2.py`
- `ingesta/scripts/orchestrate_multi.py`
- `ingesta/scripts/validate_ingesta.py`
- `ingesta/scripts/run_piloto.sh`
- `ingesta/scripts/run_batch_completo.sh`

## 4.2 Componentes a modificar
- `ingesta/scripts/generate_staging.py`
- `ingesta/scripts/ingest_from_manifest.py`
- `ingesta/scripts/run_ingesta_contenido_total.sh`
- `ingesta/scripts/nohup_ingesta_total.sh`
- `ingesta/README.md`

## 4.3 Configuracion nueva
- `ingesta/config/domains.json`
- `ingesta/config/agents/*.json` (8 agentes)
- `ingesta/config/model_routing.json` (local/cloud)
- `ingesta/config/pilot_contracts.txt`

## 5. Plan por fases

## Fase 0 - Hardening base (1 dia)
- Crear `ingesta/config/` y contratos de configuracion.
- Estandarizar logging JSON y codigos de salida.
- Agregar `--dry-run` consistente en scripts nuevos.

Criterio de salida:
- Configs cargan sin error.
- Logs legibles en `ingesta/logs/`.

## Fase 1 - Clasificacion y metadatos (2 dias)
- Implementar `classify_contracts.py` (rule-based: contratista + keywords + estructura).
- Extender `generate_staging.py` con:
  - `--contract-id`
  - `--domain`
  - `--contracts-file`
  - salida por contrato: `staging/{contract_id}/...` y `manifests/{contract_id}/...`
- Incluir header YAML con `contract`, `contract_id`, `domain`.

Criterio de salida:
- JSON de clasificacion para 26 directorios.
- Manifiestos por contrato generados correctamente.

## Fase 2 - Ingesta multi-contrato (2 dias)
- Extender `ingest_from_manifest.py` para:
  - `custom_metadata` por documento (`contract_id`, `domain`, `contract_name`).
  - soporte de chunking por dominio.
  - reintentos y resumen final por contrato.
- Ajustar scripts shell para iterar por lista de contratos.

Criterio de salida:
- Ingesta de 2 contratos de prueba con metadata filtrable desde RAG.

## Fase 3 - Tier 2 y normalizacion (2 dias)
- Implementar `normalize_tier2.py`:
  - convertir `.md` planos a formato equivalente a `.content.md`.
  - preservar trazabilidad a archivo original.
- Integrar normalizacion en orquestacion antes de staging.

Criterio de salida:
- 2 contratos Tier 2 del piloto procesan extremo a extremo.

## Fase 4 - Orquestador multiagente (3 dias)
- Implementar `orchestrate_multi.py`:
  - cola por prioridad (Tier 1 antes de Tier 2).
  - concurrencia controlada (inicial: 1 contrato en ingesta, 2 en staging).
  - asignacion de agente por dominio.
  - ejecucion `piloto` y `batch`.
- Crear `run_piloto.sh` y `run_batch_completo.sh`.

Criterio de salida:
- Piloto de 8 contratos ejecutable con un solo comando.

## Fase 5 - Validacion por dominio (2 dias)
- Implementar `validate_ingesta.py`:
  - banco de preguntas por dominio.
  - metrica compuesta (`exactitud`, `cobertura`, `riesgo_alucinacion`, `completitud`, `citas`).
  - umbral por agente.
- Integrar en pipeline post-ingesta.

Criterio de salida:
- Reporte por contrato con score y decision (`ok`, `reingestar`, `manual_review`).

## Fase 6 - Routing Ollama local/cloud (2 dias)
- Implementar cliente unificado LLM (`local_first`, `cloud_fallback`).
- Parametrizar modelos por tarea:
  - `ingesta_light`: local.
  - `validation_strict`: cloud preferido.
  - `fallback`: cloud.
- Circuit breaker y timeout por proveedor.

Criterio de salida:
- Simulacion de falla local continua con conmutacion automatica a cloud.

## 6. Orden de implementacion recomendado (ejecutable)

1. Fase 0
2. Fase 1
3. Fase 2
4. Fase 4 (sin validacion)
5. Fase 3
6. Fase 5
7. Fase 6

Motivo: habilita valor temprano (piloto funcionando) y agrega sofisticacion despues.

## 7. Pruebas minimas obligatorias

- Unitarias:
  - clasificacion de dominio (casos positivos y fallback).
  - parsing y headers YAML.
  - normalizacion Tier 2.
- Integracion:
  - staging -> ingesta -> consulta filtrada por `contract_id`.
  - piloto de 2 contratos Tier 1 + 1 Tier 2.
- Operacionales:
  - reanudacion por `--start-index`.
  - tolerancia a timeout y reintento.

## 8. Definicion de terminado (DoD)

- Piloto 8 contratos ejecutado con reporte final.
- >=95% exito de ingesta en Tier 1.
- Metadatos `contract_id` y `domain` disponibles en consultas RAG.
- Validacion por dominio automatizada y reproducible.
- Scripts documentados en `ingesta/README.md` y `ingesta/EJECUTA.md`.

## 9. Riesgos tecnicos y mitigaciones

- Riesgo: formatos Tier 2 irregulares.
  - Mitigacion: normalizador por plantillas + cola de excepciones manuales.
- Riesgo: degradacion por alta concurrencia.
  - Mitigacion: limites de concurrencia y backoff.
- Riesgo: mezcla de resultados entre contratos.
  - Mitigacion: metadata obligatoria y pruebas de filtro por contrato.
- Riesgo: fuga de credenciales.
  - Mitigacion: secretos fuera de repositorio y rotacion periodica.

## 10. Entregables de la iteracion 1 (proxima ejecucion)

- Scripts funcionales:
  - `classify_contracts.py`
  - `orchestrate_multi.py` (modo piloto)
  - cambios en `generate_staging.py`
  - cambios en `ingest_from_manifest.py`
- Config minima:
  - `domains.json`
  - `pilot_contracts.txt`
- Comando unico de piloto:
  - `bash ingesta/scripts/run_piloto.sh`
