"""Local sentence embeddings for short passages, using MiniLM on the CPU."""

from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from .download_model import FILES, MODEL_DIR, verified

DIMENSIONS = 384
MAX_TOKENS = 256


class ModelUnavailable(RuntimeError):
    """The local model files are missing or incomplete."""


class MiniLM:
    def __init__(self, directory: Path = MODEL_DIR) -> None:
        for name, checksum in FILES.items():
            if not verified(directory / Path(name).name, checksum):
                raise ModelUnavailable("Run python -m documind.download_model first.")

        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        # Override the export's 128-token truncation and pad to the longest input.
        self.tokenizer.no_truncation()
        self.tokenizer.enable_padding()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            str(directory / "model.onnx"),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )

    def encode(self, texts: list[str], batch_size: int = 8) -> np.ndarray:
        """Return one unit-length vector per text, preserving the input order."""
        if not texts or not all(text.strip() for text in texts):
            raise ValueError("Each input must contain text.")
        if batch_size < 1:
            raise ValueError("Batch size must be positive.")

        batches = []
        for start in range(0, len(texts), batch_size):
            inputs = self.tokenizer.encode_batch(texts[start : start + batch_size])
            if len(inputs[0].ids) > MAX_TOKENS:
                raise ValueError(
                    "MiniLM accepts 256 tokens including special tokens. "
                    "Shorten the query or reduce chunk_size."
                )
            mask = np.asarray([item.attention_mask for item in inputs], dtype=np.int64)
            feed = {
                "input_ids": np.asarray([item.ids for item in inputs], dtype=np.int64),
                "attention_mask": mask,
                "token_type_ids": np.asarray(
                    [item.type_ids for item in inputs], dtype=np.int64
                ),
            }
            tokens = self.session.run(None, feed)[0]
            # Only real tokens contribute to a passage's mean, never batch padding.
            weights = mask[:, :, None].astype(np.float32)
            pooled = (tokens * weights).sum(axis=1) / weights.sum(axis=1)
            norms = np.linalg.norm(pooled, axis=1, keepdims=True)
            if (
                pooled.shape[1] != DIMENSIONS
                or not np.isfinite(norms).all()
                or (norms == 0).any()
            ):
                raise ModelUnavailable("Unexpected MiniLM output.")
            batches.append(pooled / norms)
        return np.concatenate(batches)


@lru_cache(maxsize=1)
def get_embedder() -> MiniLM:
    """Load only on the first search, then reuse the local model."""
    return MiniLM()


def cosine_similarity(left: np.ndarray, right: np.ndarray) -> float:
    """Compare two vectors independently of their lengths."""
    if left.ndim != 1 or left.shape != right.shape:
        raise ValueError("Expected two vectors with the same dimensions.")
    denominator = np.linalg.norm(left) * np.linalg.norm(right)
    if not np.isfinite(denominator) or denominator == 0:
        raise ValueError("Expected finite, non-zero vectors.")
    return float(np.clip(np.dot(left, right) / denominator, -1.0, 1.0))
