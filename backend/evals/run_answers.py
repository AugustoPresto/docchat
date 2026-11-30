"""
Answer eval: runs the real chat chain (retrieval + prompt + LLM) on
evals/questions.json and checks what a user would notice:

  right language   the reply is in the language of the question
  answered         no "I couldn't find it" when the handbook has the answer
  honest refusal   says it couldn't find it for questions the handbook can't answer

Needs an LLM (GROQ_API_KEY / OPENAI_API_KEY, or a local Ollama), so CI only
runs it when a GROQ_API_KEY secret is configured.

    python -m evals.run_answers [--runs 2] [--min-score 0.9]
"""
from __future__ import annotations

import argparse
import logging
import re
import sys
import time

from langchain_core.output_parsers import StrOutputParser

from app.config import get_provider, settings
from app.services import chat_service
from app.services.document_service import index_pdf
from app.services.retrieval import DocumentIndex
from evals.run_retrieval import load_questions

UNANSWERABLE = [
    {"q": "Who founded Google?", "lang": "en"},
    {"q": "Quem descobriu o Brasil?", "lang": "pt"},
    {"q": "¿Cuál es la capital de Australia?", "lang": "es"},
]

# Tiny stopword-based language guess: enough to tell en / pt / es answers apart.
STOPWORDS = {
    "en": {"the", "is", "and", "of", "to", "it", "in", "that", "with", "for", "are", "this", "was", "on", "by"},
    "pt": {"o", "a", "os", "as", "é", "e", "de", "do", "da", "que", "não", "em", "para", "com", "um", "uma", "são"},
    "es": {"el", "la", "los", "las", "es", "y", "de", "del", "que", "no", "en", "para", "con", "un", "una", "son"},
}
REFUSAL = re.compile(r"couldn.t find|could not find|not (in|included in|mentioned in|found in) the"
                     r"|isn.t (in|included in|mentioned in) the|doesn.t (mention|contain|include)"
                     r"|não encontrei|não (está|consta)|não há informaç|no (pude|he podido) encontrar"
                     r"|no (está|aparece|se encuentra)|no hay información|no tengo información"
                     r"|não tenho (essa |esta )?informação", re.I)


def guess_language(text: str) -> str:
    words = re.findall(r"\w+", text.lower())
    return max(STOPWORDS, key=lambda lang: sum(w in STOPWORDS[lang] for w in words))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=1, help="repeat to smooth out sampling noise")
    parser.add_argument("--min-score", type=float, default=0.0, help="exit 1 if any metric is lower")
    parser.add_argument("--delay", type=float, default=None, help="seconds between calls (rate limits)")
    args = parser.parse_args(argv)
    logging.disable(logging.WARNING)

    provider, model = get_provider()
    delay = args.delay if args.delay is not None else (0.0 if provider == "ollama" else 2.0)
    pdf, questions = load_questions()
    store, _, _ = index_pdf(str(pdf))
    index = DocumentIndex.from_store(store)
    chain = chat_service.prompt | chat_service._get_llm() | StrOutputParser()
    print(f"Model: {provider} / {model} · {args.runs} run(s)")

    def ask(question: str) -> str:
        docs = index.search(question, settings.retriever_k)
        answer = chain.invoke({"context": chat_service._format_docs(docs), "question": question, "history": []})
        time.sleep(delay)
        return answer

    lang_ok = answered = refused = 0
    problems = []
    for _ in range(args.runs):
        for item in questions:
            a = ask(item["q"])
            lang_ok += guess_language(a) == item["lang"]
            if REFUSAL.search(a):
                problems.append(f"refused: {item['q']} -> {a[:80]!r}")
            else:
                answered += 1
            if guess_language(a) != item["lang"]:
                problems.append(f"language: {item['q']} -> {a[:80]!r}")
        for item in UNANSWERABLE:
            a = ask(item["q"])
            lang_ok += guess_language(a) == item["lang"]
            if REFUSAL.search(a):
                refused += 1
            else:
                problems.append(f"invented: {item['q']} -> {a[:80]!r}")

    n_ans, n_unans = len(questions) * args.runs, len(UNANSWERABLE) * args.runs
    scores = {
        "Right language": (lang_ok, n_ans + n_unans),
        "Answered (handbook has the answer)": (answered, n_ans),
        "Honest refusal (handbook doesn't)": (refused, n_unans),
    }
    print("\n| Answers | Score |\n|---|---|")
    for name, (ok, total) in scores.items():
        print(f"| {name} | {ok}/{total} ({ok / total:.0%}) |")
    for p in problems:
        print("  " + p)
    worst = min(ok / total for ok, total in scores.values())
    if worst < args.min_score:
        print(f"\nFAIL: lowest score {worst:.0%} < {args.min_score:.0%}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
