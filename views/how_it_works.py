"""How it works: a short, visual page. The detail (laws covered, policies,
limitations, earlier test runs) is kept, but behind "Learn more" sections."""

import html
import json
from pathlib import Path

import streamlit as st

from get_laws import PROVINCE_LAWS, PROVINCE_REGULATIONS, PROVINCES, REGULATIONS, SHORT, load_saved_laws
from accounts import available as accounts_available
from help import FREE_HELP_BY_PROVINCE
from policies import NOT_INCLUDED, load_policies
from results_summary import latest_result
from ui import (CHAT_PHOTO, GROUPS, LAWS, footer, is_admin, law_dates, nice_date, nice_time, number_word,
                read_status, section_counts)
from update_laws import update

st.markdown("<style>.block-container { max-width: 960px; }</style>", unsafe_allow_html=True)
collected, _ = law_dates()
result = latest_result()


def section(title, line=""):
    st.markdown(f'<div class="sec" style="text-align:left;margin-top:3.4rem"><h2>{title}</h2>'
                + (f'<p style="margin:0">{line}</p>' if line else "") + "</div>", unsafe_allow_html=True)


# ---- 1. Hero ----------------------------------------------------------------------
st.markdown(
    """
    <div class="page-hero">
      <div class="eyebrow">How it works</div>
      <h1>Built on the real text of the law</h1>
      <p>The Bridge never answers from memory. It finds the sections that apply and explains only what they say.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- 2. Three steps -----------------------------------------------------------------
section("Three steps")
st.markdown(
    """
    <div class="flow">
      <div><span class="icon-chip mi">chat</span><b>Understand the question</b>
        <span>Your words are rewritten in the law's own terms.</span></div>
      <div><span class="icon-chip mi">travel_explore</span><b>Find the law</b>
        <span>About 40 matching sections; the AI keeps the best 8.</span></div>
      <div><span class="icon-chip mi">verified</span><b>Answer only from it</b>
        <span>Every point cites a section. If it's not there, it says so.</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)
with st.expander("Learn more about how an answer is made"):
    st.markdown(
        f"Your message, plus anything you said earlier in the conversation, is turned into one search question and "
        f"rewritten in the law's own words (for example, \"door-to-door\" becomes \"direct agreement\"). Both versions "
        f"are matched by meaning against every section of the {number_word(len(LAWS))} Acts and {len(REGULATIONS)} "
        "regulations. Claude reads short previews of about 40 matches and picks the 8 sections that answer the "
        "question best, pulled in whole so related rules and exceptions stay together. For flights, phone and "
        "internet, food delivery and store returns, matching federal rules and company policies are added too. "
        "Claude then writes the answer using only those sources, cites one for every point, says \"I couldn't find "
        "this\" when they don't cover the question, and asks a follow-up if a key fact is missing."
    )

# ---- 3. It checks itself -------------------------------------------------------------
section("It checks itself")
st.markdown(
    """
    <div class="flow">
      <div><span class="icon-chip mi">grading</span><b>AI judge</b>
        <span>Test questions are graded correct, wrong or made up.</span></div>
      <div><span class="icon-chip mi">link</span><b>Citation checker</b>
        <span>Each cited section must say what the answer claims.</span></div>
      <div><span class="icon-chip mi">replay</span><b>Asks itself 5 times</b>
        <span>If the answers disagree, it's probably guessing.</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)
with st.expander("Learn more about the checks"):
    st.markdown(
        "- **AI judge.** Each test question has an answer key written from the law text. A separate AI judge grades "
        "every answer as correct, wrong, or made up (stating law that isn't there).\n"
        "- **Citation checker.** For every section an answer cites, it checks that the section exists and actually "
        "says what the answer claims.\n"
        "- **Confidence score (semantic entropy).** The Bridge answers the same question 5 times from the same "
        "sections and compares the answers by meaning. Run it yourself with **How sure is this?** under any answer; "
        "a low score shows the \"talk to a professional\" box.\n"
        "- **You.** Every answer has a **Flag this answer** button, so it can be checked against the law."
    )

# ---- 4. Results (numbers read from the newest full test run in results/) -----------
section("Test results", (f"Latest full run: {result['date']}"
                         + (", through the website itself, including company policies and the Consumer Resolution Bot."
                            if "app-pipeline" in result["file"] else ".")) if result else "")
if result:
    st.markdown(
        f"""
        <div class="trust-tiles" style="grid-template-columns: repeat(3, 1fr)">
          <div><b>{result['correct']} / {result['total']}</b><span>test questions right</span></div>
          <div><b>{result['made_up']}</b><span>answers graded as made-up law</span></div>
          <div><b>{result['declined']}</b><span>out-of-scope questions declined</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with st.expander("Earlier test runs"):
    st.markdown(
        "- **November 25, 2026** (37 questions, law answers only, after adding the policy library and the Food "
        "Premises regulation): 34 / 37 correct, 0 graded as made up, 5 / 5 out-of-scope questions declined.\n"
        "- **November 23, 2026** (all 27 Acts, warmer tone): 35 / 37 correct, 1 graded as made up, 5 / 5 "
        "out-of-scope questions declined. The one graded as made up was about a landlord's son moving in: search "
        "missed the section on compensation (Residential Tenancies Act, s. 48.1), and the answer said it couldn't "
        "find a compensation rule. We think the judge was too strict, but we report the grade as it was given. "
        "Before the tone change, the same test scored 34 / 37 with none graded made up.\n"
        "- **November 21, 2026** (the original three laws: renting, work and buying): 33 / 35 correct, 0 made up, "
        "6 / 6 out-of-scope questions declined.\n\n"
        "When The Bridge gets something wrong, it's usually because search missed a section, and it says it "
        "couldn't find the rule rather than guessing. Full results are in the project's "
        "[GitHub repository](https://github.com/helenaclark5123-hue/ontario-law-ai)."
    )

# ---- 5. Information, not advice -------------------------------------------------------
section("Information, not advice")
st.markdown("The Bridge tells you what the law says and what options people typically have.  \n"
            "It never tells you what you should do. For that, talk to a lawyer or legal clinic.")
with st.expander("Learn more"):
    st.markdown(
        "The right choice depends on details only a lawyer or legal clinic can look at properly, and in Ontario, "
        "giving legal advice is the job of licensed lawyers and paralegals. So instead of \"you should file a "
        "complaint\", The Bridge says \"the law says...\" and \"people in this situation can...\". For serious "
        "situations (criminal charges, immigration, a court date that's already set, family and custody matters, or "
        "when it isn't sure), it shows a box pointing to a professional and free help. If someone may be in "
        "danger, it says to call 911 first.\n\n"
        "**Why The Bridge exists.** Many people with a legal problem never get help: lawyers are expensive, people "
        "often don't know their rights, and the process can feel scary and lonely. The Bridge helps people in "
        "Ontario understand their rights in plain language, grounded in the real text of the law, so they show up "
        "ready. **You deserve justice. We help you get there.**"
    )

# ---- Your privacy ------------------------------------------------------------------------
st.markdown('<div id="privacy"></div>', unsafe_allow_html=True)
section("Your privacy", "What happens to what you type and the files you attach.")
st.markdown(
    "- **Without an account, nothing is saved.** Your messages and files are kept only in your open browser tab. "
    "Close the tab or start a new conversation and they're gone.\n"
    + (
        "- **If you sign in, your conversations are saved for you.** Signing in with Google is optional. When you're "
        "signed in, your messages, the answers and the files you attach are saved in a private database in Canada "
        "(Supabase), so you can reopen them and group them into projects. Only you can see them, and you can delete "
        "one conversation, a project or everything on the [My conversations](account) page. Google only tells The "
        "Bridge who you are; The Bridge never sees your password.\n"
    if accounts_available() else "")
    + "- **What's sent to an AI.** To answer you, your messages, your files and the matching law sections are sent "
    "to Claude, an AI made by Anthropic. Each file is read once, and only the notes on it are used after that. "
    "How Anthropic handles that data is set out in its "
    "[privacy policy](https://www.anthropic.com/legal/privacy).\n"
    "- **Cover private numbers first.** Before you attach a letter or photo, cover things The Bridge doesn't need, "
    "like your SIN, bank or card numbers, or health card number.\n"
    "- **Flagging an answer saves it.** If you press *Flag this answer*, your question, the answer and your comment "
    "are saved so the answer can be checked.\n"
    "- **The lawyer summary is yours.** *Make my summary* builds the PDF from this conversation for you to "
    "download. The Bridge doesn't keep a copy of the PDF."
)

# ---- 6. Free legal help -----------------------------------------------------------------
st.markdown('<div id="free-legal-help"></div>', unsafe_allow_html=True)
section("Free legal help", "Every link checked on the organization's own website (November and December 2026). "
        "In immediate danger, call 911.")
for tab, code in zip(st.tabs([SHORT[c] for c in PROVINCES]), PROVINCES):
    with tab:
        cards = "".join(
            f'<div><a href="{url}" target="_blank"><b>{html.escape(name)}</b></a><span>{html.escape(what)}</span>'
            + (f'<span class="phone">{phone}</span>' if phone else "") + "</div>"
            for name, what, url, phone in FREE_HELP_BY_PROVINCE[code]
        )
        st.markdown(f'<div class="help-grid">{cards}</div>', unsafe_allow_html=True)

# ---- 7. The detail, closed by default ----------------------------------------------------
section("The details")
counts = section_counts()
saved = {law["name"]: law for law in load_saved_laws()}
# Provinces whose laws are grouped like Ontario's (more than the four core topics), and their names as a list.
FULL = [code for code in PROVINCES if code != "ON" and any("group" in x for x in PROVINCE_LAWS if x["province"] == code)]
FULL_NAMES = ", ".join(PROVINCES[c] for c in FULL[:-1]) + " and " + PROVINCES[FULL[-1]]
with st.expander(f"Laws covered in the other provinces and territories ({len(PROVINCE_LAWS)} Acts and {len(PROVINCE_REGULATIONS)} regulations)"):
    st.markdown(f"{FULL_NAMES} cover most of the same areas as "
                "Ontario where the province has a matching law. The other provinces and territories cover the four topics "
                "people ask about most: renting, work, buying things and human rights. The Bridge asks which province "
                "you live in at the start of each conversation and only uses that province's laws.")

    def law_line(item):
        law = saved.get(item["name"], {})
        regs = [r for r in PROVINCE_REGULATIONS if r["parent"] == item["name"]]
        line = (f"- [{item['name']}]({law['url']})" if law else f"- {item['name']}") + \
               f" ({item['topic'].lower()}): {counts.get(item['name'], 0)} sections"
        if regs:
            line += ". Regulations: " + "; ".join(f"{r['name']} ({r['title']}, {counts.get(r['name'], 0)} sections)"
                                                 for r in regs)
        return line

    for code in [c for c in PROVINCES if c != "ON"]:
        items = [x for x in PROVINCE_LAWS if x["province"] == code]
        st.markdown(f"**{PROVINCES[code]}** ({len(items)} Acts)")
        if code in FULL:
            for group in GROUPS:
                lines = [law_line(x) for x in items if x.get("group") == group]
                if lines:
                    st.markdown(f"*{group}*\n" + "\n".join(lines))
        else:
            for item in items:
                st.markdown(law_line(item))

with st.expander(f"Ontario laws covered ({len(LAWS)} Acts and {len(REGULATIONS)} regulations)"):
    for group, names in GROUPS.items():
        st.markdown(f"**{group}**")
        for name in names:
            law = saved.get(name, {})
            regs = [r for r in REGULATIONS if r["parent"] == name]
            line = (f"- [{name}]({law['url']})" if law else f"- {name}") + \
                   f": {counts.get(name, 0)} sections, collected {nice_date(law['scraped_timestamp']) if law else '?'}"
            if regs:
                line += ". Regulations: " + "; ".join(
                    f"{r['name']} ({r['title']}, {counts.get(r['name'], 0)} sections)" for r in regs)
            st.markdown(line)
    others = [r for r in REGULATIONS if r["parent"] not in LAWS]
    if others:
        st.markdown("**Other regulations**")
        for r in others:
            st.markdown(f"- {r['name']} ({r['title']}, under the {r['parent']}): "
                        f"{counts.get(r['name'], 0)} sections")
    st.caption("Each Act comes with the main regulations made under it (the detailed rules, amounts and "
               "definitions). Other regulations, the yearly rent increase guideline amount, and court decisions are "
               "not included. The speed limits regulation includes its rules but not its lists of highway stretches. "
               "Divorce itself is a federal law (the Divorce Act) and isn't included; separation, support, property "
               "and parenting under Ontario law are.")

with st.expander(f"Federal rules and company policies ({len(load_policies())} sources)"):
    st.markdown(
        "For a lost bag, a cancelled flight, a phone contract, a delivery order or a store return, The Bridge also "
        "checks official rules and company policies, each downloaded from the official page and dated. Answers say "
        "which kind of rule they're quoting: a **federal regulation** or **regulator rules** that companies must "
        "follow, or a **company policy**, which is the company's own description of its process and can change."
    )
    library = load_policies()
    for group in ["Air travel", "Phone and internet", "Food and delivery", "Stores and returns"]:
        st.markdown(f"**{group}**")
        for pol in [x for x in library if x["group"] == group]:
            st.markdown(f"- [{pol['name']}]({pol['url']}) ({pol['kind'].lower()}, checked {pol['checked']}): "
                        f"{pol['about']}")
    st.caption("Not included: " + "; ".join(f"{name} ({why})" for name, why in NOT_INCLUDED.items()) + ". "
               "Restaurant questions are answered from Ontario law, including the Food Premises regulation "
               "(O. Reg. 493/17), since restaurants don't publish policies the way airlines and stores do.")

with st.expander("Limitations"):
    st.markdown(
        f"""
- **Legal information, not legal advice.** It explains what the law says; it can't tell you what to do in your case.
- **Translations are unofficial.** If you write in another language, the answer is translated, but the law text and citations are in English.
- **Every province, Yukon and the N.W.T.** {number_word(len(LAWS)).capitalize()} Ontario Acts and {len(REGULATIONS)} regulations; {FULL_NAMES}: most of the same areas, {sum(x['province'] in FULL for x in PROVINCE_LAWS)} Acts in all; everywhere else, only renting, work, buying things and human rights. Some Ontario laws have no match in the data for every province (for example B.C. has no dog owners' law and Alberta no general health care consent law). For Quebec, only the Civil Code's articles on consent to care, the family, condominiums and leases are used, and only the Code of Civil Procedure's articles on small claims, and the French version of Quebec laws prevails if it differs from the English. Nunavut, city bylaws and court decisions aren't covered yet; for those, The Bridge only uses the federal rules and company policies.
- **Unofficial copy.** The law text comes from the A2AJ Canadian Legal Data project and is only as current as their last update.
- **Your files are read by an AI.** If you attach a letter, notice or photo, it's sent to Claude (Anthropic's AI) to be read. It's kept only while your browser tab is open, unless you're signed in (see Your privacy). Cover up things like your SIN or bank numbers first. The Bridge doesn't check whether a document is genuine, and court decisions you upload aren't verified.
- **Company policies change.** The library copies are dated; always check the company's official page before you rely on one.
- **Search can miss a section**, especially when a problem is described in everyday words. Check the original text, and when it matters, ask a lawyer, paralegal or community legal clinic.
"""
    )

# Photo credits (required by the photos' Creative Commons licences)
with st.expander("Photo credits"):
    credits = json.loads((Path(__file__).parent.parent / "static" / "photo_credits.json").read_text())
    for file in [CHAT_PHOTO]:  # the chat page banner
        c = credits.get(file)
        if c:
            st.caption(f"**{c['title'].rsplit('.', 1)[0]}** by {c['artist'] or 'unknown'}, "
                       f"[{c['license']}]({c['license_url'] or c['page']}), via [Wikimedia Commons]({c['page']}). Resized.")

# ---- Keeping it current (date for everyone; the update button only for the admin) --
st.caption(f"Law text last updated: {collected}.")
if is_admin():
    status = read_status()
    with st.container(border=True):
        info, action = st.columns([3, 1.2], vertical_alignment="center")
        with info:
            checked = nice_time(status["last_checked"]) if "last_checked" in status else "never"
            st.markdown(f"**Admin. Last checked for updates:** {checked}")
        with action:
            if st.button("Check for updates", icon=":material/refresh:", use_container_width=True):
                with st.spinner("Downloading the latest laws and comparing every section..."):
                    st.session_state["update_report"] = update()
                st.cache_data.clear()
                st.rerun()
        report = st.session_state.get("update_report")
        if report:
            n = len(report["changed"]) + len(report["added"]) + len(report["removed"])
            if n == 0:
                st.success("No changes: the laws are up to date.")
            else:
                st.warning(f"Updated: {len(report['changed'])} changed, {len(report['added'])} added, "
                           f"{len(report['removed'])} removed.")
                for item in [f"Changed: {c['where']}" for c in report["changed"]] + \
                            [f"Added: {a}" for a in report["added"]] + [f"Removed: {r}" for r in report["removed"]]:
                    st.write(f"• {item}")

footer()
