# Prompt for Claude Code: make The Bridge website simpler and more professional

Read this whole file first. Then look through the project (app.py, ui.py, views/home.py, views/assistant.py, views/how_it_works.py, help.py, summary.py, README.md, CHANGES_SUMMARY.md) so you know what exists. **Don't write code yet.** Send me a short plan with a simple sketch of the new page layouts (what goes where, top to bottom) and wait for my OK.

**Goal:** The Bridge should look and feel like a real, trustworthy product: clean, calm, mostly visuals and short lines, with very little reading. Think Stripe, Linear or a modern legal-tech startup, not a school report. Keep everything that works under the hood (search, answers, citations, checks, Karen Mode, attachments, lawyer PDF, flags). This is a design and copy job, not a rebuild of the AI.

---

## 0. Before anything: the API key (I'll do this myself)
The live site currently says "the API key isn't working," so no answers come out. I will make a new key and paste it into Streamlit's Secrets myself. **Never ask me to paste the key into the chat and never write it into any file.** If the key is missing or broken while you test, tell me and wait.

---

## 1. Overall design rules (apply everywhere)
- **Less writing.** Every section gets a headline of 8 words or fewer, plus at most one short supporting sentence. If something needs a paragraph, it goes in a collapsible section ("Learn more") or gets cut.
- **One clear action per section.** The main action across the site is "Ask The Bridge".
- **Consistent spacing and grid.** Same card style, same corner radius, same padding, equal card heights in a row, and lots of white space between sections.
- **Readable contrast.** Brighten the grey card text and the salmon/red link text on dark backgrounds so it passes WCAG AA contrast. Red is for buttons and small accents, not body text.
- **Keep the current brand:** dark navy, Canadian red accent, serif headings, the logo, "You deserve justice. We help you get there." If you think a lighter theme would look more professional, show me both options before switching.
- **Mobile first.** Every page must look good at 390px wide (cards stack, nothing cut off, buttons full width). Test at phone, tablet and desktop widths.
- **Icons over emojis**, and the same icon set everywhere.
- **No text cut off with "…".** Shorten the text instead (e.g. the Karen Mode example button).

---

## 2. A proper home page (views/home.py)
Rebuild it as a clean landing page, top to bottom:

1. **Hero.** Headline "You deserve justice. We help you get there." One line under it: "Ask about your rights in Ontario. Get a plain answer from the real law." Then the ask box and 3 example chips. Under that, a small trust row: Free · Cites the law · Information, not advice.
2. **How it works: 3 steps** with icons and one line each (Tell us what happened → It finds the law → You get a cited answer).
3. **Product preview.** A clean, crisp mock of a real chat answer (real text from the app, with a citation chip), built in HTML/CSS so it's sharp, not a blurry screenshot.
4. **What it helps with.** A grid of 6–8 topic tiles (Renting, Work, Buying, Travel, Family, Benefits…), each just an icon or photo plus a title. Clicking one starts a chat with an example question. Remove the long descriptions and multiple links per card.
5. **Karen Mode band.** Short and punchy: headline, one line, a "Try it" button.
6. **Why trust it.** 3 or 4 stat tiles from real numbers in the app (number of laws, sections, and the real test result) plus "Checks its own answers" with a "See how" link to How it works. Only use numbers that are actually true right now (see section 6).
7. **Final call to action** ("Not sure where you stand?" + button).
8. **Footer** with the legal disclaimer (shorter), links to Home / Assistant / How it works / Free legal help, and data sources in small text.

---

## 3. Assistant page (views/assistant.py)
- Keep the chat as it is (it already feels good), but make the empty state calmer: a short greeting line and 4 example chips, nothing else.
- Move the long disclaimer and data-source text out of the chat area into a small footer line or an info icon.
- **Friendly error messages for visitors.** Never show ".env", "Secrets" or developer wording. Show "The Bridge is having trouble answering right now. Please try again in a minute." and log the real error for me.
- Make the buttons under each answer (How sure is this?, Get ready for a lawyer, Flag) a tidy row of small, consistent buttons.

---

## 4. How it works page (views/how_it_works.py): cut it way down
It's currently a very long wall of text. Turn it into a short, visual page:
1. Hero: "Built on the real text of the law" + one line.
2. **3 steps** (cards with icons).
3. **"It checks itself":** 3 cards (AI judge · Citation checker · Confidence score / asks itself 5 times), one line each.
4. **Results:** stat tiles with the real test numbers.
5. **Information, not advice:** 2 short lines.
6. **Free legal help:** a compact list or cards (keep the verified links).
7. **Collapsible sections** ("Laws covered", "Federal rules and company policies", "Limitations", "Photo credits") holding the long lists, closed by default.

Keep every fact that's there now (the limitations and photo credits are required); just hide the detail behind expanders.

---

## 5. Technical fixes
1. **"Check for updates" button:** hide it from the public. Only show it when an admin password from Streamlit Secrets is entered (e.g. ?admin in the URL plus a password box), or move updating to a script I run myself. Keep the "Law text last updated" date visible to everyone.
2. **Flagged answers get lost:** Streamlit Cloud wipes files on restart, so logs/flags.jsonl disappears. Suggest the simplest free option to keep them (e.g. a Google Sheet or Supabase), explain the setup steps I need to do, and only build it after I agree. Until then, keep writing to the file and say so in the code comments.
3. **Speed and memory:** check that the embedding model, the database and the law data load once (st.cache_resource) and aren't reloaded on every page or rerun. Report how long a cold start and one answer take, and suggest anything that would make it faster or smaller without lowering accuracy.
4. **Rerun the tests** after the key works: the full test set, plus add 5–8 new test questions covering Karen Mode, company policies and the newer laws. Update the numbers on the site to match the new run, with the date. Don't change or round any numbers yourself.
5. **Tidy the repo:** Bridge-blueprint-tech-and-status.md is untracked. Ask me whether to commit or delete it. Keep BRIDGE_VISION_PROMPT.md and this file out of the public site.

---

## 6. Rules
- **Don't invent facts, stats, testimonials or user stories.** Only use numbers from the app's data or results/. If a number is from an old test run, label it with the date.
- Keep "This is legal information, not legal advice" visible on every page (it can be short).
- Keep everything that already works. After each step, run the app locally, look at it at phone and desktop width, take screenshots, and show me before/after.
- Work in small steps and commit each with a clear message. Update README.md and CHANGES_SUMMARY.md at the end.
- If something in this file doesn't match the code, tell me instead of guessing.
