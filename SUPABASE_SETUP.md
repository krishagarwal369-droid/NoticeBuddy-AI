# Supabase PostgreSQL setup for NoticeBuddy AI

This project can run with local SQLite or a hosted Supabase PostgreSQL database. The app automatically creates the required tables after a valid PostgreSQL connection is configured.

## 1. Create a Supabase project

1. Open https://supabase.com/dashboard.
2. Create a project in your Supabase account.
3. Set and securely save the database password.

## 2. Copy the PostgreSQL connection URI

1. Open the project and choose **Connect**.
2. Select the **Session pooler** connection option.
3. Copy the PostgreSQL URI exactly as provided.
4. Replace the password placeholder with the database password you saved.
5. Add `sslmode=require` if the URI does not already include an SSL parameter.

Use the actual pooler host, port, and username shown in your project. Do not try to construct the pooler host manually. The Session pooler is suitable when a deployment needs IPv4 connectivity.

Example shape only (not a working credential):

```text
postgresql://postgres.<PROJECT_REF>:<DB_PASSWORD>@<SESSION_POOLER_HOST>:5432/postgres?sslmode=require
```

If the database password contains URL-reserved characters such as `@`, `#`, `?`, `/` or spaces, percent-encode them before placing the password inside the URI.

## 3. Add the URI to Streamlit Secrets

1. Open https://share.streamlit.io/ and find the NoticeBuddy AI app.
2. Open the app menu and choose **Settings**, or click **Manage app** in the running app and open **Settings**.
3. Open the **Secrets** section.
4. Add this TOML entry with your full URI:

```toml
DATABASE_URL = "postgresql://postgres.<PROJECT_REF>:<DB_PASSWORD>@<SESSION_POOLER_HOST>:5432/postgres?sslmode=require"
```

5. Save the settings. Streamlit will restart/redeploy the app with the new secret.

Do not put the real URI in GitHub, source code, README files, screenshots, or chat messages.

## 4. Verify the connection

After the app restarts:

- The left sidebar should display `Storage: Supabase PostgreSQL`.
- Open **Student Login** and create a test student profile.
- Sign out and sign in again with that test account.
- Add a test notice, a reminder, and an Action Center task. They should reappear after logging out and back in.

On first successful connection, NoticeBuddy automatically creates these tables:

- `students`
- `notices`
- `manual_deadlines`
- `action_tasks`
- `notice_chats`
- `chat_workspaces`

## Troubleshooting

- **Still says SQLite (local):** Streamlit did not receive the `DATABASE_URL` secret. Reopen Settings → Secrets and save it again.
- **Authentication failed:** Check the database password. Reset it in Supabase if you no longer know it, then update Streamlit Secrets.
- **Connection timeout / host resolution:** Copy the Session pooler URI from the project's Connect panel again. Do not reuse a sample host or assume the direct database endpoint works from every network.
- **SSL error:** Ensure `sslmode=require` is present in the connection URI.

For Supabase connection methods, see https://supabase.com/docs/guides/database/connecting-to-postgres.
For Streamlit Cloud secrets, see https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management.
