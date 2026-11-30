"""
Retrieval eval: does the passage with the answer come back in the top-k chunks?

Indexes the sample handbook with the real embedding model (FastEmbed by
default), then compares vector-only and hybrid search on evals/questions.json.

    python -m evals.run_retrieval                       # print the report
    python -m evals.run_retrieval --min-hit-rate 0.9    # fail below 90% (CI)
    python -m evals.run_retrieval --markdown report.md  # also write a table

Metrics per mode:
  hit@k  share of questions whose answer passage is in the top k (k = RETRIEVER_K)
  top-1  how often it is the very first chunk
  MRR    mean of 1/rank of the answer passage (0 when missing): rewards ranking it first
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from app.config import settings
from app.services.document_service import index_pdf
from app.services.retrieval import DocumentIndex

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = Path(__file__).with_name("questions.json")


def load_questions() -> tuple[Path, list[dict]]:
    data = json.loads(QUESTIONS.read_text())
    return ROOT / data["document"], data["questions"]


def _flat(text: str) -> str:
    """PDF text breaks lines mid-sentence; compare on single spaces."""
    return " ".join(text.split())


def evaluate(index: DocumentIndex, questions: list[dict], k: int, hybrid: bool) -> dict:
    hits, top1, rr, misses = 0, 0, 0.0, []
    start = time.perf_counter()
    for item in questions:
        docs = index.search(item["q"], k, hybrid=hybrid)
        rank = next((i for i, d in enumerate(docs, 1) if item["expect"] in _flat(d.page_content)), None)
        if rank:
            hits += 1
            top1 += rank == 1
            rr += 1 / rank
        else:
            misses.append(item["q"])
    n = len(questions)
    return {
        "hit_rate": hits / n,
        "top1": top1,
        "mrr": rr / n,
        "hits": hits,
        "total": n,
        "ms_per_query": (time.perf_counter() - start) * 1000 / n,
        "misses": misses,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--k", type=int, default=settings.retriever_k)
    parser.add_argument("--min-hit-rate", type=float, default=0.0, help="exit 1 if hybrid hit@k is lower")
    parser.add_argument("--markdown", type=Path, help="write the results table to this file")
    args = parser.parse_args(argv)

    pdf, questions = load_questions()
    t0 = time.perf_counter()
    store, pages, chunks = index_pdf(str(pdf))
    index = DocumentIndex.from_store(store)
    print(f"Indexed {pdf.name}: {pages} pages, {chunks} chunks in {time.perf_counter() - t0:.1f}s "
          f"({settings.embed_model})")

    results = {
        "vector only": evaluate(index, questions, args.k, hybrid=False),
        "hybrid (vector + BM25)": evaluate(index, questions, args.k, hybrid=True),
    }
    lines = [
        f"| Retrieval | Answer in top {args.k} | Answer ranked 1st | MRR | Latency |",
        "|---|---|---|---|---|",
    ]
    for name, r in results.items():
        lines.append(f"| {name} | {r['hits']}/{r['total']} ({r['hit_rate']:.0%}) | {r['top1']}/{r['total']} "
                     f"| {r['mrr']:.2f} "
                     f"| {r['ms_per_query']:.0f} ms |")
    table = "\n".join(lines)
    print("\n" + table)
    for name, r in results.items():
        for q in r["misses"]:
            print(f"  miss [{name}]: {q}")
    if args.markdown:
        args.markdown.write_text(table + "\n")

    hybrid = results["hybrid (vector + BM25)"]
    if hybrid["hit_rate"] < args.min_hit_rate:
        print(f"\nFAIL: hybrid hit rate {hybrid['hit_rate']:.0%} < {args.min_hit_rate:.0%}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
