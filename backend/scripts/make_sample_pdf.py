"""
Generate sample/DocChat-Handbook.pdf: the demo document offered by the
"Try a sample document" button and used by the retrieval evals.

It's written from plain text here (no PDF library needed) so the content is
reviewable in git and the file can be rebuilt with:

    python scripts/make_sample_pdf.py
"""
from __future__ import annotations

import textwrap
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "sample" / "DocChat-Handbook.pdf"

# Each page: list of (style, text). Styles: "h1", "h2", "p".
PAGES: list[list[tuple[str, str]]] = [
    [
        ("h1", "The DocChat Handbook"),
        ("p", "A short guide to how DocChat works, written to be explored with DocChat itself. "
              "Ask it anything about this document: how answers are found, what runs offline, "
              "what the free demo can and cannot do, and why each design decision was made."),
        ("h2", "What DocChat is"),
        ("p", "DocChat is a full-stack retrieval-augmented generation (RAG) application. You upload "
              "a PDF and ask questions in plain language; the answer is written by a language model "
              "using only passages retrieved from that PDF, and every answer lists the pages it came from."),
        ("p", "The backend is written in Python with FastAPI and LangChain. The frontend is a React "
              "application built with Vite. Vectors are stored in FAISS, one index per document, and "
              "document metadata lives in a small SQLite database."),
        ("h2", "Who it is for"),
        ("p", "DocChat was designed for two audiences at once. The first is someone with a modest "
              "laptop and no reliable internet connection who wants a private assistant for their own "
              "documents. The second is a recruiter or tester who should be able to open the public "
              "demo and use it immediately, without creating an account or a password."),
    ],
    [
        ("h1", "How a question is answered"),
        ("p", "Answering a question takes five steps. Steps one to three happen once per document, "
              "right after upload; steps four and five happen for every question."),
        ("p", "Step 1, parsing: the PDF is read page by page with pypdfium2, a Python binding to "
              "PDFium, the C++ PDF engine used by Google Chrome."),
        ("p", "Step 2, chunking: the text is split into chunks of about 1000 characters with an "
              "overlap of 200 characters, so a sentence cut at a chunk border still appears whole in "
              "one of the two neighbouring chunks."),
        ("p", "Step 3, embedding: each chunk is turned into a vector of 384 numbers by the "
              "all-MiniLM-L6-v2 model, running on ONNX Runtime through the FastEmbed library."),
        ("p", "Step 4, retrieval: the question is searched in two ways at once, by meaning (FAISS "
              "vector search) and by exact words (BM25 keyword search). The two rankings are merged "
              "and the best four chunks are kept."),
        ("p", "Step 5, generation: the four chunks, the last ten turns of the conversation and the "
              "question are sent to the language model, which streams its answer word by word."),
    ],
    [
        ("h1", "Hybrid search"),
        ("p", "Small embedding models are good at meaning but weak at rare words: proper names, "
              "product codes, acronyms and words in other languages. Keyword search is the opposite. "
              "DocChat runs both and merges them with Reciprocal Rank Fusion, which adds up "
              "1 / (60 + rank) for every list a chunk appears in."),
        ("p", "The keyword index is accent-insensitive, so a search for indigena also finds "
              "indígena. Keyword hits that only share common words with the question, such as the "
              "or about, are ignored when their score is below 30 percent of the best hit."),
        ("p", "On a 469-page Portuguese history book, hybrid search found the passage containing the "
              "answer for 8 of 12 test questions, against 5 of 12 for vector search alone. Building "
              "the keyword index for that book takes 0.2 seconds and each search about 4 milliseconds."),
        ("h2", "A model that was tested and rejected"),
        ("p", "A multilingual embedding model, paraphrase-multilingual-MiniLM-L12-v2, was also "
              "evaluated on the same book. It found the answer for only 3 of 12 questions and used "
              "about 500 MB more memory, so the smaller English model was kept and hybrid search "
              "was added instead."),
    ],
    [
        ("h1", "Offline mode"),
        ("p", "Yes, DocChat works without internet. Installed on your own computer, it runs completely "
              "offline: no account, no API key and no connection are needed once the models are "
              "downloaded. Only the public cloud demo needs internet, because it calls Groq."),
        ("p", "In offline mode the language model is Llama 3.2 with 3 billion parameters, served by "
              "Ollama on the same computer. The embedding model is downloaded once into the "
              "model_cache folder; after that DocChat works with no internet connection at all."),
        ("p", "PyTorch is not required. Embeddings run on ONNX Runtime, which keeps the server at "
              "about 66 MB of memory when idle and about 330 MB at peak while indexing a large book. "
              "The previous PyTorch version used about 1.1 GB at peak."),
        ("p", "PDF parsing used to be the slowest step on weak computers. Reading the 469-page book "
              "took 24 seconds with the pure-Python pypdf library and takes 1.5 seconds with pypdfium2."),
        ("p", "Users with an NVIDIA or Apple Silicon GPU can switch to the optional "
              "sentence-transformers backend, which uses the larger all-mpnet-base-v2 model."),
    ],
    [
        ("h1", "The free cloud demo"),
        ("p", "The public demo runs as a single free web service on Render. The same Docker image "
              "serves the React interface and the API, so there is one address and no CORS setup. "
              "Answers come from Groq, using the openai/gpt-oss-20b model with low reasoning effort."),
        ("p", "The free plan has 512 MB of memory and one tenth of a CPU. It goes to sleep after 15 "
              "minutes without visits, and the first visit after that waits about one minute while the "
              "server wakes up. Indexing is slow at that CPU size, about 7 seconds per page, so short "
              "PDFs work best. This handbook is pre-indexed, so it opens instantly."),
        ("h2", "Privacy on the demo"),
        ("p", "There is no login. Each browser receives a random anonymous identifier, and a visitor "
              "only ever sees their own documents. Uploaded PDFs are deleted right after indexing, "
              "documents expire after 24 hours, each visitor can keep at most 5 documents, and files "
              "are limited to 20 MB. The free server has no permanent disk, so a restart also clears "
              "everything."),
    ],
    [
        ("h1", "Lessons learned"),
        ("p", "Free hosting is not free of work. The project first ran on Fly.io, which started "
              "charging for the virtual machine and for a storage volume that is billed even while the "
              "app is suspended. A health check that the interface called every 60 seconds also kept "
              "the machine awake. The move to Render removed both costs."),
        ("p", "Threads matter on tiny machines. With one tenth of a CPU, ONNX Runtime started one "
              "thread per core of the host machine, and the threads fought each other: a 33-page "
              "article took more than 15 minutes to index. Limiting embeddings to a single thread "
              "brought it down to about 4 minutes."),
        ("p", "Models disappear. Groq retired llama-3.1-8b-instant on 16 August 2026, and every "
              "answer on the demo started failing while the health check still reported ok. The "
              "default was moved to openai/gpt-oss-20b, Groq's recommended replacement."),
        ("p", "Prompts need measurements too. The rule to answer in the language of the question only "
              "worked reliably on gpt-oss after it was moved below the document context; this was "
              "checked with 24 test answers in four languages before shipping."),
    ],
]

SIZES = {"h1": 20, "h2": 14, "p": 11}
FONTS = {"h1": "F2", "h2": "F2", "p": "F1"}
WRAP = {"h1": 50, "h2": 70, "p": 92}
LEADING = {"h1": 28, "h2": 22, "p": 15}
GAP_AFTER = {"h1": 8, "h2": 2, "p": 8}


def _escape(text: str) -> bytes:
    text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return text.encode("cp1252")


def _page_stream(blocks: list[tuple[str, str]], number: int) -> bytes:
    out = [b"BT"]
    y = 760
    for style, text in blocks:
        if style == "h2":
            y -= 10
        for line in textwrap.wrap(text, WRAP[style]):
            out.append(b"/%s %d Tf 1 0 0 1 64 %d Tm (%s) Tj" % (
                FONTS[style].encode(), SIZES[style], y, _escape(line)))
            y -= LEADING[style]
        y -= GAP_AFTER[style]
    out.append(b"/F1 9 Tf 1 0 0 1 64 40 Tm (DocChat Handbook - page %d) Tj" % number)
    out.append(b"ET")
    return b"\n".join(out)


def build() -> bytes:
    n = len(PAGES)
    font1, font2 = 3 + 2 * n, 4 + 2 * n
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [%s] /Count %d >>" % (
            b" ".join(b"%d 0 R" % (3 + 2 * i) for i in range(n)), n),
    ]
    for i, page in enumerate(PAGES):
        stream = _page_stream(page, i + 1)
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 %d 0 R /F2 %d 0 R >> >> /Contents %d 0 R >>"
            % (font1, font2, 4 + 2 * i)
        )
        objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
    for base in (b"Helvetica", b"Helvetica-Bold"):
        objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /%s /Encoding /WinAnsiEncoding >>" % base)

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for num, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n" % num + body + b"\nendobj\n"
    xref = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for off in offsets:
        pdf += b"%010d 00000 n \n" % off
    pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(pdf)


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(build())
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes, {len(PAGES)} pages)")
