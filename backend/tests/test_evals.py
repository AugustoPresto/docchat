"""Guards for the eval data: questions must stay answerable from the sample PDF."""
from app.services.document_service import iter_pdf_pages
from evals.run_answers import REFUSAL, guess_language
from evals.run_retrieval import _flat, load_questions


def test_every_expected_snippet_is_in_the_sample_pdf():
    pdf, questions = load_questions()
    text = _flat(" ".join(t for _, _, t in iter_pdf_pages(str(pdf))))
    missing = [q["expect"] for q in questions if q["expect"] not in text]
    assert not missing, f"snippets not found in {pdf.name}: {missing}"


def test_language_guess_and_refusal_detection():
    assert guess_language("The bridge was opened in 1974 and it is 13 km long.") == "en"
    assert guess_language("A ponte foi inaugurada em 1974 e tem 13 km.") == "pt"
    assert guess_language("El Pan de Azúcar mide 396 metros de altura.") == "es"
    assert REFUSAL.search("I couldn't find this information in the document.")
    assert REFUSAL.search("Desculpe, mas essa informação não está no documento.")
    assert REFUSAL.search("Lo siento, pero no tengo información sobre eso en el contexto.")
    assert not REFUSAL.search("The secret code is AZUL-7781.")
