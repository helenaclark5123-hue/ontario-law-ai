"""Accounts: optional Google sign-in, saved conversations, projects and files.

Signing in is optional. Guests chat exactly as before; signed-in people get
their conversations saved, can group them into projects, and can reopen the
files they attached.

Sign-in uses Streamlit's built-in login (st.login) with Google, so The Bridge
never sees or stores a password. Saved data lives in Supabase (a Postgres
database plus file storage). The app talks to Supabase with its secret
service key, which never leaves the server, and every query is filtered by
the signed-in person's Google ID, so people only ever see their own data.
The tables have row-level security turned on with no policies, so the public
key can't read anything (see supabase/schema.sql).

Settings (Streamlit secrets, never in the code):
    [auth] ...                      Google sign-in (see docs/ACCOUNTS_SETUP.md)
    SUPABASE_URL = "https://xxxx.supabase.co"
    SUPABASE_SERVICE_KEY = "..."

On my computer, without those settings, set BRIDGE_DEV_LOGIN=1 to get a
"test account" button and a local store in logs/accounts/ (never uploaded).
"""

import base64
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

import requests
import streamlit as st

BUCKET = "uploads"
LOCAL_DIR = Path(__file__).parent / "logs" / "accounts"
TIMEOUT = 20


def _secret(name):
    try:
        return st.secrets.get(name)
    except Exception:  # no secrets file on my computer
        return None


def google_ready():
    """True when Google sign-in is set up in the secrets."""
    try:
        return "auth" in st.secrets
    except Exception:
        return False


def dev_login():
    """The local test account, only on my computer without Google set up."""
    return not google_ready() and os.environ.get("BRIDGE_DEV_LOGIN") == "1"


def available():
    return google_ready() or dev_login()


def signed_in():
    if dev_login():
        return bool(st.session_state.get("dev_user"))
    try:
        return bool(st.user.is_logged_in)
    except Exception:
        return False


def current_user():
    """{"id", "name", "email"} for the signed-in person, or None."""
    if not signed_in():
        return None
    if dev_login():
        return st.session_state["dev_user"]
    return {"id": "google:" + str(st.user.get("sub")), "name": st.user.get("name") or "",
            "email": st.user.get("email") or ""}


def sign_in():
    if dev_login():
        st.session_state["dev_user"] = {"id": "dev:test", "name": "Test account", "email": "test@example.test"}
        st.rerun()
    st.login("google")


def sign_out():
    if dev_login():
        st.session_state.pop("dev_user", None)
        st.rerun()
    st.logout()


def now():
    return datetime.now(timezone.utc).isoformat()


def plain(value):
    """A JSON-safe copy (tuples become lists, anything odd becomes text)."""
    return json.loads(json.dumps(value, default=str))


def safe_name(name):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name)[:80] or "file"


# ---- Supabase ------------------------------------------------------------------
class SupabaseStore:
    def __init__(self, url, key):
        self.url = url.rstrip("/")
        self.headers = {"apikey": key, "Authorization": f"Bearer {key}"}

    def _rest(self, method, table, params=None, body=None, prefer="return=representation"):
        r = requests.request(method, f"{self.url}/rest/v1/{table}", params=params, json=body, timeout=TIMEOUT,
                             headers={**self.headers, "Content-Type": "application/json", "Prefer": prefer})
        r.raise_for_status()
        return r.json() if r.content else []

    def projects(self, user):
        return self._rest("GET", "projects", {"user_id": f"eq.{user}", "order": "created_at.asc"})

    def add_project(self, user, name):
        return self._rest("POST", "projects", body={"user_id": user, "name": name})[0]

    def rename_project(self, user, project_id, name):
        self._rest("PATCH", "projects", {"id": f"eq.{project_id}", "user_id": f"eq.{user}"}, {"name": name})

    def delete_project(self, user, project_id):
        # Its conversations stay, outside any project (the database sets project_id to null).
        self._rest("DELETE", "projects", {"id": f"eq.{project_id}", "user_id": f"eq.{user}"})

    def conversations(self, user):
        return self._rest("GET", "conversations", {"user_id": f"eq.{user}", "order": "updated_at.desc",
                                                   "select": "id,title,project_id,province,updated_at"})

    def conversation(self, user, conversation_id):
        rows = self._rest("GET", "conversations", {"id": f"eq.{conversation_id}", "user_id": f"eq.{user}"})
        return rows[0] if rows else None

    def save_conversation(self, user, record):
        self._rest("POST", "conversations", {"on_conflict": "id"}, {**record, "user_id": user, "updated_at": now()},
                   prefer="resolution=merge-duplicates,return=minimal")

    def move_conversation(self, user, conversation_id, project_id):
        self._rest("PATCH", "conversations", {"id": f"eq.{conversation_id}", "user_id": f"eq.{user}"},
                   {"project_id": project_id})

    def delete_conversation(self, user, conversation_id):
        self._delete_files(f"{safe_name(user)}/{conversation_id}/")
        self._rest("DELETE", "conversations", {"id": f"eq.{conversation_id}", "user_id": f"eq.{user}"})

    def delete_everything(self, user):
        self._delete_files(f"{safe_name(user)}/")
        self._rest("DELETE", "conversations", {"user_id": f"eq.{user}"})
        self._rest("DELETE", "projects", {"user_id": f"eq.{user}"})

    def save_file(self, user, conversation_id, name, data, media_type):
        path = f"{safe_name(user)}/{conversation_id}/{uuid.uuid4().hex[:8]}-{safe_name(name)}"
        r = requests.post(f"{self.url}/storage/v1/object/{BUCKET}/{path}", data=data, timeout=60,
                          headers={**self.headers, "Content-Type": media_type, "x-upsert": "true"})
        r.raise_for_status()
        return path

    def file_link(self, user, path):
        if not path.startswith(f"{safe_name(user)}/"):
            return None
        r = requests.post(f"{self.url}/storage/v1/object/sign/{BUCKET}/{path}", json={"expiresIn": 3600},
                          headers=self.headers, timeout=TIMEOUT)
        r.raise_for_status()
        return f"{self.url}/storage/v1{r.json()['signedURL']}"

    def _delete_files(self, prefix):
        r = requests.post(f"{self.url}/storage/v1/object/list/{BUCKET}", headers=self.headers, timeout=TIMEOUT,
                          json={"prefix": prefix, "limit": 1000})
        r.raise_for_status()
        paths = []
        for item in r.json():
            if item.get("id"):  # a file
                paths.append(prefix + item["name"])
                continue
            # A folder (one per conversation): list the files inside it.
            folder = prefix + item["name"] + "/"
            inner = requests.post(f"{self.url}/storage/v1/object/list/{BUCKET}", headers=self.headers,
                                  timeout=TIMEOUT, json={"prefix": folder, "limit": 1000})
            inner.raise_for_status()
            paths += [folder + f["name"] for f in inner.json() if f.get("id")]
        if paths:
            requests.delete(f"{self.url}/storage/v1/object/{BUCKET}", headers=self.headers, timeout=TIMEOUT,
                            json={"prefixes": paths}).raise_for_status()


# ---- The local test store (my computer only) -------------------------------------
class LocalStore:
    def _file(self, user):
        return LOCAL_DIR / f"{safe_name(user)}.json"

    def _load(self, user):
        f = self._file(user)
        return json.loads(f.read_text()) if f.exists() else {"projects": [], "conversations": []}

    def _save(self, user, data):
        LOCAL_DIR.mkdir(parents=True, exist_ok=True)
        self._file(user).write_text(json.dumps(data, indent=1))

    def projects(self, user):
        return self._load(user)["projects"]

    def add_project(self, user, name):
        data = self._load(user)
        project = {"id": str(uuid.uuid4()), "name": name, "created_at": now()}
        data["projects"].append(project)
        self._save(user, data)
        return project

    def rename_project(self, user, project_id, name):
        data = self._load(user)
        for p in data["projects"]:
            if p["id"] == project_id:
                p["name"] = name
        self._save(user, data)

    def delete_project(self, user, project_id):
        data = self._load(user)
        data["projects"] = [p for p in data["projects"] if p["id"] != project_id]
        for c in data["conversations"]:
            if c.get("project_id") == project_id:
                c["project_id"] = None
        self._save(user, data)

    def conversations(self, user):
        rows = self._load(user)["conversations"]
        return sorted(({k: c.get(k) for k in ("id", "title", "project_id", "province", "updated_at")} for c in rows),
                      key=lambda c: c["updated_at"], reverse=True)

    def conversation(self, user, conversation_id):
        return next((c for c in self._load(user)["conversations"] if c["id"] == conversation_id), None)

    def save_conversation(self, user, record):
        data = self._load(user)
        data["conversations"] = [c for c in data["conversations"] if c["id"] != record["id"]]
        data["conversations"].append({**record, "updated_at": now()})
        self._save(user, data)

    def move_conversation(self, user, conversation_id, project_id):
        data = self._load(user)
        for c in data["conversations"]:
            if c["id"] == conversation_id:
                c["project_id"] = project_id
        self._save(user, data)

    def delete_conversation(self, user, conversation_id):
        data = self._load(user)
        data["conversations"] = [c for c in data["conversations"] if c["id"] != conversation_id]
        self._save(user, data)

    def delete_everything(self, user):
        self._file(user).unlink(missing_ok=True)

    def save_file(self, user, conversation_id, name, data, media_type):
        folder = LOCAL_DIR / "files" / safe_name(user) / conversation_id
        folder.mkdir(parents=True, exist_ok=True)
        (folder / safe_name(name)).write_bytes(data)
        return f"{user}/{conversation_id}/{safe_name(name)}"

    def file_link(self, user, path):
        return None  # files are kept, but there's no web link on my computer


def store():
    url, key = _secret("SUPABASE_URL"), _secret("SUPABASE_SERVICE_KEY")
    if url and key:
        return SupabaseStore(url, key)
    return LocalStore() if dev_login() else None


def can_save():
    return signed_in() and store() is not None


# ---- Turning a conversation into a saved record and back ---------------------------
CONVERSATION_KEYS = ("conversation_id", "project_id")


def block_bytes(block):
    """The file as it was read (photos may have been made smaller), and its type."""
    source = block["source"]
    if source["type"] == "base64":
        return base64.standard_b64decode(source["data"]), source["media_type"]
    return source["data"].encode(), source["media_type"]


def title_for(messages):
    first = next((m["content"] for m in messages if m["role"] == "user"), "New conversation")
    first = " ".join(first.split())
    return first if len(first) <= 70 else first[:67].rstrip() + "..."


def save_current(files=()):
    """Save the conversation on screen (and any newly attached files) for the
    signed-in person. files is a list of (name, Claude content block) to keep.
    Returns True if it was saved."""
    if not can_save():
        return False
    user, s = current_user()["id"], store()
    state = st.session_state
    messages = state.get("messages", [])
    if not messages:
        return False
    conversation_id = state.setdefault("conversation_id", str(uuid.uuid4()))
    if files:
        kept = []
        for name, block in files:
            data, media_type = block_bytes(block)
            kept.append({"name": name, "path": s.save_file(user, conversation_id, name, data, media_type)})
        for m in reversed(messages):
            if m["role"] == "user":
                m["stored_files"] = m.get("stored_files", []) + kept
                break
    s.save_conversation(user, {
        "id": conversation_id, "title": title_for(messages), "project_id": state.get("project_id"),
        "province": state.get("province"), "karen": bool(state.get("karen")), "messages": plain(messages),
    })
    return True


def open_conversation(conversation_id):
    """Load a saved conversation into the chat."""
    record = store().conversation(current_user()["id"], conversation_id)
    if not record:
        return False
    st.session_state["messages"] = record["messages"]
    st.session_state["province"] = record.get("province")
    st.session_state["karen"] = bool(record.get("karen"))
    st.session_state["conversation_id"] = record["id"]
    st.session_state["project_id"] = record.get("project_id")
    for key in ("checks", "cite_checks", "waiting", "lawyer_pdf", "flagged"):
        st.session_state.pop(key, None)
    return True
