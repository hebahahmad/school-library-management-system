# School Library Management System

A portfolio project for managing classroom book circulation and analyzing borrowing patterns. Built with Python, Streamlit, SQLite, pandas and Plotly. All demo data is fictional.

## Features
- Password-protected staff login, administrator and teacher roles
- Add, edit, search and archive students and catalog books
- Track multiple copies, checkouts, returns, due dates and overdue loans
- Search and export filtered student, catalog and circulation reports
- Review parent reminder drafts without sending any messages
- Dashboard with availability, overdue counts, borrowing categories and monthly trends
- Educational pandas notebook and automated Pytest checks in GitHub Actions

## Quick start

Requires Python 3.11 and a terminal. Clone this repository, then run:

```bash
git clone https://github.com/hebahahmad/school-library-management-system.git
cd school-library-management-system
python -m venv .venv
```

Activate the environment with `.venv\Scripts\activate` (Windows PowerShell: `.venv\Scripts\Activate.ps1`) or `source .venv/bin/activate` (macOS/Linux).

```bash
python -m pip install -r requirements.txt
python manage.py init
python manage.py create-admin
python manage.py seed-demo
streamlit run app.py
```

Open http://localhost:8501 and sign in with the administrator account you created interactively. There are no default passwords. Only seed fictional data into an empty database. Administrators can create additional staff accounts from the app. Both staff roles can manage circulation and the catalog; only administrators can create accounts.

## How it works

| Module | Purpose |
|---|---|
| app.py | Authenticated Streamlit interface |
| database.py | SQLite schema, transactions and circulation rules |
| auth.py | Salted PBKDF2 password hashing, login and account permissions |
| analytics.py | pandas reports, CSV formula protection, reminder drafts |
| demo.py | Fictional sample data |
| manage.py | Local setup commands |
| notebooks/library_analysis.ipynb | Data analysis exercises |
| tests/ | Database, authentication, analytics and UI tests |

Data relationships: students (1) to loans (many), books (1) to loans (many). Availability is calculated from unreturned loans, not a manually updated counter. A loan becomes overdue only when its due date is earlier than today. Archiving preserves the loan history.

## Testing

```bash
python -m pytest -v
```

[GitHub Actions](https://github.com/hebahahmad/school-library-management-system/actions) runs syntax checks and tests on pushes and pull requests. Tests use temporary isolated databases and generated test passwords.

## Analysis notebook

Install Jupyter locally if desired: `python -m pip install jupyter`, then `jupyter notebook notebooks/library_analysis.ipynb`. The notebook builds a temporary fictional database, explores DataFrames, filters overdue loans, groups counts by category and charts trends. Exercises are left for the learner.

## Deployment (private demo)

A Dockerfile is provided for a single-instance, persistent SQLite deployment. Build and initialize:

```bash
docker build -t school-library .
docker volume create library-data
docker run --rm -v library-data:/app/data school-library python manage.py init
docker run --rm -it -v library-data:/app/data school-library python manage.py create-admin
docker run --rm -v library-data:/app/data school-library python manage.py seed-demo
docker run --rm -p 127.0.0.1:8501:8501 -v library-data:/app/data school-library
```

For remote use, choose a private host with HTTPS, restricted network access and a persistent volume. Back up SQLite consistently using the SQLite backup API while protecting the backup. Configure LIBRARY_DB_PATH to a protected writable path. Do not expose an unprotected port. Streamlit Community Cloud may use ephemeral local storage; this example is intended for local or persistent private hosting, not a public live student database.

## Security and privacy

- No real student records, parent contacts, database files, password hashes or credentials belong in Git.
- Salted PBKDF2-HMAC-SHA256 with 600,000 iterations, constant-time comparison, login throttling for existing accounts, administrator-only account creation and server-side session state.
- Parameterized SQLite statements, foreign keys and immediate write transactions protect record consistency and prevent checkout races.
- CSV formula-like text is escaped before export. CSVs remain confidential if populated with private data.
- Parent reminders are generated locally as text drafts only.
- This is a learning project, not a certified production school system. It still needs operational security review, institutional approval, secure backups, TLS, authentication lifecycle (password resets/MFA), stronger network-wide throttling and audit logging before any use with real students.

## Official documentation

- [Python sqlite3](https://docs.python.org/3/library/sqlite3.html)
- [Python hashlib](https://docs.python.org/3/library/hashlib.html)
- [Streamlit](https://docs.streamlit.io/)
- [pandas](https://pandas.pydata.org/docs/)
- [Plotly](https://plotly.com/python/)
- [pytest](https://docs.pytest.org/)
- [GitHub Actions](https://docs.github.com/en/actions)
- [OWASP Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
