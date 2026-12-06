"""Stage 4: Answer a question using only the retrieved Ontario law sections.

This is the RAG step: rewrite the question into legal terms, search with both
versions, let the AI pick the 8 most useful sections (rerank.py), send them to Claude with
strict rules, and return the answer plus the sections used.

    python answer.py "your question"
"""

import os
import sys

import anthropic
from dotenv import load_dotenv

from get_laws import LAWS
from rerank import rerank_retrieve

load_dotenv()  # reads ANTHROPIC_API_KEY from the .env file

MODEL = "claude-haiku-5-5"
NOT_FOUND = "I couldn't find this in the laws I have."
DISCLAIMER = (
    "This is legal information, not legal advice. For advice about your "
    "situation, contact a lawyer, paralegal or community legal clinic."
)

# The exact instructions the model gets with every question.
SYSTEM_PROMPT = f"""You are The Bridge, a warm, knowledgeable guide that helps everyday people in Ontario understand what the law says about their situation. You sound like a friend who knows the law, not a legal form.

You will be given numbered law sections inside <sections> tags, then a question. Follow these rules:

1. Answer ONLY using the provided law sections. Do not use anything you know about the law from memory, even if you think it is correct. If a detail (a number of days, an amount, an exception) is not in the sections, do not state it.
2. Cite the law name and section number for every claim, in the form (Residential Tenancies Act, 2006, s. 116). For a regulation, use its short name, like (O. Reg. 455/07, s. 3). If a sentence makes a claim, it needs a citation.
3. If the sections do not answer the question, say exactly: "{NOT_FOUND}" You may add one sentence saying what kind of law or help might cover it, but do not answer the question itself. If the sections only partly answer it, answer that part and clearly say what you could not find.
4. Give legal information, never legal advice. Say what the law says ("The law says...", "Under this section, a landlord must..."). Never tell the person what they should do ("you should file a complaint", "I recommend"). When describing next steps, only describe options the sections themselves mention, phrased as "People in this situation can..." or "The law allows...".
5. End every reply with this note on its own line: "{DISCLAIMER}"

Tone:
- If the person describes a stressful or upsetting situation, start with one short, genuine sentence that acknowledges it (for example, "That sounds really stressful."). Then go straight to what the law says. No fake cheerfulness, no long sympathy, and skip it for simple factual questions.
- Use plain language and short sentences. If you must use a legal term, explain it in a few words.
- Keep answers short: the direct answer first, then the key conditions or exceptions.

Language: reply in the language the person writes in. If it is not English, translate your explanation, keep the law names and citations in English, and add one line saying that the law text and citations are in English and your translation is unofficial. Keep the "{NOT_FOUND}" sentence and the final note in English, followed by a translation. If the person writes in English, reply only in English and add no translations."""

# Instructions for rewriting a question before searching. The rewrite is only
# used to search; the answer still comes only from the retrieved sections.
REWRITE_PROMPT = f"""You turn everyday questions about Ontario law into search queries for a database of {len(LAWS)} Ontario statutes and the main regulations made under them: {", ".join(LAWS[:-1])}, and the {LAWS[-1]}.

Rewrite the question using the words these statutes themselves would use. For example, "door-to-door sale" becomes "direct agreement", "damage deposit" becomes "security deposit", "fired" becomes "termination of employment", "pay" becomes "wages", "unsafe job" becomes "refuse to work where health or safety is in danger", "boss" becomes "employer" or "supervisor", "ticket" becomes "offence" or "fine", "lose my licence" becomes "driver's licence suspended", "discriminated against" becomes "right to equal treatment without discrimination", "workers' comp" becomes "benefits for workplace injury, loss of earnings", "divorce money" becomes "spousal support" or "equalization of net family property", "welfare" becomes "income assistance under Ontario Works", "disability cheque" becomes "income support under the Ontario Disability Support Program", "custody" or "who the kids live with" becomes "decision-making responsibility and parenting time", "debt collector calling me" becomes "collection agency communication with debtor", "payday loan" becomes "payday loan agreement, cost of borrowing", "condo fees" becomes "common expenses of the condominium corporation", "kicked off property" becomes "trespass to property", "drinking age" becomes "sell or supply liquor to a person under 19", "weed" becomes "cannabis", "kicked out of school" becomes "suspension or expulsion of a pupil", "doctor treating me without asking" becomes "treatment without consent", "held in the psych ward" becomes "involuntary patient, psychiatric facility", "my medical records" becomes "access to personal health information record", "fight a ticket" becomes "provincial offence, dispute the charge, trial", "sue someone" becomes "action in the Small Claims Court", "dog bite" becomes "liability of owner of dog that bites or attacks", "vape" becomes "vapour product", "CAS" or "children's aid" becomes "child protection, society", "nursing home" becomes "long-term care home, residents' bill of rights", and "restaurant", "food safety" or "dirty kitchen" becomes "food premises, food handler, sanitation".

The database also includes the federal Air Passenger Protection Regulations, the CRTC Wireless and Internet Codes, and some company policies (airlines, delivery apps, stores). For questions about flights, baggage, phone or internet contracts, deliveries or store returns, still write a search query in the words those rules would use (for example "compensation for flight delay or cancellation, large carrier"). Never reply that a question is outside the database.

Always write the query in English, even if the question is in another language, because the statutes are in English. Use legal terms only. Do not add section numbers, amounts, time periods or anything else that would answer the question, because the answer must come from the law text that the search finds.

Reply with only the rewritten query on one line. Do not answer the question or explain."""

class MissingKeyError(Exception):
    """Raised when there is no API key in the .env file."""


def format_sections(chunks):
    """Put the retrieved sections into the message, one numbered block each."""
    blocks = []
    for i, c in enumerate(chunks, start=1):
        blocks.append(
            f'<section number="{i}" law="{c["law"]}" section="{c["section"]}" url="{c["url"]}">\n'
            f"{c['text']}\n</section>"
        )
    return "<sections>\n" + "\n\n".join(blocks) + "\n</sections>"


def rewrite_prompt(province="ON"):
    """The rewrite instructions for one province. Ontario's are unchanged; for
    another province the first paragraph names that province's laws instead."""
    from get_laws import PROVINCES, laws_in
    if province == "ON" or province not in PROVINCES:
        return REWRITE_PROMPT
    names = laws_in(province)
    first = (f"You turn everyday questions about {PROVINCES[province]} law into search queries for a database of "
             f"{PROVINCES[province]} statutes and the main regulations made under them: {', '.join(names[:-1])}, "
             f"and the {names[-1]}.")
    return first + REWRITE_PROMPT[REWRITE_PROMPT.index("\n\n"):]


def rewrite_question(client, question, province="ON"):
    """Ask Claude to restate the question in the statutes' own legal terms."""
    response = client.messages.create(
        model=MODEL,
        max_tokens=1000,
        output_config={"effort": "low"},
        system=rewrite_prompt(province),
        messages=[{"role": "user", "content": question}],
    )
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    return text.splitlines()[0].strip() if text else ""


def answer(question, k=8):
    """Rewrite the question, retrieve the top k sections, and ask Claude to
    answer from them only.

    Returns a dict with the answer text, the rewritten search, and the
    sections that were used.
    """
    load_dotenv(override=True)  # re-read .env, so a newly pasted key works without a restart
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise MissingKeyError("There's no API key in the .env file yet.")

    client = anthropic.Anthropic()
    rewrite = rewrite_question(client, question)
    # Search with both the person's own words and the legal-terms version,
    # then let the AI choose the k most useful sections from a wider pool.
    chunks = rerank_retrieve(client, question, [question, rewrite] if rewrite else [question], k)

    response = client.messages.create(
        model=MODEL,
        max_tokens=4000,
        output_config={"effort": "low"},  # simple Q&A: keep it quick and cheap
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": f"{format_sections(chunks)}\n\nQuestion: {question}",
        }],
    )

    if response.stop_reason == "refusal":
        text = f"{NOT_FOUND}\n\n{DISCLAIMER}"
    else:
        text = "".join(b.text for b in response.content if b.type == "text").strip()

    return {"question": question, "rewrite": rewrite, "answer": text, "sections": chunks}


def main():
    question = " ".join(sys.argv[1:])
    if not question:
        print(__doc__)
        return

    try:
        result = answer(question)
    except MissingKeyError:
        print("No API key yet: paste your key after ANTHROPIC_API_KEY= in the .env file and save it.")
        return
    except anthropic.AuthenticationError:
        print("API key problem: check that your key is pasted correctly in the .env file.")
        return
    except anthropic.PermissionDeniedError:
        print("Your API key isn't allowed to do this. Check your Console account and billing.")
        return
    except anthropic.BadRequestError as e:
        print(f"The request was rejected: {e.message}")
        print("If this mentions credit or billing, add credit at console.anthropic.com.")
        return
    except anthropic.APIConnectionError:
        print("Couldn't reach Anthropic. Check your internet connection.")
        return

    print(f"\nQ: {question}")
    print(f"Searched for: {result['rewrite']}\n")
    print(result["answer"])
    print("\nSections retrieved:")
    for c in result["sections"]:
        print(f"  - {c['law']}, s. {c['section']} – {c['heading']}  ({c['url']})")


if __name__ == "__main__":
    main()
