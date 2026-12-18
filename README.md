# Career Guidance and Information Portal

A Flask and SQLite career-development workspace for undergraduate students. Students can keep a profile, complete an interest and skill assessment, explore rule-based career recommendations, try short career activities, maintain a private skills wallet, practice aptitude questions, browse illustrative scholarship listings, track application dates and read career guides. A separate local admin area manages reference content and displays basic portal statistics.

Scholarship listings and entries marked as samples are demonstration data. Dates and eligibility are not official and must be checked with the provider. Career Trial Room activities are exploratory and do not determine suitability.

## Technology

- Python 3.10+
- Flask
- SQLite (built into Python)
- HTML5, CSS3 and vanilla JavaScript
- Font Awesome icons and Google Fonts via CDN

## Project structure

```text
career-guidance-portal/
├── app.py                 # Flask routes, SQLite schema, seed data and matching
├── portal.sqlite3         # Created automatically on first run; ignored by Git
├── requirements.txt
├── private_uploads/       # Created automatically; private student certificate files
├── static/
│   ├── app.js
│   ├── style.css
│   └── feature.css         # Responsive additions and feature-specific styles
├── templates/              # Jinja page templates
└── tests/
    └── test_portal.py
```

## Install and run

Open this project folder in VS Code. In PowerShell, from the project directory:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

If PowerShell blocks activation, run the environment's interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open <http://127.0.0.1:5000>. The SQLite database and demo content are initialized automatically. If `PORTAL_SECRET_KEY` is not set, a random session key is generated at startup (sessions will need to sign in again after a restart). Set `PORTAL_SECRET_KEY` to a private persistent random value and `FLASK_DEBUG=0` before using the app beyond a local demonstration.

## Default local admin

- Username: `admin`
- Password: `admin12345`
- Admin sign-in: <http://127.0.0.1:5000/admin/login>

The default admin password is for local demonstration only. Change it before deployment. Student passwords are stored as salted password hashes. Do not expose the Flask development server or demo credentials to the public internet.

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Notes

- External fonts, icons and resource links need an internet connection. Core forms, database operations and navigation run locally.
- Uploaded certificates accept PDF, PNG and JPG files up to 8 MB. Files are stored outside the public static directory and served only after the owning student signs in.
- Opportunity lists are ranked using assessment interest and skill overlap. Scholarship sample records can only be screened by education level because no validated income thresholds are provided.
- SQLite is appropriate for local demonstration and small single-instance use. A production deployment should add CSRF protection, production-grade secret management, rate limiting, backup policy and a production WSGI server.
