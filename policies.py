"""The policy library: official rules and company policies beyond Ontario law.

For things like lost bags on Air Canada, a phone bill dispute, or returning
something to a store, the answer depends on federal rules and on the company's
own published policy, not just Ontario law. This file:

  1. downloads each source from its official page (see SOURCES),
  2. splits it into sections by heading (or by section number for the federal
     regulation), dropping menus and footers,
  3. saves a dated copy in policies/ and puts the sections in their own search
     collection, separate from the laws.

Run `python policies.py` to download everything again (to refresh),
`python policies.py --resume` to skip sources already checked today,
`python policies.py --new` to download only sources not saved yet, or
`python policies.py --index` to only rebuild the search collection.

How pages are downloaded: the federal regulation comes from the Justice Laws
website's official XML. Company and regulator pages are read with Claude's
web fetch tool, because many of these sites block ordinary download scripts.
The text is kept exactly as fetched; the AI does not rewrite it.
Sites that forbid automated reading in their robots rules are left out.
"""

import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import anthropic
import requests
from dotenv import load_dotenv

from search import _lock, embed, QUERY_PREFIX

POLICY_DIR = Path(__file__).parent / "policies"
COLLECTION = "policies"
MAX_CHARS = 1500       # longer sections are split at paragraph breaks
FETCH_MODEL = "claude-haiku-5-5"

FEDERAL_REG = "Federal regulation"
REGULATOR = "Regulator rules"
COMPANY = "Company policy"

# group, name (how answers cite it), kind, official page, how to fetch, and
# optional start/end text to keep just the part that matters.
SOURCES = [
    # ---- Air travel ---------------------------------------------------------
    {"group": "Air travel", "name": "Air Passenger Protection Regulations", "kind": FEDERAL_REG,
     "url": "https://laws-lois.justice.gc.ca/eng/regulations/SOR-2019-150/FullText.html",
     "xml": "https://laws-lois.justice.gc.ca/eng/XML/SOR-2019-150.xml",
     "about": "Canada-wide rules on what airlines owe passengers for delays, cancellations, "
              "denied boarding and lost or damaged bags."},
    {"group": "Air travel", "name": "Canadian Transportation Agency: Air travel complaints", "kind": REGULATOR,
     "url": "https://otc-cta.gc.ca/eng/air-travel-complaints-overview",
     "about": "How to complain to the federal agency if an airline doesn't resolve your problem."},
    {"group": "Air travel", "name": "Air Canada: Delayed or damaged baggage", "kind": COMPANY,
     "url": "https://www.aircanada.com/ca/en/aco/home/plan/baggage/delayed-damaged-baggage.html",
     "about": "Air Canada's steps and deadlines for delayed, damaged or lost bags."},
    {"group": "Air travel", "name": "Air Canada: Flight disruptions", "kind": COMPANY,
     "url": "https://www.aircanada.com/ca/en/aco/home/fly/flight-information/flight-disruptions.html",
     "about": "Air Canada's policy on delays and cancellations."},
    {"group": "Air travel", "name": "WestJet: Baggage expenses and claims", "kind": COMPANY,
     "url": "https://www.westjet.com/en-ca/baggage/delayed-damaged/submit-expenses",
     "about": "How to ask WestJet to pay you back for delayed or damaged bags."},
    {"group": "Air travel", "name": "WestJet: Flight interruptions and passenger rights", "kind": COMPANY,
     "url": "https://www.westjet.com/en-ca/interruptions",
     "about": "WestJet's policy on delays, cancellations and compensation."},
    {"group": "Air travel", "name": "Porter: Delayed or damaged baggage", "kind": COMPANY,
     "url": "https://www.flyporter.com/en-ca/travel-information/baggage/delayed-or-damaged-baggage",
     "about": "Porter's steps for delayed or damaged bags."},
    # ---- Phone and internet -------------------------------------------------
    {"group": "Phone and internet", "name": "CRTC Wireless Code", "kind": REGULATOR,
     "url": "https://crtc.gc.ca/eng/archive/2017/2017-200.htm", "split": "code",
     "start": "Appendix 1 to Telecom Regulatory Policy", "end": "Appendix 2 to Telecom Regulatory Policy",
     "about": "Federal rules for cell phone contracts: cancelling, unlocking, bill shock, trial periods."},
    {"group": "Phone and internet", "name": "CRTC Internet Code", "kind": REGULATOR,
     "url": "https://crtc.gc.ca/eng/archive/2019/2019-269.htm", "split": "code",
     "start": "Appendix to Telecom Regulatory Policy", "end": "Date modified:",
     "about": "Federal rules for home internet contracts: prices, cancelling, outages."},
    {"group": "Phone and internet", "name": "CCTS: How to file a complaint", "kind": REGULATOR,
     "url": "https://www.ccts-cprst.ca/for-consumers/telecom-complaints/methods-of-submitting-a-complaint/",
     "about": "The free complaints commission for phone, internet and TV services."},
    {"group": "Phone and internet", "name": "Rogers: Returning a wireless phone or accessory", "kind": COMPANY,
     "url": "https://www.rogers.com/support/mobility/returning-a-wireless-phone-or-accessory",
     "about": "Rogers' return period and conditions for phones and accessories."},
    {"group": "Phone and internet", "name": "Bell: Equipment returns and refunds", "kind": COMPANY,
     "url": "https://support.bell.ca/billing-and-accounts/Policies/Returns",
     "about": "Bell's return period and conditions for phones and other equipment."},
    # ---- Food and delivery (for Karen Mode) ----------------------------------
    {"group": "Food and delivery", "name": "DoorDash: Missing or incorrect items", "kind": COMPANY,
     "url": "https://help.doordash.com/en-us/consumers/article/my-order-was-missing-an-item-incorrect-order",
     "about": "How to report a missing or wrong item in a DoorDash order, and what DoorDash may do "
              "(DoorDash's general help page, not a Canada-only page)."},
    {"group": "Food and delivery", "name": "SkipTheDishes: Frequently asked questions", "kind": COMPANY,
     "url": "https://www.skipthedishes.com/faq",
     "about": "Skip's answers on wrong orders, cancellations, refunds and contacting support."},
    {"group": "Food and delivery", "name": "Instacart Canada: Quality guarantee terms", "kind": COMPANY,
     "url": "https://instacart.ca/help/article/quality-guarantee-terms",
     "about": "Instacart's refunds and credits for missing, damaged or wrong grocery items."},
    # ---- Stores -------------------------------------------------------------
    {"group": "Stores and returns", "name": "Canadian Tire: Returns", "kind": COMPANY,
     "url": "https://www.canadiantire.ca/en/customer-service/returns.html",
     "about": "Canadian Tire's return policy."},
    {"group": "Stores and returns", "name": "Best Buy Canada: Return and exchange policies", "kind": COMPANY,
     "url": "https://www.bestbuy.ca/en-ca/help/returns-and-exchanges/best-buy-return-and-exchange-policies",
     "about": "Best Buy Canada's return and exchange policy."},
    {"group": "Stores and returns", "name": "Walmart Canada: Standard return policy", "kind": COMPANY,
     "url": "https://www.walmart.ca/en/help/article/return-policy/6657a60d5a3f4e6cbd1409330b680562",
     "about": "Walmart Canada's return policy."},
    {"group": "Stores and returns", "name": "Home Depot Canada: Return policy", "kind": COMPANY,
     "url": "https://www.homedepot.ca/returns",
     "about": "Home Depot Canada's return period, exceptions and refunds."},
    {"group": "Stores and returns", "name": "IKEA Canada: Return policy", "kind": COMPANY,
     "url": "https://www.ikea.com/ca/en/customer-service/returns-claims/return-policy",
     "about": "IKEA Canada's return periods for unopened and opened products, and exceptions."},
    {"group": "Stores and returns", "name": "Apple Canada: Sales and refund policy", "kind": COMPANY,
     "url": "https://www.apple.com/ca/legal/sales-support/sales-policies/retail_ca.html",
     "about": "Apple's return period, refunds and price adjustments for purchases in Canada."},
    {"group": "Stores and returns", "name": "Office of Consumer Affairs (Government of Canada): Refund and exchange", "kind": REGULATOR,
     "url": "https://ised-isde.canada.ca/site/office-consumer-affairs/en/business-practices-and-consumer-concerns/refund-and-exchange",
     "about": "The federal consumer office's explanation of when a store has to give a refund or exchange."},
    # ---- Banks and credit cards ---------------------------------------------
    {"group": "Banks and credit cards", "name": "FCAC: How to file a complaint with your financial institution", "kind": REGULATOR,
     "url": "https://www.canada.ca/en/financial-consumer-agency/services/complaints/file-complaint-financial-institution.html",
     "about": "The federal agency's steps for complaining to a bank or credit card company, and where to go next."},
]

# Tried and left out (Nov 25, 2026), so nobody adds them by mistake:
NOT_INCLUDED = {
    "Flair Airlines": "its website blocks automated reading",
    "Porter (claims page)": "its robots rules don't allow automated reading",
    "Costco Canada": "its robots rules don't allow automated reading",
    "Shoppers Drug Mart": "its return page loads without the policy text",
    "Uber Eats": "its help pages block automated reading",
    "Amazon.ca": "its robots rules don't allow automated reading",
    "Tim Hortons and McDonald's Canada": "no published refund policy for wrong orders was found",
    "Air Transat": "its website doesn't allow automated reading (Dec 11, 2026)",
    "VIA Rail and TELUS": "their pages load the policy text only in a browser, so the download got just menus (Dec 11, 2026)",
    "Loblaw stores (Real Canadian Superstore and others)": "no official return policy page was found (Dec 11, 2026)",
}

# Headings of menus, footers and other parts that aren't the policy itself.
SKIP_HEADING = re.compile(
    r"related topics|more information|additional links|customer support|special offers|about |follow us|"
    r"connect with|sign up|newsletter|download (the|our) app|footer|site map|quick links|need (more )?help\?|"
    r"popular|you may also like|share this|cookie",
    re.I,
)


def slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


# ---- Downloading --------------------------------------------------------------
def fetch_page(client, url):
    """Read a web page with Claude's web fetch tool. Returns its text (Markdown)."""
    response = client.messages.create(
        model=FETCH_MODEL,
        max_tokens=500,
        output_config={"effort": "low"},
        tools=[{"type": "web_fetch_20260209", "name": "web_fetch", "max_uses": 1}],
        messages=[{"role": "user", "content": f"Fetch {url} and reply only with OK."}],
    )
    for block in response.content:
        if block.type == "web_fetch_tool_result":
            result = block.content.to_dict()
            if "error_code" in result:
                raise RuntimeError(result["error_code"])
            return result["content"]["source"]["data"]
    raise RuntimeError("the page wasn't fetched")


def clean(text):
    """Remove link addresses and images, keeping the words."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)            # images
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)        # [words](link) -> words
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def split_page(markdown, start=None, end=None):
    """Split a fetched page into [(heading path, text)], keeping only the main content."""
    lines = markdown.splitlines()
    first = next((i for i, l in enumerate(lines) if l.startswith("# ")), 0)
    if start:
        first = next((i for i, l in enumerate(lines) if start in l), first)
    last = len(lines)
    if end:
        last = next((i for i, l in enumerate(lines) if i > first and end in l), last)
    parts, path, body, skipping = [], {}, [], False

    def flush():
        text = clean("\n".join(body))
        if text and not skipping and len(text) > 40:
            parts.append((" > ".join(path[k] for k in sorted(path)), text))
        body.clear()

    for line in lines[first:last]:
        heading = re.match(r"^(#{1,4})\s+(.*)", line)
        if heading:
            flush()
            level, title = len(heading.group(1)), clean(heading.group(2))
            path = {k: v for k, v in path.items() if k < level}
            path[level] = title
            # Skip menus and the like, and everything under a page's footer.
            skipping = bool(SKIP_HEADING.search(title)) or any("footer" in t.lower() for t in path.values())
        else:
            body.append(line)
    flush()
    return parts


CODE_PART = re.compile(r"^([A-J])\.\s+([A-Z][^.:;,]{2,70})$")
CODE_RULE = re.compile(r"^(\d+)\.\s+([A-Z][^.:;,]{2,90})$")


def split_code(text, start, end):
    """Split a CRTC code (the appendix of its decision) into its rules:
    [("G. Contract cancellation and extension > 2. Trial period", text)]."""
    lines = text.splitlines()
    first = next((i for i, l in enumerate(lines) if start in l), 0)
    last = next((i for i, l in enumerate(lines) if i > first and end in l), len(lines))
    parts, part, rule, body = [], "", "", []

    def flush():
        words = clean("\n".join(body))
        if words:
            parts.append((" > ".join(x for x in (part, rule) if x) or "Introduction", words))
        body.clear()

    for line in lines[first:last]:
        stripped = line.strip()
        if CODE_PART.match(stripped) or stripped in ("Definitions", "Preamble") or stripped.endswith("– Definitions"):
            flush()
            part, rule = " ".join(stripped.split()), ""
        elif CODE_RULE.match(stripped):
            flush()
            rule = " ".join(stripped.split())
        else:
            body.append(line)
    flush()
    return parts


def label(el):
    found = el.find("Label")
    return found.text.strip() if found is not None and found.text else ""


def text_of(el):
    """Readable text of one provision from the Justice Laws XML, with (1), (a) labels."""
    out = []
    for child in el:
        if child.tag == "Text":
            out.append(" ".join("".join(child.itertext()).split()))
        elif child.tag in ("Subsection", "Paragraph", "Subparagraph", "Clause", "Definition"):
            inner = text_of(child)
            lab = label(child)
            out.append(f"{lab} {inner}" if lab and child.tag != "Definition" else inner)
        elif child.tag == "ContinuedSectionSubsection" or child.tag.startswith("Continued"):
            out.append(" ".join("".join(child.itertext()).split()))
    return "\n".join(o for o in out if o)


def split_regulation(xml_text):
    """The federal regulation's sections: [("s. 23 Baggage", text)]."""
    root = ET.fromstring(xml_text)
    parts = []
    for section in root.iter("Section"):
        number = label(section)
        note = section.find("MarginalNote")
        heading = " ".join("".join(note.itertext()).split()) if note is not None else ""
        text = text_of(section)
        if number and text:
            parts.append((f"s. {number}" + (f" {heading}" if heading else ""), text))
    return parts


def chunk(parts):
    """Split long sections at paragraph breaks so search works well."""
    out = []
    for heading, text in parts:
        pieces, current = [], ""
        for para in text.split("\n\n"):
            if current and len(current) + len(para) > MAX_CHARS:
                pieces.append(current)
                current = ""
            current = f"{current}\n\n{para}".strip()
        if current:
            pieces.append(current)
        out += [(heading, piece) for piece in pieces]
    return out


def download():
    """Download every source and save a dated copy in policies/."""
    load_dotenv(Path(__file__).parent / ".env", override=True)
    client = anthropic.Anthropic(timeout=120, max_retries=1)  # don't wait forever on a slow site
    POLICY_DIR.mkdir(exist_ok=True)
    resume = "--resume" in sys.argv
    only_new = "--new" in sys.argv
    for source in SOURCES:
        saved = POLICY_DIR / f"{slug(source['name'])}.json"
        if only_new and saved.exists():
            continue
        if resume and saved.exists() and json.loads(saved.read_text())["checked"] == date.today().isoformat():
            print(f"  already  {source['name']} (checked today)")
            continue
        try:
            if "xml" in source:
                xml = requests.get(source["xml"], timeout=30, headers={"User-Agent": "Mozilla/5.0"})
                xml.raise_for_status()
                parts = split_regulation(xml.content)  # bytes, so accents decode correctly
            elif source.get("split") == "code":
                parts = split_code(fetch_page(client, source["url"]), source["start"], source["end"])
            else:
                parts = split_page(fetch_page(client, source["url"]), source.get("start"), source.get("end"))
            if not parts:
                raise RuntimeError("no policy text found on the page")
        except Exception as e:
            print(f"  SKIPPED  {source['name']}: {e} (keeping the earlier copy, if any)")
            continue
        record = {**source, "checked": date.today().isoformat(),
                  "parts": [{"heading": h, "text": t} for h, t in parts]}
        (POLICY_DIR / f"{slug(source['name'])}.json").write_text(json.dumps(record, indent=1, ensure_ascii=False))
        print(f"  saved    {source['name']}: {len(parts)} sections, {sum(len(t) for _, t in parts):,} characters")


# ---- Search -------------------------------------------------------------------
def load_policies():
    """Every saved source, in the order of SOURCES."""
    saved = {p.stem: json.loads(p.read_text()) for p in POLICY_DIR.glob("*.json")}
    return [saved[slug(s["name"])] for s in SOURCES if slug(s["name"]) in saved]


def policies_version():
    """Changes whenever a saved policy file is added, removed or updated."""
    return tuple(sorted((f.name, f.stat().st_size, f.stat().st_mtime) for f in POLICY_DIR.glob("*.json")))


def section_count():
    """How many sections the policy search should hold."""
    return sum(len(chunk([(p["heading"], p["text"]) for p in pol["parts"]])) for pol in load_policies())


def get_collection():
    import chromadb
    from search import DB_DIR
    with _lock:
        client = chromadb.PersistentClient(path=str(DB_DIR))
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def build_index():
    """Put every saved section in the policies search collection."""
    import chromadb
    from search import DB_DIR
    client = chromadb.PersistentClient(path=str(DB_DIR))
    if COLLECTION in [c.name for c in client.list_collections()]:
        client.delete_collection(COLLECTION)
    collection = get_collection()
    ids, docs, metas = [], [], []
    for policy in load_policies():
        for i, (heading, text) in enumerate(chunk([(p["heading"], p["text"]) for p in policy["parts"]])):
            ids.append(f"{slug(policy['name'])}-{i}")
            # The source name and heading go in front, so "Air Canada lost bag" finds Air Canada's page.
            docs.append(f"{policy['name']}. {heading}\n{text}")
            metas.append({"name": policy["name"], "group": policy["group"], "kind": policy["kind"],
                          "url": policy["url"], "checked": policy["checked"], "heading": heading})
    from vectors import vectors_for
    numbers = vectors_for("policies", list(zip(ids, docs)), prune=True)
    for start in range(0, len(ids), 256):
        collection.add(ids=ids[start:start + 256], documents=docs[start:start + 256],
                       embeddings=numbers[start:start + 256], metadatas=metas[start:start + 256])
    print(f"Indexed {len(ids)} policy sections from {len(load_policies())} sources.")


# Only passages at least this similar to the question are used, so a
# question about rent doesn't get airline policies mixed in.
MIN_SCORE = 0.62
RULE_MIN_SCORE = 0.68


def retrieve_policies(queries, k=4, rules=3):
    """The best policy passages for the search queries (may be fewer, or none):
    the k best overall, plus up to `rules` of the best official rules (federal
    regulation or regulator), so a company's page can't crowd out the rules
    the company must follow."""
    collection = get_collection()
    if not collection.count():
        return []
    best = {}
    for query in queries:
        results = collection.query(query_embeddings=embed([QUERY_PREFIX + query]), n_results=(k + rules) * 3)
        for id_, doc, meta, dist in zip(results["ids"][0], results["documents"][0],
                                        results["metadatas"][0], results["distances"][0]):
            score = round(1 - dist, 3)
            if score >= MIN_SCORE and (id_ not in best or score > best[id_]["score"]):
                best[id_] = {**meta, "text": doc.split("\n", 1)[1], "score": score}
    ranked = sorted(best.values(), key=lambda p: p["score"], reverse=True)
    picked = ranked[:k]
    # Extra rule slots need a closer match, so unrelated rules aren't added.
    picked += [p for p in ranked[k:] if p["kind"] != COMPANY and p["score"] >= RULE_MIN_SCORE][:rules]
    return picked


def format_policies(passages):
    """Policy passages for the AI's prompt."""
    return "\n\n".join(
        f'<policy source="{p["name"]}" kind="{p["kind"]}" checked="{p["checked"]}" '
        f'heading="{p["heading"]}">\n{p["text"]}\n</policy>' for p in passages
    )


if __name__ == "__main__":
    if "--index" not in sys.argv:
        print("Downloading policies...")
        download()
    build_index()
