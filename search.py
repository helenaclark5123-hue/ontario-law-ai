"""Stage 3: Make the laws searchable by meaning.

Each chunk is turned into an embedding (a list of 384 numbers that captures
its meaning) and stored in a ChromaDB database in the db/ folder. A question
is turned into numbers the same way, and the database finds the chunks whose
numbers are closest, so "can my landlord kick me out" can match eviction
sections even without the same words.

    python search.py build              # (re)build the database from data/chunks/
    python search.py "your question"    # show the 5 best matching sections
"""

import quiet  # noqa: F401  (must come before the AI libraries)

import json
import sys
import threading
from pathlib import Path

import chromadb
import numpy as np
from fastembed import TextEmbedding

from get_laws import FEDERAL, cite

ROOT = Path(__file__).parent
DB_DIR = ROOT / "db"
COLLECTION = "ontario_laws"

# A free embedding model that runs on this computer (no API key needed).
MODEL_NAME = "BAAI/bge-small-en-v1.5"
# This model works best when questions (not law text) start with this phrase.
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

_model = None
# Several questions can be answered at once (e.g. two people on the website),
# so loading shared things is done by one at a time.
_lock = threading.Lock()


def get_model():
    """Load the embedding model once and reuse it."""
    global _model
    with _lock:
        if _model is not None:
            return _model
        # FastEmbed runs the same model as sentence-transformers, but without
        # PyTorch (600+ MB), so it also fits on Streamlit Community Cloud.
        _model = TextEmbedding(MODEL_NAME)
        return _model


def embed(texts):
    """Turn a list of texts into embeddings (lists of numbers)."""
    vectors = np.array(list(get_model().embed(texts)))
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors.tolist()


def get_collection():
    """Open (or create) the law collection in the db/ folder."""
    with _lock:
        client = chromadb.PersistentClient(path=str(DB_DIR))
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def metadata_for(chunk):
    """The extra details stored next to each chunk's numbers."""
    keys = ["law", "citation", "section", "heading", "law_part", "part", "total_parts", "url", "hash"]
    return {**{k: chunk[k] for k in keys}, "province": chunk.get("province", "ON")}


def build():
    """Store every chunk in a fresh database, using the saved numbers in vectors/."""
    from make_chunks import load_chunks
    chunks = load_chunks()

    client = chromadb.PersistentClient(path=str(DB_DIR))
    if COLLECTION in [c.name for c in client.list_collections()]:
        client.delete_collection(COLLECTION)
    collection = get_collection()

    # The numbers come from the saved files in vectors/ (see vectors.py); only
    # new or changed chunks are worked out again, so this takes seconds.
    from vectors import vectors_for
    batch = 256
    for province in sorted({c.get("province", "ON") for c in chunks}):
        mine = [c for c in chunks if c.get("province", "ON") == province]
        numbers = vectors_for(f"laws-{province}", [(c["id"], c["text"]) for c in mine], prune=True)
        for start in range(0, len(mine), batch):
            collection.add(
                ids=[c["id"] for c in mine[start:start + batch]],
                documents=[c["text"] for c in mine[start:start + batch]],
                embeddings=numbers[start:start + batch],
                metadatas=[metadata_for(c) for c in mine[start:start + batch]],
            )
        print(f"  {province}: {len(mine)} chunks")
    print(f"\nDone: {collection.count()} chunks stored in {DB_DIR.name}/")


def search(question, k=5, province="ON"):
    """Return the k chunks whose meaning is closest to the question, from one
    province's laws (Ontario unless another province is given) and the federal
    laws, which apply everywhere."""
    results = get_collection().query(
        query_embeddings=embed([QUERY_PREFIX + question]),
        n_results=k,
        where={"province": {"$in": [province, FEDERAL]}},
    )
    return [
        {**meta, "text": doc, "score": round(1 - dist, 3)}
        for doc, meta, dist in zip(
            results["documents"][0], results["metadatas"][0], results["distances"][0]
        )
    ]


# Sections up to this long are given to the AI whole. Longer ones (like the
# 22-part regulations section) are trimmed to the matching parts + neighbours.
MAX_SECTION_CHARS = 6000

_laws_cache = {}


def saved_sections():
    """Full text of every section in data/, by (law, section number).

    Re-read whenever the law files change (e.g. after an update).
    """
    from get_laws import DATA_DIR, load_saved_laws

    version = tuple(p.stat().st_mtime for p in sorted(DATA_DIR.glob("*_*.json")))
    with _lock:
        if _laws_cache.get("version") != version:
            _laws_cache["sections"] = {
                (law["name"], number): text
                for law in load_saved_laws()
                for number, text in law["sections"].items()
            }
            _laws_cache["version"] = version
        return _laws_cache["sections"]


def expand(hit, matched_parts):
    """Turn a matching chunk into its whole section, so subsections that
    depend on each other (like ESA s. 13(3) and 13(5)) always arrive together.

    matched_parts maps each part number that matched to its score.
    """
    from make_chunks import split_long

    full = saved_sections().get((hit["law"], hit["section"]), "").strip()
    label = cite(hit["law"], hit["section"]) + (f" – {hit['heading']}" if hit["heading"] else "")

    if len(full) <= MAX_SECTION_CHARS:
        text = f"{label}\n{full}"
    else:
        # Too long to send whole: starting from the best-matching part, keep
        # each matching part with the parts right before and after it, until
        # we reach MAX_SECTION_CHARS.
        parts = split_long(full)
        keep, size = set(), 0
        for p in sorted(matched_parts, key=matched_parts.get, reverse=True):
            for n in (p, p - 1, p + 1):
                if 1 <= n <= len(parts) and n not in keep:
                    if keep and size + len(parts[n - 1]) > MAX_SECTION_CHARS:
                        break
                    keep.add(n)
                    size += len(parts[n - 1])
        keep = sorted(keep)
        pieces, previous = [], 0
        for n in keep:
            if n != previous + 1:
                pieces.append("[...]")
            pieces.append(parts[n - 1])
            previous = n
        if previous != len(parts):
            pieces.append("[...]")
        text = f"{label} (excerpt)\n" + "\n".join(pieces)

    return {**hit, "text": text, "part": 1, "total_parts": 1}


def retrieve(queries, k=8, province="ON"):
    """Return the k best *sections* for one or more search queries.

    Searches each query for many chunks, keeps each section's best score
    (so two parts of one section don't take two places), then returns the
    top k sections in full.
    """
    best, matched = {}, {}
    for query in queries:
        for hit in search(query, k * 4, province):
            key = (hit["law"], hit["section"])
            parts = matched.setdefault(key, {})
            parts[hit["part"]] = max(parts.get(hit["part"], 0), hit["score"])
            if key not in best or hit["score"] > best[key]["score"]:
                best[key] = hit
    top = sorted(best.values(), key=lambda h: h["score"], reverse=True)[:k]
    return [expand(h, matched[(h["law"], h["section"])]) for h in top]


def show(question, k=5):
    """Print the top results for a question in a readable way."""
    print(f"\nQ: {question}")
    for i, r in enumerate(search(question, k), start=1):
        part = f" (part {r['part']} of {r['total_parts']})" if r["total_parts"] > 1 else ""
        print(f"  {i}. [{r['score']:.3f}] {r['law']}, s. {r['section']} – {r['heading']}{part}")


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        build()
    elif sys.argv[1:]:
        show(" ".join(sys.argv[1:]))
    else:
        print(__doc__)
