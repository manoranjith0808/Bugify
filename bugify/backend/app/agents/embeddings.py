"""Text embeddings with TF-IDF fallback and cosine similarity."""

from typing import Iterable

from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import settings


def embed(text: str) -> list[float]:
    """Embed text with the configured provider, falling back to local TF-IDF."""

    if settings.llm_provider.lower() == "gemini" and settings.llm_api_key:
        try:
            from google import genai

            client = genai.Client(api_key=settings.llm_api_key)
            response = client.models.embed_content(model=settings.embed_model or "gemini-embedding-001", contents=text)
            embeddings = getattr(response, "embeddings", None)
            if embeddings and getattr(embeddings[0], "values", None):
                return [float(value) for value in embeddings[0].values]
        except Exception:
            pass
    return local_tfidf_embedding(text)


def local_tfidf_embedding(text: str) -> list[float]:
    """Create a fixed-size local TF-IDF-style embedding for duplicate comparison."""

    vectorizer = HashingVectorizer(
        alternate_sign=False,
        analyzer="char_wb",
        ngram_range=(2, 4),
        n_features=128,
        norm="l2",
    )
    return [float(value) for value in vectorizer.transform([text or "empty"]).toarray()[0]]


def cosine(a: Iterable[float], b: Iterable[float]) -> float:
    """Compute cosine similarity for two vectors."""

    left = [float(value) for value in a]
    right = [float(value) for value in b]
    if not left or not right:
        return 0.0
    size = min(len(left), len(right))
    if size == 0:
        return 0.0
    return float(cosine_similarity([left[:size]], [right[:size]])[0][0])

# Atlas Vector Search is the production-scale replacement for this local cosine scan.
