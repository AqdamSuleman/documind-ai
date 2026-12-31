"""Small numerical checks and opt-in inference with the real CPU model."""

import json
import os
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

from documind.api import app
from documind.download_model import MODEL_ID
from documind.embeddings import (
    MiniLM,
    ModelUnavailable,
    cosine_similarity,
    get_embedder,
)

SEARCH = "/api/v1/search/preview"


class SimilarityTest(unittest.TestCase):
    def test_cosine_independent_of_magnitude(self) -> None:
        x = np.array([1.0, 0.0])
        y = np.array([0.0, 1.0])
        self.assertAlmostEqual(cosine_similarity(x, 5 * x), 1.0)
        self.assertAlmostEqual(cosine_similarity(x, y), 0.0)
        self.assertAlmostEqual(cosine_similarity(x, -x), -1.0)

    def test_rejects_zero_or_incompatible_vectors(self) -> None:
        for other in [np.zeros(2), np.ones(3), np.array([np.nan, 1])]:
            with self.assertRaises(ValueError):
                cosine_similarity(np.ones(2), other)

    def test_missing_or_corrupt_files_do_not_trigger_downloads(self) -> None:
        with (
            TemporaryDirectory() as directory,
            patch("documind.download_model.urlopen") as fetch,
        ):
            folder = Path(directory)
            with self.assertRaises(ModelUnavailable):
                MiniLM(folder)
            (folder / "tokenizer.json").write_text("invalid", encoding="utf-8")
            with self.assertRaises(ModelUnavailable):
                MiniLM(folder)
            fetch.assert_not_called()

    def test_invalid_search_rejected_before_loading_model(self) -> None:
        with (
            closing(TestClient(app)) as client,
            patch("documind.semantic.get_embedder") as load,
        ):
            for changes in [{"query": " "}, {"top_k": 0}, {"pages": ["example"] * 33}]:
                body = {"query": "question", "pages": ["some text"]} | changes
                self.assertEqual(client.post(SEARCH, json=body).status_code, 422)
            load.assert_not_called()

    def test_missing_model_returns_503_and_health_still_works(self) -> None:
        with (
            closing(TestClient(app)) as client,
            patch(
                "documind.semantic.get_embedder",
                side_effect=ModelUnavailable("Missing model"),
            ),
        ):
            body = {"query": "question", "pages": ["example"]}
            self.assertEqual(client.post(SEARCH, json=body).status_code, 503)
            self.assertEqual(client.get("/api/v1/health").status_code, 200)


@unittest.skipUnless(
    os.getenv("DOCUMIND_TEST_MODEL") == "1", "Enable the local MiniLM tests"
)
class LocalMiniLMTest(unittest.TestCase):
    def test_batch_shape_norm_and_padding_invariance(self) -> None:
        texts = ["Docker logs", "How do I back up a PostgreSQL database?", "Python"]
        model = get_embedder()
        vectors = model.encode(texts, batch_size=2)
        self.assertEqual(vectors.shape, (3, 384))
        self.assertTrue(np.isfinite(vectors).all())
        np.testing.assert_allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)
        np.testing.assert_allclose(
            vectors, model.encode(texts, batch_size=1), atol=1e-5
        )

    def test_empty_and_long_inputs(self) -> None:
        model = get_embedder()
        for texts in [[], ["  "], ["word " * 255]]:
            with self.assertRaises(ValueError):
                model.encode(texts)
        self.assertEqual(model.encode(["word " * 254]).shape, (1, 384))
        with self.assertRaises(ValueError):
            model.encode(["test"], batch_size=0)

    def test_related_sentences_rank_above_unrelated_ones(self) -> None:
        vectors = get_embedder().encode(
            [
                "How can I back up a database?",
                "Use pg_dump to export the PostgreSQL database.",
                "A bicycle has two wheels.",
            ]
        )
        self.assertGreater(
            cosine_similarity(vectors[0], vectors[1]),
            cosine_similarity(vectors[0], vectors[2]),
        )

    def test_real_search_preserves_source_and_limits_results(self) -> None:
        sample = Path(__file__).resolve().parents[1] / "examples/pages.json"
        body = sample.read_text(encoding="utf-8")
        data = json.loads(body)
        queries = [
            ("How can I see stopped containers?", 1, "Container status"),
            ("How do I back up a PostgreSQL database?", 2, "Database backups"),
            ("How can I isolate Python dependencies?", 2, "Python environments"),
        ]
        with closing(TestClient(app)) as client:
            for query, page, heading in queries:
                response = client.post(SEARCH, json=data | {"query": query, "top_k": 2})
                self.assertEqual(response.status_code, 200)
                result = response.json()
                self.assertEqual(result["dimensions"], 384)
                self.assertEqual(result["model_id"], MODEL_ID)
                best, second = result["results"]
                self.assertGreater(best["score"], second["score"])
                self.assertEqual(best["chunk"]["heading"], heading)
                self.assertEqual(best["chunk"]["page_number"], page)

    def test_overlong_query_returns_422(self) -> None:
        with closing(TestClient(app)) as client:
            body = {"query": "word " * 255, "pages": ["short"]}
            response = client.post(SEARCH, json=body)
            self.assertEqual(response.status_code, 422)
            self.assertIn("256 tokens", response.text)
