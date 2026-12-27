"""Category matcher using sentence-transformers (lazy singleton)."""

import logging

import numpy as np

logger = logging.getLogger("twodots.ml.matcher")

_model = None


def load_model():
    global _model
    if _model is not None:
        return _model
    from django.conf import settings
    from sentence_transformers import SentenceTransformer

    name = getattr(settings, "ML_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2")
    _model = SentenceTransformer(name)
    return _model


def _softmax(scores):
    arr = np.asarray(scores, dtype=float)
    arr = arr - np.max(arr)
    exp = np.exp(arr)
    return exp / np.sum(exp)


def match_categories(extracted_text, active_categories):
    """Return (best_category, confidence_score).

    active_categories: iterable of objects with .name (and optionally .id).
    extracted_text: string (in-memory only, never logged).
    """
    if not extracted_text or not str(extracted_text).strip():
        return None, None
    if not active_categories:
        return None, 0.0
    model = load_model()
    cat_names = [getattr(c, "name", str(c)) for c in active_categories]
    text_emb = model.encode([extracted_text], normalize_embeddings=True)
    cat_emb = model.encode(cat_names, normalize_embeddings=True)
    sims = (text_emb @ cat_emb.T).flatten()
    probs = _softmax(sims)
    idx = int(np.argmax(probs))
    best = list(active_categories)[idx]
    return best, float(probs[idx])
