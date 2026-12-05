# NoticeBuddy AI

An AI-powered student assistant that helps simplify college, scholarship, and government notices into clear summaries, important dates, eligibility details, required documents, and next steps.

## Project Demo
https://noticebuddy-ai-vfarf7vbc9r2mywkqfdt57.streamlit.app/

## Code Repository
https://github.com/krishagarwal369-droid/NoticeBuddy-AI

## Core Technologies
- Python and Streamlit for application logic and UI.
- Google GenAI API for AI-powered notice explanations and Q&A.
- EasyOCR for image text extraction.
- PyMuPDF for extracting selectable text from PDFs.
- SQLite for local development, with Supabase PostgreSQL support for hosted persistence.
- Psycopg 3 for PostgreSQL connections.
- GitHub for source control; Streamlit Community Cloud for demo deployment.

## Database

The app supports two storage modes through `database.py`:

- **Local development:** SQLite, saved to `noticebuddy.db` (or the path in `NOTICEBUDDY_DB_PATH`).
- **Hosted deployment:** Supabase PostgreSQL, enabled by setting `DATABASE_URL`.

The app creates its tables automatically on first run. Tables include `students`, `notices`, `manual_deadlines`, `action_tasks`, `notice_chats`, and `chat_workspaces`.

Student passwords are stored as salted PBKDF2-HMAC-SHA256 hashes, not plain text.

### Enable Supabase PostgreSQL on Streamlit Community Cloud

1. Create/open a Supabase project.
2. In the Supabase project, choose **Connect** and copy the **Session pooler** PostgreSQL connection URI. Use the actual host, port and username provided by Supabase; do not make up the pooler hostname. Enable SSL with `sslmode=require`.
3. Open the app in Streamlit Community Cloud, click **Manage app → Settings → Secrets**, and add the following TOML entry, replacing the placeholder with the full URI:
   ```toml
   DATABASE_URL = "postgresql://postgres.<PROJECT_REF>:<DB_PASSWORD>@<SESSION_POOLER_HOST>:5432/postgres?sslmode=require"
   ```
4. Save the Secrets settings. On restart, NoticeBuddy reads `DATABASE_URL` and automatically creates the database tables in Supabase.
5. Confirm the sidebar reports **Supabase PostgreSQL**.

For detailed setup and troubleshooting, see [SUPABASE_SETUP.md](SUPABASE_SETUP.md).

**Security:** Never send the database password in chat or commit it to GitHub. Keep it only in Streamlit Secrets. If the password contains reserved URL characters, URL-encode it before inserting it into the connection URI.

## Demo student account

- Email: `student@noticebuddy.ai`
- Password: `NBStudent@2026`

This shared demo credential is for demonstrations only. Replace or disable it before public production use.

## AI Model / Tool Documentation
- Google GenAI API: https://ai.google.dev/gemini-api/docs
- Streamlit: https://docs.streamlit.io
- EasyOCR: https://github.com/JaidedAI/EasyOCR
- PyMuPDF: https://pymupdf.readthedocs.io/
- Supabase PostgreSQL: https://supabase.com/docs/guides/database/connecting-to-postgres

## Research and Data Sources
- User-provided college, scholarship, and government notices.
- Official documentation for Google GenAI API, Streamlit, EasyOCR, PyMuPDF, SQLite, and Supabase.
- No external research dataset is claimed.

## Contact
- Team email: krishagarwal369@gmail.com
- Phone: 7060414455
- Phone: +91 79063 87966

## Team GitHub Profiles
- https://github.com/kartik45cloud
- https://github.com/krishagarwal369-droid
- https://github.com/Kanishk095

## Note
Please verify information against the original official notice before acting on it.
