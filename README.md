# The Bridge

**You deserve justice. We help you get there.**

**Try it:** https://ontario-law-ai-hairmdjbph7rmavchjbpbd.streamlit.app/

The Bridge helps everyday people in Ontario understand their rights and take
action, in plain, warm language, grounded in the real text of the law. It
answers only from the law sections it finds, cites the exact section for
every point, and points people to the right official body or free legal help.
It doesn't replace lawyers; it helps people show up ready. Built as a school
project by vibe coding with Claude Code.

**This is legal information, not legal advice.**

**Laws covered:** 34 Ontario Acts and 25 of their main regulations, grouped
into housing, work, money, family, health, benefits, rights and school,
driving and court, and everyday rules; every other province's, Yukon's and the
N.W.T.'s own laws for most of the same areas; and 19 federal Acts with 8 of
their regulations, which apply everywhere. The full list is on the app's
How it works page and in `get_laws.py`.

## How it works

1. **Get the laws** (`get_laws.py`; Ontario, each other province's, Yukon's and the Northwest Territories' own laws for most of the same areas, and federal laws that apply everywhere): downloads the Acts and regulations from the
   [A2AJ Canadian Legal Data](https://huggingface.co/datasets/a2aj/canadian-laws)
   dataset (an unofficial copy of Ontario e-Laws).
2. **Chunk** (`make_chunks.py`): one chunk per section, keeping the section
   number and heading. Saved in `data/chunks/`, one file per province or territory
   (`ON.json`, `BC.json`, ...), so no file comes near GitHub's 100 MB limit.
3. **Search by meaning** (`search.py`): embeds every chunk with the free
   `BAAI/bge-small-en-v1.5` model in a ChromaDB database (`db/`). The numbers are saved compactly in
   `vectors/` (`vectors.py`), so `db/` isn't stored on GitHub: the app rebuilds it
   from `vectors/` in seconds on startup. Questions are
   also rewritten into legal terms (`answer.py`), and Claude Haiku picks the 8
   best sections from about 40 matches (`rerank.py`).
4. **Answer** (`answer.py`, `chat.py`): Claude Haiku answers only from those
   sections, cites a section for every point, and says when it can't find
   something. Warm tone, information not advice, any language. Answers type
   out live, like Claude.
   - **Your documents** (`evidence.py`): people can attach PDFs, photos and
     .txt files (letters, notices, leases, pay stubs, screenshots of texts,
     court or tribunal decisions). Each file is read once into short notes
     (who, dates, amounts, key wording), which are shown to the person, used to
     search the laws, and given to the answer. Files are kept only for the
     browser session.
   - **Policy library** (`policies.py`, `policies/`, 23 sources): for flights,
     phone and internet, food delivery, store returns and bank complaints, the
     federal Air Passenger Protection Regulations, the CRTC Wireless and
     Internet Codes, the Canadian Transportation Agency, CCTS, Financial
     Consumer Agency of Canada and federal Office of Consumer Affairs pages, and
     the published policies of Air Canada, WestJet, Porter, Rogers, Bell,
     DoorDash, SkipTheDishes, Instacart, Canadian Tire, Best Buy, Walmart, Home
     Depot, IKEA and Apple. Each
     is downloaded from its official page, dated, split into sections and kept
     in its own search collection. Answers say whether they're quoting a rule
     companies must follow or a company's own policy. Refresh with
     `python policies.py`.
5. **Next steps and safety** (`help.py`): verified links to official bodies
   and free legal help; a "talk to a professional" box for serious situations;
   911 first for immediate danger.
6. **Checks:** an AI-judge evaluation (`evaluate.py`), a citation checker
   (`citations.py`), a semantic entropy confidence score (`entropy.py`), and a
   "Flag this answer" button. After every answer the app runs two checks in the
   background: the confidence score, and the citation checker, which re-reads
   each cited section and shows a "Check this before relying on it" box if part
   of the answer goes further than the law.
7. **Get ready for a lawyer** (`summary.py`): a PDF case summary written for
   counsel: matter overview, parties, facts in order, key dates, legal issues,
   the laws cited, options described, and what information is still needed.
   The facts are restated professionally, not copied from the chat.
8. **Self-updating** (`update_laws.py`): re-downloads the laws, compares every
   section, and re-embeds only the ones that changed (`logs/update_log.md`).
9. **App** (`app.py`, `views/`, `ui.py`): a Streamlit website.
10. **Consumer Resolution Bot** (formerly Karen Mode; `chat.py`, `views/resolution.py`):
    for small disputes with a business, with the business's own policy, what to
    ask for and what to say. Its chat page is light gold with navy accents.
11. **Community** (`community.py`, `views/community.py`): people share their
    experiences anonymously and read others' by area of law and province. An AI
    removes names, businesses, addresses and numbers before a story is posted.
    Stories are kept in Supabase (`community_posts` in `supabase/schema.sql`).

Test results are saved in `results/` (`python evaluate.py --app` runs the 44 test questions through the website's own pipeline; latest full run, Dec 2, 2026: 40/44 correct, 0 made up). The website reads its numbers from the newest full run (`results_summary.py`). The full history is in `CHANGES_SUMMARY.md`.

Flags: set `FLAGS_FORM_URL` in Streamlit Secrets to a Google Form's pre-filled link (see `flags.py`) so flagged answers are kept in a Google Sheet; otherwise they only go to `logs/flags.jsonl`.

Admin: the "Check for updates" button only appears with `?admin` in the address and the password set as `ADMIN_PASSWORD` in Streamlit Secrets; otherwise run `python update_laws.py` on your computer.

## Run it on your computer

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
echo "ANTHROPIC_API_KEY=your-key-here" > .env
.venv/bin/streamlit run app.py --server.address localhost
```

## Accounts (optional)

People can sign in with Google to save their conversations, reopen them, keep
the files they attached, and group conversations into projects. Signing in is
optional: guests use the assistant exactly as before. Saved data lives in
Supabase (Canada region). It's switched off until the Google and Supabase
settings are added to Streamlit Secrets; the steps are in
`docs/ACCOUNTS_SETUP.md`, and the database tables are in `supabase/schema.sql`.
To try it on your computer without Google, run the app with
`BRIDGE_DEV_LOGIN=1`, which signs in to a local test account saved in
`logs/accounts/` (never uploaded).

## Limitations

- Ontario (34 Acts and 25 regulations, including car insurance and accident benefits, wills and estates,
  handling an estate, powers of attorney and substitute decisions, deadlines to sue, and accessibility).
- Federal laws, searched together with every province's own laws: the Divorce Act and the Federal Child Support
  Guidelines, the Employment Insurance Act and Regulations, the Canada Labour Code (federally regulated work) and the
  Canada Labour Standards Regulations, the Criminal Code's everyday sections only (self-defence, harassment, threats,
  assault, sexual assault, intimate images, impaired driving, theft, extortion, break-ins, fraud, identity theft,
  mischief, citizen's arrest), the Personal Information Protection and Electronic Documents Act (PIPEDA), the Old
  Age Security Act and Regulations, the Canada Pension Plan and its Regulations, the Bankruptcy and Insolvency Act
  (only the parts on personal bankruptcy, consumer proposals, what you keep, stays and discharge), the Immigration and
  Refugee Protection Act, the Citizenship Act, the Canadian Human Rights Act, the Youth Criminal Justice Act, the
  Cannabis Act (only possession, sharing and home growing), the Controlled Drugs and Substances Act, the Canada
  Student Financial Assistance Act and Regulations, the Canada Disability Benefit Act and Regulations, the Interest
  Act, the Wage Earner Protection Program Act and Regulations, and the Income Tax Act's sections on the medical
  expense and disability tax credits, the GST/HST credit, the Canada Child Benefit and the Canada Workers Benefit
  (only those 13 sections; the GST/HST credit is in the Income Tax Act, not the Excise Tax Act). Other federal regulations (for example the
  Immigration and Refugee Protection Regulations) and the Charter aren't included; the Charter isn't in the data.
- Every other province, Yukon and the Northwest Territories have their own
  laws for most of the same areas, wherever the A2AJ data has a matching law: 325 Acts and 105 regulations outside
  Ontario (B.C. 30 Acts, Alberta 31, Saskatchewan 32, Manitoba 29, Quebec 21, New Brunswick 33, Nova Scotia 32,
  P.E.I. 31, Newfoundland and Labrador 29, Yukon 28, N.W.T. 29). This includes each place's car insurance and
  accident benefits, wills and estates, deadlines to sue, accessibility (where it has an Act), and powers of
  attorney and substitute decisions, with key car insurance regulations. Outside B.C., Alberta and Quebec, only the key
  regulations are included (tenancies, employment standards, payday loans, debt collection, condos, social
  assistance and disability benefits, child support guidelines, small claims, and demerit points or new drivers where
  the data has them), so other detailed rules set by regulation may be missing.
  Not available as their own law: dog owners' liability in most provinces (only Manitoba, P.E.I., Yukon and the
  N.W.T. have one; Alberta and Quebec have dangerous dog laws), Alberta general health care consent, Quebec payday
  loans, trespass and long-term care, long-term care in Manitoba, N.L., Yukon and the N.W.T., disability support
  in Saskatchewan, N.B. and N.L., Saskatchewan's ticket procedure, P.E.I. small claims, accessibility in Alberta,
  P.E.I., Yukon and the N.W.T., a separate wills Act in P.E.I. (its Probate Act has probate and who inherits
  without a will), and adult guardianship in Manitoba and N.L. For Quebec, only the Civil Code's articles on
  consent to care, protecting adults, the family, wills and estates, condominiums, leases, mandates (including
  protection mandates) and time limits (prescription), and the Code of Civil Procedure's
  articles on small claims, are used. Nunavut's own laws
  aren't covered: the A2AJ dataset has no Nunavut laws, so for Nunavut The Bridge only uses the federal laws. For Quebec, the French version of a law prevails, plus the policy library; no city bylaws or court decisions.
  The law text is an unofficial copy, only as current as A2AJ's last update.
- Search can miss the right section when people describe problems in everyday words.
- Translations into other languages are unofficial.
- Company policies change; the library copies are dated and only cover the
  companies listed. Some couldn't be included: Flair, Costco, Amazon, Uber
  Eats and Air Transat block automated reading, and VIA Rail's and TELUS's
  pages only show their text in a browser (the full list is on the How it
  works page).
- Attached files are sent to Anthropic's API to be read. The Bridge doesn't check
  whether a document is genuine, and court decisions people upload aren't verified.
- On Streamlit Community Cloud, "Check for updates" changes and flagged answers
  are lost when the app restarts.
