#!/usr/bin/env python3
"""Re-insert CBM docs into Milvus with embeddings from NIM."""
import glob, json, requests
from pymilvus import connections, Collection

EMBED_URL = "http://localhost:9080/v1/embeddings"
EMBED_MODEL = "nvidia/llama-3.2-nv-embedqa-1b-v2"
STAGING = "/home/user/ingesta/staging/docs_visual_interpretation"

connections.connect(host='localhost', port='19530')
col = Collection('docs_visual_interpretation')
col.load()

files = sorted(glob.glob(f"{STAGING}/COLUMNA-*.txt"))
print(f"Found {len(files)} CBM files to insert")

vectors, sources, metas, texts = [], [], [], []

for f in files:
    with open(f) as fh:
        raw = fh.read()
    fname = f.split('/')[-1]
    source_path = f"/tmp-data/uploaded_files/docs_visual_interpretation/{fname}"
    source = json.dumps({
        "source_id": source_path, "source_name": source_path,
        "source_type": "text", "source_location": "", "source_location_type": "",
        "access_level": 1, "filename": fname,
        "date_created": "2026-03-11", "last_modified": "2026-03-11", "summary": "",
        "custom_metadata": {"contract_id": "CBM", "domain": "well_drilling",
            "collection": "docs_visual_interpretation", "filename": fname}
    })
    meta = json.dumps({
        "type": "text", "page_number": -1, "description": "",
        "hierarchy": {"page_count": -1, "page": -1, "block": -1, "line": -1, "span": -1,
            "nearby_objects": {"text": {"content": [], "bbox": [], "type": []},
                "images": {"content": [], "bbox": [], "type": []},
                "structured": {"content": [], "bbox": [], "type": []}}}
    })
    resp = requests.post(EMBED_URL, json={
        "model": EMBED_MODEL, "input": [raw[:8000]], "input_type": "passage"
    }, timeout=30)
    resp.raise_for_status()
    vec = resp.json()["data"][0]["embedding"]
    vectors.append(vec)
    sources.append(source)
    metas.append(meta)
    texts.append(raw)
    print(f"  Embedded: {fname[:60]}...")

print(f"\nInserting {len(vectors)} records into Milvus...")
result = col.insert([vectors, sources, metas, texts])
col.flush()
print(f"Inserted {len(result.primary_keys)} records. IDs: {result.primary_keys[:3]}...")

res = col.query(expr='', output_fields=['source'], limit=16384)
cbm_count = sum(1 for r in res if 'CBM' in str(r.get('source', '')))
print(f"\nVerification: {cbm_count} CBM docs in Milvus")
print("DONE")
