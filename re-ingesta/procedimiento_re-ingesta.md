# Procedimiento de Re-Ingesta de Contratos

**Autor:** Claude Code (Opus 4.6)
**Fecha:** 2026-03-11
**Version:** 1.0
**Servidor:** serverbien (192.168.60.52)

---

## 1. Arquitectura del Sistema de Ingesta

El sistema NIM RAG tiene 3 capas de almacenamiento que deben mantenerse sincronizadas al hacer re-ingesta:

```
+-----------------------+     +------------------+     +----------------+
|   Staging (disco)     | --> | Ingestor-Server  | --> |    Milvus      |
|   /home/user/ingesta/ |     | (8082) + MinIO   |     |  (19530)       |
|   staging/*.txt       |     | /tmp-data/       |     |  vectores +    |
|                       |     | uploaded_files/  |     |  metadata      |
+-----------------------+     +------------------+     +----------------+
```

**Importante:** Milvus almacena vectores + metadata, pero el Ingestor-Server mantiene un **registro interno** de archivos ya subidos en `/tmp-data/uploaded_files/`. Esto significa:

- Si eliminas un doc de **Milvus** directamente (via pymilvus), el ingestor aun lo recuerda
- Al intentar re-subir con `POST /documents`, dira: **"Document already exists. Use PATCH /documents"**
- La solucion correcta es usar **`PATCH /documents`** (update) en vez de `POST /documents` (create)

---

## 2. Escenarios de Re-Ingesta

### 2.1 Corregir metadata de un contrato ya ingestado

**Ejemplo:** Reclasificar 19 docs de `contract_id=unknown` a `contract_id=CBM`

**Metodo:** `PATCH /documents` (reemplaza el doc completo con metadata nueva)

### 2.2 Re-ingestar un contrato completo desde cero

**Ejemplo:** Borrar todo lo de 463_2021 y reprocesarlo

**Metodo:** `DELETE /documents` + `POST /documents`

### 2.3 Agregar archivos nuevos a un contrato existente

**Ejemplo:** Se agrega un PDF nuevo al directorio del contrato

**Metodo:** Ejecutar el pipeline VLLM solo para los nuevos archivos + `POST /documents`

---

## 3. Procedimiento Paso a Paso

### 3.1 Preparacion

#### 3.1.1 Identificar que se va a re-ingestar

```bash
# Ver contratos actuales en Milvus
python3 << 'PYEOF'
from pymilvus import connections, Collection
import json

connections.connect("default", host="localhost", port="19530")
col = Collection("docs_visual_interpretation")
col.load()

# Muestra de contract_ids
results = col.query(expr='pk > 0', output_fields=["content_metadata"], limit=1000)
cids = {}
for r in results:
    meta = r['content_metadata']
    if isinstance(meta, str):
        meta = json.loads(meta)
    cid = meta.get('contract_id', '?')
    cids[cid] = cids.get(cid, 0) + 1

for c, n in sorted(cids.items(), key=lambda x: -x[1]):
    print(f"  {c}: {n} docs")
PYEOF
```

#### 3.1.2 Verificar archivos staged

```bash
# Los archivos staged deben existir en:
ls /home/user/ingesta/staging/docs_visual_interpretation/ | grep "NOMBRE_CONTRATO" | wc -l
```

#### 3.1.3 Verificar servicios activos

```bash
# Todos deben estar UP
docker ps --format "table {{.Names}}\t{{.Status}}" | grep -E "ingestor|milvus|embedding|nim-llm"
```

---

### 3.2 Escenario A: Corregir Metadata (PATCH)

Este es el escenario mas comun. Se usa cuando los documentos ya estan ingestados pero con metadata incorrecta (contract_id, domain, contract_name).

#### Paso 1: Corregir metadata en los archivos staged

```bash
# Editar los archivos .txt en staging para corregir el frontmatter YAML
# Los archivos tienen un header como:
#   contract_id: "UNKNOWN"
#   domain: "generic"
#
# Cambiar a:
#   contract_id: "CBM"
#   domain: "well_drilling"

# Script para correccion masiva:
python3 << 'PYEOF'
import glob

staging = '/home/user/ingesta/staging/docs_visual_interpretation/'
# Ajustar patron segun contrato
files = glob.glob(staging + 'NOMBRE_PATRON*.txt')

for fpath in files:
    with open(fpath, 'r') as f:
        content = f.read()

    content = content.replace('contract_id: "UNKNOWN"', 'contract_id: "NUEVO_ID"')
    content = content.replace('domain: "generic"', 'domain: "nuevo_domain"')

    with open(fpath, 'w') as f:
        f.write(content)
    print(f"  FIXED: {fpath.split('/')[-1][:60]}")
PYEOF
```

#### Paso 2: Re-ingestar via PATCH /documents

```bash
python3 << 'PYEOF'
import requests, os, json, time, glob

staging = '/home/user/ingesta/staging/docs_visual_interpretation/'
files = glob.glob(staging + 'NOMBRE_PATRON*.txt')  # Ajustar patron

INGESTOR = 'http://localhost:8082'
ok = fail = 0

for fpath in files:
    fname = os.path.basename(fpath)

    data = json.dumps({
        "collection_name": "docs_visual_interpretation",
        "blocking": False,
        "split_options": {"chunk_size": 700, "chunk_overlap": 120},
        "custom_metadata": [{
            "filename": fname,
            "metadata": {
                "contract_id": "NUEVO_CONTRACT_ID",
                "domain": "NUEVO_DOMAIN",
                "contract_name": "NUEVO_CONTRACT_NAME"
            }
        }],
        "generate_summary": False
    })

    with open(fpath, 'rb') as f:
        # PATCH = actualizar documento existente
        resp = requests.patch(
            f'{INGESTOR}/documents',
            files={'documents': (fname, f, 'text/plain')},
            data={'data': data},
            timeout=120
        )

    if resp.status_code == 200:
        task_id = resp.json().get('task_id', '')
        # Esperar resultado
        for _ in range(30):
            time.sleep(3)
            sr = requests.get(f'{INGESTOR}/status?task_id={task_id}', timeout=10)
            sd = sr.json()
            if sd.get('state') == 'FINISHED':
                ok += 1
                print(f"  OK [{ok}] {fname[:55]}")
                break
            elif sd.get('state') == 'FAILED':
                fail += 1
                print(f"  FAIL {fname[:55]}")
                break
    else:
        fail += 1
        print(f"  HTTP {resp.status_code} {fname[:55]}")

print(f"\nResultado: OK={ok} FAIL={fail}")
PYEOF
```

#### Paso 3: Verificar en Milvus

```bash
python3 << 'PYEOF'
from pymilvus import connections, Collection
import json

connections.connect("default", host="localhost", port="19530")
col = Collection("docs_visual_interpretation")
col.release()  # Forzar reload para ver datos nuevos
col.load()

results = col.query(
    expr='content_metadata like "%NUEVO_CONTRACT_ID%"',
    output_fields=["pk", "content_metadata"],
    limit=50
)
print(f"Docs con nuevo contract_id: {len(results)}")
PYEOF
```

---

### 3.3 Escenario B: Borrar y Re-ingestar un Contrato Completo

Usar cuando se necesita eliminar todo lo de un contrato y volver a procesarlo.

#### Paso 1: Eliminar del Ingestor (MinIO + Milvus)

```bash
python3 << 'PYEOF'
import requests, json

INGESTOR = 'http://localhost:8082'
COLLECTION = 'docs_visual_interpretation'

# Listar documentos del contrato
resp = requests.get(
    f'{INGESTOR}/documents',
    params={'collection_name': COLLECTION},
    timeout=30
)
docs = resp.json()

# Filtrar por contrato (ajustar segun caso)
# NOTA: La API puede no soportar filtro por metadata, verificar
print(f"Total docs en coleccion: {len(docs)}")
print(json.dumps(docs[:2], indent=2)[:500])
PYEOF
```

**Alternativa directa via Milvus** (si la API no permite filtrar):

```bash
python3 << 'PYEOF'
from pymilvus import connections, Collection
import json

connections.connect("default", host="localhost", port="19530")
col = Collection("docs_visual_interpretation")
col.load()

# Buscar todos los docs del contrato
CONTRACT = 'contract_id_a_eliminar'
results = col.query(
    expr=f'content_metadata like "%{CONTRACT}%"',
    output_fields=["pk"],
    limit=10000
)

pks = [r['pk'] for r in results]
print(f"Docs a eliminar: {len(pks)}")

if pks:
    # Eliminar en lotes de 1000
    for i in range(0, len(pks), 1000):
        batch = pks[i:i+1000]
        col.delete(expr=f'pk in {batch}')
        print(f"  Eliminados {len(batch)} (lote {i//1000+1})")
    col.flush()
    print("Flush completado")
PYEOF
```

#### Paso 2: Limpiar archivos internos del Ingestor

```bash
# Los archivos cached en el ingestor-server estan en el volumen Docker
docker exec ingestor-server ls /tmp-data/uploaded_files/docs_visual_interpretation/ | grep "PATRON" | wc -l

# Para eliminarlos (permite POST en vez de PATCH):
docker exec ingestor-server bash -c 'rm /tmp-data/uploaded_files/docs_visual_interpretation/PATRON*.txt'
```

#### Paso 3: Re-ingestar con POST /documents

Usar el script `ingest_from_manifest.py`:

```bash
python3 /home/user/ingesta/scripts/ingest_from_manifest.py \
  --manifest /home/user/ingesta/manifests/MI_MANIFEST.csv \
  --collection docs_visual_interpretation \
  --contract-id MI_CONTRACT_ID \
  --domain MI_DOMAIN \
  --contract-name MI_CONTRACT_NAME \
  --enable-custom-metadata \
  --results-file /home/user/ingesta/logs/reingesta_FECHA.csv \
  --chunk-size 700 \
  --chunk-overlap 120
```

---

### 3.4 Escenario C: Re-ingestar desde el Pipeline Completo (Fases 1-6)

Usar cuando se quiere reprocesar un contrato o directorio desde cero, incluyendo la interpretacion VLLM.

#### Paso 1: Ejecutar Pipeline VLLM

```bash
cd /home/user/ingesta

# Configurar variables
export CONTRACT_DIR="/mnt/RepositorioGG/Contratos VT/NOMBRE_CONTRATO"
export VLLM_RETRY_COUNT=5
export VLLM_RETRY_DELAY=15

# Ejecutar (sobrevive desconexion SSH)
nohup bash scripts/run_vllm_pipeline.sh "$CONTRACT_DIR" \
  > logs/vllm_reingesta_$(date +%Y%m%d_%H%M%S).log 2>&1 &

echo "PID: $!"
```

#### Paso 2: Monitorear

```bash
tail -f /home/user/ingesta/logs/vllm_reingesta_*.log
```

#### Paso 3: Generar Manifest

El pipeline genera automaticamente el manifest en la Fase 5. Si necesitas generarlo manualmente:

```bash
python3 << 'PYEOF'
import csv, glob, hashlib, os

staging = '/home/user/ingesta/staging/docs_visual_interpretation/'
files = sorted(glob.glob(staging + 'PATRON*.txt'))

manifest_path = '/home/user/ingesta/manifests/reingesta_CONTRATO_manifest.csv'
with open(manifest_path, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['doc_id','source_path','staged_path','collection','doc_type','variant','contract','contract_id','domain'])
    for fpath in files:
        fname = os.path.basename(fpath)
        with open(fpath, 'rb') as fp:
            doc_id = hashlib.md5(fp.read()).hexdigest()
        w.writerow([
            doc_id,
            'SOURCE_PATH/' + fname,
            fpath,
            'docs_visual_interpretation',
            'docs_visual_interpretation',
            'compact',
            'CONTRACT_NAME',
            'CONTRACT_ID',
            'DOMAIN'
        ])

print(f"Manifest: {manifest_path} ({len(files)} registros)")
PYEOF
```

#### Paso 4: Ingestar al RAG

```bash
# Si es primera vez (POST):
python3 scripts/ingest_from_manifest.py \
  --manifest manifests/reingesta_CONTRATO_manifest.csv \
  --collection docs_visual_interpretation \
  --contract-id CONTRACT_ID \
  --domain DOMAIN \
  --contract-name CONTRACT_NAME \
  --enable-custom-metadata \
  --results-file logs/reingesta_CONTRATO_results.csv

# Si ya existe (PATCH) - ver Escenario A
```

---

## 4. Diferencia entre POST y PATCH

| Accion | Metodo | Endpoint | Cuando usar |
|--------|--------|----------|-------------|
| **Crear** | `POST` | `/documents` | Documento nuevo, nunca subido |
| **Actualizar** | `PATCH` | `/documents` | Documento ya existe en ingestor |
| **Eliminar** | `DELETE` | `/documents` | Borrar del ingestor + Milvus |

**Error comun:**

```
"Document X already exists. Use update document API instead."
```

Esto ocurre cuando se usa POST para un archivo que ya fue subido. Solucion: usar PATCH.

**Importante:** El registro del ingestor esta en `/tmp-data/uploaded_files/` (volumen Docker). Si borras directamente de Milvus via pymilvus, el ingestor aun recuerda el archivo. Para sincronizar:

```bash
# Opcion 1: Usar PATCH (recomendado)
# Opcion 2: Limpiar cache del ingestor
docker exec ingestor-server rm /tmp-data/uploaded_files/docs_visual_interpretation/ARCHIVO.txt
# Luego usar POST normalmente
```

---

## 5. Diferencia entre Eliminar de Milvus vs Eliminar del Ingestor

| Capa | Comando | Que elimina | Efecto |
|------|---------|-------------|--------|
| **Milvus** (pymilvus) | `col.delete(expr='pk in [...]')` | Solo vectores + metadata en Milvus | Ingestor aun recuerda el archivo |
| **Ingestor** (API) | `DELETE /documents` | MinIO + Milvus + cache interno | Limpieza completa |
| **Ingestor** (manual) | `docker exec rm /tmp-data/...` | Solo cache interno | Permite re-POST |

**Recomendacion:** Siempre usar la API del Ingestor (`DELETE` o `PATCH`) en vez de manipular Milvus directamente. Esto garantiza consistencia entre las 3 capas.

---

## 6. Estructura de Metadata en Milvus

Cada documento en la coleccion `docs_visual_interpretation` tiene estos campos:

| Campo | Tipo | Descripcion |
|-------|------|-------------|
| `pk` | int64 | Primary key (auto-generado) |
| `vector` | float[2048] | Embedding del texto (llama-3.2-nv-embedqa-1b-v2) |
| `source` | JSON | Info del archivo fuente |
| `content_metadata` | JSON | Metadata personalizada |
| `text` | varchar | Texto del chunk |

La `content_metadata` contiene:

```json
{
  "contract_id": "144_2014",
  "domain": "generic",
  "contract_name": "organizado_144_2014_ct_anh_coslimh2014",
  "filename": "archivo.p1.qwen3_vl_235b_cloud.visual.txt",
  "type": "text",
  "text_metadata": { ... },
  "hierarchy": { ... }
}
```

---

## 7. Dominios Validos

| Domain | Descripcion | Contratos ejemplo |
|--------|-------------|-------------------|
| `generic` | Informes generales, admin | 144_2014, 646_2023 |
| `well_drilling` | Pozos, registros, completacion | CBM |
| `geological_mapping` | Mapas geologicos, cartografia | 463_2021, 431_2020 |
| `seismic_acquisition` | Sismica 2D/3D, procesamiento | MULTICLIENTE |
| `onshore_geophysics` | Geofisica terrestre, gravimetria | 074_2005 |

---

## 8. Troubleshooting

### Error: "Document already exists"

```
Causa: POST a un archivo ya subido al ingestor
Solucion: Usar PATCH en vez de POST
```

### Error: FAIL con duration=0s y sin mensaje de error

```
Causa: Duplicado en el manifest (mismo doc_id procesado 2 veces)
Solucion: Deduplicar manifest antes de ingestar
  python3 -c "
  import csv
  rows = list(csv.DictReader(open('manifest.csv')))
  seen = set()
  unique = [r for r in rows if r['staged_path'] not in seen and not seen.add(r['staged_path'])]
  ..."
```

### Error: pymilvus delete exitoso pero POST falla

```
Causa: Milvus limpio pero ingestor cache intacto
Solucion: Usar PATCH, o limpiar cache:
  docker exec ingestor-server rm /tmp-data/uploaded_files/COLECCION/ARCHIVO.txt
```

### Error: HTTP 422 en /documents

```
Causa: Schema del body incorrecto
Solucion: Verificar que custom_metadata incluye "filename":
  {
    "custom_metadata": [{
      "filename": "nombre_archivo.txt",   <-- OBLIGATORIO
      "metadata": { "contract_id": "X", "domain": "Y", "contract_name": "Z" }
    }]
  }
```

### Error: Metadata aparece como null despues de re-ingesta

```
Causa: Se elimino de Milvus via pymilvus y se reinserto sin vectores
Solucion: Siempre usar la API del ingestor (PATCH /documents)
  que regenera embeddings y metadata automaticamente
```

---

## 9. Checklist de Re-Ingesta

```
[ ] Identificar contrato/archivos a re-ingestar
[ ] Verificar servicios activos (ingestor, milvus, embedding)
[ ] Determinar escenario (A: corregir metadata, B: borrar+reinsertar, C: pipeline completo)
[ ] Backup del manifest actual (.bak)
[ ] Ejecutar re-ingesta (PATCH o DELETE+POST)
[ ] Verificar resultado en logs
[ ] Verificar en Milvus (query por contract_id)
[ ] Actualizar manifest si aplica
[ ] Documentar en informe-ingestas/
```

---

## 10. Comandos Utiles de Referencia

```bash
# Ver colecciones en Milvus
python3 -c "from pymilvus import connections, utility; connections.connect('default',host='localhost',port='19530'); print(utility.list_collections())"

# Contar docs por coleccion
python3 -c "from pymilvus import connections, Collection; connections.connect('default',host='localhost',port='19530'); c=Collection('docs_visual_interpretation'); c.load(); print(c.num_entities)"

# Buscar texto en Milvus
python3 -c "from pymilvus import connections, Collection; connections.connect('default',host='localhost',port='19530'); c=Collection('docs_visual_interpretation'); c.load(); print(c.query(expr='text like \"%PALABRA%\"', output_fields=['pk','content_metadata'], limit=5))"

# Ver health del ingestor
curl -s http://localhost:8082/health | python3 -m json.tool

# Ver archivos cached del ingestor
docker exec ingestor-server ls /tmp-data/uploaded_files/docs_visual_interpretation/ | wc -l

# Logs del ingestor
docker logs ingestor-server --tail 50

# APIs disponibles
curl -s http://localhost:8082/openapi.json | python3 -c "import sys,json; [print(f'{m.upper()} {p}') for p,ms in json.load(sys.stdin)['paths'].items() for m in ms]"
```

---

## 11. Historial de Re-Ingestas

| Fecha | Contrato | Accion | Docs | Resultado |
|-------|----------|--------|-----:|-----------|
| 2026-03-11 | CBM (19 docs) | PATCH metadata unknown->CBM/well_drilling | 19 | 19/19 OK |
| 2026-03-11 | Manifest cleanup | Dedup por staged_path | 286 eliminados | 6230->5944 |
| 2026-03-11 | 023_2009 | Verificacion | 3 PDFs | Ya procesados (textual) |
