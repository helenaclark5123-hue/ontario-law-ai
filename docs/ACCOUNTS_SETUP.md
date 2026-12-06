# Switching on accounts (Google sign-in and saved conversations)

Until these steps are done, the live site works exactly as before: there is
no "Sign in with Google" button, and nothing is saved. You do these steps
yourself, because they create accounts and keys. Never paste the keys into a
chat or a file in this project; they go only into Streamlit's Secrets box.

## 1. The database (Supabase, free)

1. Go to supabase.com and create a free account and a new project.
   - **Region: Canada (Central)**, so saved conversations stay in Canada.
   - Choose a strong database password and keep it in your password manager.
2. In the project, open **SQL Editor > New query**, paste everything from
   `supabase/schema.sql`, and press **Run**. This creates the two tables and a
   private file bucket called `uploads`.
3. Open **Project Settings > API** (or **API Keys**) and note:
   - the **Project URL** (looks like `https://abcd1234.supabase.co`)
   - the **service_role** key (secret). This one can read everything, so it
     only ever goes into Streamlit Secrets.

## 2. Google sign-in (Google Cloud, free)

1. Go to console.cloud.google.com and create a project (for example "The Bridge").
2. **APIs & Services > OAuth consent screen**: choose **External**, give the
   app name "The Bridge" and a support email, and add the scopes `openid`,
   `email` and `profile`. Publish the app when you're ready for the public
   (while it's in "Testing", only test users you add can sign in).
3. **APIs & Services > Credentials > Create credentials > OAuth client ID**:
   - Application type: **Web application**
   - Authorised redirect URIs:
     - `https://ontario-law-ai-hairmdjbph7rmavchjbpbd.streamlit.app/oauth2callback`
     - `http://localhost:8501/oauth2callback` (to try it on your computer)
4. Note the **Client ID** and **Client secret**.

## 3. Add the settings to Streamlit Cloud

On share.streamlit.io, open the app's **Settings > Secrets** and add these
lines under the ones already there (fill in your own values):

```toml
SUPABASE_URL = "https://abcd1234.supabase.co"
SUPABASE_SERVICE_KEY = "the service_role key"

[auth]
redirect_uri = "https://ontario-law-ai-hairmdjbph7rmavchjbpbd.streamlit.app/oauth2callback"
cookie_secret = "a long random string (for example from a password generator, 40+ characters)"

[auth.google]
client_id = "the Google client ID"
client_secret = "the Google client secret"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

Save. The app restarts, and **Sign in** appears in the top bar.

## Trying it on your computer without Google

Run the app with `BRIDGE_DEV_LOGIN=1` (the "law-app-test-signin" entry in
`.claude/launch.json` does this). A "Sign in with Google" button then signs in
to a local test account, and conversations are saved in `logs/accounts/`,
which is never uploaded to GitHub. This only works when Google sign-in isn't
set up, so it can never switch on on the live site.

## How the data is protected

- Google tells The Bridge who you are; The Bridge never sees a password.
- Only the server holds the Supabase service key. Every read, save and delete
  is filtered by the signed-in person's Google ID.
- Row-level security is on with no policies, so Supabase's public key can't
  read the tables.
- Attached files are kept in a private bucket, in a folder per person and
  conversation. Links to them are signed and expire after an hour.
- People can delete one conversation, a project, or everything from the
  **My conversations** page.
