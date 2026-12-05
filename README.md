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
- SQLite for student accounts, notices, saved items, reminders, task lists and notice chats.
- GitHub for source control; Streamlit Community Cloud for demo deployment.

## Database

The app creates its SQLite database automatically on first run.

- Database module: `database.py`
- Default local database file: `noticebuddy.db`
- Optional database file path: set the `NOTICEBUDDY_DB_PATH` environment variable.
- Tables: `students`, `notices`, `manual_deadlines`, `action_tasks`, `notice_chats`, and `chat_workspaces`.
- Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes, not as plain text.

### Important deployment note

SQLite is suitable for local development and a server with a persistent disk. Streamlit Community Cloud's local filesystem is not a reliable permanent database location and may be reset when an app is restarted or redeployed. For reliable hosted persistence, configure an external database such as Supabase/PostgreSQL and connect the app to it before claiming production-grade cloud storage. Do not commit the database file or secrets to GitHub.

## Demo student account

- Email: `student@noticebuddy.ai`
- Password: `NBStudent@2026`

This shared demo credential is for demonstrations only. It should be replaced or disabled before public production use.

## AI Model / Tool Documentation
- Google GenAI API: https://ai.google.dev/gemini-api/docs
- Streamlit: https://docs.streamlit.io
- EasyOCR: https://github.com/JaidedAI/EasyOCR
- PyMuPDF: https://pymupdf.readthedocs.io/

## Research and Data Sources
- User-provided college, scholarship, and government notices.
- Official documentation for Google GenAI API, Streamlit, EasyOCR, PyMuPDF, and SQLite.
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
