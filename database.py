import sqlite3

DATABASE_NAME = "smartlearn.db"

def get_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

def create_tables():
    conn = get_connection()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS learners (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        target_role TEXT
    );

    CREATE TABLE IF NOT EXISTS skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        skill_name TEXT UNIQUE NOT NULL
    );

    CREATE TABLE IF NOT EXISTS roles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role_name TEXT UNIQUE NOT NULL
    );

    CREATE TABLE IF NOT EXISTS role_skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role_name TEXT NOT NULL,
        skill_name TEXT NOT NULL,
        UNIQUE(role_name, skill_name)
    );

    CREATE TABLE IF NOT EXISTS learner_skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        learner_id INTEGER NOT NULL,
        skill_id INTEGER NOT NULL,
        UNIQUE(learner_id, skill_id),
        FOREIGN KEY (learner_id) REFERENCES learners(id) ON DELETE CASCADE,
        FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_name TEXT NOT NULL,
        skill_name TEXT NOT NULL,
        description TEXT
    );

    CREATE TABLE IF NOT EXISTS progress (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        learner_id INTEGER NOT NULL,
        course_id INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'Not Started',
        score INTEGER NOT NULL DEFAULT 0,
        UNIQUE(learner_id, course_id),
        FOREIGN KEY (learner_id) REFERENCES learners(id) ON DELETE CASCADE,
        FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
    );
    """)
    conn.commit()
    conn.close()

def seed_data():
    roles = {
        "Data Analyst": ["Python", "SQL", "Statistics", "Power BI", "Excel"],
        "Cybersecurity Analyst": ["Networking", "Linux", "Python", "Cryptography", "Security Tools"],
        "Web Developer": ["HTML", "CSS", "JavaScript", "Python", "SQL"]
    }
    descriptions = {
        "Python": "Learn programming basics, data types, loops and functions.",
        "SQL": "Learn relational databases, queries and joins.",
        "Statistics": "Learn descriptive statistics, probability and data interpretation.",
        "Power BI": "Learn dashboards, data modelling and visual reports.",
        "Excel": "Learn spreadsheets, formulas, charts and data cleaning.",
        "Networking": "Learn network fundamentals, IP addressing and protocols.",
        "Linux": "Learn Linux commands, files, permissions and shell basics.",
        "Cryptography": "Learn encryption, hashing and security fundamentals.",
        "Security Tools": "Explore defensive security tools and safe lab workflows.",
        "HTML": "Learn webpage structure and semantic HTML.",
        "CSS": "Learn styling, layouts and responsive design.",
        "JavaScript": "Learn browser scripting and interactive webpages."
    }
    all_skills = sorted({skill for values in roles.values() for skill in values})
    conn = get_connection()
    for role in roles:
        conn.execute("INSERT OR IGNORE INTO roles (role_name) VALUES (?)", (role,))
        for skill in roles[role]:
            conn.execute("INSERT OR IGNORE INTO role_skills (role_name, skill_name) VALUES (?, ?)",
                         (role, skill))
    for skill in all_skills:
        conn.execute("INSERT OR IGNORE INTO skills (skill_name) VALUES (?)", (skill,))
        conn.execute("INSERT INTO courses (course_name, skill_name, description) "
                     "SELECT ?, ?, ? WHERE NOT EXISTS "
                     "(SELECT 1 FROM courses WHERE skill_name = ?)",
                     (skill + " Fundamentals", skill, descriptions.get(skill, "Build foundational knowledge."), skill))
    conn.commit()
    conn.close()
