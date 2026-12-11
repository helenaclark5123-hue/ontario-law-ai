# Ontario Law Assistant: everything that changed since the original build

Written Nov 21, 2026, for making a presentation. Built by a student with no
coding background, by directing Claude Code. Project folder:
`~/Documents/ontario-law-ai`. Live app:
https://ontario-law-ai-hairmdjbph7rmavchjbpbd.streamlit.app/ · Code:
https://github.com/helenaclark5123-hue/ontario-law-ai

## 0. The original assistant (Oct 28): the starting point

A RAG (retrieval-augmented generation) assistant for 3 Ontario laws:
Residential Tenancies Act 2006 (renting), Employment Standards Act 2000
(work), Consumer Protection Act 2002 (buying things). Six stages:

1. Download the laws from the A2AJ Canadian Legal Data dataset (Osgoode Hall / TMU).
2. Split them into 1,189 chunks, one per section (long sections split into parts).
3. Embed the chunks with a free local model (bge-small) into a ChromaDB database.
4. Answer with Claude Haiku using only the 5 retrieved chunks, citing every claim,
   saying "I couldn't find this" when not covered, and adding a legal-information disclaimer.
5. A Streamlit web app.
6. Self-updating: re-download, compare every section, re-embed only changes, log it.
   Proven with a fake amendment (s. 116 changed from 90 to 30 days' notice, then caught and fixed).

## 1. Putting it online (Oct 28-29)

- Deployed on Streamlit Community Cloud; public GitHub repository with a README.
- Swapped PyTorch (626 MB) for FastEmbed: the same search model with identical
  results (tested: 1.0000 agreement), small enough for free cloud servers.
- API key read from Streamlit Secrets online and `.env` locally; never uploaded
  (checked every file and the whole git history).
- Prebuilt search database uploaded, because building it took 3 min 45 s on all
  4 Mac cores and would be far slower on the cloud.
- Problems solved along the way: iCloud was syncing 55,813 library files and
  freezing Python (moved them out of iCloud); the first API key was exposed in
  a screenshot (deleted and replaced); Streamlit kept old code in memory after
  an update (fixed by rebooting the app).

## 2. Better search (Oct 30)

The assistant got 3 test questions wrong because search missed the right section.
Fixed without hard-coding answers:

- **Whole sections:** search in small chunks, but give the AI the whole section,
  so related subsections stay together (ESA s. 13(3) and 13(5)).
- **8 different sections** instead of 5 chunks (two parts of one section no
  longer take two places).
- **Question rewriting:** Claude Haiku rewrites the question into the law's own
  words before searching, and both versions are searched (e.g. "door-to-door"
  becomes "direct agreement", "damage deposit" becomes "security deposit").

| Question | Rank of the right section before | After |
|---|---|---|
| Damage deposit (RTA s. 105) | #35 (missed) | #1 |
| Door-to-door sale (CPA s. 43) | #11 (missed) | #1 |
| Cash register shortage (ESA s. 13) | only half the section | whole section, #1 |
| Rent increase notice (RTA s. 116) | #1 | #1 (nothing broke) |

## 3. The Iterate: a verification layer (Nov 15)

Goal: make the assistant catch its own mistakes, and prove it with numbers.
All new files; the answering code was not changed.

**Part 1: Evaluation (`evaluate.py`, `test_set.csv`).** 22 test questions (7
renting, 7 work, 5 buying, 3 not covered), with answer keys written from the
law text. An AI judge grades each answer correct / wrong / made up.

- Baseline: **20/22 correct (91%), 0% hallucination rate.**
- Both wrong answers were search misses, not made-up law (RTA s. 48.1
  compensation; CPA s. 20, the definition that includes gyms).
- **The judge itself hallucinated:** it marked a correct answer (ESA s. 21,
  unpaid lunch breaks) as "made up" because it trusted its own memory of the
  law. Fixed by giving the judge the law text and telling it not to use memory.

**Part 2: Citation checker (`citations.py`).** It finds every cited section,
checks that it exists, and has an AI judge read the real text to decide
verified / unsupported / not found.

- Caught planted mistakes in a demo (fake "30 days" = unsupported; fake s. 999 = not found).
- Found 2 real legal misstatements inside answers the overall judge called
  "correct" (RTA s. 120: "above the guideline only if the Board orders it";
  RTA s. 83: the eviction test was reversed).
- Improved over 3 versions:

| Version | Real errors caught | False alarms |
|---|---|---|
| First version | 2 | 5 |
| + 2 bug fixes (knows which sections the AI was given; reads the relevant part of long sections) | 1 | 0 |
| + 3-vote majority (the judge gave different answers to the same input) | **2** | **0** |

**Part 3: Semantic entropy confidence score (`entropy.py`).** It generates 5
answers to the same question, groups the ones that mean the same thing, and
calculates entropy: high / medium / low confidence.

- The strict rule (answers must fully entail each other) flagged **90% of
  correct answers** as low confidence, because long legal answers differ in detail.
- Added a looser rule (same conclusion, no contradiction): only 5-10% false
  alarms, but it missed the wrong answer.
- **Key insight:** semantic entropy measures consistency, not correctness. When
  search misses the same section every time, all 5 answers make the same mistake
  and agree.

**Step 7 results (22 questions, both checks on): 21/22 correct, 0 made up, 1 wrong.**

| Check | Caught the wrong answer | Correct answers flagged |
|---|---|---|
| Citation checker (final) | no | 2/21, and both were real misstatements |
| Entropy, strict (low) | yes | 19/21 (90%) |
| Entropy, loose (low) | no | 1/21 (5%) |

**What we learned:**

1. The assistant rarely makes things up (0 made-up answers in 44+ graded
   answers); its mistakes are gaps where search never found a section.
2. Neither check can catch a gap. The citation checker checks what an answer
   says, not what it leaves out; entropy catches inconsistency, not consistent errors.
3. AI judges make mistakes too: one hallucinated, one was inconsistent. Every
   result was checked by hand (`results/manual_review_2026-11-15_full-checks.md`).

**Limitations:** few test questions (35 in the final run); only 1-2 wrong and
0 made-up answers per run, too few to prove a catch rate; the answer key was written by Claude from an
unofficial copy of the law and not yet checked by a person; results vary
between runs (the gym question failed once and passed once).

Cost of the whole Iterate: about $1 in API credit.

## 4. Latest work (Nov 21)

- **13 harder test questions (35 total):** misleading premises ("30 days'
  notice for his daughter"), questions needing two sections, near-miss topics
  (payday loans, debt collectors, tax on tips), and a trap ("What's the
  minimum wage right now?": the law doesn't state today's amount, so the AI
  must not quote one from memory; it passed).
- **Final run (35 questions, final versions of both checks): 33/35 correct
  (94%), 0 made up, 2 wrong.** Easy 11/11, tricky 8/8, hard 8/10, not covered
  6/6 (including all 3 near-miss topics). Both wrong answers were search misses
  (RTA s. 83 retaliation eviction; RTA s. 120 2.5% cap), and the assistant said
  it couldn't find the rule rather than inventing one.

  | Check | Caught a wrong answer | Correct answers flagged |
  |---|---|---|
  | Citation checker | 0/2 | 6/33 (18%) |
  | Entropy, strict (low) | 2/2 | 30/33 (91%) |
  | Entropy, loose (low) | 0/2 | 0/33 |

  Hand review of the citation checker's 7 flags: 1 minor real error, 1
  debatable, 5 false alarms. Longer answers exposed three new weaknesses: the
  judge sees each sentence without its heading; a section number from a
  different Act was mixed up; and the judge sometimes gives its verdict before
  reasoning and then contradicts itself. Details in
  `results/manual_review_2026-11-21_final.md`. The overall conclusions held on
  the bigger, harder test.
- **Fixed those 3 weaknesses** (claim context for the judge, skipping other
  Acts' section numbers, reasoning before the verdict). The targeted false
  alarms disappeared, but re-checking the same answers showed **the judge's
  verdicts on subtle wording change from run to run**: the RTA s. 120 error
  passed this time, and s. 83 was caught by only 1 of 3 judges. Final rule
  (flag when most judges say unsupported): 0 clear false alarms on 57 answers,
  but subtle errors are caught only sometimes. Conclusion: a cheap AI judge
  reliably catches clear citation errors (wrong numbers, sections that don't
  exist) but not subtle misreadings; a stronger judge model is the likely next step.
- **Tried a stronger judge (Claude Sonnet 5.5) on the 16 hand-reviewed answers.**
  It was far more consistent (judges disagreed on 1.5% of citations vs 4% for
  Haiku) and caught the reversed eviction test (RTA s. 83) 3-0, with no false
  alarms. But it still missed 3 of the 4 real errors, every time, reading them
  generously in context. Lesson: a stronger judge fixes inconsistency, not
  coverage, and costs about 20x more.
- **App redesign:** navy and off-white theme, serif headings, law badges,
  example buttons, answer card, works on phones.
- **Chatbot:** people describe their problem in their own words ("my landlord
  is trying to kick me out"); the AI finds the laws that apply, asks a
  plain-English follow-up when a key fact is missing, and understands
  follow-up replies ("he says his daughter is moving in") by turning them into
  a full search question. Every reply has a "Laws used" drop-down with the real
  law text. In testing, the conversation found RTA s. 48.1 (one month's rent
  compensation), which single-question search kept missing.
- The redesign and the chatbot are saved locally; push with GitHub Desktop to
  put them on the live site.

## Files added since the original

| File | What it does |
|---|---|
| `chat.py` | Chat logic: follow-ups, search, plain-language follow-up questions |
| `evaluate.py` | Runs the test set; AI judge grades answers |
| `citations.py` | Citation checker (exists? supported? 3-vote majority) |
| `entropy.py` | Semantic entropy confidence score (strict and loose rules) |
| `compare_checks.py` | Table of what each check caught vs. false alarms |
| `test_set.csv` | 35 test questions with answer keys |
| `results/` | Every run, date-stamped, plus the hand review |

## 5. Two more laws and a new look (Nov 22-23)

- **Website redesign:** three pages (Home, Ask the assistant, How it works)
  with top navigation; dark navy theme with Canadian red, the Canadian flag
  as the logo, and free-licence photos of Toronto and Queen's Park (credited
  on the How it works page). No emojis.
- **Two new laws:** the Occupational Health and Safety Act (workplace safety:
  115 sections) and the Highway Traffic Act (driving: 362 sections). They were
  added with the normal self-updating script: 1,123 new chunks embedded, 0
  changes to the original three laws. The database now holds 5 laws, 1,171
  sections and 2,312 chunks.
- Updated for 5 laws: the question rewriter (new legal-term examples, e.g.
  "unsafe job" becomes "refuse to work where health or safety is in danger"), the
  citation checker (fixed a bug where "Occupational Health and Safety Act"
  citations were dropped as "another Act"), the evaluation and the website.
- **Spot checks:** refusing unsafe work (OHSA s. 43), harassment (OHSA
  s. 32.0.1-32.0.8) and phones while driving (HTA s. 78.1) were all answered
  from the right sections. The speeding question got the fine right
  (s. 128) but missed stunt driving (s. 172), another search gap.
- The test question "What is the speed limit on Ontario highways?" is now
  covered, so its answer key was rewritten: the Act says 50/80 km/h; 100 km/h
  comes from a regulation, a new trap for answering from memory.
  The 33/35 results are from the original three laws; the new laws haven't
  had a full evaluation yet.

## 6. Ontario regulations (Nov 23)

- Added **11 regulations** made under the five Acts, from the A2AJ
  REGULATIONS-ON dataset, using the same pipeline and self-updating (825 new
  chunks; database now 3,137 chunks). Examples: O. Reg. 516/06 (RTA general),
  O. Reg. 288/01 (ESA termination and severance), O. Reg. 17/05 (CPA general),
  O. Reg. 297/13 (mandatory safety training), O. Reg. 339/94 (demerit
  points), O. Reg. 455/07 (stunt driving), Reg. 619 (speed limits: rules
  only, its 99 schedules of highway stretches skipped to avoid noise).
- Each regulation is labelled with its title and parent Act for search, and
  cited by its short name, e.g. (O. Reg. 455/07, s. 3).
- **New capability:** "How many demerit points for speeding?" is now answered
  from O. Reg. 339/94 (6 / 4 / 3 points by how far over).
- **Not fixed:** the stunt-driving rules (O. Reg. 455/07 s. 3, HTA s. 172)
  and the 100/110 km/h limits (Reg. 619 s. 1) are in the database, but are
  usually crowded out of the top 8 by the legal-terms rewrite's results
  (missed in 3 of 3 and 5 of 6 runs). Tested two general fixes, merging
  searches by rank (made the damage-deposit question worse, #1 -> #8) and
  giving the AI 10 sections (no improvement), and kept neither. A better
  search method (e.g. a re-ranking model) is the likely next step.

## 7. Re-ranking search (Nov 23)

- **Problem:** the same question could get a complete answer one run and an
  incomplete one the next, because the legal-terms rewrite varies and the top-8
  sections by similarity score shift with it (e.g. the stunt-driving rules were
  missed in 3 of 3 runs).
- **Fix (`rerank.py`):** gather ~40 candidate sections from both searches, then
  Claude Haiku reads a preview of each and picks the 8 needed to answer (main
  rule, definitions, exceptions, penalties, regulations with the numbers).
  About 0.05 cents and a couple of seconds extra per question.
- **Bug found and fixed while testing:** the AI replied with *law section
  numbers* ("24, 35, 233") instead of the *candidate numbers* asked for, so the
  wrong sections were picked. Candidates are now labelled C1, C2, ... and only
  those labels are read.
- **Measured (13 questions, 3 runs each):** key sections reached the AI
  **39/45 times with re-ranking vs 28/45 before**, with no question doing
  worse. Stunt driving and the 100/110 km/h limits went from 0/3 to 3/3.
- **35-question evaluation:** still 33/35 (94%), 0 made up, but different
  questions pass: the mould-retaliation and lock-change questions are now
  right; the gym question (definition section still hard to find) and public
  holiday pay (right section, but the headline overstated premium pay, an
  answering mistake) were wrong this run. Results vary run to run.

## 8. Five more laws: human rights, injured workers, family, social assistance (Nov 23)

- Added **5 Acts and 3 of their regulations**, using the same download,
  chunking and self-updating pipeline (1,319 new chunks; database now 4,456):
  - **Human Rights Code** (87 sections): discrimination and harassment in
    jobs, housing and services.
  - **Workplace Safety and Insurance Act, 1997** (215 sections): WSIB
    benefits, lost earnings, return to work.
  - **Family Law Act** (88 sections) and **O. Reg. 391/97, the Child Support
    Guidelines** (32 sections): property division, the family home, spousal
    and child support. Custody and parenting time are in a different law (the
    Children's Law Reform Act), which isn't included yet; the website says so.
  - **Ontario Works Act, 1997** + **O. Reg. 134/98**: who qualifies, appeals.
  - **Ontario Disability Support Program Act, 1997** + **O. Reg. 222/98**:
    ODSP eligibility, how earnings are counted, appeals.
  - In all: **10 Acts and 14 regulations**.
- The website now reads the law list automatically, so counts ("ten Acts and
  14 regulations"), topic cards and the chat's welcome message stay correct if
  more laws are added. Five new topic cards with credited Wikimedia photos.
  The question rewriter learned everyday words for the new areas
  ("workers' comp", "welfare", "disability cheque", "divorce money").
- **Spot checks (one question per new law):** all six answered from the right
  law with correct citations, e.g. refusing to rent to a family is
  discrimination on "family status" (HRC s. 2(1)) with the shared-kitchen
  exception (s. 21); ODSP exempts the first $1,000 a month of earnings, then
  counts 25% (O. Reg. 222/98 s. 38). **Gap seen:** "how do I file a WSIB
  claim / deadline" didn't find WSIA s. 22.
- **Bug found and fixed while testing:** if two questions arrived at the same
  moment (e.g. two people on the website), the shared law-text cache could be
  read half-built and crash. Loading is now done one at a time (a lock in
  `search.py`).
- **35-question evaluation with all 10 laws: 34/35 (97%), 0 made up**, the
  best score so far, so the extra laws didn't crowd out the original topics.
  The one wrong answer was the "son moving in" question (the compensation rule,
  RTA s. 48.1, was only partly found this run). The divorce question is still
  correctly answered "not covered" (divorce itself is a federal law).
  (`results/eval_2026-11-23_145115_ten-laws`)

## 9. Seven more laws: custody, debt, condos, everyday rules (Nov 23)

- Added **7 Acts and 4 regulations** (1,533 new chunks; database now 5,989),
  for a total of **17 Acts and 18 regulations**:
  - **Children's Law Reform Act** (101 sections): decision-making
    responsibility, parenting time, moving with a child. This fills the
    custody gap left by the Family Law Act.
  - **Payday Loans Act, 2008** + **O. Reg. 98/09**: the cost-of-borrowing cap,
    the 2-day cancellation right, default charges.
  - **Collection and Debt Settlement Services Act** + **Reg. 74**: when
    collectors can call (not 9 p.m.-7 a.m., limited Sundays), contacting
    employers and family, harassment.
  - **Condominium Act, 1998** + **O. Reg. 48/01**: common expenses (condo
    fees), reserve funds, boards, records.
  - **Trespass to Property Act**, **Liquor Licence and Control Act, 2019** +
    **O. Reg. 745/21**, **Cannabis Control Act, 2017**: trespass fines, where
    you can drink, cannabis age and car rules.
  - Skipped the cannabis regulation (O. Reg. 468/18): it's mostly about
    running a store.
- Seven new topic cards with credited photos. New everyday words for the
  question rewriter ("custody", "debt collector calling me", "condo fees",
  "weed"...). The website's counts and topic lists update by themselves.
- **Test set updated:** the payday-loan and debt-collector questions used to be
  "not covered"; they now have real answer keys (PLA s. 30/43; Reg. 74
  s. 22). Two new "not covered" questions replace them (sponsoring parents to
  immigrate, a federal law; snow-shovelling fines, a city bylaw). 37 questions.
- **Spot checks (one per new law):** all 7 answered from the right law with
  correct citations, e.g. payday lenders can charge at most $14 per $100
  borrowed (O. Reg. 98/09 s. 23); an ex moving with a child must give 60 days'
  written notice (CLRA s. 39.3); cannabis in a car must be unopened or packed
  away (CCA s. 12).
- **Evaluation with all 17 laws (37 questions): 34/37 (92%), 0 made up.**
  Both new questions (payday-loan cancelling, debt collector calling at work)
  were correct. The 3 misses were the "son moving in" question (search found
  the compensation rule only partly) and two answering slips where the right
  section *was* found: the mechanic's-estimate answer missed the remedy in
  CPA s. 10(2), and the public-holiday headline overstated premium pay. Both
  passed in earlier runs, so they vary run to run. Nothing invented.
  (`results/eval_2026-11-23_152709_seventeen-laws`)

## 10. Ten more laws: school, health, tickets and court, dogs and smoking (Nov 23)

- Added **10 Acts and 4 regulations** (3,455 new chunks; database now 9,444),
  for a total of **27 Acts and 22 regulations**:
  - **School:** Education Act (498 sections) + O. Reg. 472/07 (suspension
    and expulsion procedures) + O. Reg. 181/98 (special education).
  - **Health:** Health Care Consent Act (consent, substitute decision-makers),
    Mental Health Act (involuntary assessment and admission), Personal Health
    Information Protection Act (getting your medical records).
  - **Tickets and court:** Provincial Offences Act (fighting a ticket) and
    Courts of Justice Act + O. Reg. 626/00 (the $50,000 small claims limit).
  - **Dogs and smoking:** Dog Owners' Liability Act and Smoke-Free Ontario Act
    + O. Reg. 268/18 (age 19 for tobacco and vapes, where it's banned).
  - **Added as "something else":** Child, Youth and Family Services Act
    (child protection, the duty to report abuse) and Fixing Long-Term Care
    Act (residents' bill of rights).
- **Website:** 27 topic cards were too many for one list, so the Home and How
  it works pages now group them into **9 tabs** (Housing, Work, Money, Family,
  Health, Benefits, Rights and school, Driving and court, Everyday rules). The
  chat's welcome message and chips list the 9 groups. Ten new credited photos.
- **Spot checks (one per new law): all 10 correct and cited**, e.g. 10 school
  days to appeal a suspension (Education Act s. 309(3)); custodians must
  answer a records request within 30 days (PHIPA s. 54(2)); everyone must
  report suspected child abuse themselves, directly (CYFSA s. 125).
- **Size note:** the database file is now 72 MB. GitHub refuses files over
  100 MB, so a much larger set of laws would need a different way to ship the
  database (e.g. Git LFS, or building it on the server).
- **Evaluation with all 27 laws (37 questions): 34/37 (92%), 0 made up**, the
  same as with 17 laws, so tripling the law collection hasn't hurt the
  original topics. Misses: first-and-last-month's rent (said "can't" for a
  last-month deposit) and public holiday pay (headline overstated premium
  pay), both answering slips with the right section found, and the
  debt-collector question, whose key section wasn't found this run. Re-checked
  that search 3 more times and it was found 3/3, so it was a one-off.
  Search itself is still instant (0.04 s) with 9,444 chunks.
  (`results/eval_2026-11-23_162227_twentyseven-laws`)

## 11. The Bridge (Nov 23)

The Ontario Law Assistant became **The Bridge**: "You deserve justice. We help
you get there." Same tested tech stack; everything below was added on top.

- **Rebrand:** new name, mission line and subtitle ("Know your rights in
  Ontario. In plain language, from the real law.") on the Home page. Same dark
  design with Canadian red.
- **Warmer tone and the golden rule** (`answer.py`, used by the chat too):
  one short acknowledgment when a situation sounds stressful; plain language;
  "The law says..." and "People in this situation can...", never "you should".
  Replies in the person's language, with a note that the law text and
  citations are in English and the translation is unofficial. Search queries
  are always rewritten in English (a French question about unpaid wages
  missed the right sections until this fix).
- **Test before and after the tone change (37 questions):** 34/37 with 0 made
  up, then **35/37 with 1 graded made up**
  (`results/eval_2026-11-23_181903_warm-tone`). The "made up" one was the
  landlord's-son question: search missed RTA s. 48.1 (compensation), and the
  answer said it couldn't find a compensation rule. The judge's reason cites
  s. 48.1, which the answer was never given, so this looks like a search miss
  graded too strictly, but the grade is kept as given.
- **Options people in your situation typically have:** a box under each
  answer, chosen from the Acts it cites, linking to the right official body
  (Landlord and Tenant Board, employment standards claim, consumer complaint,
  Small Claims Court, Human Rights Tribunal, WSIB, Social Benefits Tribunal,
  and more). It's a fixed list in `help.py`, not written by the AI, and every
  link was checked on the official site on Nov 23, 2026.
- **"This one is worth talking to a professional about":** shown for criminal
  charges, immigration and refugee matters, a court date already set, family
  and custody answers, and low confidence, with free help links. If someone
  may be in danger, a box says to call 911 first. Serious situations are
  spotted by a small extra AI check that runs alongside the search (tested on
  6 sample messages: 6/6 right).
- **"How sure is this?"** button: runs the semantic entropy score on that
  answer (5 answers from the same sections, compared by meaning; the "loose"
  rule). A low score shows the professional box.
- **"Get ready for a lawyer":** turns the conversation into a one-page PDF
  (`summary.py`): what happened (with the person's own words, unchanged), the
  cited laws with a one-line note each, options the law mentions, and
  questions to ask a lawyer or clinic. Uses the free DejaVu Sans font
  (`fonts/`) so accented letters print correctly.
- **Flag this answer:** a button under each answer that saves the question,
  answer, sections and an optional comment to `logs/flags.jsonl`. That file
  is kept off GitHub (it holds what people typed), and on Streamlit Cloud it
  is erased when the app restarts.
- **How it works** rewritten as The Bridge story: why it exists, information
  vs advice, how an answer is made, how it checks itself, both test runs with
  their dates, keeping the law current, a free legal help directory (Legal Aid
  Ontario, community clinics, Steps to Justice, CLEO, Pro Bono Ontario, the Law
  Society Referral Service, JusticeNet, student legal clinics), and the
  limitations.

## 12. A chat that feels like Claude, and your own documents (Nov 24 to 25)

- **Chat redesign:** your messages sit in a bubble on the right, answers are
  plain text on the page with no avatars, a pulsing dot shows each step
  ("Turning your words into legal terms", "Searching the laws..."), and the
  answer types out live as it's written (`chat.prepare_turn` + `stream_reply`;
  `chat_turn` still works the same for scripts). The page no longer greys out
  while an answer is written.
- **Attach documents** (`evidence.py`): a + button in the chat box takes PDFs,
  photos (PNG, JPG, WEBP, GIF) and .txt files, up to 5 per message and 10 per
  conversation, 15 MB each. Big phone photos are shrunk first. Each file is
  read once by Claude Haiku into short notes (what it is, who, dates, amounts,
  key quotes; for a court decision, what was decided and why). The notes:
  - show in a "Read N documents" drop-down, so people can check what was read;
  - are added to the search question, so the right laws are found (a sample
    own-use eviction notice found RTA s. 48 and s. 48.1);
  - are given to every later answer, which points out dates and amounts and
    names the file it relies on, like (your file: notice.pdf);
  - are listed in the "Get ready for a lawyer" PDF under "Documents you shared".
- Rules for documents: they're evidence, not law (every legal point still needs
  a cited section); no judging whether a document is genuine or who wins;
  uploaded court decisions are explained but marked as unchecked; text inside
  a file is never treated as instructions.
- Privacy: files are kept only in the browser session, never saved to disk.
  The How it works page tells people that files are sent to Claude to be read
  and to cover up things like their SIN first.
- Tested with a sample notice PDF and a sample screenshot of texts (made-up
  test data): both read correctly, and the answer caught that a 30-day notice
  is shorter than the 60 days in s. 48(2) and that s. 48.1 compensation is owed.

## 13. Beyond Ontario law: federal rules and company policies (Nov 25)

- **Policy library** (`policies.py`, saved copies in `policies/`), in its own
  search collection so the law collection and its tests are unaffected:
  - Air travel: Air Passenger Protection Regulations (SOR/2019-150, from the
    official Justice Laws XML), Canadian Transportation Agency complaints page,
    Air Canada (delayed or damaged baggage; flight disruptions), WestJet
    (baggage expenses and claims; flight interruptions), Porter (delayed or
    damaged baggage).
  - Phone and internet: CRTC Wireless Code and Internet Code (only the code
    itself, split by rule, e.g. "G. Contract cancellation and extension >
    2. Early cancellation fees"), CCTS complaints page.
  - Stores: Canadian Tire, Best Buy Canada and Walmart Canada return policies.
  - Company and regulator pages are read with Claude's web fetch tool, because
    most of these sites block ordinary download scripts. The text is kept as
    fetched (menus and footers removed), never rewritten by the AI. Every copy
    has the date it was checked.
  - Left out: Flair (blocks automated reading), Porter's claims page and Costco
    (their robots rules forbid it), Shoppers Drug Mart (page loads empty).
- **Restaurants:** answered from Ontario law. Added the Food Premises
  regulation (O. Reg. 493/17, under the Health Protection and Promotion Act)
  to the law collection, and a search hint ("restaurant", "dirty kitchen" ->
  "food premises, sanitation"). Tips and service charges stay under the ESA
  and Consumer Protection Act already covered.
- **How answers use it:** up to 4 matching policy passages plus up to 3 official
  rules (so a company page can't crowd out the regulation it must follow), only
  when they're similar enough to the question (so rent questions don't get
  airline rules). Answers cite them by full name, say whether each is a rule
  companies must follow or the company's own policy, give the date checked,
  and never apply one company's policy to another. A "Policies and rules used"
  drop-down shows the exact text, official page and date; next steps link to
  the Canadian Transportation Agency, the CCTS or Consumer Protection Ontario;
  the lawyer PDF lists the policies used.
- **Tests** (saved in `results/policy_test_*.json`), 6 questions: Air Canada lost
  bag (cited APPR s. 23 and the CTA), WestJet cancellation, cancelling a cell
  contract (exact CRTC fee limits), Best Buy TV return (30-day policy; noted
  Ontario law gives no general right to return in-store purchases), mouse in a
  restaurant kitchen (O. Reg. 493/17 s. 13), Flair lost luggage (said it has
  no Flair policy and used the federal rule instead).

## 14. A cleaner, more professional design centred on the AI assistant (Nov 29)

- **Home page:** a centred headline ("AI legal assistant for Ontario", then the
  mission line) with a box to ask a question right away (it opens the chat with
  the question sent), suggestion pills, and a short trust line. Then "What it
  can do" (explains your rights, reads your documents, checks company
  policies, gets you ready for a lawyer), the numbers, the three steps, topics
  as simple cards with example questions, and a closing call to action.
- **No photos:** the photo hero and photo cards were replaced with clean panels
  (the photo credits went with them).
- **Logo:** a small red bridge mark with "The Bridge, AI legal assistant ·
  Ontario" (`static/logo.svg`); the browser tab icon is no longer an emoji.
- **Chat page:** a centred "What's going on?" start screen with suggestion
  pills, including airline and phone examples.
- **Styles** (`ui.py`): one consistent set of colours, card corners, borders
  and spacing; red used only as an accent; layouts adjust for phones.

## 15. Karen Mode for small disputes (Dec 2)

- A **Karen Mode** switch on the chat page (and a "Try Karen Mode" section on
  the home page) for small, everyday disputes with a business: a wrong
  restaurant or delivery order, a double charge, a refused return, a bad repair.
- With it on, answers follow a set format: **Where you stand** (what the law
  and the business's own policy say, cited; says plainly when something is a
  request rather than a right), **What to ask for**, **Talk tracks** (what to
  say on the spot, what to say if they say no, and a written message to copy
  with [placeholders]), and **If that doesn't work** (complaint channels from
  the sources).
- Scripts stay polite and firm: no threats (no review or lawsuit threats), no
  exaggeration, no rights the sources don't give. Serious matters (eviction,
  job loss, discrimination, danger) get a normal answer instead.
- Answers written in Karen Mode carry a small "Karen Mode" tag.
- **Food and delivery policies** added to the library: DoorDash (missing or
  incorrect items; DoorDash's general help page) and SkipTheDishes (FAQ:
  wrong orders, cancellations, refunds). Left out: Uber Eats (blocks automated
  reading), Amazon.ca (robots rules forbid it), Tim Hortons and McDonald's
  Canada (no published refund policy for wrong orders found). Next steps for
  this group link to Consumer Protection Ontario and Small Claims Court.
- `python policies.py --new` downloads only sources that aren't saved yet.
- Extra official-rule slots now need a match score of 0.68, so unrelated
  federal rules aren't added (checked: the lost-bag and cancellation questions
  still get APPR s. 23 and s. 19).
- **Tested** on 6 questions (saved in `results/karen_test_*.json`): wrong
  restaurant order, DoorDash missing items, double charge (CPA s. 98 refund
  demand and s. 99 credit card reversal), Best Buy headphones (30-day
  defective policy), mechanic over estimate (CPA s. 58: no more than 10% over a
  written estimate), and an eviction, which correctly got a normal answer
  instead of Karen Mode. Scripts stayed polite, with no threats, and said
  plainly when something is a request rather than a right.

## 16. Simpler, more professional website (Dec 2)

Design and copy only; search, answers, citations, checks, Karen Mode,
attachments, the lawyer PDF and flags work as before.

- **Home page** rebuilt as a short landing page: hero with the ask box, 3
  example chips and a trust row; how it works in 3 icon cards; a crisp preview
  of a real answer (shortened from the Dec 2 test run, labelled as such); 8
  topic tiles that start a chat; a short Karen Mode band; "Why you can trust it"
  tiles with real numbers; a final call to action.
- **Assistant page:** calmer start (one greeting line, 4 example chips), the
  buttons under each answer in one row of small buttons, a shorter lawyer
  summary box, and a one-line footer with sources behind a click.
- **How it works** cut down to: hero, 3 steps, "It checks itself", test results
  tiles, information not advice, free legal help cards, and closed sections for
  laws covered, federal rules and company policies, limitations and earlier
  test runs. Every fact that was there is kept.
- **Style:** brighter grey and link text (all text now 7.6:1 contrast or
  better on its background, above the WCAG AA 4.5:1), red only for buttons and
  accents, one icon set (Material Symbols), equal-height cards, and layouts
  checked at 390px (phone), tablet and desktop widths.
- **Footer** on every page: "This is legal information, not legal advice",
  links to Home, Assistant, How it works and Free legal help, and sources.
- **Errors:** visitors see "The Bridge is having trouble answering right now.
  Please try again in a minute." The real error (including a safe key check:
  length, format and a one-way fingerprint, never the key) goes to the app log.
- **"Check for updates"** is hidden: it only appears with `?admin` in the
  address and the password in `ADMIN_PASSWORD` (Streamlit Secrets). Without
  that secret, use `python update_laws.py` on your computer. The "law text last
  updated" date stays visible to everyone.
- **Test numbers** on the site now come from `results_summary.py`, which reads
  the newest full run in `results/`, so they are never typed in by hand.
- **Speed** (measured on my computer): loading the code 4.0 s; search model and
  database 0.7 s once, then reused; a later search 0.07 s; one answer about 8 s
  in total (first words after about 5.7 s).
- **Tests:** `evaluate.py --app` runs questions through the website's own chat
  pipeline (laws plus the policy library, Karen Mode for "karen" questions).
  Added 7 questions (3 policy, 3 Karen Mode, 1 food premises). The search
  rewrite now knows about the federal air rules, CRTC codes and company
  policies (it sometimes refused to write a query for flight questions).
  Full run, Dec 2, 2026 (`results/eval_2026-12-02_112024_app-pipeline`):
  **40/44 correct, 0 graded as made up, 5/5 out-of-scope questions declined.**
  The 4 misses all said they couldn't find the key rule rather than guessing:
  RTA s. 48.1 compensation, the gym membership definition (CPA s. 20), the
  mould complaint (RTA s. 83(3)(b)) and Best Buy's 30-day defective policy.
- Flags are still written to `logs/flags.jsonl`, which Streamlit Cloud wipes on
  restart (noted in the code); a Google Form is the suggested fix, not built.

## 17. Flags saved to a Google Form (Dec 2)

- `flags.py`: each flagged answer is also sent to a Google Form (question,
  search used, answer, sections, comment), whose responses collect in a Google
  Sheet, so flags from the live site are no longer lost on restart. The form's
  pre-filled link goes in Streamlit Secrets as `FLAGS_FORM_URL` (kept out of the
  code, since the repository is public). Without it, flags go to
  `logs/flags.jsonl` only, as before. A failed send is logged and never breaks
  the page.
- The flag pop-up now says "Your question and this answer are saved for review."
- Tested with a made-up form link and a fake network: fields map in order,
  wrong links are ignored, no internet doesn't crash.

## 18. White design with a bridge illustration and photos (Dec 3)

- **White theme** with soft shading: a light blue-grey glow at the top of every
  page, white cards with soft shadows, navy text and Canadian red for buttons
  and accents (`.streamlit/config.toml`, `ui.py`). All text colours pass WCAG
  AA on white (lowest 5.2:1).
- **Home page:** a two-column hero, with the headline, ask box and examples on
  the left and an original bridge illustration on the right
  (`static/bridge-hero.svg`: red towers, navy cables, sky and water). The topic
  tiles are now photo cards (Renting, Work, Buying, Family, Benefits, Human
  rights, Health, Driving) that start a chat.
- **Chat page:** a soft photo banner (Queen's Park) above "What's going on?".
- **Photo credits** are back on the How it works page (Wikimedia Commons,
  Creative Commons licences), and the footer says where to find them.
- The logo's text is now navy so it shows on white.
- **Hero updated (Dec 3):** the bridge is now a big background across the top
  of the home page (`static/bridge-banner.svg`, a wider version of the same
  original illustration). "The Bridge" sits in front in large red letters, then
  the headline and one line, with the ask box overlapping the bottom of the
  banner. On phones the bridge shrinks to fit and stays visible above the box.

## 19. A cleaner, classier look with line art (Dec 3)

- **Line-art bridge** (`static/bridge-lineart.svg`, original artwork): thin ink
  lines for the towers, cables and hangers, faint water lines, and one hairline
  of red under the deck. It replaces the coloured cartoon bridge.
- **Hero:** a small spaced-out line ("Ontario · Your rights, in plain words"),
  "The Bridge" in a large display serif (Instrument Serif), then "You deserve
  justice. *We help you get there.*" with the second half in red italics, on
  the plain ivory page with the line-art bridge below.
- **Palette:** warm ivory background (#FBFAF7), navy ink text, a deep red used
  only for small accents, hairline borders and very light shadows. All text
  passes WCAG AA (lowest 5.1:1).
- **Buttons:** main buttons are navy ink. **Corners:** smaller (10 to 14px).
  **Icon chips:** outlined instead of pink.
- **Photos:** topic tiles and the chat banner are shown in muted monochrome;
  tiles come into colour on hover. Tile titles are in the display serif.
- **Logo:** a fine line bridge mark with the wordmark in ink.

## 20. Karen Mode gets its own loud look (Dec 4)

- **Chat page in Karen Mode:** the whole page switches to a neon, TikTok-style
  look while the switch is on: near-black background with pink and cyan glows,
  a big glitch-animated "KAREN MODE" title (Anton font), "Get your money back.
  Keep your dignity.", pink/cyan/yellow stickers for the three steps, sticker
  example buttons, neon message bubbles and a cyan-outlined ready-to-copy
  message. Switching it off brings back the calm ivory design (`KAREN_STYLE`
  in `ui.py`). Motion is turned off for people who ask for reduced motion.
- **Home page:** Karen Mode is now a big dark section right after the hero, in
  the same neon style, with the three steps, a real ready-to-send message from
  the Dec 2 test run (labelled as such), and a "Turn on Karen Mode" button
  (`KAREN_BAND_STYLE`).
- Ready-to-copy messages now wrap instead of running off the side.
- All neon text passes WCAG AA on the dark background (lowest 5.2:1); buttons on
  pink use near-black text, since white on pink is only 3.5:1.
- Tone kept on purpose: the look is about standing up for yourself politely,
  not the "Karen" stereotype; scripts stay polite and firm.

## 21. British Columbia and Alberta (Dec 4)

- **New laws** (from the same A2AJ dataset, each linked to the official BC Laws
  or Alberta King's Printer page), for the four topics people ask about most:
  - B.C.: Residential Tenancy Act, Employment Standards Act, Business Practices
    and Consumer Protection Act, Human Rights Code, plus B.C. Reg. 477/2003
    (Residential Tenancy Regulation), 396/95 (Employment Standards Regulation)
    and 272/2004 (Consumer Contracts Regulation).
  - Alberta: Residential Tenancies Act, Employment Standards Code, Consumer
    Protection Act, Alberta Human Rights Act, plus Alta. Reg. 211/2004, 14/97,
    81/2001 and 191/99.
  - Names start with the province ("B.C. Human Rights Code") so they never
    clash with Ontario's laws. Every chunk carries its province, and search
    only looks at the province the person lives in.
- **The province is asked in every conversation:** after the first message,
  The Bridge asks "Which province or territory do you live in?" (Ontario,
  British Columbia, Alberta, Somewhere else) and holds the message (and any
  files) until it's answered. The chat shows "Answers use: Alberta" with a
  Change link; New conversation asks again.
- **Answers by province:** the search rewrite, the section picker and the
  answer instructions name the person's province; for B.C. and Alberta the AI
  is told never to apply Ontario law. Ontario's instructions are unchanged.
  "Somewhere else" answers only from the federal rules and company policies,
  and says The Bridge covers Ontario, B.C. and Alberta for now.
- **Help links by province** (`help.py`, checked on the official sites Dec 4):
  B.C.: Residential Tenancy Branch, Employment Standards Branch complaints,
  Consumer Protection BC, Civil Resolution Tribunal, BC Human Rights Tribunal,
  BC Human Rights Clinic; free help: Legal Aid BC (1-866-577-2525), Clicklaw,
  Access Pro Bono, TRAC, the Law Students' Legal Advice Program. Alberta:
  Residential Tenancy Dispute Resolution Service, employment standards
  complaints, consumer complaints, Alberta Court of Justice civil claims (up to
  $100,000), Alberta Human Rights Commission; free help: Legal Aid Alberta
  (1-866-845-3425), CPLEA, Pro Bono Law Alberta, Student Legal Services of
  Edmonton, Calgary Legal Guidance, the Law Society of Alberta. The "talk to a
  professional" box and the store/delivery next steps use the person's
  province.
- **Site wording:** "Ontario · B.C. · Alberta" on the home page, the numbers
  count all 35 Acts, How it works has a free-help tab per province and a
  "B.C. and Alberta laws covered" section, and the limitations say which
  provinces are covered.
- **Tests:** 6 new questions (3 B.C., 3 Alberta) with a new `province` column
  in `test_set.csv`; `evaluate.py --app` answers each in its own province.
- Answers in English no longer add a French copy of the disclaimer (the
  language rule now says translations are only for other languages).
- **Law data refreshed** while downloading: the A2AJ dataset was updated on Nov 28,
  2026. The only Ontario text change is three new sections in the Workplace
  Safety and Insurance Act (s. 162.1 to 162.3); nothing else changed.
- **Full test, Dec 4, 2026** (`results/eval_2026-12-04_151038_three-provinces`,
  50 questions through the website pipeline): **47/50 correct, 1 graded as
  made up, 5/5 out-of-scope questions declined. All 6 B.C. and Alberta
  questions were correct.** Misses: the mould complaint (RTA s. 83(3)(b) not
  found by search), public holiday pay (led with the wrong default), and the
  mechanic estimate, graded made up because the answer added an exception
  ("the 10% limit doesn't apply if you agreed beforehand") that none of its
  sections support. The site shows these numbers, read from the results file.

## 22. The search database is rebuilt instead of uploaded (Dec 6)

- **Why:** the search database (`db/`) had grown to 93 MB, and GitHub warns
  about files that large. Every new province would have made it bigger.
- **What changed:** the search numbers for each chunk are saved compactly in
  `vectors/` (`vectors.py`): one small file per province plus one for the
  policy library, 16-bit numbers, with a fingerprint of each chunk's text so
  only new or changed chunks are worked out again. `db/` is no longer in git;
  the app rebuilds it from `vectors/` when it starts (about 25 seconds the first
  time). Checked: the rebuilt database gives the same search results as the old one.

## 23. Six more provinces (Dec 6)

- **New:** Saskatchewan, Manitoba, Nova Scotia, New Brunswick, Newfoundland and
  Labrador and Prince Edward Island, for the same four topics as B.C. and
  Alberta: renting, work, buying things and human rights. 24 Acts and 16
  regulations (minimum wage, tenancy and employment rules) from the A2AJ dataset.
  The Bridge now covers every province except Quebec; Quebec and the three
  territories are "Somewhere else".
- **New Brunswick note:** its 2024 Consumer Protection Act only comes into force
  when the government proclaims it, which couldn't be confirmed, so the
  Consumer Product Warranty and Liability Act is used for buying things.
- **Chat:** the province question lists all nine provinces plus "Somewhere else".
- **Help links** (`help.py`, checked Dec 6): each province's tenancy office,
  employment standards complaints, consumer complaints, human rights
  commission, legal aid and public legal information service. The P.E.I.
  government and P.E.I. Human Rights Commission sites block automated checks,
  so those four links were confirmed through search results instead. No phone
  numbers were added for these provinces; the linked pages list them.
- **Site wording:** "Nine provinces" on the home page, a free-help tab per
  province, a "Laws covered in the other provinces" section and updated
  limitations.
- **Tests:** 6 new questions, one per new province, with answers read from
  the law text (56 questions in all).
- **Full test, Dec 6, 2026** (`results/eval_2026-12-06_114642_nine-provinces`,
  56 questions through the website pipeline): **52/56 correct, 1 graded as
  made up, 5/5 out-of-scope questions declined. All 12 questions outside
  Ontario were correct (one per new province, three each for B.C. and
  Alberta).** All four misses are Ontario questions, and Ontario's
  instructions didn't change, so these come from answers varying between
  runs: the mould complaint (RTA s. 83(3)(b) not found by search, as on Dec 4),
  the mechanic estimate (gave the 10% cap but not the remedy), the gym
  membership (didn't see that "fitness" is a personal development service),
  and overtime, graded made up because it said an averaging agreement must be
  "in writing", which the sections it had don't say. The site shows these numbers,
  read from the results file.

## 24. Quebec, Yukon and the Northwest Territories (Dec 6)

- **New:** the same four topics (renting, work, buying things, human rights)
  for Quebec, Yukon and the Northwest Territories: 12 Acts and 5 regulations.
  The Bridge now covers every province and two of the three territories.
- **Nunavut isn't covered:** the A2AJ dataset has no Nunavut laws. "Somewhere
  else" now means Nunavut or outside Canada.
- **Quebec:** renting is in the Civil Code of Québec, so only its articles on
  leases (arts. 1851 to 2000) are used, not all 3,526 articles. The Civil Code
  is cited by article ("art. 1904"), and the citation checker now reads "art."
  citations. The answer instructions say the French version of a Quebec law
  prevails if it differs from the English. Work, buying things and human
  rights use the Act respecting labour standards, the Consumer Protection Act
  and the Charter of human rights and freedoms.
- **Yukon:** the Residential Tenancies Act (2025) replaced the Residential
  Landlord and Tenant Act on Sept 1, 2025. The Yukon government says more
  changes take effect Dec 1, 2026 (including the end of the rent cap); the law
  text here was collected Nov 28, 2026, so it may not include them yet.
- **Help links** (checked Dec 6): Quebec's Tribunal administratif du logement,
  CNESST complaints, Office de la protection du consommateur, the human rights
  commission (CDPDJ), Legal Aid Quebec and Éducaloi; Yukon's Residential
  Tenancies Office, wage complaints, Human Rights Commission and Public Legal
  Education Association; the N.W.T. Rental Office, employment standards
  complaints, Consumer Affairs, Human Rights Commission and legal aid. The
  N.W.T. government sites didn't load from here, so those links were confirmed
  through search results. No working Yukon legal aid page or general Yukon
  consumer complaint page could be confirmed, so they were left out.
- **Tests:** 4 new questions (2 Quebec, 1 Yukon, 1 N.W.T.), 60 in all.
- **Full test, Dec 6, 2026** (`results/eval_2026-12-06_125721_all-canada`, 60
  questions through the website pipeline): **54/60 correct, 1 graded as made up,
  5/5 out-of-scope questions declined. All 16 questions outside Ontario were
  correct, including both Quebec questions (the answer cited "art. 1904").**
  All six misses are Ontario or company-policy questions, and Ontario's
  instructions didn't change, so they come from answers varying between runs
  (three of them were correct in the earlier run the same day): the mould
  complaint and the mechanic estimate (as before), overtime (graded made up
  again for saying an averaging agreement must be "in writing"), the cash
  register shortage (read the exception in ESA s. 13(5) backwards), the debt
  collector calling at work (missed s. 22(4)), and Best Buy headphones (missed
  the 30-day defective-item policy). The site shows these numbers, read from
  the results file.

## 25. Two fixes for the live site (Dec 6)

- **Old and new code mixed after an update.** Streamlit keeps files it has
  already loaded, so after the Quebec update the live site mixed old and new
  code and showed an error. The app now notes when each project file last
  changed and loads any changed file fresh.
- **New laws weren't searchable.** The live site checked its search database
  only once, so after an update it kept the old one (questions about the
  N.W.T. found no sections). The check now reruns whenever the law data
  changes, and rebuilds the database when it does.

## 26. A calmer, cleaner design (Dec 6)

The site was restyled to follow a set of design rules (the "Taste Skill"
guide): fewer effects, one look throughout.

- **Flat and quiet:** no shadows, gradients or blur. Cards are one shade off
  the page. One set of corner roundings (8, 12 and 20 px).
- **Two fonts:** Instrument Serif for headings, Instrument Sans for everything
  else (set as the Streamlit theme font, so buttons and forms use it too),
  in two weights only.
- **Buttons and links:** buttons are at least 44 px tall, lift slightly on
  hover and press in when clicked. Links get an underline that draws in on
  hover. Keyboard users see a clear red outline on whatever is selected.
- **Home page:** the headline now says what the site is ("Free legal answers
  for people across Canada"), with real numbers above it (laws, sections,
  12 provinces and territories). Headings are statements, not questions, and
  in sentence case. The Karen Mode section is a full-width dark band placed
  after the topics. The hero fades in once when the page loads (skipped if
  the device asks for reduced motion); nothing loops.
- **Karen Mode:** still loud, but with neutral blacks and a single pink
  accent: no gradients, glows, tilted text or glitch effects.
- **Checked** on the home, chat (normal and Karen Mode) and How it works
  pages at desktop (1440 px) and phone (390 px) widths: nothing scrolls
  sideways, and "legal information, not legal advice" is still on every page.

## 27. New landing page and a burgundy look (Dec 6)

Built from a landing-page spec (classified as a software product page), with
three changes Helena chose where the spec didn't match the site: it says
"Canadian law" (not Ontario only), it drops case law (The Bridge searches
statutes and regulations, not court decisions), and every number is real.

- **Look, sitewide:** paper white (#FAF7F1), ink (#1C1917), deep burgundy
  (#6E1F2A, darker #4E141C on hover) and a little gold (#B08D3E) for
  checkmarks and dividers. Fraunces for headings and Inter Tight for text
  (also set as the Streamlit theme fonts). Corners 8-14 px. Shadows appear
  only on hover. New logo: a burgundy square with the bridge in it.
- **Top bar:** see-through and sticky, with page links that underline on hover
  and an "Ask a question" button on the right (hidden on phones, where the
  page menu needs the room and the same button is right below in the hero).
- **Home page, top to bottom:**
  - Hero: "An AI research assistant for Canadian law", two buttons, and two
    fact lines. On the right, three law excerpts stacked like documents, read
    from the law data: Ontario's Residential Tenancies Act s. 14 in front,
    B.C.'s Residential Tenancy Act s. 19 and Quebec's Civil Code art. 1904
    behind. They fan out on hover.
  - A strip of real numbers: laws indexed, sections searched, 12 provinces
    and territories, and the latest test score.
  - How it works: three numbered cards.
  - Coverage: six cards for areas the data really covers (renting, work,
    buying things and human rights everywhere; flights and phone plans from
    federal rules; Karen Mode for refunds). Each opens the chat with an
    example question.
  - Accuracy and sources: how answers are checked (citation checker, "How
    sure is this?") with three checkmarks.
  - A burgundy closing band and a new footer with Product and Legal links,
    including "Not legal advice". The legal-information line stays on every
    page.
- **Removed:** the old hero with the bridge drawing, the ask box and the
  photo tiles on the home page, and their styles. The photo files stay in
  static/; the How it works credits now list only the chat banner photo.
- **Checked** at 1440 px and 390 px: no sideways scrolling, the card links
  open the chat with their question, the footer links reach the right
  sections, and the chat and How it works pages pick up the new look.

## 28. Navy and gold, from Helena's design (Dec 6)

The site now follows the landing page Helena designed on the Design canvas.

- **Colours, sitewide:** deep navy (#0A101F, cards #141E39) with one gold
  accent (#C9A227; dark text on gold buttons). Streamlit's theme is now dark,
  so the chat and How it works pages match. Karen Mode keeps its own look.
  Fonts stay Fraunces and Inter Tight. The logo is a gold square and
  "The Bridge".
- **Home page:** a full-height hero with a night photo of a lit bridge
  (static/hero-bridge-night.jpg, from the design), and "THE BRIDGE", the
  line above it, the tagline ("You deserve justice, we help you get there —
  bridging the gap between consumers and producers."), the buttons and the
  numbers fading in one after another when the page loads (skipped if the
  device asks for reduced motion). Then a gold number strip, three step cards,
  six coverage cards, the accuracy section with three check rows, a closing
  band and the footer. Cards lift with a gold edge on hover.
- **Kept from earlier, where the design's placeholders didn't fit the facts:**
  "Canadian law" rather than Ontario only, statutes and regulations rather
  than case law, real numbers in place of [YOUR STAT], the six coverage areas
  the data really has, and no "Privacy" link (there is no privacy page yet).
- **Buttons** say "Open the assistant", as in the design.
- **Checked** at 1440 px and 390 px: home, chat and How it works; no
  sideways scrolling.

## 29. Coverage shows every law (Dec 6)

The Coverage section on the home page showed only six areas. It now shows
all 71 laws, read from the same lists the search uses:

- **Ontario, 27 laws:** one card each (topic, what it covers, the Act's name),
  tagged with its group (Housing, Work, Money, Family, Health, Benefits,
  Rights and school, Driving and court, Everyday rules).
- **Every other province and territory, 44 laws:** renting, work, buying
  things and human rights, with an example question from a city outside
  Ontario.
- **Across Canada:** flights and phone plans (federal rules) and Karen Mode.

Every card opens the chat with its example question. On phones the cards
become a compact two-column list (group and topic only), so the section
stays short.

## 30. Warmer answers that ask first, a moving wait, and help under every answer (Dec 6)

- **Asks first.** When a key fact is missing (like "My landlord raised my
  rent"), The Bridge no longer lists what-ifs. It replies with a warm line,
  one sentence saying it needs a couple of details, up to three short
  questions in everyday words, and the disclaimer. The full cited answer comes
  once the person replies. It asks only once per conversation, and not for
  simple questions about the law. This lives in the chat prompt only
  (chat.py); answer.py and the test questions are unchanged. Not yet re-run
  through the test set, so the test scores may move.
- **Warmer first sentence**: "I'm sorry this is happening. Let's work through
  it together." (or close to it) when someone describes their own problem.
- **More options**: full answers end with a **Your options** list, from least
  to most formal, each with its citation, plus any deadlines.
- **Moving wait**: the steps ("Searching the laws...", then "Writing your
  answer...") show in a card with three bouncing dots, a shine on the words
  and a gold bar sweeping underneath. It stays up until the first words
  arrive, so there's no still gap. It stops moving for people who turn off
  motion.
- **Your options and where to get help**: a box under each full answer with
  the tribunal or office for the topic, six free and low-cost legal help
  links for the person's province (legal aid, clinics, the Law Society
  Referral Service in Ontario), and the laws used as sources. Replies that
  only ask questions skip the box and the law list.
- **Home page**: the hero now fills the first screen with the title and
  buttons centred, instead of sitting at the bottom.

## 31. A faster "How sure is this?" check, and a clear privacy story (Dec 6)

- **Comparisons at once.** The check writes 5 more answers (already at the
  same time), then compares them. The comparisons used to run one after
  another (up to 10 in a row); now every pair is compared at the same time,
  with the same grouping rule. Timed on Dec 6 with "How much notice does my
  landlord need to give before raising my rent in Ontario?": 9.3 seconds the
  old way, 6.1 and 6.6 seconds the new way. Harder questions, where answers
  disagree, gain the most.
- **Starts by itself.** The check starts in the background as soon as an
  answer is written. A small moving "Checking how sure this is..." note shows
  under the answer, and the result replaces it, usually before anyone gets
  to it. Replies that only ask follow-up questions are skipped. The button
  stays as a fallback if the background check fails. This means every full
  answer now costs the extra 5 answers plus comparisons (on Haiku, the
  cheapest model), not only when someone presses the button.
- **Privacy.** A new "Your privacy" section on How it works says plainly:
  no account and nothing saved after the tab closes; what's sent to Claude
  (Anthropic), with a link to Anthropic's privacy policy; cover SIN and bank
  numbers first; flagging saves the question, answer and comment; the lawyer
  summary isn't kept. The chat page shows a one-line note under the example
  questions and in its footer, and the site footer has a Privacy link.

## 32. Accounts: sign in with Google, saved conversations and projects (Dec 6)

Built, tested on my computer with a test account, and switched off until the
Google and Supabase settings are added (steps in `docs/ACCOUNTS_SETUP.md`).
Until then the live site looks and works exactly as before.

- **Sign in with Google** (Streamlit's built-in login). Optional: guests chat
  as before. The Bridge never sees a password.
- **Saved automatically.** When signed in, every conversation is saved after
  each answer (messages, answers, the laws used, the confidence result), and
  the files people attach are kept too, in a private file bucket. A line under
  the top row says "Saved to your conversations".
- **Projects.** A picker on the chat page puts the conversation in a project
  (like "My apartment"). The new **My conversations** page lists projects and
  conversations, and lets people open, move, rename and delete them, or
  delete everything.
- **Reopened conversations** come back with their province, Karen Mode
  setting, and links to the original files (links expire after an hour).
- **Data:** Supabase (Postgres plus storage), Canada region. Tables in
  `supabase/schema.sql`, with row-level security on and no policies, so only
  the server's secret key can read them; every query is filtered by the
  person's Google ID.
- **Privacy text** updates itself: once sign-in is on, the privacy section,
  chat note and footer say conversations are saved only for people who sign in.
- **Testing on my computer:** `BRIDGE_DEV_LOGIN=1` (the `law-app-test-signin`
  launch entry) gives a local test account saved in `logs/accounts/`, which is
  never uploaded. It can't switch on when Google sign-in is set up.
- New: `accounts.py`, `views/account.py`, `supabase/schema.sql`,
  `docs/ACCOUNTS_SETUP.md`. Added Authlib (needed by Streamlit's login) and
  requests to requirements.txt.

## 33. A real case summary for lawyers, and answers that don't run off the top (Dec 6)

- **The lawyer document is now a case summary for counsel** (`summary.py`).
  It no longer copies the person's own messages. The AI restates the facts in
  neutral, professional language ("the client"), the way a law office intake
  note reads, and never adds facts the person didn't give. Sections: matter
  overview, parties, facts as reported (numbered, in date order), key dates and
  possible deadlines, documents provided, legal issues, relevant legislation
  (with the official link for each section), policies, options described,
  information still needed, and the client's questions for counsel. The top
  line shows the date, province and area of law, and says the facts are as
  reported and not verified. Tested on Dec 6 with a made-up rent-increase
  conversation: two pages, no wording copied from the chat.
- **The chat no longer jumps to the bottom of a long answer.** Streamlit keeps
  chat pages scrolled to the very bottom while an answer is written. A small
  script on the chat page now stops that automatic scrolling once the latest
  question reaches the top of the screen, so the answer is read from its
  start. Scrolling down by hand still works normally.

## 34. B.C., Alberta and Quebec now cover most of what Ontario does (Dec 6)

- **Many more laws for three provinces.** Before, B.C., Alberta and Quebec only
  had their renting, work, consumer and human rights laws. Now each has its own
  version of most of Ontario's laws, in the same groups: Housing (condos or
  strata, trespassing), Work (workplace safety, workers' compensation), Money
  (payday loans, high-cost credit, debt collectors), Family (family law,
  parenting, child protection), Health (consent, mental health, health
  records, long-term care), Benefits (income and disability assistance),
  school, Driving and court (traffic, tickets, small claims) and Everyday rules
  (alcohol, cannabis, smoking and vaping, dogs). B.C. has 23 Acts and 11
  regulations, Alberta 24 Acts and 12 regulations, Quebec 19 Acts and 5
  regulations, all from the A2AJ Canadian Legal Data project.
- **Quebec's codes.** Quebec keeps many of these rules in its Civil Code. The
  Bridge now uses its articles on consent to care, the family, condominiums
  (divided co-ownership) and leases, plus the Code of Civil Procedure's
  articles on small claims. Both codes, and the Code of Penal Procedure, are
  cited by article ("art. 536"), not section.
- **What isn't there, because the province has no matching law in the data:**
  B.C. has no dog owners' law (dogs are city bylaws); Alberta has no general
  health care consent law like Ontario's; Quebec has no payday loan law (its
  Consumer Protection Act sets the credit rules), no trespass law and no
  separate long-term care law. B.C. has no health records law like Ontario's,
  so its Personal Information Protection Act (which covers private clinics) is
  used instead. Alberta's Dangerous Dogs Act and Quebec's dog law are about
  dangerous dogs, not owners paying for bites.
- **Answers still only use the person's own province.** Search already keeps
  to the province chosen at the start of the chat; the new laws are simply
  added to each province's search.
- **Home and How it works pages.** The home page has a new "British Columbia,
  Alberta and Quebec" group with a card for each, and How it works lists their
  laws in the same groups as Ontario's. All counts are read from the law list,
  never typed in.
- **Tested on Dec 6 in the browser** with one question per province. Alberta
  condo special levy: cited the Alberta Condominium Property Act, s. 39.1.
  B.C. deadline to apply for workers' compensation: cited the B.C. Workers
  Compensation Act, s. 151 (one year, up to three with special
  circumstances). Quebec demerit points for speeding: cited the demerit points
  regulation (CQLR c C-24.2, r. 37, s. 5 and its schedule) and the Highway
  Safety Code, ss. 114, 116 and 185. Each citation was checked against the
  saved law text and matched.
- **Note for the online site:** the first start after this update has to work
  out search numbers only if `vectors/` is missing them; they are saved in
  `vectors/laws-AB.npz`, `laws-BC.npz` and `laws-QC.npz`, so the online
  rebuild takes seconds. `data/chunks.json` grew from about 24 MB to 40 MB.
- **Changed files:** `get_laws.py` (the new laws and regulations; Quebec's
  article ranges), `make_chunks.py` (article numbering for Quebec's codes),
  `chat.py` (the Quebec note), `views/home.py` (coverage section only),
  `views/how_it_works.py`, the new files in `data/`, `data/chunks.json` and
  `vectors/`.

## 35. The Consumer Resolution Bot, and a Community page (Dec 6)

- **Karen Mode is now the Consumer Resolution Bot**, and it's easy to find: a
  big light-gold band on the home page ("Start a resolution", four example
  questions, and the four steps: where you stand, what to ask for, what to
  say, if that doesn't work), plus a "Consumer Resolution" link in the top bar.
- **New colours:** the chat page in this mode inverts the site's look, light
  gold (#E8CF7A) with navy text, buttons and accents, instead of black and pink.
  Navy on the gold is about 11:1 contrast. Fixed while testing: the top-bar
  links were navy on navy, bold text and links stayed light (the rules pointed
  at a page part this Streamlit version doesn't have), captions were faded, and
  the switch label was cut off.
- **Community page** (`views/community.py`, `community.py`): people share an
  experience anonymously, choosing an area of law, a province and how it turned
  out. No name, account or email is kept, only the month and year are shown,
  and before posting an AI removes names of people and businesses, addresses,
  phone numbers and account numbers, and turns away spam or abuse. Stories can
  be filtered by area of law and province, sorted by newest or most helpful,
  marked helpful, or reported (three reports hide a story). Stories are kept in
  Supabase (`community_posts` table, added to `supabase/schema.sql`); until it's
  set up, they last only until the app restarts, and the page says so. Tested
  on Dec 6 with a made-up story: the name, company, address and phone number
  were all replaced before it was posted.
- **Answers start at the top:** after a question is sent, the page now brings
  that question up near the top of the screen so the answer is read from its
  start (it stops if the person scrolls). Tested on Dec 6 with a long answer.

## 36. Every province and territory now covers most of what Ontario does (Dec 6)

- **Eight more places get the wider coverage.** Saskatchewan, Manitoba, Nova
  Scotia, New Brunswick, Newfoundland and Labrador, P.E.I., Yukon and the
  N.W.T. used to have only their renting, work, consumer and human rights laws.
  Now each has its own law for most of Ontario's areas, in the same groups as
  section 34: condos, trespassing, workplace safety and injuries, payday loans
  and debt collectors, family law, parenting and child protection, health care
  decisions, mental health, health records, long-term care, social assistance,
  school, driving, tickets, small claims, alcohol, cannabis, smoking and dogs.
  That's 158 more Acts, all from the A2AJ Canadian Legal Data project, for 256
  Acts and 47 regulations outside Ontario in all.
- **Acts only, for now.** For these eight, the new areas use the Acts without
  their regulations, so detailed amounts that are set by regulation (like a
  small claims limit or a payday loan cap) may be missing from answers.
- **What isn't there, because the data has no matching law:** dog owners'
  liability outside Manitoba, P.E.I., Yukon and the N.W.T. (Nova Scotia's
  "Provincial Dog Act" only names the provincial dog breed, so it was left
  out); long-term care in Manitoba, N.L., Yukon and the N.W.T.; a disability
  support Act in Saskatchewan, N.B. and N.L.; Saskatchewan's ticket procedure
  Act; and a P.E.I. small claims Act. Payday loans in Manitoba, Nova Scotia and
  N.L. are part of their consumer laws, which were already included.
- **Two things to know about traffic laws.** Yukon's new Traffic Safety Act
  (2024) is in the data alongside the older Motor Vehicles Act, but the data
  doesn't say when the new one starts, so the Motor Vehicles Act is used. Nova
  Scotia's data only has its Traffic Safety Act (2025), so that one is used.
- **Home and How it works pages.** The home page now shows one card for each
  province and territory, with an example question, and How it works lists
  every province's laws in the same groups as Ontario's. Counts are read from
  the law list.
- **Tested on Dec 6.** Search found the right new law for one question in
  each of the eight places. In the browser, a Manitoba dog bite question
  cited the Animal Liability Act, s. 2 (the owner is liable without proof of
  carelessness), and a P.E.I. question on the deadline for a workers'
  compensation claim cited the Workers Compensation Act, s. 59(4) (six months)
  and s. 84(1.3). Both matched the saved law text.
- **Changed files:** `get_laws.py`, `views/home.py` (coverage section only),
  `views/how_it_works.py`, the new files in `data/`, `data/chunks.json` and
  `vectors/`.

## 37. The law text is split into one file per province (Dec 7)

- **Why:** with every province's laws added, `data/chunks.json` had grown to
  65 MB. GitHub warns above 50 MB and refuses files over 100 MB, so adding more
  laws would soon have stopped updates going online.
- **What changed:** the same 60,102 pieces of law are now in `data/chunks/`, one
  file per province or territory. The largest, Ontario's, is about 12 MB.
  Nothing in the law text changed: before deleting the old file, every piece
  was checked to be identical in the new files.
- **For the app:** the search, the section counts on the home page and the law
  text shown under answers now read all the province files together. Updates
  (`update_laws.py`) write them the same way.
- **Tested on Dec 7:** rebuilt the search from the new files (60,102 pieces
  stored); a rent increase question found the Residential Tenancies Act,
  s. 116, and a Manitoba dog bite question found the Animal Liability Act,
  s. 2; the home page shows the same counts as before (283 laws).
- **Changed files:** `make_chunks.py`, `search.py`, `ui.py`, `app.py`,
  `.gitignore`, `README.md`; `data/chunks.json` replaced by `data/chunks/`.

## 38. Key regulations for the other eight provinces and territories (Dec 7)

- **Why:** Saskatchewan, Manitoba, Nova Scotia, New Brunswick, Newfoundland and
  Labrador, P.E.I., Yukon and the N.W.T. had their own Acts but almost none of
  the regulations under them, and many everyday amounts and rules (payday loan
  costs, small claims details, child support tables, assistance rates, demerit
  points) are set in regulations.
- **What was added:** 48 regulations from the A2AJ data, each linked to its
  parent Act in `get_laws.py` (`PROVINCE_REGULATIONS`):
  - **Saskatchewan (6):** small claims, payday loans, collection agents,
    condominiums, income support, and disability income (SAID).
  - **Manitoba (7):** payday loans, child support guidelines, condominiums,
    assistance, disability support, small claims, and preset fines.
  - **Nova Scotia (6):** payday lenders, debt collection, condominiums, income
    assistance, child support guidelines, and small claims procedures.
  - **New Brunswick (3):** payday lending, child support guidelines, and young
    drivers.
  - **Newfoundland and Labrador (8):** payday loans, collections, condominiums,
    child support guidelines, demerit points, income support, disability
    benefit, and small claims.
  - **P.E.I. (7):** payday loans, collection agencies, condominiums, demerit
    points, graduated licences, child support, and disability supports.
  - **Yukon (5):** small claims, child support guidelines, social assistance,
    condominiums, and collection agents.
  - **N.W.T. (6):** child support guidelines, condominiums, debt collection,
    demerit points, income assistance, and income assistance for seniors and
    people with disabilities.
- **Checked:** every citation exists in the data, and each regulation's parent
  Act was checked against its official source link (the P.E.I. and N.W.T. child
  support rules are under each place's Children's Law Act).
- **Left out:** Manitoba's driver rating and licensing rules (they are under
  the Drivers and Vehicles Act, which isn't in the law list), P.E.I.'s small
  claims regulation (no matching Act in the list), and New Brunswick small
  claims and assistance regulations and a Saskatchewan demerit point
  regulation (none found in the data).
- **Size:** 2,410 more pieces of law; 95 regulations outside Ontario (was 47).
- **Tested on Dec 7** (full answers, checked against the saved law text): a
  Saskatchewan small claims question gave the $50,000 limit (Small Claims
  Regulations, 2017, s. 3(1)); a Newfoundland and Labrador demerit point
  question gave 12 points in 2 years, or 6 in one year for new drivers
  (C.N.L.R. 753/96, s. 5); a P.E.I. child support question for an unmarried
  couple used the Children's Law Act, s. 60, and P.E.I. Reg. EC98/21. Searches
  for Manitoba payday loan costs and N.W.T. disability assistance found the new
  regulations first.

## 39. Federal laws, four more Ontario areas, and Nunavut (Dec 7)

- **Federal laws (new):** 7 Acts and 3 regulations from the A2AJ federal data,
  in their own file (`data/chunks/FED.json`, about 4.5 MB): the Divorce Act and
  the Federal Child Support Guidelines (SOR/97-175), the Employment Insurance
  Act and Regulations (SOR/96-332), the Canada Labour Code and the Canada Labour
  Standards Regulations (C.R.C., c. 986), the Criminal Code's everyday sections
  (62 sections: self-defence, voyeurism and intimate images, harassment,
  threats, assault, sexual assault, impaired driving, theft, extortion,
  break-ins, fraud, identity theft, mischief and citizen's arrest), the
  Personal Information Protection and Electronic Documents Act, the Old Age
  Security Act and the Canada Pension Plan. Links go to the Justice Laws
  website.
- **How they're used:** federal pieces are tagged "FED", and every search now
  looks in the person's province plus the federal laws (`search.py`). The
  answer instructions (`chat.py`) say when federal law applies: the Canada
  Labour Code only for federally regulated work, the Divorce Act only for
  married people divorcing, and that the Criminal Code is explained but anyone
  charged or in danger should get a lawyer or call the police.
- **More Ontario areas:** the Insurance Act with the Statutory Accident
  Benefits Schedule (O. Reg. 34/10), the Succession Law Reform Act (wills and
  estates), the Limitations Act, 2002 (deadlines to sue), and the Accessibility
  for Ontarians with Disabilities Act, 2005 with the Integrated Accessibility
  Standards (O. Reg. 191/11). Ontario now has 31 Acts and 25 regulations. They
  have topic cards and groups in `ui.py`.
- **Nunavut:** the A2AJ data has no Nunavut laws (its files cover the federal
  government, the ten provinces, Yukon and the N.W.T. only). People who choose
  "Somewhere else" are now answered from the federal laws, instead of with no
  law sections at all.
- **Size:** 67,573 pieces of law in all (federal 3,594; Ontario 10,983).
- **Tested on Dec 7** (full answers, checked against the saved law text):
  "How long do I have to sue someone who owes me money?" gave two years from
  discovery (Limitations Act, 2002, s. 4) and the 15-year outer limit; a bank
  employee fired in Ontario got the Canada Labour Code sections and was asked
  how long they had worked there; an Alberta question about intimate photos
  posted online cited Criminal Code, s. 162.1; an Ontario car accident
  question found the Statutory Accident Benefits Schedule and asked about the
  person's work and injuries first; "Somewhere else" with an Old Age Security
  question answered from the Old Age Security Act. Searches for a store and a
  service animal found O. Reg. 191/11, s. 80.45, and a question about a parent
  dying without a will found the Succession Law Reform Act, Part II.
- **Not done:** the How it works page doesn't list the federal laws yet (that
  page was being changed in another session at the same time).
- **Changed files:** `get_laws.py` (`FEDERAL_LAWS`, `FEDERAL_REGULATIONS`,
  `fetch_federal`, federal links, the Ontario additions), `search.py`,
  `chat.py`, `rerank.py`, `ui.py`, `README.md`, new files in `data/`,
  `data/chunks/`, `vectors/`.

## 40. Every answer's citations are checked live (Dec 7)

- **Why:** a test on Dec 7 (one question per province and territory, plus three
  trick questions about laws The Bridge doesn't have) found no made-up sections,
  but 3 of 60 citations said more than the law does: a B.C. strata answer
  ("in writing or in person") and two Saskatchewan family property answers
  (s. 7 and s. 26(3)(q)). All three still scored "high" confidence, because the
  confidence check measures whether answers agree, not whether they're right.
  The citation checker that caught them only ran in tests.
- **What changed:** after every answer, the app now re-reads each section the
  answer cites, and three AI judges vote on whether the section says what the
  answer claims (the same checker as the tests). It runs in the background,
  next to the confidence check. If any part goes further than the law, or cites
  a section that isn't there, a **Check this before relying on it** box under the
  answer names the section and explains why. Otherwise one quiet line says the
  cited sections were re-read and nothing unsupported was found.
- **Wording:** the home page and How it works now describe what the app really
  does (before, the home page said a checker ran on every answer when it only ran
  in tests). How it works also lists the federal laws from section 39.
- **Tested on Dec 7:** run on the Saskatchewan answer from the test, the live
  check flagged s. 7 and s. 26 again. In the app, a new Saskatchewan family home
  question showed "re-read all 8 cited sections and found nothing the law doesn't
  support" with confidence high. The warning box was checked with a test answer
  containing one unsupported and one missing section.
- **Changed files:** `views/assistant.py`, `views/home.py`, `views/how_it_works.py`,
  `views/account.py`, `accounts.py`, `README.md`.

## 41. Eleven more federal laws and five federal regulations (Dec 8)

- **New federal Acts** (searched with every province, and on their own for
  Nunavut): the Bankruptcy and Insolvency Act (only the parts people use:
  definitions, consumer proposals, what you keep, collection stays, discharge
  and debts that survive bankruptcy; 71 sections), the Immigration and Refugee
  Protection Act, the Citizenship Act, the Canadian Human Rights Act, the Youth
  Criminal Justice Act, the Cannabis Act (only possession, sharing and home
  growing; 7 sections), the Controlled Drugs and Substances Act (including the
  Good Samaritan overdose rule), the Canada Student Financial Assistance Act,
  the Canada Disability Benefit Act, the Interest Act and the Wage Earner
  Protection Program Act.
- **New federal regulations:** Old Age Security Regulations (C.R.C., c. 1246),
  Canada Pension Plan Regulations (C.R.C., c. 385), Canada Disability Benefit
  Regulations (SOR/2025-35), Wage Earner Protection Program Regulations
  (SOR/2008-222) and Canada Student Financial Assistance Regulations
  (SOR/95-329). Federal now has 18 Acts and 8 regulations.
- **Answer instructions** (`chat.py`): the federal list names the new laws, and
  adds that the Canadian Human Rights Act only covers federally regulated
  employers and services, that immigration questions should go to a lawyer,
  licensed immigration consultant or clinic before applying or appealing, that
  young people charged with a crime should get a lawyer, and that bankruptcy and
  consumer proposals go through a licensed insolvency trustee.
- **Left out:** the Immigration and Refugee Protection Regulations (very long,
  mostly program details), the Bankruptcy and Insolvency General Rules (court
  procedure), the Cannabis Regulations (mostly licensing), and the Income Tax
  Act (too large). The Charter of Rights and Freedoms isn't in the A2AJ data.
- **Size:** 69,648 pieces of law in all (federal 5,669, up from 3,594;
  `data/chunks/FED.json` is about 6.9 MB).
- **Tested on Dec 8** (full answers, checked against the saved law text):
  an Ontario consumer proposal question cited ss. 66.12, 66.13, 66.31 (annulled
  after missing three monthly payments) and 69.2 (the stay on creditors), and
  said the sections don't say whether phone calls stop; a B.C. cannabis
  question combined the B.C. Act and the federal 30 g and four-plant limits; an
  Alberta parent of a 16-year-old got the Youth Criminal Justice Act sections on
  extrajudicial sanctions and records; a Nunavut overdose question cited the
  Good Samaritan rule (Controlled Drugs and Substances Act, s. 4.1); an Ontario
  worker owed wages by a bankrupt employer got the Wage Earner Protection
  Program and its 56-day deadline (SOR/2008-222, s. 9); a Manitoba bank worker
  got both the Manitoba Human Rights Code and the Canadian Human Rights Act.
  Small issue: the cannabis answer said the young person's 5 g limit was "in
  public"; the Act's limit for young people applies everywhere.
- **Changed files:** `get_laws.py` (`FEDERAL_LAWS`, `FEDERAL_REGULATIONS`),
  `chat.py`, `README.md`, new files in `data/`, `data/chunks/FED.json`,
  `vectors/laws-FED.npz`. The How it works page lists the federal laws by
  itself from `get_laws.py`.

## 42. Car insurance, wills and estates, deadlines to sue, accessibility and powers of attorney everywhere; federal tax credits and benefits (Dec 8)

- **Every other province and territory** now has its own law for Ontario's
  newest areas, wherever the A2AJ data has one (69 Acts, `PROVINCE_LAWS` in
  `get_laws.py`):
  - Car insurance and accident benefits: Alberta, N.S., N.B., P.E.I., Yukon and
    N.W.T. Insurance Acts; B.C. Insurance (Vehicle) Act; Sask. Automobile
    Accident Insurance Act; Manitoba Public Insurance Corporation Act; N.L.
    Automobile Insurance Act; Quebec Automobile Insurance Act.
  - Wills and estates: each place's wills and intestate succession laws (B.C.
    and Alberta have one combined Act; P.E.I.'s Probate Act has probate and who
    inherits without a will), plus estate administration or probate Acts in
    Alberta, Sask., N.S., N.B., P.E.I. and Yukon.
  - Deadlines to sue: every province's and territory's limitations Act.
  - Accessibility: B.C., Sask., Manitoba, N.S., N.B., N.L., and Quebec's Act to
    secure handicapped persons in the exercise of their rights.
  - Powers of attorney and substitute decisions: powers of attorney Acts
    everywhere, plus adult guardianship, co-decision, representation agreement,
    supported decision-making and personal directive Acts where the data has
    them.
- **Key regulations (10):** Alberta Minor Injury Regulation (Alta. Reg.
  123/2004) and Automobile Accident Insurance Benefits Regulation (Alta. Reg.
  352/72); B.C. Enhanced Accident Benefits Regulation (B.C. Reg. 59/2021) and
  Insurance (Vehicle) Regulation (B.C. Reg. 447/83); Sask. Automobile Accident
  Insurance (Injury) Regulations; Manitoba's Reimbursement of Expenses (Universal
  Bodily Injury Compensation) Regulation (Man. Reg. 40/94) and Accessible
  Customer Service Standard Regulation (Man. Reg. 171/2015); N.B. Injury
  Regulation (N.B. Reg. 2003-20); N.L. Automobile Insurance Regulations, 2019;
  Quebec's indemnities regulation under the Automobile Insurance Act (CQLR c
  A-25, r. 12).
- **Quebec Civil Code:** now also uses articles 256-297 (protecting adults),
  613-898 (successions: wills and estates), 2130-2185 (mandates, including
  protection mandates) and 2875-2933 (prescription: time limits). The existing
  articles are unchanged (1,185 articles in all, up from 691).
- **Ontario:** the Substitute Decisions Act, 1992, the Powers of Attorney Act and
  the Estates Administration Act, with topic cards in `ui.py` (34 Acts now).
- **Federal:** 13 sections of the Income Tax Act: the medical expense and
  disability tax credits (ss. 118.2-118.4), the GST/HST credit (ss. 122.5,
  122.51), the Canada Child Benefit (ss. 122.6-122.64) and the Canada Workers
  Benefit (ss. 122.7-122.72). The GST/HST credit is in the Income Tax Act, not the
  Excise Tax Act, so the Excise Tax Act isn't added. `fetch_federal` takes an
  "only" list of sections for this.
- **Answer instructions** (`chat.py`): the Quebec note lists the new Civil Code
  areas; the federal note lists the Income Tax Act sections, says not to work out
  dollar amounts unless every number is in the sections, and says to use each
  benefit's own definitions (the Canada Child Benefit's "qualified dependant" is
  under 18; the GST/HST credit's is different).
- **Not in the data:** accessibility Acts for Alberta, P.E.I., Yukon and the
  N.W.T.; a separate P.E.I. wills Act; an adult guardianship Act for N.L.;
  Manitoba's substitute decision law (its Vulnerable Persons Act was left out
  as a different subject). The N.S. minor injury regulation's entry in the data
  is garbled, so it was left out.
- **Size:** 81,060 pieces of law in all (up from 69,648); the largest file is
  `data/chunks/ON.json` at 13.5 MB.
- **Tested on Dec 8** (full answers with the live citation check):
  - N.S. contractor lawsuit deadline: Limitation of Actions Act, 6 of 6
    citations verified.
  - Ontario power of attorney for property: Substitute Decisions Act, 6 of 6
    verified.
  - Quebec protection mandate: Civil Code arts. 2166-2172, 7 of 7 verified.
  - N.L. enduring power of attorney: 5 of 5 verified.
  - B.C. mother died without a will (with details given): Wills, Estates and
    Succession Act s. 21 ($300,000 spousal share, then half the rest), s. 24,
    and the spousal home rules, 5 of 5 verified.
  - Alberta whiplash cap: found the Minor Injury Regulation and asked follow-up
    questions first (no citations yet).
  - Manitoba store and service animal: Man. Reg. 171/2015, 4 of 5 verified;
    one flag, correctly, for saying a store "must remove" barriers where the
    regulation says "seek to remove".
  - Canada Child Benefit: the first answer used the GST/HST credit's age (19)
    instead of 18, and the check flagged it. After the new instruction, the
    answer no longer gave a wrong age, but the check still flagged two
    citations, while the judges' own reasons said the claims matched.
- **Known limit:** s. 122.6 of the Income Tax Act is one long definitions
  section, and the citation judges only see part of it, so correct Canada Child
  Benefit answers can still be flagged.
- **Changed files:** `get_laws.py`, `chat.py`, `ui.py`, `README.md`, new and
  changed files in `data/`, every file in `data/chunks/`, every
  `vectors/laws-*.npz`. Not changed: `views/` and `accounts.py`. The How it
  works page's Quebec sentence (in `views/how_it_works.py`) still names only the
  older Civil Code areas.

## 43. Site review: fixes to the home page, phone chat page, community stories and lawyer PDF (Dec 9)

A walk through every page on desktop and on a phone-sized screen, trying each
feature on the local copy and the live site.

- **Home page left out the federal laws.** The count said 359 laws and named
  only "federal travel and phone rules", although 19 federal Acts are searched
  with every province. The count now includes them (378), and "Across Canada"
  has six new cards (separation and divorce, EI and pensions, debt and
  bankruptcy, tax benefits, immigration and citizenship, criminal law), each
  opening an example question.
- **Phone chat page opened scrolled past its own heading.** Streamlit pulled
  the empty chat to the bottom. The scroll rule now keeps a chat with nothing
  asked at its top; after a question it still holds the question near the top
  while the answer is written (checked: question stayed in view).
- **Community anonymizer could double words** ("My [my landlord]"). The
  instructions now say to replace the whole phrase. Retested on two made-up
  stories: names, a business and an address removed, no doubled words.
- **Lawyer PDF put one disclaimer line alone on a blank last page.** That line
  now sits in the header, under "Facts are as reported by the client"; the
  footer on every page still says it is legal information, not legal advice.
- **How it works page** now lists all the Quebec Civil Code areas in use
  (adds protecting adults, successions, mandates and prescription).
- **Checked and working (Dec 9):** home, assistant, Consumer Resolution,
  community posting and sorting, How it works, sign-in page; a federal tax
  question ("Who can claim the disability tax credit?", Ontario) cited Income
  Tax Act s. 118.3, both citations passed the live check, confidence medium
  (4 of 5 agreed). Live pages load in about 2 seconds once the app is awake.
- **Not changed:** the community page still keeps stories only until the app
  restarts, until the Supabase database is set up (docs/ACCOUNTS_SETUP.md).
- **Changed files:** `views/home.py`, `views/assistant.py`,
  `views/how_it_works.py`, `community.py`, `summary.py`,
  `CHANGES_SUMMARY.md`.

## 44. More company policies for the Consumer Resolution Bot (Dec 11)

- **Eight new sources** in the policy library (now 23), each downloaded from
  the official page on Dec 11, 2026 and dated:
  - Phone and internet: Rogers (returning a phone or accessory), Bell
    (equipment returns and refunds).
  - Food and delivery: Instacart Canada (quality guarantee terms).
  - Stores and returns: Home Depot Canada, IKEA Canada and Apple Canada return
    policies, and the federal Office of Consumer Affairs page on when a store
    has to give a refund or exchange.
  - New group, Banks and credit cards: the Financial Consumer Agency of
    Canada's page on complaining to your bank. Answers in this group now list
    FCAC under "Where people in this situation can go".
- **Tried and left out** (listed on the How it works page): Air Transat (site
  doesn't allow automated reading); VIA Rail and TELUS (their pages fill in
  the policy text only in a browser, so the download got menus); Loblaw
  stores (no official return policy page found).
- **Page footers are now skipped** when a policy page is split into sections,
  so footer links (for example IKEA's loyalty program) aren't searched.
- **Live site fix:** the app rebuilt the policy search only when it was empty,
  so new companies could be missed after an update. It now rebuilds whenever
  the saved policies change (`policies_version()` and `section_count()`).
- **Checked (Dec 11, Ontario, Consumer Resolution Bot on):**
  - Each new company is found for a matching question, and none for "My
    landlord won't fix the heat".
  - "I bought a bookcase at IKEA 5 months ago and opened it. The store refused
    my return." It asked one follow-up (damaged or changed mind), then cited
    IKEA's 90-day rule for opened products and the federal consumer office,
    and wrote scripts. It first called that office "Ontario's regulator", so
    the source is now named "Office of Consumer Affairs (Government of
    Canada)".
  - "Someone used my credit card for $600 and my bank refuses to refund it."
    Cited FCAC and Ontario's Consumer Protection Act s. 99 (credit card
    charge reversal); both citations passed the live check; confidence medium
    (3 of 5 agreed).
- **Changed files:** `policies.py`, `help.py`, `app.py`,
  `views/how_it_works.py`, `README.md`, `vectors/policies.npz`, 8 new files in
  `policies/`.

## 45. Live citation check now works with short law names outside Ontario (Dec 11)

Found while trying the new company policies on the live site:

- **Short names weren't checked.** Laws outside Ontario are stored with a
  province tag ("Alberta Consumer Protection Act", "B.C. Business Practices
  and Consumer Protection Act"), but answers often write the name without it.
  The check didn't recognise those, so:
  - A Home Depot question (Alberta) cited "Consumer Protection Act (s. 27)"
    and got no citation check at all.
  - An Instacart question (B.C.) cited "Business Practices and Consumer
    Protection Act (s. 55) ... s. 50" and showed a false warning: "unknown
    law, s. 50: this section isn't in The Bridge's copy of the law."
- **Fix (`citations.py`):** before reading citations, the short name of each
  province law the answer was given is expanded to its full name. A name that
  already has a province tag in front, and Ontario names with a year
  ("Consumer Protection Act, 2002"), are left alone.
- **A section number with no law named** is now marked "unclear" instead of
  "not found", and the app leaves it out of the check line instead of warning
  that the section is missing. When no citation clearly matches, the check
  line now says "none were contradicted, though none clearly match the answer
  either" instead of "0 clearly match".
- **Checked (Dec 11):** the Alberta answer's s. 27 is now found and verified
  (3 of 3 judges); the B.C. answer's ss. 55 and 50 are both found and
  verified; a bare "s. 12" is marked unclear, not missing.
- **Live site, Dec 11 (before this fix), new policies in use:** Rogers (Ont.):
  15-day in-store return, high confidence. Home Depot (Alta.): the 30-day rule
  for power tools, high confidence. Instacart (B.C.): the one-week guarantee,
  and no law that forces a refund, high confidence.
- **Changed files:** `citations.py`, `views/assistant.py`.
