import json
import os
import random
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from functools import wraps
from pathlib import Path

from flask import Flask, abort, flash, redirect, render_template, request, send_from_directory, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename


BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "portal.sqlite3"
UPLOAD_DIR = BASE_DIR / "private_uploads"
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}
app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("PORTAL_SECRET_KEY") or secrets.token_hex(32),
    MAX_CONTENT_LENGTH=8 * 1024 * 1024,
)

CAREERS = [
    {"title": "Software Developer", "field": "Technology", "description": "Design, build, test and maintain software used by people and organizations.", "skills": "Python, JavaScript, problem solving, Git", "tools": "VS Code, Git, Flask, PostgreSQL", "responsibilities": "Build features, review code, debug issues and collaborate with a product team.", "growth": "Junior Developer → Software Engineer → Senior Engineer → Technical Lead"},
    {"title": "Data Analyst", "field": "Data", "description": "Turn data into useful findings that help teams make better decisions.", "skills": "SQL, spreadsheets, statistics, communication", "tools": "Excel, SQL, Python, Tableau", "responsibilities": "Clean datasets, investigate questions, build reports and explain trends.", "growth": "Analyst → Senior Analyst → Analytics Lead → Data Manager"},
    {"title": "Web Developer", "field": "Technology", "description": "Create accessible, responsive websites and web applications.", "skills": "HTML, CSS, JavaScript, accessibility", "tools": "Git, browser devtools, Flask, Figma", "responsibilities": "Implement interfaces, connect APIs, test across devices and improve performance.", "growth": "Frontend Developer → Full-stack Developer → Engineering Lead"},
    {"title": "UI/UX Designer", "field": "Design", "description": "Research user needs and shape clear, inclusive digital experiences.", "skills": "Visual design, user research, prototyping, communication", "tools": "Figma, FigJam, design systems", "responsibilities": "Interview users, map workflows, prototype ideas and test usability.", "growth": "Product Designer → Senior Designer → Design Lead"},
    {"title": "Cybersecurity Analyst", "field": "Security", "description": "Help organizations reduce security risk and respond to suspicious activity.", "skills": "Networking, Linux, analysis, clear documentation", "tools": "Wireshark, SIEM platforms, Python", "responsibilities": "Monitor alerts, investigate events, document findings and improve controls.", "growth": "Security Analyst → Incident Responder → Security Engineer → Security Lead"},
    {"title": "Digital Marketer", "field": "Business", "description": "Reach audiences online through useful content, campaigns and measurement.", "skills": "Writing, analytics, experimentation, audience research", "tools": "Analytics platforms, content tools, advertising dashboards", "responsibilities": "Plan campaigns, publish content, review performance and optimize results.", "growth": "Marketing Coordinator → Specialist → Growth Manager → Marketing Lead"},
]

OPPORTUNITIES = [
    {"title": "Python Foundations", "category": "Online course", "description": "A guided introduction to Python, functions and practical problem solving.", "skills": "Python, logic", "eligibility": "Open to undergraduate learners", "url": "https://www.edx.org/learn/python", "tags": "technology,programming,data,python", "demo": 0},
    {"title": "Frontend Practice Sprint", "category": "Skill program", "description": "Build responsive interfaces through short weekly portfolio exercises.", "skills": "HTML, CSS, JavaScript", "eligibility": "Beginner to intermediate; personal computer recommended", "url": "https://developer.mozilla.org/en-US/learn", "tags": "technology,web,design,frontend", "demo": 0},
    {"title": "Campus Data Intern (Demo)", "category": "Internship", "description": "Sample analytics internship listing for practicing opportunity discovery.", "skills": "Spreadsheets, SQL basics, communication", "eligibility": "Undergraduate students; sample listing only", "url": "#", "tags": "data,analytics,business", "demo": 1},
    {"title": "Open Source Contributor Path", "category": "Career option", "description": "Learn collaborative software development by contributing to public projects.", "skills": "Git, one programming language, teamwork", "eligibility": "Open to all experience levels", "url": "https://opensource.guide/how-to-contribute/", "tags": "technology,programming,software", "demo": 0},
    {"title": "Product Design Portfolio Lab (Demo)", "category": "Skill program", "description": "A sample guided project for practicing research and interface design.", "skills": "Figma, user research, prototyping", "eligibility": "Students interested in product design; sample listing only", "url": "#", "tags": "design,creative,ui,ux", "demo": 1},
    {"title": "Student Career Readiness Workshop", "category": "Placement", "description": "Practice resumes, interviews and workplace communication in a short workshop.", "skills": "Communication, reflection, interview practice", "eligibility": "Undergraduate students", "url": "https://www.linkedin.com/learning/", "tags": "career,communication,placement,business", "demo": 0},
    {"title": "Intro to Network Security", "category": "Online course", "description": "Explore networking fundamentals and security principles in a structured course.", "skills": "Networking, Linux fundamentals", "eligibility": "Open to learners; check provider for current availability", "url": "https://www.coursera.org/learn/intro-cyber-security", "tags": "security,technology,cybersecurity", "demo": 0},
]

SCHOLARSHIPS = [
    {"name": "Future Skills Student Award (Sample)", "description": "Demonstration listing for students building a portfolio in technology or design.", "eligibility": "Undergraduate student with a portfolio or project", "level": "Undergraduate", "income": "Not specified", "amount": "Sample award: $1,000", "deadline": "2027-06-30", "url": "#", "demo": 1},
    {"name": "Community Learner Grant (Sample)", "description": "Example need-aware grant record. Verify all details with an official provider.", "eligibility": "Full-time undergraduate; financial need may be considered", "level": "Undergraduate", "income": "Provider review required", "amount": "Varies; sample listing", "deadline": "2027-08-15", "url": "#", "demo": 1},
    {"name": "Open Learning Course Bursary", "description": "A sample course-support opportunity; terms and dates are illustrative only.", "eligibility": "Students enrolled in an eligible online course", "level": "Any undergraduate year", "income": "No stated threshold", "amount": "Course fee support", "deadline": "2027-04-15", "url": "#", "demo": 1},
]

QUESTIONS = [
    ("Quantitative", "Easy", "A notebook costs $12 after a 20% discount. What was its original price?", "15", "14.40", "10", "18", "12", "Divide the sale price by 0.8: 12 ÷ 0.8 = 15."),
    ("Quantitative", "Easy", "What is 15% of 240?", "36", "24", "30", "40", "42", "10% of 240 is 24 and 5% is 12, so the total is 36."),
    ("Quantitative", "Medium", "A car travels 150 km in 2.5 hours. What is its average speed?", "60 km/h", "55 km/h", "62.5 km/h", "75 km/h", "65 km/h", "Average speed is distance divided by time: 150 ÷ 2.5 = 60 km/h."),
    ("Logical", "Easy", "Which number comes next: 3, 6, 12, 24, ...?", "48", "36", "30", "42", "54", "Each number is doubled, so the next number is 48."),
    ("Logical", "Medium", "All Nors are Pels. No Pels are Tivs. Which statement must be true?", "No Nors are Tivs", "All Tivs are Nors", "Some Nors are Tivs", "No Pels are Nors", "All Nors are Tivs", "Since every Nor is a Pel and no Pel is a Tiv, no Nor can be a Tiv."),
    ("Verbal", "Easy", "Choose the closest meaning to 'concise'.", "Brief and clear", "Uncertain", "Highly detailed", "Difficult to understand", "Unnecessarily long", "Concise means using few words while remaining clear."),
    ("Verbal", "Medium", "Choose the grammatically correct sentence.", "Each student has a study plan.", "Each students have a study plan.", "Each student have a study plan.", "Each student are having a study plan.", "Each students has a study plan.", "The singular subject 'each student' takes the singular verb 'has'."),
    ("Technical", "Easy", "Which HTML element is most appropriate for the main heading of a page?", "<h1>", "<head>", "<title>", "<header>", "<main>", "The h1 element represents the primary heading in the page content."),
    ("Technical", "Medium", "What does a primary key do in a relational database?", "Uniquely identifies a row", "Encrypts a table", "Sorts every query", "Creates a backup", "Validates an email address", "A primary key uniquely identifies each row in its table."),
    ("Technical", "Medium", "In Python, what does len([4, 7, 9]) return?", "3", "2", "4", "20", "9", "The list contains three items, so len returns 3."),
    ("Quantitative", "Hard", "A value increases by 20% and then decreases by 20%. What is the overall change?", "4% decrease", "No change", "4% increase", "8% decrease", "20% decrease", "Starting from 100, the value becomes 120 and then 96, which is a 4% decrease."),
    ("Logical", "Hard", "If every Zed is a Wex and some Wexes are Vims, what must be true?", "Every Zed is a Wex", "Every Zed is a Vim", "Some Zeds are Vims", "No Wex is a Zed", "Some Zeds are Wexes", "The first statement directly guarantees that every Zed is a Wex; the other conclusions are not guaranteed."),
    ("Verbal", "Hard", "Choose the best completion: 'Although the proposal was concise, it was not ___; every key risk was addressed.'", "superficial", "brief", "clear", "complete", "verbose", "The contrast indicates that concise did not mean superficial; the key risks were still addressed."),
    ("Technical", "Hard", "Which approach best prevents a database query from treating user input as SQL syntax?", "Use parameterized queries", "Concatenate strings carefully", "Hide database errors", "Encode the page as HTML", "Escape quotes manually", "Parameterized queries keep input values separate from executable SQL."),
]


@contextmanager
def connect_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db():
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    with connect_db() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL, college TEXT NOT NULL DEFAULT '', department TEXT NOT NULL DEFAULT '',
                year TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS assessments (
                student_id INTEGER PRIMARY KEY REFERENCES students(id) ON DELETE CASCADE,
                interests TEXT NOT NULL DEFAULT '', technical_skills TEXT NOT NULL DEFAULT '', soft_skills TEXT NOT NULL DEFAULT '',
                fields TEXT NOT NULL DEFAULT '', education TEXT NOT NULL DEFAULT '', goals TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS careers (
                id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL UNIQUE, field TEXT NOT NULL, description TEXT NOT NULL,
                skills TEXT NOT NULL, tools TEXT NOT NULL, responsibilities TEXT NOT NULL, growth TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS opportunities (
                id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL,
                skills TEXT NOT NULL, eligibility TEXT NOT NULL, url TEXT NOT NULL, tags TEXT NOT NULL DEFAULT '', demo INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS scholarships (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, description TEXT NOT NULL, eligibility TEXT NOT NULL,
                level TEXT NOT NULL, income TEXT NOT NULL, amount TEXT NOT NULL, deadline TEXT NOT NULL, url TEXT NOT NULL, demo INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS wallet_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                kind TEXT NOT NULL, title TEXT NOT NULL, details TEXT NOT NULL DEFAULT '', file_name TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS aptitude_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT NOT NULL, difficulty TEXT NOT NULL, prompt TEXT NOT NULL,
                answer TEXT NOT NULL, option_a TEXT NOT NULL, option_b TEXT NOT NULL, option_c TEXT NOT NULL, option_d TEXT NOT NULL, explanation TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS test_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                category TEXT NOT NULL, difficulty TEXT NOT NULL, score INTEGER NOT NULL, total INTEGER NOT NULL,
                answers TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS saved_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                item_type TEXT NOT NULL, item_id INTEGER, title TEXT NOT NULL, deadline TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'Upcoming',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE(student_id, item_type, item_id, title)
            );
            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL
            );
        """)
        if db.execute("SELECT COUNT(*) FROM careers").fetchone()[0] == 0:
            db.executemany("INSERT INTO careers(title,field,description,skills,tools,responsibilities,growth) VALUES(:title,:field,:description,:skills,:tools,:responsibilities,:growth)", CAREERS)
        if db.execute("SELECT COUNT(*) FROM opportunities").fetchone()[0] == 0:
            db.executemany("INSERT INTO opportunities(title,category,description,skills,eligibility,url,tags,demo) VALUES(:title,:category,:description,:skills,:eligibility,:url,:tags,:demo)", OPPORTUNITIES)
        if db.execute("SELECT COUNT(*) FROM scholarships").fetchone()[0] == 0:
            db.executemany("INSERT INTO scholarships(name,description,eligibility,level,income,amount,deadline,url,demo) VALUES(:name,:description,:eligibility,:level,:income,:amount,:deadline,:url,:demo)", SCHOLARSHIPS)
        if db.execute("SELECT COUNT(*) FROM aptitude_questions").fetchone()[0] == 0:
            db.executemany("INSERT INTO aptitude_questions(category,difficulty,prompt,answer,option_a,option_b,option_c,option_d,explanation) VALUES(?,?,?,?,?,?,?,?,?)", QUESTIONS)
        else:
            for question in QUESTIONS:
                exists = db.execute("SELECT 1 FROM aptitude_questions WHERE prompt=?", (question[2],)).fetchone()
                if not exists:
                    db.execute("INSERT INTO aptitude_questions(category,difficulty,prompt,answer,option_a,option_b,option_c,option_d,explanation) VALUES(?,?,?,?,?,?,?,?,?)", question)
        if db.execute("SELECT COUNT(*) FROM admins").fetchone()[0] == 0:
            db.execute("INSERT INTO admins(username,password_hash) VALUES(?,?)", ("admin", generate_password_hash("admin12345")))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("student_id"):
            flash("Please sign in to continue.", "info")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped


def get_student():
    if not session.get("student_id"):
        return None
    with connect_db() as db:
        return db.execute("SELECT * FROM students WHERE id=?", (session["student_id"],)).fetchone()


def profile_percent(student):
    if not student:
        return 0
    fields = [student["name"], student["email"], student["college"], student["department"], student["year"]]
    return round(sum(bool(value) for value in fields) / len(fields) * 100)


def matched_careers(student_id):
    with connect_db() as db:
        assessment = db.execute("SELECT * FROM assessments WHERE student_id=?", (student_id,)).fetchone()
        careers = db.execute("SELECT * FROM careers").fetchall()
    if not assessment:
        return careers[:3]
    interests = (assessment["interests"] + "," + assessment["fields"] + "," + assessment["technical_skills"]).lower()
    scored = []
    for career in careers:
        terms = (career["title"] + "," + career["field"] + "," + career["skills"] + "," + career["tools"]).lower()
        score = sum(1 for token in set(interests.replace("/", ",").split(",")) if len(token.strip()) > 2 and token.strip() in terms)
        scored.append((score, career))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [career for _, career in scored[:4]]


def matched_opportunities(student_id):
    with connect_db() as db:
        assessment = db.execute("SELECT * FROM assessments WHERE student_id=?", (student_id,)).fetchone()
        opportunities = db.execute("SELECT * FROM opportunities").fetchall()
    if not assessment:
        return [{**{key: item[key] for key in item.keys()}, "match_score": 0} for item in opportunities]

    interests = [
        term.strip().lower()
        for field in ("interests", "fields", "goals")
        for term in assessment[field].replace(";", ",").replace("\n", ",").split(",")
        if len(term.strip()) > 2
    ]
    skills = [
        term.strip().lower()
        for field in ("technical_skills", "soft_skills")
        for term in assessment[field].replace(";", ",").replace("\n", ",").split(",")
        if len(term.strip()) > 2
    ]
    ranked = []
    for item in opportunities:
        searchable = " ".join(
            str(item[key]).lower()
            for key in ("title", "category", "description", "skills", "eligibility", "tags")
        )
        matched_terms = {term for term in interests + skills if term in searchable}
        score = sum(2 if term in skills else 1 for term in matched_terms)
        ranked.append((score, {**{key: item[key] for key in item.keys()}, "match_score": score}))
    ranked.sort(key=lambda pair: (-pair[0], pair[1]["title"].lower()))
    return [item for _, item in ranked]


@app.context_processor
def shared_context():
    student = get_student()
    alert_count = 0
    if student:
        today = date.today().isoformat()
        with connect_db() as db:
            alert_count = db.execute(
                "SELECT COUNT(*) FROM saved_items WHERE student_id=? AND status='Upcoming' AND deadline<>'' AND deadline<=?",
                (student["id"], (date.today() + timedelta(days=7)).isoformat()),
            ).fetchone()[0]
    return {
        "current_student": student,
        "profile_completion": profile_percent(student),
        "today": date.today().isoformat(),
        "deadline_alert_count": alert_count,
    }


@app.route("/")
def home():
    return redirect(url_for("dashboard" if session.get("student_id") else "login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name, email = request.form.get("name", "").strip(), request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        college, department, year = (request.form.get(key, "").strip() for key in ("college", "department", "year"))
        if not all((name, college, department, year)) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(password) < 8:
            flash("Enter your student details, a valid email address, and a password with at least 8 characters.", "error")
        else:
            try:
                with connect_db() as db:
                    cursor = db.execute("INSERT INTO students(name,email,password_hash,college,department,year) VALUES(?,?,?,?,?,?)", (name,email,generate_password_hash(password),college,department,year))
                    session.clear()
                    session["student_id"] = cursor.lastrowid
                flash("Your account is ready. Start by completing your assessment.", "success")
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                flash("An account with that email already exists.", "error")
    return render_template("auth.html", mode="register", title="Create your student account")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        with connect_db() as db:
            student = db.execute("SELECT * FROM students WHERE email=?", (email,)).fetchone()
        if student and check_password_hash(student["password_hash"], request.form.get("password", "")):
            session.clear()
            session["student_id"] = student["id"]
            return redirect(url_for("dashboard"))
        flash("Email or password wasn’t recognized.", "error")
    return render_template("auth.html", mode="login", title="Welcome back")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    student = get_student()
    with connect_db() as db:
        assessment = db.execute("SELECT * FROM assessments WHERE student_id=?", (student["id"],)).fetchone()
        scores = db.execute("SELECT * FROM test_results WHERE student_id=? ORDER BY created_at DESC LIMIT 5", (student["id"],)).fetchall()
        upcoming = db.execute("SELECT * FROM saved_items WHERE student_id=? AND status='Upcoming' AND (deadline='' OR deadline>=?) ORDER BY deadline LIMIT 4", (student["id"], date.today().isoformat())).fetchall()
        wallet_count = db.execute("SELECT COUNT(*) FROM wallet_items WHERE student_id=?", (student["id"],)).fetchone()[0]
        saved_count = db.execute("SELECT COUNT(*) FROM saved_items WHERE student_id=?", (student["id"],)).fetchone()[0]
    return render_template("dashboard.html", student=student, assessment=assessment, careers=matched_careers(student["id"]), scores=scores, upcoming=upcoming, wallet_count=wallet_count, saved_count=saved_count)


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    student = get_student()
    if request.method == "POST":
        values = [request.form.get(key, "").strip() for key in ("name", "college", "department", "year")]
        if not all(values):
            flash("Complete all required profile fields.", "error")
        else:
            with connect_db() as db:
                db.execute("UPDATE students SET name=?,college=?,department=?,year=? WHERE id=?", (*values, student["id"]))
            flash("Profile updated.", "success")
            return redirect(url_for("profile"))
    return render_template("profile.html", student=student)


@app.route("/assessment", methods=["GET", "POST"])
@login_required
def assessment():
    student = get_student()
    with connect_db() as db:
        existing = db.execute("SELECT * FROM assessments WHERE student_id=?", (student["id"],)).fetchone()
    if request.method == "POST":
        fields = [request.form.get(key, "").strip() for key in ("interests", "technical_skills", "soft_skills", "fields", "education", "goals")]
        if not fields[0] or not fields[3]:
            flash("Add at least one interest and one preferred career field.", "error")
        else:
            with connect_db() as db:
                db.execute("INSERT INTO assessments(student_id,interests,technical_skills,soft_skills,fields,education,goals,updated_at) VALUES(?,?,?,?,?,?,?,CURRENT_TIMESTAMP) ON CONFLICT(student_id) DO UPDATE SET interests=excluded.interests,technical_skills=excluded.technical_skills,soft_skills=excluded.soft_skills,fields=excluded.fields,education=excluded.education,goals=excluded.goals,updated_at=CURRENT_TIMESTAMP", (student["id"], *fields))
            flash("Assessment saved. Your recommendations have been refreshed.", "success")
            return redirect(url_for("recommendations"))
    return render_template("assessment.html", assessment=existing)


@app.route("/recommendations")
@login_required
def recommendations():
    query = request.args.get("q", "").strip().lower()
    category = request.args.get("category", "")
    records = matched_opportunities(session["student_id"])
    with connect_db() as db:
        assessment_ready = db.execute("SELECT 1 FROM assessments WHERE student_id=?", (session["student_id"],)).fetchone() is not None
        saved = {row["item_id"] for row in db.execute("SELECT item_id FROM saved_items WHERE student_id=? AND item_type='opportunity'", (session["student_id"],)).fetchall()}
    records = [row for row in records if (not category or row["category"] == category) and (not query or query in " ".join(str(row[key]) for key in ("title", "description", "skills", "tags")).lower())]
    categories = sorted({row["category"] for row in records})
    return render_template("recommendations.html", opportunities=records, categories=categories, selected_category=category, query=query, saved_ids=saved, careers=matched_careers(session["student_id"]), assessment_ready=assessment_ready)


@app.route("/save-item", methods=["POST"])
@login_required
def save_item():
    item_type = request.form.get("item_type", "")
    title = request.form.get("title", "").strip()
    deadline = request.form.get("deadline", "").strip()
    item_id = request.form.get("item_id", type=int)
    if item_type not in {"opportunity", "scholarship", "custom"} or not title:
        abort(400)
    if item_type == "custom" and item_id is not None:
        abort(400)
    if deadline:
        try:
            datetime.strptime(deadline, "%Y-%m-%d")
        except ValueError:
            flash("Choose a valid deadline date.", "error")
            return redirect(request.referrer or url_for("deadlines"))
    with connect_db() as db:
        if item_type == "opportunity":
            record = db.execute("SELECT title FROM opportunities WHERE id=?", (item_id,)).fetchone()
            if not record:
                abort(404)
            title, deadline = record["title"], ""
        elif item_type == "scholarship":
            record = db.execute("SELECT name,deadline FROM scholarships WHERE id=?", (item_id,)).fetchone()
            if not record:
                abort(404)
            title, deadline = record["name"], record["deadline"]
        duplicate = db.execute(
            "SELECT 1 FROM saved_items WHERE student_id=? AND item_type=? AND title=?",
            (session["student_id"], item_type, title),
        ).fetchone()
        if not duplicate:
            db.execute("INSERT INTO saved_items(student_id,item_type,item_id,title,deadline) VALUES(?,?,?,?,?)", (session["student_id"], item_type, item_id, title, deadline))
    if duplicate:
        flash("That item is already in your deadline tracker.", "info")
        return redirect(request.referrer or url_for("deadlines"))
    flash("Saved to your deadline tracker.", "success")
    return redirect(request.referrer or url_for("deadlines"))


@app.route("/trial-room", methods=["GET", "POST"])
@login_required
def trial_room():
    selected = request.args.get("career", CAREERS[0]["title"])
    career = next((role for role in CAREERS if role["title"] == selected), CAREERS[0])
    result = None
    if request.method == "POST":
        answer = request.form.get("answer", "")
        correct_answers = {
            "Data Analyst": "12",
            "UI/UX Designer": "ask",
            "Cybersecurity Analyst": "verify",
            "Digital Marketer": "journey",
        }
        expected = correct_answers.get(career["title"], "reproduce")
        correct = answer == expected
        result = "Your response shows a useful approach to this sample task." if correct else "That is one possible instinct; consider gathering evidence and context before choosing a next step."
        result += " The activity is only for exploration and cannot determine career suitability."
    return render_template("trial_room.html", careers=CAREERS, career=career, result=result)


@app.route("/wallet", methods=["GET", "POST"])
@login_required
def wallet():
    if request.method == "POST":
        kind = request.form.get("kind", "").strip()
        title = request.form.get("title", "").strip()
        details = request.form.get("details", "").strip()
        upload = request.files.get("document")
        stored_name = ""
        if kind not in {"Technical skill", "Soft skill", "Certificate", "Achievement", "Completed course"} or not title:
            flash("Choose a record type and add a title.", "error")
        else:
            if upload and upload.filename:
                extension = upload.filename.rsplit(".", 1)[-1].lower() if "." in upload.filename else ""
                if extension not in ALLOWED_EXTENSIONS:
                    flash("Upload a PDF, PNG or JPG file (maximum 8 MB).", "error")
                    return redirect(url_for("wallet"))
                stored_name = secure_filename(f"{session['student_id']}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}_{upload.filename}")
                upload.save(UPLOAD_DIR / stored_name)
            with connect_db() as db:
                db.execute("INSERT INTO wallet_items(student_id,kind,title,details,file_name) VALUES(?,?,?,?,?)", (session["student_id"], kind, title, details, stored_name))
            flash("Added to your private wallet.", "success")
            return redirect(url_for("wallet"))
    with connect_db() as db:
        items = db.execute("SELECT * FROM wallet_items WHERE student_id=? ORDER BY created_at DESC", (session["student_id"],)).fetchall()
    return render_template("wallet.html", items=items)


@app.route("/wallet/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_wallet_item(item_id):
    with connect_db() as db:
        item = db.execute("SELECT * FROM wallet_items WHERE id=? AND student_id=?", (item_id, session["student_id"])).fetchone()
        if item:
            if item["file_name"]:
                (UPLOAD_DIR / item["file_name"]).unlink(missing_ok=True)
            db.execute("DELETE FROM wallet_items WHERE id=? AND student_id=?", (item_id, session["student_id"]))
    flash("Wallet record removed.", "success")
    return redirect(url_for("wallet"))


@app.route("/wallet/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def edit_wallet_item(item_id):
    with connect_db() as db:
        item = db.execute("SELECT * FROM wallet_items WHERE id=? AND student_id=?", (item_id, session["student_id"])).fetchone()
    if not item:
        abort(404)
    if request.method == "POST":
        kind = request.form.get("kind", "").strip()
        title = request.form.get("title", "").strip()
        details = request.form.get("details", "").strip()
        upload = request.files.get("document")
        file_name = item["file_name"]
        if kind not in {"Technical skill", "Soft skill", "Certificate", "Achievement", "Completed course"} or not title:
            flash("Choose a record type and add a title.", "error")
        else:
            if upload and upload.filename:
                extension = upload.filename.rsplit(".", 1)[-1].lower() if "." in upload.filename else ""
                if extension not in ALLOWED_EXTENSIONS:
                    flash("Upload a PDF, PNG or JPG file (maximum 8 MB).", "error")
                    return redirect(url_for("edit_wallet_item", item_id=item_id))
                file_name = secure_filename(f"{session['student_id']}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}_{upload.filename}")
                upload.save(UPLOAD_DIR / file_name)
                if item["file_name"]:
                    (UPLOAD_DIR / item["file_name"]).unlink(missing_ok=True)
            with connect_db() as db:
                db.execute("UPDATE wallet_items SET kind=?,title=?,details=?,file_name=? WHERE id=? AND student_id=?", (kind, title, details, file_name, item_id, session["student_id"]))
            flash("Wallet record updated.", "success")
            return redirect(url_for("wallet"))
    return render_template("wallet_edit.html", item=item)


@app.route("/wallet/file/<int:item_id>")
@login_required
def wallet_file(item_id):
    with connect_db() as db:
        item = db.execute("SELECT file_name FROM wallet_items WHERE id=? AND student_id=?", (item_id, session["student_id"])).fetchone()
    if not item or not item["file_name"]:
        abort(404)
    return send_from_directory(UPLOAD_DIR, item["file_name"], as_attachment=False)


@app.route("/aptitude", methods=["GET", "POST"])
@login_required
def aptitude():
    result = None
    if request.method == "POST" and request.form.get("action") == "start":
        category = request.form.get("category", "Mixed")
        difficulty = request.form.get("difficulty", "Easy")
        if category not in {"Mixed", "Quantitative", "Logical", "Verbal", "Technical"} or difficulty not in {"Easy", "Medium", "Hard"}:
            abort(400)
        with connect_db() as db:
            if category == "Mixed":
                rows = db.execute("SELECT * FROM aptitude_questions WHERE difficulty=?", (difficulty,)).fetchall()
            else:
                rows = db.execute("SELECT * FROM aptitude_questions WHERE category=? AND difficulty=?", (category, difficulty)).fetchall()
        if not rows:
            flash("There are no questions for that practice area and difficulty yet.", "info")
            return redirect(url_for("aptitude"))
        questions = random.sample(list(rows), min(5, len(rows)))
        session["active_test"] = {"ids": [row["id"] for row in questions], "category": category, "difficulty": difficulty, "started": datetime.now(timezone.utc).isoformat()}
    elif request.method == "POST" and request.form.get("action") == "submit":
        active = session.pop("active_test", None)
        if not active:
            flash("Start a practice test first.", "error")
            return redirect(url_for("aptitude"))
        with connect_db() as db:
            questions = db.execute(f"SELECT * FROM aptitude_questions WHERE id IN ({','.join('?' for _ in active['ids'])})", active["ids"]).fetchall()
        questions = sorted(questions, key=lambda row: active["ids"].index(row["id"]))
        try:
            started_at = datetime.fromisoformat(active["started"])
        except (KeyError, TypeError, ValueError):
            abort(400)
        if started_at.tzinfo is None:
            started_at = started_at.replace(tzinfo=timezone.utc)
        timed_out = datetime.now(timezone.utc) - started_at > timedelta(minutes=10)
        if timed_out:
            flash("The ten-minute limit expired. Your test was submitted for review.", "info")
        answers, score = [], 0
        for question in questions:
            chosen = "" if timed_out else request.form.get(f"question_{question['id']}", "")
            if chosen not in {question["option_a"], question["option_b"], question["option_c"], question["option_d"]}:
                chosen = ""
            correct = chosen == question["answer"]
            score += int(correct)
            answers.append({"prompt": question["prompt"], "chosen": chosen or "No answer", "answer": question["answer"], "correct": correct, "explanation": question["explanation"]})
        with connect_db() as db:
            db.execute("INSERT INTO test_results(student_id,category,difficulty,score,total,answers) VALUES(?,?,?,?,?,?)", (session["student_id"], active["category"], active["difficulty"], score, len(questions), json.dumps(answers)))
        result = {"score": score, "total": len(questions), "answers": answers, "category": active["category"], "difficulty": active["difficulty"]}
    active = session.get("active_test")
    questions = []
    if active:
        with connect_db() as db:
            questions = db.execute(f"SELECT * FROM aptitude_questions WHERE id IN ({','.join('?' for _ in active['ids'])})", active["ids"]).fetchall()
        questions = sorted(questions, key=lambda row: active["ids"].index(row["id"]))
    with connect_db() as db:
        history = db.execute("SELECT * FROM test_results WHERE student_id=? ORDER BY created_at DESC LIMIT 8", (session["student_id"],)).fetchall()
    return render_template("aptitude.html", questions=questions, test_config=active, result=result, history=history)


@app.route("/scholarships")
@login_required
def scholarships():
    query = request.args.get("q", "").strip().lower()
    level = request.args.get("level", "")
    income = request.args.get("income", "").strip()
    with connect_db() as db:
        records = db.execute("SELECT * FROM scholarships ORDER BY deadline").fetchall()
        saved = {row["item_id"] for row in db.execute("SELECT item_id FROM saved_items WHERE student_id=? AND item_type='scholarship'", (session["student_id"],)).fetchall()}
    records = [row for row in records if (not level or row["level"] in {level, "Any undergraduate year"}) and (not query or query in " ".join(str(row[key]) for key in ("name", "description", "eligibility", "amount")).lower())]
    potential_ids = {row["id"] for row in records if not level or row["level"] in {level, "Any undergraduate year"}}
    return render_template("scholarships.html", scholarships=records, query=query, selected_level=level, income=income, potential_ids=potential_ids, saved_ids=saved)


@app.route("/deadlines", methods=["GET", "POST"])
@login_required
def deadlines():
    if request.method == "POST" and request.form.get("action") == "complete":
        with connect_db() as db:
            cursor = db.execute("UPDATE saved_items SET status='Completed' WHERE id=? AND student_id=? AND status='Upcoming'", (request.form.get("item_id", type=int), session["student_id"]))
        if not cursor.rowcount:
            abort(404)
        flash("Application marked complete.", "success")
        return redirect(url_for("deadlines"))
    if request.method == "POST":
        return save_item()
    with connect_db() as db:
        items = db.execute("SELECT * FROM saved_items WHERE student_id=? ORDER BY CASE status WHEN 'Completed' THEN 2 WHEN deadline<>'' AND deadline<? THEN 1 ELSE 0 END, deadline", (session["student_id"], date.today().isoformat())).fetchall()
    return render_template("deadlines.html", items=items)


@app.route("/deadlines/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_deadline(item_id):
    with connect_db() as db:
        cursor = db.execute("DELETE FROM saved_items WHERE id=? AND student_id=?", (item_id, session["student_id"]))
    if not cursor.rowcount:
        abort(404)
    flash("Reminder removed.", "success")
    return redirect(url_for("deadlines"))


@app.route("/guidance")
@login_required
def guidance():
    with connect_db() as db:
        careers = db.execute("SELECT * FROM careers ORDER BY field,title").fetchall()
    return render_template("guidance.html", careers=careers)


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        with connect_db() as db:
            admin = db.execute("SELECT * FROM admins WHERE username=?", (request.form.get("username", "").strip(),)).fetchone()
        if admin and check_password_hash(admin["password_hash"], request.form.get("password", "")):
            session.clear()
            session["admin_id"] = admin["id"]
            return redirect(url_for("admin_dashboard"))
        flash("Admin credentials were not recognized.", "error")
    return render_template("auth.html", mode="admin", title="Portal administration")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_id", None)
    return redirect(url_for("admin_login"))


@app.route("/admin", methods=["GET", "POST"])
@admin_required
def admin_dashboard():
    if request.method == "POST":
        entity = request.form.get("entity", "")
        required_fields = {
            "career": ("title", "field", "description", "skills", "tools", "responsibilities", "growth"),
            "opportunity": ("title", "category", "description", "skills", "eligibility", "url"),
            "scholarship": ("name", "description", "eligibility", "level", "income", "amount", "deadline", "url"),
            "question": ("category", "difficulty", "prompt", "answer", "option_a", "option_b", "option_c", "option_d", "explanation"),
        }
        if entity not in required_fields:
            abort(400)
        if any(not request.form.get(key, "").strip() for key in required_fields[entity]):
            flash("Complete all required content fields.", "error")
            return redirect(url_for("admin_dashboard"))
        if entity == "question" and request.form.get("answer", "").strip() not in {
            request.form.get(key, "").strip() for key in ("option_a", "option_b", "option_c", "option_d")
        }:
            flash("The correct answer must exactly match one of the four options.", "error")
            return redirect(url_for("admin_dashboard"))
        if entity == "scholarship":
            try:
                datetime.strptime(request.form.get("deadline", "").strip(), "%Y-%m-%d")
            except ValueError:
                flash("Enter a valid scholarship date.", "error")
                return redirect(url_for("admin_dashboard"))
        try:
            with connect_db() as db:
                if entity == "career":
                    db.execute("INSERT INTO careers(title,field,description,skills,tools,responsibilities,growth) VALUES(?,?,?,?,?,?,?)", tuple(request.form.get(key, "").strip() for key in ("title", "field", "description", "skills", "tools", "responsibilities", "growth")))
                elif entity == "opportunity":
                    db.execute("INSERT INTO opportunities(title,category,description,skills,eligibility,url,tags,demo) VALUES(?,?,?,?,?,?,?,1)", tuple(request.form.get(key, "").strip() for key in ("title", "category", "description", "skills", "eligibility", "url", "tags")))
                elif entity == "scholarship":
                    db.execute("INSERT INTO scholarships(name,description,eligibility,level,income,amount,deadline,url,demo) VALUES(?,?,?,?,?,?,?,?,1)", tuple(request.form.get(key, "").strip() for key in ("name", "description", "eligibility", "level", "income", "amount", "deadline", "url")))
                elif entity == "question":
                    db.execute("INSERT INTO aptitude_questions(category,difficulty,prompt,answer,option_a,option_b,option_c,option_d,explanation) VALUES(?,?,?,?,?,?,?,?,?)", tuple(request.form.get(key, "").strip() for key in ("category", "difficulty", "prompt", "answer", "option_a", "option_b", "option_c", "option_d", "explanation")))
                else:
                    abort(400)
            flash("Portal content added.", "success")
        except sqlite3.IntegrityError:
            flash("That record could not be added. Check for duplicate values and required fields.", "error")
        return redirect(url_for("admin_dashboard"))
    with connect_db() as db:
        students = db.execute("SELECT id,name,email,college,department,year,created_at FROM students ORDER BY created_at DESC").fetchall()
        careers = db.execute("SELECT * FROM careers ORDER BY title").fetchall()
        opportunities = db.execute("SELECT * FROM opportunities ORDER BY title").fetchall()
        scholarships = db.execute("SELECT * FROM scholarships ORDER BY name").fetchall()
        questions = db.execute("SELECT id,category,difficulty,prompt FROM aptitude_questions ORDER BY category,prompt").fetchall()
        stats = {"students": len(students), "careers": len(careers), "opportunities": len(opportunities), "scholarships": len(scholarships), "tests": db.execute("SELECT COUNT(*) FROM test_results").fetchone()[0]}
    return render_template("admin.html", students=students, careers=careers, opportunities=opportunities, scholarships=scholarships, questions=questions, stats=stats)


@app.route("/admin/edit/<entity>/<int:item_id>", methods=["GET", "POST"])
@admin_required
def admin_edit(entity, item_id):
    configurations = {
        "career": ("careers", [("title", "Title", "text"), ("field", "Field", "text"), ("description", "Description", "textarea"), ("skills", "Skills", "text"), ("tools", "Tools", "text"), ("responsibilities", "Responsibilities", "textarea"), ("growth", "Growth path", "textarea")]),
        "opportunity": ("opportunities", [("title", "Title", "text"), ("category", "Category", "text"), ("description", "Description", "textarea"), ("skills", "Skills", "text"), ("eligibility", "Eligibility", "text"), ("url", "Resource URL", "url"), ("tags", "Matching tags", "text")]),
        "scholarship": ("scholarships", [("name", "Name", "text"), ("description", "Description", "textarea"), ("eligibility", "Eligibility", "textarea"), ("level", "Education level", "text"), ("income", "Income criteria", "text"), ("amount", "Amount", "text"), ("deadline", "Last application date", "date"), ("url", "Application URL", "url")]),
        "question": ("aptitude_questions", [("category", "Category", "text"), ("difficulty", "Difficulty", "text"), ("prompt", "Question", "textarea"), ("answer", "Correct answer", "text"), ("option_a", "Option A", "text"), ("option_b", "Option B", "text"), ("option_c", "Option C", "text"), ("option_d", "Option D", "text"), ("explanation", "Explanation", "textarea")]),
    }
    if entity not in configurations:
        abort(404)
    table, field_specs = configurations[entity]
    with connect_db() as db:
        record = db.execute(f"SELECT * FROM {table} WHERE id=?", (item_id,)).fetchone()
    if not record:
        abort(404)
    if request.method == "POST":
        values = [request.form.get(name, "").strip() for name, _, _ in field_specs]
        if any(not value for (name, _, _), value in zip(field_specs, values) if not (entity == "opportunity" and name == "tags")):
            flash("Complete each required content field.", "error")
        elif entity == "question" and values[3] not in values[4:8]:
            flash("The correct answer must exactly match one of the four options.", "error")
        else:
            assignments = ",".join(f"{name}=?" for name, _, _ in field_specs)
            try:
                with connect_db() as db:
                    db.execute(f"UPDATE {table} SET {assignments} WHERE id=?", (*values, item_id))
                flash("Reference content updated.", "success")
                return redirect(url_for("admin_dashboard"))
            except sqlite3.IntegrityError:
                flash("That title is already in use.", "error")
    fields = [{"name": name, "label": label, "kind": kind, "value": request.form.get(name, record[name])} for name, label, kind in field_specs]
    record_title = next((record[key] for key in ("title", "name", "prompt") if key in record.keys()), "Record")
    return render_template("edit_record.html", entity=entity, fields=fields, record_title=record_title)


@app.route("/admin/delete/<entity>/<int:item_id>", methods=["POST"])
@admin_required
def admin_delete(entity, item_id):
    tables = {"career": "careers", "opportunity": "opportunities", "scholarship": "scholarships", "question": "aptitude_questions"}
    if entity not in tables:
        abort(404)
    with connect_db() as db:
        db.execute(f"DELETE FROM {tables[entity]} WHERE id=?", (item_id,))
    flash("Record deleted.", "success")
    return redirect(url_for("admin_dashboard"))


@app.errorhandler(413)
def upload_too_large(_error):
    flash("File is larger than the 8 MB upload limit.", "error")
    return redirect(url_for("wallet"))


with app.app_context():
    init_db()


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "1") == "1")
