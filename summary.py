""""Get ready for a lawyer": turn a conversation into a case summary a lawyer
can use at a first meeting.

The person's own messages are not copied in. Instead the AI rewrites the
facts in neutral, professional language (third person, "the client"), and
lays them out the way a lawyer's intake note would be:
  1. Matter overview: area of law, province, and a short statement of the matter
  2. Parties
  3. Facts as reported, in date order where possible
  4. Key dates and possible deadlines
  5. Documents the person shared
  6. Legal issues raised
  7. Laws cited (each with a one-line note written from the section's text)
  8. Options the answers described
  9. Information still needed, and the client's questions for counsel

It is legal information, not advice: the AI is told not to recommend anything
and not to add facts the person didn't give.
"""

import json
import re
from datetime import date
from pathlib import Path

from get_laws import CIVIL_CODE, cite  # noqa: F401

import anthropic
from fpdf import FPDF

from answer import DISCLAIMER, MODEL
from citations import extract_citations

FONTS = Path(__file__).parent / "fonts"
MAX_LAWS = 6  # keeps the summary to about two pages

SUMMARY_PROMPT = """You prepare a case summary that a person will hand to a lawyer, paralegal or community legal clinic at a first meeting. You get the conversation the person had with The Bridge (a legal information assistant), notes on any documents they shared, and the text of the law sections the assistant cited.

Write it the way an experienced intake clerk would write a file note for a lawyer: neutral, precise, third person ("the client"), in complete professional sentences. Never copy the person's wording, slang, emotion or typos; restate the facts in plain professional language. Keep every concrete detail that matters legally: dates, amounts, addresses or places (general only), names of organizations, what was said or sent, by whom, and when.

Strict rules:
- Use only facts the person stated or that appear in the document notes. Never invent or assume facts, dates or amounts. If something important is unclear, put it under "gaps" instead.
- Mark anything the person was unsure about as "reportedly" or "the client believes".
- This is legal information, not legal advice: never recommend what the client should do, and never predict the outcome.

Reply with only JSON with these keys:
- "area": the area of law in a few words, without the province (e.g. "Residential tenancy: rent increase", "Employment: termination").
- "overview": 2 to 3 sentences stating the matter for a lawyer: who the client is in relation to the other party, what happened in essence, and what the client is seeking (only if they said so).
- "parties": a list of {"role": e.g. "Client", "Landlord", "Employer", "description": one short line, no personal names unless the person gave an organization's name}.
- "facts": a list of short factual statements in date order where possible, each one sentence, e.g. "On or about March 3, 2026, the landlord delivered a written notice of rent increase." Up to 10.
- "dates": a list of {"date": the date or period as stated (e.g. "November 28", "Within 90 days of notice"), "what": what happened or is due}. Include deadlines or time limits the assistant's answers mentioned, starting their "what" with "Possible deadline: ". Empty list if none.
- "issues": 2 to 5 legal issues framed as neutral questions, e.g. "Whether the notice of rent increase complied with the 90-day notice requirement."
- "laws": one item per law section given to you, in the same order: {"ref": the ref exactly as given, "note": one sentence (at most 25 words) saying what that section provides and why it may be relevant, based only on its text}.
- "options": up to 5 procedural or practical options the assistant's answers said the law provides, stated neutrally (e.g. "Filing a T1 application with the Landlord and Tenant Board"). Only include options stated in the answers.
- "gaps": 2 to 5 facts or documents a lawyer would likely ask for that the client has not provided yet (e.g. "Copy of the written lease", "Exact date the notice was received").
- "questions": 3 to 5 specific questions the client may want to ask counsel.

Write in English, or in French if the person wrote in French."""


def cited_sections(messages, lookup):
    """Every (law, section) cited in the assistant's replies that we have text for."""
    found = []
    for m in messages:
        if m["role"] == "assistant" and not m.get("error"):
            for c in extract_citations(m["content"], None):
                key = (c["law"], c["section"])
                if key in lookup and key not in found:
                    found.append(key)
    return found


def _list(value, keys=None):
    """A clean list from the AI's JSON: strings, or dicts with the given keys."""
    items = value if isinstance(value, list) else []
    if keys is None:
        return [str(i).strip() for i in items if str(i).strip()]
    return [{k: str(i.get(k, "")).strip() for k in keys} for i in items if isinstance(i, dict)]


def build_summary(messages, lookup, province=""):
    """Ask Claude to write the case summary. Returns a dict."""
    sections = cited_sections(messages, lookup)[:MAX_LAWS]
    transcript = "\n\n".join(
        f"{'CLIENT' if m['role'] == 'user' else 'ASSISTANT'}: {m['content']}"
        for m in messages if not m.get("error")
    )
    documents = [d for m in messages for d in m.get("files", [])]
    if documents:
        transcript += "\n\nDOCUMENTS THE CLIENT SHARED:\n" + "\n\n".join(
            f"{d['name']} ({d['what']}):\n{d['notes']}" for d in documents)
    law_text = "\n\n".join(
        f'<section ref="{cite(law, number)}">\n{lookup[(law, number)]["text"][:3000]}\n</section>'
        for law, number in sections
    )
    response = anthropic.Anthropic().messages.create(
        model=MODEL,
        max_tokens=4000,
        output_config={"effort": "low"},
        system=SUMMARY_PROMPT,
        messages=[{"role": "user", "content": f"<jurisdiction>{province or 'Not stated'}</jurisdiction>\n\n<conversation>\n{transcript}\n</conversation>\n\n"
                                              f"<sections>\n{law_text}\n</sections>"}],
    )
    text = "".join(b.text for b in response.content if b.type == "text")
    match = re.search(r"\{.*\}", text, re.S)
    try:
        data = json.loads(match.group(0)) if match else {}
    except json.JSONDecodeError:
        data = {}
    notes = {item.get("ref"): item.get("note", "") for item in data.get("laws", []) if isinstance(item, dict)}
    return {
        "area": str(data.get("area", "")).strip(),
        "overview": str(data.get("overview", "")).strip(),
        "parties": _list(data.get("parties"), ("role", "description")),
        "facts": _list(data.get("facts")),
        "dates": _list(data.get("dates"), ("date", "what")),
        "issues": _list(data.get("issues")),
        "laws": [(cite(law, n), lookup[(law, n)]["heading"], notes.get(cite(law, n), ""),
                  lookup[(law, n)]["url"]) for law, n in sections],
        "options": _list(data.get("options")),
        "gaps": _list(data.get("gaps")),
        "questions": _list(data.get("questions")),
    }


class SummaryPDF(FPDF):
    def footer(self):
        self.set_y(-14)
        self.set_font("DejaVu", size=7.5)
        self.set_text_color(110, 110, 110)
        self.multi_cell(0, 3.6, f"{DISCLAIMER}  The Bridge · page {self.page_no()}", align="C")


def make_pdf(summary, messages, province=""):
    """Lay out the case summary on letter-size pages and return the PDF bytes."""
    pdf = SummaryPDF(format="Letter")
    pdf.add_font("DejaVu", "", str(FONTS / "DejaVuSans.ttf"))
    pdf.add_font("DejaVu", "B", str(FONTS / "DejaVuSans-Bold.ttf"))
    pdf.set_margins(18, 16, 18)
    pdf.set_auto_page_break(True, margin=20)
    pdf.add_page()
    ink, grey, accent = (25, 25, 25), (95, 95, 95), (20, 40, 80)

    def heading(text):
        pdf.ln(2.5)
        pdf.set_font("DejaVu", "B", 11)
        pdf.set_text_color(*accent)
        pdf.cell(0, 6.5, text.upper(), new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(*accent)
        pdf.set_line_width(0.3)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
        pdf.ln(1.5)
        pdf.set_text_color(*ink)

    def para(text, size=9.5, bold=False, indent=0, color=ink):
        pdf.set_text_color(*color)
        pdf.set_font("DejaVu", "B" if bold else "", size)
        pdf.set_x(pdf.l_margin + indent)
        pdf.multi_cell(0, size * 0.48, text, align="L", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(*ink)

    def bullets(items, numbered=False):
        """A list with a hanging indent, so wrapped lines line up under the text."""
        for n, item in enumerate(items, 1):
            pdf.set_font("DejaVu", "", 9.5)
            pdf.set_x(pdf.l_margin + 2)
            pdf.cell(6, 4.56, f"{n}." if numbered else "•")
            pdf.multi_cell(0, 4.56, item, align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(0.5)

    def label_rows(rows):
        """Two columns (label, text), both wrapping, each row starting below the taller one."""
        label_w = 50
        for label, text in rows:
            if pdf.get_y() > pdf.h - 40:
                pdf.add_page()
            top = pdf.get_y()
            pdf.set_font("DejaVu", "B", 9.5)
            pdf.set_xy(pdf.l_margin + 2, top)
            pdf.multi_cell(label_w - 4, 4.6, label, align="L", new_x="LMARGIN", new_y="NEXT")
            bottom = pdf.get_y()
            pdf.set_font("DejaVu", "", 9.5)
            pdf.set_xy(pdf.l_margin + label_w, top)
            pdf.multi_cell(0, 4.6, text, align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.set_y(max(bottom, pdf.get_y()) + 0.8)

    # Title block
    pdf.set_font("DejaVu", "B", 18)
    pdf.set_text_color(*ink)
    pdf.cell(0, 9, "Case summary for counsel", new_x="LMARGIN", new_y="NEXT")
    details = [f"{date.today():%B %-d, %Y}"]
    if province:
        details.append(f"Jurisdiction: {province}")
    if summary.get("area"):
        details.append(f"Area of law: {summary['area']}")
    para("   |   ".join(details), size=9, color=grey)
    para("Facts are as reported by the client and have not been verified. "
         "Prepared with The Bridge, a legal information tool.", size=8.5, color=grey)

    if summary.get("overview"):
        heading("Matter overview")
        para(summary["overview"])

    if summary.get("parties"):
        heading("Parties")
        label_rows((p["role"] or "Party", p["description"]) for p in summary["parties"])

    heading("Facts as reported")
    if summary.get("facts"):
        bullets(summary["facts"], numbered=True)
    else:
        para("The client has not yet described the facts in detail.")

    if summary.get("dates"):
        heading("Key dates and possible deadlines")
        label_rows((d["date"] or "Date unclear", d["what"]) for d in summary["dates"])

    documents = [d for m in messages for d in m.get("files", [])]
    if documents:
        heading("Documents provided")
        bullets(f"{d['name']}: {d['what']}" for d in documents)

    if summary.get("issues"):
        heading("Legal issues")
        bullets(summary["issues"], numbered=True)

    heading("Relevant legislation")
    if not summary["laws"]:
        para("No specific sections were cited in the conversation.")
    for ref, title, note, url in summary["laws"]:
        para(ref + (f" ({title})" if title else ""), bold=True)
        if note:
            para(note, indent=2)
        para(f"Official text: {url}", size=7.5, indent=2, color=grey)
        pdf.ln(0.8)

    used = {}
    for m in messages:
        for pol in m.get("policies", []):
            if m["role"] == "assistant" and (pol["name"] in m["content"] or pol["name"].split(":")[0] + ":" in m["content"]):
                used.setdefault(pol["name"], pol)
    if used:
        heading("Policies and rules")
        for name, pol in used.items():
            para(name, bold=True)
            para(f"{pol['kind']}, checked on {pol['checked']}. These can change: check the official page.", indent=2)
            para(f"Official page: {pol['url']}", size=7.5, indent=2, color=grey)
            pdf.ln(0.8)

    if summary.get("options"):
        heading("Options described")
        bullets(summary["options"])

    if summary.get("gaps"):
        heading("Information still needed")
        bullets(summary["gaps"])

    if summary.get("questions"):
        heading("Client's questions for counsel")
        bullets(summary["questions"], numbered=True)

    pdf.ln(2)
    para("This summary describes what the law says, based on an unofficial copy of the legislation. "
         "It is not legal advice and may be incomplete. Always check the official text.", size=8.5, color=grey)
    return bytes(pdf.output())
