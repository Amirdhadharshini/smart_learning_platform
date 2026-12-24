from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_connection, create_tables, seed_data

app = Flask(__name__)
app.secret_key = "change-this-secret-key-before-deployment"

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "learner_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

def current_learner():
    conn = get_connection()
    learner = conn.execute(
        "SELECT id, name, email, target_role FROM learners WHERE id = ?",
        (session["learner_id"],)
    ).fetchone()
    conn.close()
    return learner

def get_required_skills(role):
    conn = get_connection()
    rows = conn.execute(
        "SELECT skill_name FROM role_skills WHERE role_name = ? ORDER BY skill_name",
        (role,)
    ).fetchall()
    conn.close()
    return [row["skill_name"] for row in rows]

def get_learner_skills(learner_id):
    conn = get_connection()
    rows = conn.execute("""
        SELECT s.skill_name
        FROM learner_skills ls
        JOIN skills s ON s.id = ls.skill_id
        WHERE ls.learner_id = ?
        ORDER BY s.skill_name
    """, (learner_id,)).fetchall()
    conn.close()
    return [row["skill_name"] for row in rows]

@app.route("/")
def home():
    if "learner_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 6:
            flash("Enter all details. Password must contain at least 6 characters.", "danger")
            return render_template("register.html")
        conn = get_connection()
        try:
            conn.execute(
                "INSERT INTO learners (name, email, password) VALUES (?, ?, ?)",
                (name, email, generate_password_hash(password))
            )
            conn.commit()
            flash("Account created. Please log in.", "success")
            return redirect(url_for("login"))
        except Exception:
            flash("That email may already be registered. Try logging in.", "danger")
        finally:
            conn.close()
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        conn = get_connection()
        learner = conn.execute(
            "SELECT * FROM learners WHERE email = ?", (email,)
        ).fetchone()
        conn.close()
        if learner and check_password_hash(learner["password"], password):
            session.clear()
            session["learner_id"] = learner["id"]
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.", "info")
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    learner = current_learner()
    known = get_learner_skills(learner["id"])
    required = get_required_skills(learner["target_role"]) if learner["target_role"] else []
    missing = [skill for skill in required if skill not in known]
    conn = get_connection()
    stats = conn.execute("""
        SELECT COUNT(*) AS total,
               SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed
        FROM progress WHERE learner_id = ?
    """, (learner["id"],)).fetchone()
    conn.close()
    total = stats["total"] or 0
    completed = stats["completed"] or 0
    percent = round(completed / total * 100) if total else 0
    return render_template("dashboard.html", learner=learner, known=known,
                           required=required, missing=missing,
                           total=total, completed=completed, percent=percent)

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    learner = current_learner()
    conn = get_connection()
    roles = conn.execute("SELECT role_name FROM roles ORDER BY role_name").fetchall()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        role = request.form.get("target_role", "")
        valid_roles = [r["role_name"] for r in roles]
        if not name or role not in valid_roles:
            flash("Please enter your name and select a valid career role.", "danger")
        else:
            conn.execute("UPDATE learners SET name = ?, target_role = ? WHERE id = ?",
                         (name, role, learner["id"]))
            conn.commit()
            flash("Profile updated.", "success")
            conn.close()
            return redirect(url_for("dashboard"))
    conn.close()
    return render_template("profile.html", learner=learner, roles=roles)

@app.route("/skills", methods=["GET", "POST"])
@login_required
def skills():
    learner = current_learner()
    conn = get_connection()
    all_skills = conn.execute("SELECT skill_name FROM skills ORDER BY skill_name").fetchall()
    if request.method == "POST":
        selected = request.form.getlist("skills")
        conn.execute("DELETE FROM learner_skills WHERE learner_id = ?", (learner["id"],))
        for skill in selected:
            row = conn.execute("SELECT id FROM skills WHERE skill_name = ?", (skill,)).fetchone()
            if row:
                conn.execute("INSERT INTO learner_skills (learner_id, skill_id) VALUES (?, ?)",
                             (learner["id"], row["id"]))
        conn.commit()
        conn.close()
        flash("Your skills have been saved.", "success")
        return redirect(url_for("dashboard"))
    known = get_learner_skills(learner["id"])
    conn.close()
    return render_template("skills.html", all_skills=all_skills, known=known)

@app.route("/recommendations")
@login_required
def recommendations():
    learner = current_learner()
    known = get_learner_skills(learner["id"])
    required = get_required_skills(learner["target_role"]) if learner["target_role"] else []
    missing = [skill for skill in required if skill not in known]
    conn = get_connection()
    courses = []
    for skill in missing:
        rows = conn.execute(
            "SELECT * FROM courses WHERE skill_name = ? ORDER BY course_name", (skill,)
        ).fetchall()
        courses.extend(rows)
    progress_rows = conn.execute(
        "SELECT course_id, status, score FROM progress WHERE learner_id = ?",
        (learner["id"],)
    ).fetchall()
    progress_map = {row["course_id"]: row for row in progress_rows}
    conn.close()
    return render_template("recommendations.html", courses=courses,
                           progress_map=progress_map, missing=missing, learner=learner)

@app.route("/course/<int:course_id>/update", methods=["POST"])
@login_required
def update_course(course_id):
    status = request.form.get("status")
    try:
        score = int(request.form.get("score", "0"))
    except ValueError:
        score = -1
    if status not in ["Not Started", "In Progress", "Completed"] or not 0 <= score <= 100:
        flash("Choose a valid status and score from 0 to 100.", "danger")
        return redirect(url_for("recommendations"))
    learner = current_learner()
    conn = get_connection()
    exists = conn.execute("SELECT id FROM courses WHERE id = ?", (course_id,)).fetchone()
    if exists:
        conn.execute("""
            INSERT INTO progress (learner_id, course_id, status, score)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(learner_id, course_id)
            DO UPDATE SET status = excluded.status, score = excluded.score
        """, (learner["id"], course_id, status, score))
        conn.commit()
        flash("Course progress saved.", "success")
    conn.close()
    return redirect(url_for("recommendations"))

@app.route("/report")
@login_required
def report():
    learner = current_learner()
    known = get_learner_skills(learner["id"])
    required = get_required_skills(learner["target_role"]) if learner["target_role"] else []
    missing = [skill for skill in required if skill not in known]
    conn = get_connection()
    progress = conn.execute("""
        SELECT c.course_name, c.skill_name, p.status, p.score
        FROM progress p JOIN courses c ON c.id = p.course_id
        WHERE p.learner_id = ? ORDER BY c.course_name
    """, (learner["id"],)).fetchall()
    conn.close()
    acquired = len([s for s in required if s in known])
    skill_percent = round(acquired / len(required) * 100) if required else 0
    return render_template("report.html", learner=learner, known=known,
                           required=required, missing=missing,
                           progress=progress, skill_percent=skill_percent)

if __name__ == "__main__":
    create_tables()
    seed_data()
    app.run(host="0.0.0.0", port=5000, debug=False)
