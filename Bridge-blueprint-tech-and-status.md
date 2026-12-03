# Bridge blueprint: updated technology and status sections

These sections replace sections 8 to 14, 16, 17 and 18 of the August 2026
blueprint, so it matches the app as it is on December 2, 2026. Sections 1 to 7
(problem, solution, market, competitors, business model, marketing, pitch
answers) are unchanged, except for the notes at the end of this file.

---

## 8. Technology stack (as built)

The Bridge is a working web app, live on Streamlit Community Cloud and built
with Claude Code. Everything below is in use today.

| Part | What it uses | Why |
|---|---|---|
| Website | Streamlit (Python), deployed from GitHub | One language for the whole app, free hosting |
| AI model | Claude Haiku 5.5 (Anthropic API) | The cheapest current Claude model; accurate enough when it's given the law text |
| Search | ChromaDB (vector database) with the free BAAI bge-small embedding model | Runs inside the app, no extra service or bill |
| Ontario law | The A2AJ Canadian Legal Data dataset (Osgoode Hall Law School and Toronto Metropolitan University), linked to the official text on ontario.ca/laws | Clean, section-by-section copies of Ontario statutes and regulations |
| Federal rules | The official Justice Laws XML (laws-lois.justice.gc.ca) | Official source for the Air Passenger Protection Regulations |
| Company and regulator pages | Read with Claude's web fetch tool, then saved as dated copies | Most of these sites block ordinary download scripts |
| PDF summaries | fpdf2 with the free DejaVu Sans font | Accented letters print correctly |
| Version control | GitHub | Every change to the code and the legal database is recorded |

There's no LangChain, Pinecone or CanLII API in the build. The same jobs
(search, retrieval, connecting the database to Claude) are done in a few
hundred lines of the app's own Python, which keeps it free and easy to check.

## 9. How an answer is made (the RAG pipeline)

1. **The person describes their situation** in their own words, in any
   language, and can attach a letter, notice, lease, pay stub or photo.
2. **Files are read once** into short notes (who, dates, amounts, key wording).
   The person can see the notes, and the files themselves aren't stored.
3. **The question is made self-contained**, using earlier messages in the
   conversation and the notes on any files.
4. **A safety check runs at the same time.** It looks for immediate danger,
   criminal charges, immigration matters, or a court date already set.
5. **The question is rewritten into legal terms**, for example "fired" becomes
   "termination of employment".
6. **Search:** both versions of the question are matched by meaning against
   every section. About 40 candidate sections are found, and Claude picks the
   8 most useful. Matching federal rules and company policies are added when
   they're relevant enough.
7. **The answer is written only from those sources.** It cites the section for
   every point and follows the golden rule (information, not advice). If the
   sources don't cover the question, it says "I couldn't find this in the laws
   I have."
8. **The answer appears live, word by word.** Underneath are the exact law and
   policy text used, links to official bodies, a professional-help box or a
   911 box when needed, a "How sure is this?" check, and a "Flag this answer"
   button.

## 10. The legal database (as built)

- **27 Ontario Acts and 23 of their regulations: 5,304 sections of law.**
  Topics: renting and condos, work and workplace safety, injuries (WSIB),
  buying things, payday loans and debt collectors, family and custody, child
  protection, health consent, mental health, health records, long-term care,
  Ontario Works and ODSP, human rights, school, driving, tickets, small claims
  court, alcohol, cannabis, smoking, dog bites, trespassing, and food premises
  (restaurants).
- **A policy library of 15 sources (225 sections), each dated:**
  - Air travel: the federal Air Passenger Protection Regulations, the Canadian
    Transportation Agency's complaints page, and Air Canada, WestJet and Porter
    pages on baggage and flight disruptions.
  - Phone and internet: the CRTC Wireless Code and Internet Code, and the CCTS
    complaints page.
  - Stores: Canadian Tire, Best Buy Canada and Walmart Canada return policies.
  - Food and delivery: DoorDash and SkipTheDishes help pages on wrong or missing orders.
- **Every section keeps its source:** law name, section number, heading, and a
  link to the official page.
- **Answers say what kind of rule they're quoting.** Law and the rules
  companies must follow are kept separate from a company's own policy, which
  can change at any time.
- **Not included yet:** court decisions, other provinces, the federal
  Criminal Code, immigration and tax law. Flair, Costco and Shoppers Drug Mart
  are also missing, because their sites block automated reading.

## 11. Powering Bridge with Claude (as built)

- **Model:** Claude Haiku 5.5 for every step (search rewrite, picking
  sections, safety check, reading files, answers, the judge in tests). Testing
  showed it's accurate enough when it's given the law text.
- **The system prompt's rules:**
  1. Answer only from the provided sections, never from memory.
  2. Cite the law and section for every claim.
  3. If the sources don't answer it, say so.
  4. The golden rule: say what the law says and what options it describes
     ("People in this situation can..."), never "you should".
  5. End with the disclaimer.
- **Tone:** one short, genuine acknowledgment for stressful situations, then
  plain language.
- **Language:** replies in the person's language, with law names and
  citations in English and a note that the translation is unofficial.

## 12. Token costs (measured design, estimated cost)

- **Each answer** uses about five small Claude Haiku 5.5 calls (rewrite,
  safety check, section picking, the answer, and a follow-up rewrite in longer
  conversations). They total roughly 30,000 to 40,000 input tokens and a few
  thousand output tokens.
- **At $0.10 per million input tokens and $0.50 per million output tokens**,
  that's roughly half a cent per answer. This is an estimate from typical
  token counts, not a measured bill; the Anthropic Console usage page gives
  the real figure.
- **Optional extras cost a little more:** "How sure is this?" (5 extra
  answers), reading a file (one call per file), and the lawyer PDF (one call).
- **Built-in cost controls:** only the 8 most relevant sections are sent, not
  whole statutes; only the last 8 messages of a conversation are sent; and
  each file is read once into notes, which are reused instead of the file.

## 13. Accuracy framework (what's in place)

| Layer | Status |
|---|---|
| Disclaimer on every page and every answer | Done |
| Answers only from primary sources, with links and dates | Done |
| Golden rule (information, not advice) | Done, in the system prompt |
| Escalation | Done. Danger: a "call 911" box first. Criminal charges, immigration, a court date already set, family matters, or low confidence: a "talk to a professional" box with free help links. |
| Confidence check | Done ("How sure is this?", based on semantic entropy) |
| User flagging | Done (button under each answer), but flags are only kept on the computer running the app; the live site loses them when it restarts |
| Automated testing | Done: 37 test questions graded by an AI judge, plus a citation checker. Latest run (Nov 25, 2026): 34/37 correct, 0 made up, 5/5 out-of-scope questions declined. |
| Review by a lawyer or law students | **Not done yet.** Needed before a public launch. |
| Incorporation and insurance | **Not done yet.** |

**Escalation decision to confirm:** the August blueprint says Bridge should
*never answer* criminal, immigration, custody, tax or medical malpractice
questions. The app works differently:

- Family and custody questions get an answer plus a "talk to a professional"
  box, which was a deliberate choice.
- Criminal and immigration questions get the box. Criminal, tax and medical
  malpractice law aren't in the database, so those questions get "I couldn't
  find this" plus free help links.

Choose which approach the pitch describes.

## 14. Keeping the law current (as built)

- **Laws:** `update_laws.py` (also a button on the How it works page)
  re-downloads the laws, compares every section, and re-indexes only the ones
  that changed. Each run is logged with what changed.
- **Policies:** `python policies.py` downloads every policy page again and
  dates the new copies.
- **Version control:** the code, the law files and the search database are all
  on GitHub, so any past version can be restored.
- **Testing:** the 37-question test set and the citation checker are re-run
  after changes. Each run is saved with its date and time and never
  overwritten.
- **Not automated yet:** alerts when a law changes (RSS, email or Google
  Alerts), scheduled weekly test runs, and a review queue for flagged answers.

## 15. Where Bridge stands (December 2026)

**Phase 2 (Build MVP): done, and beyond the original plan.**

Built:
- An AI legal assistant with a Claude-style chat, live answers and follow-up
  questions
- 27 Ontario laws, 23 regulations, and a 13-source policy library
- Reading uploaded documents (PDFs, photos, text files)
- "Get ready for a lawyer": a one-page PDF with what happened, the laws that
  apply, options, and questions to ask
- Next-step links to official bodies, and a free legal help directory (Ontario)
- The 911 box, the professional-help box, and the confidence check
- The flag button, the test set and citation checker, and the update tool
- A public website on Streamlit Community Cloud
- Karen Mode: for small disputes (wrong orders, double charges, refused returns), answers show where
  you stand, what to ask for, and polite, firm talk tracks for what to say and write

Not built yet (from the plan):
- Community forum
- Mental health resources and check-ins
- User accounts, premium tier, daily limits, B2B licensing
- Case tracker, document templates, lawyer matching
- Landing page with email signups
- Provinces other than Ontario

**Phase 1 (Validate)** still needs to be done: user interviews, email signups,
and content.

## 16. Next steps

1. Get the live site answering again (new API key in Streamlit Secrets).
2. Have a licensed Ontario lawyer or a law school clinic review the system
   prompt, the disclaimer and a sample of answers.
3. Run 10 to 20 user interviews with people who've had a legal problem, using
   the live app.
4. Make the flag button save flags somewhere permanent, so real users' reports
   can be reviewed.
5. Add a simple landing page with email signups.
6. Decide the next areas to cover, based on what users ask that The Bridge
   can't answer.

---

## Notes on the rest of the blueprint

- **Founder name:** Helena is the founder. Change the last line of the
  blueprint from "Founder: Alina" to "Founder: Helena".
- **Statistics:** "14 million Canadians", "$25 billion" and "3 million
  immigrants in Ontario" each need a source you can name in the pitch.
- **Example stories:** lines like "I used Bridge to get a full refund from Air
  Canada" should be marked as example content until a real user says them.
- **Business model costs:** the old estimates ($0.01 to $0.30 per conversation,
  about $3 per premium user a month) are much higher than the estimate in
  section 12. Update them once you have real usage numbers from the Anthropic
  Console.
