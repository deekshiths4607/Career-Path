import sqlite3
import hashlib
import os

DB_NAME = "careerpath.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120000)
    return salt.hex() + "$" + digest.hex()

def verify_password(password, stored):
    try:
        salt_hex, digest_hex = stored.split("$")
        salt = bytes.fromhex(salt_hex)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120000)
        return digest.hex() == digest_hex
    except (ValueError, AttributeError):
        return False

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            education TEXT DEFAULT 'Undergraduate',
            marks REAL DEFAULT 0,
            interests TEXT DEFAULT ''
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            field TEXT NOT NULL,
            eligibility TEXT NOT NULL,
            duration TEXT NOT NULL,
            description TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS scholarships (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            provider TEXT NOT NULL,
            min_marks REAL NOT NULL,
            max_income REAL NOT NULL,
            deadline TEXT NOT NULL,
            link TEXT NOT NULL,
            description TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS placements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            type TEXT NOT NULL,
            eligibility TEXT NOT NULL,
            package TEXT NOT NULL,
            deadline TEXT NOT NULL,
            link TEXT NOT NULL,
            description TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS test_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            taken_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # Create a demo administrator only if it does not already exist.
    admin = cur.execute("SELECT id FROM users WHERE email = ?", ("admin@careerpath.com",)).fetchone()
    if not admin:
        cur.execute(
            "INSERT INTO users (name,email,password_hash,education,marks,interests) VALUES (?,?,?,?,?,?)",
            ("Administrator", "admin@careerpath.com", hash_password("Admin@123"), "Admin", 0, "Administration")
        )

    if cur.execute("SELECT COUNT(*) FROM courses").fetchone()[0] == 0:
        courses = [
            ("B.E. Computer Science", "Engineering", "10+2 with Mathematics; check institution admission rules", "4 years", "Study programming, algorithms, databases and software development."),
            ("B.E. Artificial Intelligence and Machine Learning", "Engineering", "10+2 with Mathematics; check institution admission rules", "4 years", "Learn AI, machine learning, data science and intelligent systems."),
            ("BCA", "Computing", "10+2; subject requirements vary by institution", "3 years", "An undergraduate degree covering computer applications and software."),
            ("B.Sc. Data Science", "Science", "10+2; Mathematics may be required", "3 years", "Learn statistics, programming, data analysis and visualization."),
            ("MBA", "Management", "Bachelor's degree; entrance requirements vary", "2 years", "Develop management, finance, marketing and leadership skills.")
        ]
        cur.executemany("INSERT INTO courses (name,field,eligibility,duration,description) VALUES (?,?,?,?,?)", courses)

    if cur.execute("SELECT COUNT(*) FROM scholarships").fetchone()[0] == 0:
        scholarships = [
            ("National Scholarship Portal schemes", "Government of India / scheme providers", 50, 800000, "Check official scheme deadline", "https://scholarships.gov.in/", "Explore central and state scholarship schemes. Eligibility differs by scheme."),
            ("Karnataka State Scholarship schemes", "Government of Karnataka", 50, 800000, "Check official scheme deadline", "https://ssp.postmatric.karnataka.gov.in/", "Check the Karnataka State Scholarship Portal for current schemes and eligibility."),
            ("AICTE Pragati Scholarship", "AICTE", 60, 800000, "Check official AICTE announcement", "https://www.aicte-india.org/", "A scheme for eligible girl students in technical education. Verify current rules and availability.")
        ]
        cur.executemany("""INSERT INTO scholarships
            (name,provider,min_marks,max_income,deadline,link,description)
            VALUES (?,?,?,?,?,?,?)""", scholarships)

    if cur.execute("SELECT COUNT(*) FROM placements").fetchone()[0] == 0:
        placements = [
            ("TCS", "Graduate Trainee", "Job", "Relevant degree; check current hiring notice", "As per official notification", "Check company portal", "https://www.tcs.com/careers", "Entry-level technology and business roles. Requirements vary by drive."),
            ("Infosys", "Systems Engineer", "Job", "Relevant degree; check current hiring notice", "As per official notification", "Check company portal", "https://career.infosys.com/", "Explore current graduate hiring opportunities."),
            ("Internshala", "Multiple Internships", "Internship", "Depends on individual internship", "Varies", "Rolling listings", "https://internshala.com/", "Search internships by skill, location and duration.")
        ]
        cur.executemany("""INSERT INTO placements
            (company,role,type,eligibility,package,deadline,link,description)
            VALUES (?,?,?,?,?,?,?,?)""", placements)

    conn.commit()
    conn.close()

def register_user(name, email, password, education, marks, interests):
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO users (name,email,password_hash,education,marks,interests)
               VALUES (?,?,?,?,?,?)""",
            (name.strip(), email.strip().lower(), hash_password(password), education, float(marks), interests.strip())
        )
        conn.commit()
        return True, "Registration successful. Please log in."
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."
    finally:
        conn.close()

def authenticate(email, password):
    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
    conn.close()
    if user and verify_password(password, user["password_hash"]):
        return dict(user)
    return None

def get_rows(table):
    allowed = {"courses", "scholarships", "placements"}
    if table not in allowed:
        raise ValueError("Invalid table")
    conn = get_connection()
    rows = conn.execute(f"SELECT * FROM {table} ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(row) for row in rows]

def add_course(name, field, eligibility, duration, description):
    conn = get_connection()
    conn.execute("INSERT INTO courses (name,field,eligibility,duration,description) VALUES (?,?,?,?,?)",
                 (name, field, eligibility, duration, description))
    conn.commit()
    conn.close()

def add_scholarship(name, provider, min_marks, max_income, deadline, link, description):
    conn = get_connection()
    conn.execute("""INSERT INTO scholarships
        (name,provider,min_marks,max_income,deadline,link,description)
        VALUES (?,?,?,?,?,?,?)""",
        (name, provider, min_marks, max_income, deadline, link, description))
    conn.commit()
    conn.close()

def add_placement(company, role, type_, eligibility, package, deadline, link, description):
    conn = get_connection()
    conn.execute("""INSERT INTO placements
        (company,role,type,eligibility,package,deadline,link,description)
        VALUES (?,?,?,?,?,?,?,?)""",
        (company, role, type_, eligibility, package, deadline, link, description))
    conn.commit()
    conn.close()

def save_test_result(user_id, score, total):
    conn = get_connection()
    conn.execute("INSERT INTO test_results (user_id,score,total) VALUES (?,?,?)",
                 (user_id, score, total))
    conn.commit()
    conn.close()

def get_test_results(user_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT score,total,taken_at FROM test_results WHERE user_id=? ORDER BY id DESC",
        (user_id,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_counts():
    conn = get_connection()
    result = {
        "students": conn.execute("SELECT COUNT(*) FROM users WHERE email != 'admin@careerpath.com'").fetchone()[0],
        "courses": conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0],
        "scholarships": conn.execute("SELECT COUNT(*) FROM scholarships").fetchone()[0],
        "placements": conn.execute("SELECT COUNT(*) FROM placements").fetchone()[0],
    }
    conn.close()
    return result
