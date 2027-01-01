"""Category matcher using sentence-transformers (lazy singleton)."""

import logging
import re

import numpy as np

logger = logging.getLogger("twodots.ml.matcher")

_model = None

# all-MiniLM-L6-v2 supports 256 subword tokens; 140 words stay well under that.
_CHUNK_MAX_WORDS = 140
_CHUNK_OVERLAP_WORDS = 25
_PARAGRAPH_BOUNDARY = re.compile(r"\r?\n[ \t]*\r?\n")
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")


def load_model():
    global _model
    if _model is not None:
        return _model
    from django.conf import settings
    from sentence_transformers import SentenceTransformer

    name = getattr(settings, "ML_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2")
    cache_dir = getattr(settings, "ML_MODEL_CACHE_DIR", "") or ""
    if cache_dir:
        # sentence-transformers 5.x names this argument cache_folder.
        _model = SentenceTransformer(name, cache_folder=cache_dir)
    else:
        _model = SentenceTransformer(name)
    return _model


def _softmax(scores):
    arr = np.asarray(scores, dtype=float)
    arr = arr - np.max(arr)
    exp = np.exp(arr)
    return exp / np.sum(exp)


def _split_chunks(text, max_words=_CHUNK_MAX_WORDS, overlap_words=_CHUNK_OVERLAP_WORDS):
    """Split text into word-based chunks that fit the model token limit.

    Paragraphs are preferred as units, then sentences, lines, and finally
    words. Consecutive chunks share the last ``overlap_words`` words of the
    previous chunk. The result is deterministic; text is never logged.
    """
    source = str(text)
    if not source.strip():
        return []
    if max_words < 1:
        raise ValueError("max_words must be at least 1")
    if not 0 <= overlap_words < max_words:
        raise ValueError("overlap_words must be between 0 and max_words - 1")
    if len(source.split()) <= max_words:
        # Short text fits in one chunk; preserve it exactly.
        return [source]

    units = []
    for paragraph in _PARAGRAPH_BOUNDARY.split(source):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        words = paragraph.split()
        if len(words) <= max_words:
            units.append(paragraph)
            continue
        sentences = [part.strip() for part in _SENTENCE_BOUNDARY.split(paragraph)]
        sentences = [part for part in sentences if part]
        if len(sentences) > 1 and all(
            len(part.split()) <= max_words for part in sentences
        ):
            units.extend(sentences)
            continue
        lines = [line.strip() for line in paragraph.splitlines()]
        lines = [line for line in lines if line]
        if len(lines) > 1 and all(len(line.split()) <= max_words for line in lines):
            units.extend(lines)
            continue
        units.extend(
            " ".join(words[index : index + max_words])
            for index in range(0, len(words), max_words)
        )

    chunks = []
    pending = []
    for unit in units:
        words = unit.split()
        if not words:
            continue
        if not pending:
            pending = list(words)
            continue
        remaining = list(words)
        while remaining:
            space = max_words - len(pending)
            if space <= 0:
                chunks.append(" ".join(pending))
                pending = pending[-overlap_words:] if overlap_words else []
                space = max_words - len(pending)
            take = remaining[:space]
            pending.extend(take)
            remaining = remaining[space:]
            if remaining:
                chunks.append(" ".join(pending))
                pending = pending[-overlap_words:] if overlap_words else []
    if pending:
        chunks.append(" ".join(pending))
    return chunks


def match_categories(extracted_text, active_categories):
    """Return (best_category, confidence_score).

    active_categories: iterable of objects with .name (and optionally .id).
    extracted_text: string (in-memory only, never logged).

    Long text is split into overlapping chunks, all encoded in one batched
    call with normalized embeddings. For each category, the chunk yielding
    the highest cosine similarity is used (element-wise max-similarity
    pooling over the chunks x categories similarity matrix), then softmax is
    applied to those per-category maximum similarities.
    """
    if not extracted_text or not str(extracted_text).strip():
        return None, None
    categories = list(active_categories)
    if not categories:
        return None, 0.0
    model = load_model()
    cat_names = [getattr(c, "name", str(c)) for c in categories]
    chunks = _split_chunks(extracted_text)
    if not chunks:
        return None, None
    if len(chunks) == 1:
        # Single chunk: encode the original text to keep the previous result
        # equivalent up to floating point.
        text_emb = model.encode([extracted_text], normalize_embeddings=True)
        cat_emb = model.encode(cat_names, normalize_embeddings=True)
        sims = (text_emb @ cat_emb.T).flatten()
    else:
        chunk_emb = model.encode(chunks, normalize_embeddings=True)
        cat_emb = model.encode(cat_names, normalize_embeddings=True)
        sim_matrix = chunk_emb @ cat_emb.T
        sims = sim_matrix.max(axis=0)
    probs = _softmax(sims)
    idx = int(np.argmax(probs))
    best = categories[idx]
    return best, float(probs[idx])
