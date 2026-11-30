"""
"Try a sample document": gives a visitor the DocChat Handbook in one click.

The Docker image pre-indexes the handbook at build time (`python -m
app.services.sample_service`), so on the demo it opens instantly instead of
spending ~1 minute of a 0.1-CPU server on embeddings. Each visitor gets
their own copy of the small index (so deleting it never affects anyone
else). Without a prebuilt index (local dev) the PDF is indexed like a
normal upload.
"""
from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from app.config import settings
from app.schemas import DocumentResponse
from app.services import document_service

SAMPLE_PDF = Path(__file__).resolve().parents[2] / "sample" / "DocChat-Handbook.pdf"
SAMPLE_FILENAME = "DocChat-Handbook.pdf"
META = "meta.json"


def _prebuilt() -> tuple[Path, dict] | None:
    index_dir = Path(settings.sample_index_dir)
    try:
        meta = json.loads((index_dir / META).read_text())
    except (OSError, ValueError):
        return None
    if meta.get("embed_model") != settings.embed_model:
        return None  # built with another model: index it again instead
    return index_dir, meta


def find_existing(owner_id: str) -> DocumentResponse | None:
    for doc in document_service.list_documents(owner_id):
        if doc.filename == SAMPLE_FILENAME and doc.status != "error":
            return doc
    return None


def create_sample(owner_id: str) -> tuple[DocumentResponse, bool]:
    """Return (document, needs_processing)."""
    doc_id = str(uuid.uuid4())
    size = SAMPLE_PDF.stat().st_size
    prebuilt = _prebuilt()
    if prebuilt:
        index_dir, meta = prebuilt
        store = document_service.vector_dir() / doc_id
        shutil.copytree(index_dir, store, ignore=shutil.ignore_patterns(META))
        doc = document_service.create_document(
            owner_id, SAMPLE_FILENAME, None, size, doc_id=doc_id,
            status="ready", stage=None, progress=100,
            page_count=meta["page_count"], chunk_count=meta["chunk_count"],
        )
        return doc, False

    copy = document_service.upload_dir() / f"{doc_id}.pdf"
    shutil.copyfile(SAMPLE_PDF, copy)
    return document_service.create_document(owner_id, SAMPLE_FILENAME, copy, size, doc_id=doc_id), True


def build_prebuilt_index(out_dir: str | None = None) -> Path:
    out = Path(out_dir or settings.sample_index_dir)
    store, pages, chunks = document_service.index_pdf(str(SAMPLE_PDF))
    shutil.rmtree(out, ignore_errors=True)
    store.save_local(str(out))
    (out / META).write_text(json.dumps(
        {"embed_model": settings.embed_model, "page_count": pages, "chunk_count": chunks}
    ))
    return out


if __name__ == "__main__":
    path = build_prebuilt_index()
    print(f"Sample index written to {path}")
