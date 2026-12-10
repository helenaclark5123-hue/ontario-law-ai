"""Community stories: people share their experiences anonymously, and others
can read them by area of law.

Anonymous by design:
  - No name, account, email or IP address is stored with a story, even for
    people who are signed in.
  - Before a story is published, the AI checks it: it takes out anything that
    could identify someone (names of people and businesses, addresses, phone
    numbers, emails, account or file numbers) and turns away posts that are
    spam, abusive or not about a real experience.
  - Only the month and year are shown, never the exact date.
  - Three reports hide a story until it's looked at.

Stories are kept in Supabase (the community_posts table in supabase/schema.sql)
when it's set up, otherwise in logs/community.json on this computer. On
Streamlit Cloud that local file is wiped whenever the app restarts, so the
community needs Supabase to keep stories for good.
"""

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

import anthropic
import requests

from accounts import _secret, now
from answer import MODEL

LOCAL_FILE = Path(__file__).parent / "logs" / "community.json"
TIMEOUT = 20
HIDE_AFTER_REPORTS = 3
MAX_TITLE, MAX_STORY = 90, 2500

AREAS = ["Housing", "Work", "Money and buying things", "Family", "Health", "Benefits", "Human rights",
         "School", "Driving and court", "Travel and phone plans", "Everyday rules", "Something else"]
OUTCOMES = ["Still going", "Resolved in my favour", "Partly resolved", "Settled", "Resolved, not in my favour",
            "I let it go", "Prefer not to say"]

CHECK_PROMPT = """You check stories before they are published, anonymously, on The Bridge's community page, where people in Canada share their experiences with a legal problem (a landlord, a job, a refund, a ticket, a benefit, a family matter) so others can learn from them.

Decide whether to publish, and remove anything that could identify anyone.

Turn it away ("reject") only if it is: spam or advertising; hateful, harassing or sexually explicit; a threat; asking others to break the law; or clearly not about a real experience with a legal or consumer problem. A short, angry or badly written story is fine. A question instead of a story is fine to publish.

If you publish, make the smallest edits needed to make it anonymous, and otherwise keep the person's own words exactly:
- Replace names of people with their role in brackets, like [my landlord], [my manager], [my ex].
  Replace the whole phrase so no word is doubled: "my landlord John Smith" becomes "[my landlord]", not "my [my landlord]".
- Replace names of businesses, buildings and organizations with a general description in brackets, like [a large grocery chain], [a food delivery app], [my property management company]. Government bodies and tribunals (like the Landlord and Tenant Board or Service Canada) can stay.
- Replace street addresses, unit numbers, phone numbers, emails, websites, and account, file, case, licence or policy numbers with [removed].
- Keep cities and provinces, dates, amounts and what happened.

Reply with only JSON: {"decision": "publish" or "reject", "reason": one short, kind sentence for the person if rejected (otherwise ""), "title": the title after edits, "story": the story after edits}"""


class PostProblem(Exception):
    """Something the person needs to fix or know about, in plain words."""


def check_post(title, story):
    """Ask the AI to make the story anonymous (or turn it away). Returns (title, story)."""
    response = anthropic.Anthropic().messages.create(
        model=MODEL, max_tokens=3000, output_config={"effort": "low"}, system=CHECK_PROMPT,
        messages=[{"role": "user", "content": f"<title>{title}</title>\n<story>\n{story}\n</story>"}],
    )
    text = "".join(b.text for b in response.content if b.type == "text")
    match = re.search(r"\{.*\}", text, re.S)
    try:
        result = json.loads(match.group(0)) if match else {}
    except json.JSONDecodeError:
        result = {}
    if result.get("decision") == "reject":
        raise PostProblem(result.get("reason") or "This story can't be shared here.")
    if result.get("decision") != "publish" or not str(result.get("story", "")).strip():
        raise PostProblem("Your story couldn't be checked just now. Please try again in a minute.")
    return str(result.get("title") or title).strip()[:MAX_TITLE], str(result["story"]).strip()[:MAX_STORY + 200]


# ---- Storage -----------------------------------------------------------------------
class SupabasePosts:
    def __init__(self, url, key):
        self.url = url.rstrip("/") + "/rest/v1/community_posts"
        self.headers = {"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    def _call(self, method, params=None, body=None, prefer="return=representation"):
        r = requests.request(method, self.url, params=params, json=body, timeout=TIMEOUT,
                             headers={**self.headers, "Prefer": prefer})
        r.raise_for_status()
        return r.json() if r.content else []

    def list(self):
        return self._call("GET", {"hidden": "eq.false", "order": "created_at.desc", "limit": "500",
                                  "select": "id,created_at,area,province,title,story,outcome,helpful"})

    def add(self, post):
        self._call("POST", body=post, prefer="return=minimal")

    def bump(self, post_id, column):
        row = self._call("GET", {"id": f"eq.{post_id}", "select": f"{column}"})
        if row:
            count = (row[0].get(column) or 0) + 1
            body = {column: count}
            if column == "reports" and count >= HIDE_AFTER_REPORTS:
                body["hidden"] = True
            self._call("PATCH", {"id": f"eq.{post_id}"}, body, prefer="return=minimal")


class LocalPosts:
    def _load(self):
        return json.loads(LOCAL_FILE.read_text()) if LOCAL_FILE.exists() else []

    def _save(self, posts):
        LOCAL_FILE.parent.mkdir(parents=True, exist_ok=True)
        LOCAL_FILE.write_text(json.dumps(posts, indent=1))

    def list(self):
        return sorted((p for p in self._load() if not p.get("hidden")), key=lambda p: p["created_at"], reverse=True)

    def add(self, post):
        self._save(self._load() + [{**post, "helpful": 0, "reports": 0, "hidden": False}])

    def bump(self, post_id, column):
        posts = self._load()
        for p in posts:
            if p["id"] == post_id:
                p[column] = p.get(column, 0) + 1
                if column == "reports" and p[column] >= HIDE_AFTER_REPORTS:
                    p["hidden"] = True
        self._save(posts)


def store():
    url, key = _secret("SUPABASE_URL"), _secret("SUPABASE_SERVICE_KEY")
    return SupabasePosts(url, key) if url and key else LocalPosts()


def lasting():
    """True when stories are kept for good (Supabase), not in a local file."""
    return isinstance(store(), SupabasePosts)


def share(area, province, title, story, outcome):
    """Check a story and publish it. Raises PostProblem with a message for the person."""
    title, story = " ".join(title.split())[:MAX_TITLE], story.strip()
    if area not in AREAS or outcome not in OUTCOMES:
        raise PostProblem("Please choose an area of law and how it turned out.")
    if len(title) < 5 or len(story) < 40:
        raise PostProblem("Please add a short title and a few sentences about what happened.")
    title, story = check_post(title, story)
    store().add({"id": str(uuid.uuid4()), "created_at": now(), "area": area, "province": province,
                 "title": title, "story": story, "outcome": outcome})


def month_year(stamp):
    try:
        return datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).astimezone(timezone.utc).strftime("%B %Y")
    except ValueError:
        return ""
