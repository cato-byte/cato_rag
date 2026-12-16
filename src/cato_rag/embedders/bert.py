"""BERT: a small pretrained sentence model (all-MiniLM-L6-v2)."""

from functools import cache

import numpy as np
from huggingface_hub import hf_hub_download
from onnxruntime import InferenceSession
from tokenizers import Padding, Tokenizer, Truncation

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"  # fixed, so vectors never change
MAX_TOKENS = 256
BATCH_SIZE = 32


class Bert:
    def __init__(self, dimensions=384):
        """The model always gives 384 dimensions, so `dimensions` has no effect."""

    def fit(self, chunks):
        """Nothing to learn: the model is already trained."""

    def embed(self, chunks):
        batches = [chunks[i:i + BATCH_SIZE] for i in range(0, len(chunks), BATCH_SIZE)]
        return np.vstack([embed_batch(batch) for batch in batches])


def embed_batch(chunks):
    tokenizer, session = load_model()
    encoded = tokenizer.encode_batch(chunks)
    mask = np.array([item.attention_mask for item in encoded])
    tokens = session.run(None, {
        "input_ids": np.array([item.ids for item in encoded]),
        "attention_mask": mask,
        "token_type_ids": np.zeros_like(mask),
    })[0]

    # A chunk's vector is the average of its token vectors, ignoring padding.
    mask = mask[:, :, None]
    vectors = (tokens * mask).sum(axis=1) / mask.sum(axis=1)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


@cache
def load_model():
    """Load the model. It is downloaded the first time only."""
    tokenizer = Tokenizer.from_file(download("tokenizer.json"))
    tokenizer.truncation = Truncation(MAX_TOKENS)
    tokenizer.padding = Padding()
    session = InferenceSession(download("onnx/model.onnx"), providers=["CPUExecutionProvider"])
    return tokenizer.compile(), session


def download(filename):
    return hf_hub_download(MODEL, filename, revision=REVISION)
