"""Stage 2: Split each saved law into chunks, one per numbered section.

Each chunk keeps the law's name, the section number, the section heading and
the source URL. Long sections are split into smaller parts at subsection
boundaries like "(3)", but every part keeps its section number.
"""

import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path

from get_laws import BY_ARTICLE, CIVIL_CODE, cite  # noqa: F401

DATA_DIR = Path(__file__).parent / "data"
# One file per province or territory (data/chunks/ON.json, data/chunks/BC.json, ...),
# so no single file goes over GitHub's 100 MB limit as more laws are added.
CHUNKS_DIR = DATA_DIR / "chunks"

# Sections longer than this (in characters) get split into parts.
# ~1200 characters is roughly 250-300 words, which suits small embedding models.
MAX_CHARS = 1200

# A line that starts a new subsection, e.g. "(3) The notice shall..."
SUBSECTION_START = re.compile(r"^\(\d+(\.\d+)?\)")

# A line that starts a section, e.g. "116 (1) A landlord..." or a repealed
# range like "65.1-65.11 Repealed". group(1) is the section number.
SECTION_START = re.compile(r"^(\d+(?:\.\d+)*)(?:-[\d.]+)? ")

# How many sections ahead we may skip when a section has no line of its own.
LOOKAHEAD = 25


def find_headings(full_text, section_numbers):
    """Find the heading and Part for each section by reading the full text.

    In the full text, a section looks like:
        ## part vii general rules governing rent
        ### Notice of rent increase required
        116 (1) A landlord shall not increase the rent...

    We walk through the sections in order, so a line that merely starts with
    a number (like a year) isn't mistaken for a section. Some sections never
    get their own line (e.g. a repealed range "65.1-65.11 Repealed"), so we
    allow skipping a few sections ahead.
    """
    headings, parts = {}, {}
    current_part, last_heading = "", ""
    remaining = list(section_numbers)

    for line in full_text.splitlines():
        if line.startswith("## "):
            current_part = line[3:].strip()
        elif line.startswith("### "):
            last_heading = line[4:].strip()
        else:
            match = SECTION_START.match(line)
            if match and match.group(1) in remaining[:LOOKAHEAD]:
                skip_to = remaining.index(match.group(1))
                number = remaining[skip_to]
                del remaining[: skip_to + 1]
                headings[number] = last_heading
                parts[number] = current_part.title()
    return headings, parts


def is_empty(text):
    """Repealed or blank sections have no law left in them."""
    t = text.strip()
    return t == "[blank]" or (t.startswith("Repealed") and len(t) < 120)


def split_long(text):
    """Split a long section into parts of at most MAX_CHARS.

    We only cut between lines (never mid-sentence), and prefer to cut right
    before a new subsection like "(4)".
    """
    if len(text) <= MAX_CHARS:
        return [text]

    # Group lines into subsections.
    units = []
    for line in text.split("\n"):
        if SUBSECTION_START.match(line) or not units:
            units.append([line])
        else:
            units[-1].append(line)

    # A subsection that is itself too long gets broken into its lines.
    pieces = []
    for unit in units:
        joined = "\n".join(unit)
        pieces.extend(unit if len(joined) > MAX_CHARS else [joined])

    # Pack pieces together until a part would get too long.
    parts, current = [], ""
    for piece in pieces:
        if current and len(current) + 1 + len(piece) > MAX_CHARS:
            parts.append(current)
            current = piece
        else:
            current = f"{current}\n{piece}" if current else piece
    if current:
        parts.append(current)
    return parts


def chunk_law(law):
    """Turn one saved law into a list of chunks."""
    sections = law["sections"]
    headings, law_parts = find_headings(law["full_text"], list(sections))
    chunks = []

    for number, text in sections.items():
        if is_empty(text):
            continue
        heading = headings.get(number, "")
        pieces = split_long(text.strip())

        for i, piece in enumerate(pieces, start=1):
            # Regulations are labelled with their title and parent Act, e.g.
            # "O. Reg. 455/07 (Races, Contests and Stunts), a regulation under
            # the Highway Traffic Act, s. 3", so search knows what they're about.
            label = f"{law.get('display', law['name'])}, {'art.' if law['name'] in BY_ARTICLE else 's.'} {number}"
            if heading:
                label += f" – {heading}"
            if len(pieces) > 1:
                label += f" (part {i} of {len(pieces)})"

            chunks.append({
                "id": f"{law['citation']} s{number} p{i}",
                "law": law["name"],
                "province": law.get("province", "ON"),
                "citation": law["citation"],
                "section": number,
                "heading": heading,
                "law_part": law_parts.get(number, ""),
                "part": i,
                "total_parts": len(pieces),
                "url": law["url"],
                # The text we search over and show the AI: a label line so the
                # chunk makes sense on its own, then the law's own words.
                "text": f"{label}\n{piece}",
                # A fingerprint of the text, so Stage 6 can spot changes.
                "hash": hashlib.sha256(piece.encode()).hexdigest()[:16],
            })
    return chunks


def chunk_laws(laws):
    """Chunk several laws and return all their chunks in one list."""
    return [chunk for law in laws for chunk in chunk_law(law)]


def save_chunks(chunks):
    """Save the chunks, one file per province or territory, and remove the file
    of any province that no longer has chunks."""
    CHUNKS_DIR.mkdir(parents=True, exist_ok=True)
    by_province = {}
    for c in chunks:
        by_province.setdefault(c.get("province", "ON"), []).append(c)
    for province, mine in by_province.items():
        (CHUNKS_DIR / f"{province}.json").write_text(json.dumps(mine, indent=1, ensure_ascii=False))
    for f in CHUNKS_DIR.glob("*.json"):
        if f.stem not in by_province:
            f.unlink()


def chunk_files():
    return sorted(CHUNKS_DIR.glob("*.json"))


def load_chunks():
    """Every chunk, from all the province files."""
    return [c for f in chunk_files() for c in json.loads(f.read_text())]


def chunks_version():
    """Changes whenever any chunk file changes (used to refresh cached data)."""
    return tuple((f.name, f.stat().st_size, f.stat().st_mtime) for f in chunk_files())


def main():
    from get_laws import load_saved_laws

    all_chunks = chunk_laws(load_saved_laws())
    save_chunks(all_chunks)

    print(f"Saved {len(all_chunks)} chunks to {CHUNKS_DIR.name}/ (one file per province)\n")
    print(f"{'Law':<36}{'Sections':>9}{'Chunks':>8}{'No heading':>12}")
    for name, count in Counter(c["law"] for c in all_chunks).items():
        law_chunks = [c for c in all_chunks if c["law"] == name]
        n_sections = len({c["section"] for c in law_chunks})
        no_heading = len({c["section"] for c in law_chunks if not c["heading"]})
        print(f"{name:<36}{n_sections:>9}{count:>8}{no_heading:>12}")

    print("\n3 random chunks:")
    for c in random.sample(all_chunks, 3):
        print("=" * 70)
        print(f"[{c['id']}]  {c['law_part']}  {c['url']}")
        print("-" * 70)
        print(c["text"])
    print("=" * 70)


if __name__ == "__main__":
    main()
