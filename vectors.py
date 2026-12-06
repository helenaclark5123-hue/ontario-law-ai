"""Compact storage for the search numbers (embeddings), so the search database
never has to be uploaded.

Every chunk of law (and every policy passage) gets 384 numbers that capture its
meaning. Working those out is the slow part of building the search database,
so they're saved here in small files, one per group:

    vectors/laws-ON.npz, vectors/laws-BC.npz, ..., vectors/policies.npz

Each file holds the chunk ids, a fingerprint of each chunk's text, and the
numbers (stored as 16-bit numbers to halve the size). When the database is
built, chunks whose fingerprint matches reuse their saved numbers; only new or
changed chunks are worked out again. The database itself (db/) is rebuilt from
these files in seconds, so it doesn't need to be on GitHub.
"""

import hashlib
from pathlib import Path

import numpy as np

VEC_DIR = Path(__file__).parent / "vectors"
BATCH = 64


def fingerprint(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _path(group):
    return VEC_DIR / f"{group}.npz"


def load(group):
    """{id: (fingerprint, numbers)} for one group, or {} if there's no file yet."""
    path = _path(group)
    if not path.exists():
        return {}
    data = np.load(path, allow_pickle=False)
    return {i: (h, v) for i, h, v in zip(data["ids"].tolist(), data["hashes"].tolist(), data["emb"])}


def save(group, store):
    VEC_DIR.mkdir(exist_ok=True)
    ids = sorted(store)
    np.savez_compressed(
        _path(group),
        ids=np.array(ids),
        hashes=np.array([store[i][0] for i in ids]),
        emb=np.stack([np.asarray(store[i][1], dtype=np.float16) for i in ids]) if ids else np.zeros((0, 384), np.float16),
    )


def vectors_for(group, items, prune=False):
    """Numbers for a list of (id, text) pairs, in the same order.

    Reuses saved numbers when a chunk's text hasn't changed and works out the
    rest. With prune=True (a full rebuild), chunks no longer in `items` are
    dropped from the file.
    """
    from search import embed  # loads the model only if something needs embedding

    store = load(group)
    wanted = [(i, fingerprint(text), text) for i, text in items]
    missing = [(i, h, t) for i, h, t in wanted if store.get(i, (None,))[0] != h]
    for start in range(0, len(missing), BATCH):
        part = missing[start:start + BATCH]
        for (i, h, _), vector in zip(part, embed([t for _, _, t in part])):
            store[i] = (h, vector)
    if prune:
        keep = {i for i, _, _ in wanted}
        store = {i: v for i, v in store.items() if i in keep}
    if missing or prune:
        save(group, store)
    out = []
    for i, _, _ in wanted:
        v = np.asarray(store[i][1], dtype=np.float32)
        out.append((v / np.linalg.norm(v)).tolist())
    return out
