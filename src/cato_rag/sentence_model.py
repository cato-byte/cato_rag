"""Pretrained models that turn a sentence into a vector, run with ONNX."""

from dataclasses import dataclass
from functools import cache

import numpy as np
from huggingface_hub import hf_hub_download
from onnxruntime import InferenceSession
from tokenizers import Padding, Tokenizer, Truncation

BATCH_SIZE = 32


@dataclass(frozen=True)
class SentenceModel:
    """A model on Hugging Face. The fixed revision means that its vectors never change.

    Some models learned with a word in front of each text, and need the same word later.
    """

    repository: str
    revision: str
    dimensions: int
    max_tokens: int
    passage_prefix: str = ""
    question_prefix: str = ""

    def embed_passages(self, passages):
        """Return one row per passage."""
        return self._embed([self.passage_prefix + passage for passage in passages])

    def embed_question(self, question):
        return self._embed([self.question_prefix + question])[0]

    def _embed(self, texts):
        batches = [texts[i:i + BATCH_SIZE] for i in range(0, len(texts), BATCH_SIZE)]
        return np.vstack([embed_batch(self, batch) for batch in batches])


ENGLISH = SentenceModel(
    repository="sentence-transformers/all-MiniLM-L6-v2",
    revision="1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    dimensions=384,
    max_tokens=256,
)

MULTILINGUAL = SentenceModel(
    repository="intfloat/multilingual-e5-small",
    revision="614241f622f53c4eeff9890bdc4f31cfecc418b3",
    dimensions=384,
    max_tokens=512,
    passage_prefix="passage: ",
    question_prefix="query: ",
)


def embed_batch(model, texts):
    tokenizer, session = load_model(model)
    encoded = tokenizer.encode_batch(texts)
    mask = np.array([item.attention_mask for item in encoded])
    inputs = {
        "input_ids": np.array([item.ids for item in encoded]),
        "attention_mask": mask,
        "token_type_ids": np.zeros_like(mask),
    }
    expected = {item.name for item in session.get_inputs()}
    tokens = session.run(None, {name: inputs[name] for name in expected})[0]

    # A text's vector is the average of its token vectors, ignoring padding.
    mask = mask[:, :, None]
    vectors = (tokens * mask).sum(axis=1) / mask.sum(axis=1)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


@cache
def load_model(model):
    """Load the model. It is downloaded the first time only."""
    tokenizer = Tokenizer.from_file(download(model, "tokenizer.json"))
    tokenizer.truncation = Truncation(model.max_tokens)
    tokenizer.padding = Padding()
    path = download(model, "onnx/model.onnx")
    return tokenizer.compile(), InferenceSession(path, providers=["CPUExecutionProvider"])


def download(model, filename):
    return hf_hub_download(model.repository, filename, revision=model.revision)
