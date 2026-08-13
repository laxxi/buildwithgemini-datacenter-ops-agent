# Copyright 2026 Google LLC
# Script to create serverless Vertex AI RAG corpus and import OpenStack document

import os
import vertexai
from vertexai.preview import rag
from vertexai.preview.rag.utils import resources as rr

PROJECT_ID = "qwiklabs-gcp-03-64d0b4f6bbbd"
LOCATION = "us-central1"
GCS_PATH = "gs://datacenter-ops-public-64d0b4/rag/someopenstackdocument.pdf"

PARSING_PROMPT = (
    "Extract the individual useful facts, architectural specifications, and operational procedures described in this text. "
    "Ignore and omit all metadata, boilerplate, and page numbers. "
    "Output clean, self-contained prose."
)

print(f"Initializing Vertex AI for project {PROJECT_ID} in {LOCATION}...")
vertexai.init(project=PROJECT_ID, location=LOCATION)

# 1. Switch region's RAG managed DB to serverless mode
cfg = f"projects/{PROJECT_ID}/locations/{LOCATION}/ragEngineConfig"
print("Setting RAG Engine config to Serverless mode...")
rag.update_rag_engine_config(rag_engine_config=rag.RagEngineConfig(
    name=cfg,
    rag_managed_db_config=rag.RagManagedDbConfig(mode=rr.Serverless()),
))

# 2. Create the corpus
print("Creating RAG Corpus: openstack-docs-corpus...")
corpus = rag.create_corpus(
    display_name="openstack-docs-corpus",
    embedding_model_config=rag.EmbeddingModelConfig(
        publisher_model="publishers/google/models/text-embedding-005"),
)
print("Corpus Created Successfully:", corpus.name)

# Save corpus name to file for quick reference
os.makedirs("app", exist_ok=True)
with open("app/rag_corpus_info.txt", "w") as f:
    f.write(corpus.name)

# 3. Import document
print(f"Importing document from {GCS_PATH} into corpus...")
resp = rag.import_files(
    corpus_name=corpus.name,
    paths=[GCS_PATH],
    transformation_config=rag.TransformationConfig(
        chunking_config=rag.ChunkingConfig(chunk_size=512, chunk_overlap=100)),
    llm_parser=rag.LlmParserConfig(
        model_name="gemini-2.5-flash",
        custom_parsing_prompt=PARSING_PROMPT),
)
print("Import complete! Files imported count:", resp.imported_rag_files_count)
