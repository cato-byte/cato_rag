import pytest

from cato_rag.sentence_model import ENGLISH, MULTILINGUAL

PASSAGES = [
    "The bakery opens at seven and sells warm bread.",
    "The invoice must be paid before the end of March.",
    "The telescope shows the rings of Saturn.",
]


@pytest.mark.parametrize("model", [ENGLISH, MULTILINGUAL])
def test_vectors_have_the_announced_length(model):
    assert model.embed_passages(PASSAGES).shape == (3, model.dimensions)


@pytest.mark.parametrize(
    ("question", "passage"),
    [
        ("À quelle heure ouvre la boulangerie ?", 0),
        ("¿Cuándo hay que pagar la factura?", 1),
        ("Welk instrument toont een planeet?", 2),
    ],
)
def test_a_question_finds_a_passage_in_another_language(question, passage):
    scores = MULTILINGUAL.embed_passages(PASSAGES) @ MULTILINGUAL.embed_question(question)
    assert scores.argmax() == passage
