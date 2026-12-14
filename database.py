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
    user_columns = {row["name"] for row in cur.execute("PRAGMA table_info(users)").fetchall()}
    if "cgpa" not in user_columns: cur.execute("ALTER TABLE users ADD COLUMN cgpa REAL NOT NULL DEFAULT 0")
    if "backlogs" not in user_columns: cur.execute("ALTER TABLE users ADD COLUMN backlogs INTEGER NOT NULL DEFAULT 0")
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
        CREATE TABLE IF NOT EXISTS leetcode_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            problem_slug TEXT NOT NULL,
            solved INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, problem_slug),
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS leetcode_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            problem_slug TEXT NOT NULL,
            problem_title TEXT NOT NULL,
            proof_url TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            submitted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            reviewed_at TEXT,
            reviewed_by TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS test_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            taken_at TEXT DEFAULT CURRENT_TIMESTAMP,
            stage INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    # Safe migration for databases created by earlier project versions.
    test_columns = {row["name"] for row in cur.execute("PRAGMA table_info(test_results)").fetchall()}
    if "stage" not in test_columns:
        cur.execute("ALTER TABLE test_results ADD COLUMN stage INTEGER NOT NULL DEFAULT 1")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS test_answer_reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            question_no INTEGER NOT NULL,
            category TEXT NOT NULL,
            question TEXT NOT NULL,
            selected_answer TEXT NOT NULL,
            correct_answer TEXT NOT NULL,
            explanation TEXT NOT NULL,
            is_correct INTEGER NOT NULL,
            FOREIGN KEY(attempt_id) REFERENCES test_results(id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    cur.execute("UPDATE users SET cgpa=CASE WHEN cgpa=0 AND marks>0 THEN MIN(marks/10.0,10.0) ELSE cgpa END WHERE email != ?", ("admin@careerpath.com",))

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
            ("MBA", "Management", "Bachelor's degree; entrance requirements vary", "2 years", "Develop management, finance, marketing and leadership skills."),
            ("B.Tech Information Technology", "Engineering", "10+2 with Mathematics; check admission rules", "4 years", "Study software systems, networks, databases and IT infrastructure."),
            ("B.Sc. Computer Science", "Computing", "10+2; subject requirements vary", "3 years", "Build foundations in programming, algorithms and computer systems."),
            ("B.Com", "Commerce", "10+2; check institution requirements", "3 years", "Study accounting, finance, taxation and business."),
            ("BBA", "Management", "10+2; check institution requirements", "3 years", "Learn management, marketing, operations and entrepreneurship."),
            ("B.Des", "Design", "10+2; portfolio or entrance test may apply", "4 years", "Explore visual communication, product and user-experience design."),
            ("MCA", "Computing", "Bachelor's degree; Mathematics and entrance rules may apply", "2 years", "Advanced study in computer applications and software development."),
            ("M.Sc. Data Science", "Science", "Relevant bachelor's degree; check admission rules", "2 years", "Study advanced statistics, data engineering and machine learning."),
            ("M.Sc. Computer Science", "Computing", "Relevant bachelor's degree in computing, mathematics or related discipline; check university rules", "2 years", "Advanced study of algorithms, systems, databases, AI and research."),
            ("M.Sc. Cybersecurity", "Computing", "Relevant bachelor's degree; prerequisites vary by university", "2 years", "Study network security, cryptography, secure software and incident response."),
            ("M.Sc. Artificial Intelligence", "Computing", "Relevant bachelor's degree with computing or mathematics preparation", "2 years", "Study machine learning, deep learning, NLP and computer vision."),
            ("M.Des", "Design", "Bachelor's degree; portfolio or entrance assessment may apply", "2 years", "Advanced study of design research, interaction, product and visual design."),
            ("B.Tech Information Technology", "Engineering", "10+2 with Physics and Mathematics; eligible diploma holders may apply through lateral entry under applicable rules", "4 years", "Study software systems, networks, databases and IT infrastructure.")
        ]
        cur.executemany("INSERT INTO courses (name,field,eligibility,duration,description) VALUES (?,?,?,?,?)", courses)

    # Add expanded course catalogue entries even when this is an upgraded database.
    extra_courses = [
        ("M.Sc. Computer Science", "Computing", "Relevant bachelor's degree in computing, mathematics or related discipline; check university rules", "2 years", "Advanced study of algorithms, systems, databases, AI and research."),
        ("M.Sc. Cybersecurity", "Computing", "Relevant bachelor's degree; prerequisites vary by university", "2 years", "Study network security, cryptography, secure software and incident response."),
        ("M.Sc. Artificial Intelligence", "Computing", "Relevant bachelor's degree with computing or mathematics preparation", "2 years", "Study machine learning, deep learning, NLP and computer vision."),
        ("M.Des", "Design", "Bachelor's degree; portfolio or entrance assessment may apply", "2 years", "Advanced study of design research, interaction, product and visual design."),
        ("B.Tech Information Technology", "Engineering", "10+2 with Physics and Mathematics; eligible diploma holders may apply through lateral entry under applicable rules", "4 years", "Study software systems, networks, databases and IT infrastructure.")
    ]
    existing_course_names = {r[0] for r in cur.execute("SELECT name FROM courses").fetchall()}
    for course in extra_courses:
        if course[0] not in existing_course_names:
            cur.execute("INSERT INTO courses (name,field,eligibility,duration,description) VALUES (?,?,?,?,?)", course)

    if cur.execute("SELECT COUNT(*) FROM scholarships").fetchone()[0] == 0:
        scholarships = [
            ("National Scholarship Portal schemes", "Government of India / scheme providers", 50, 800000, "Check official scheme deadline", "https://scholarships.gov.in/", "Explore central and state scholarship schemes. Eligibility differs by scheme."),
            ("Karnataka State Scholarship schemes", "Government of Karnataka", 50, 800000, "Check official scheme deadline", "https://ssp.postmatric.karnataka.gov.in/", "Check the Karnataka State Scholarship Portal for current schemes and eligibility."),
            ("AICTE Pragati Scholarship", "AICTE", 60, 800000, "Check official AICTE announcement", "https://www.aicte-india.org/", "A scheme for eligible girl students in technical education. Verify current rules and availability."),
            ("AICTE Saksham Scholarship", "AICTE", 40, 800000, "Check official AICTE announcement", "https://www.aicte-india.org/", "Reference listing for eligible students with disabilities in technical education. Verify current rules."),
            ("INSPIRE Scholarship", "Department of Science and Technology", 80, 0, "Check official INSPIRE portal", "https://online-inspire.gov.in/", "For eligible students pursuing specified science education pathways. Verify criteria."),
            ("Foundation for Excellence Scholarship", "Foundation for Excellence", 70, 0, "Check official programme", "https://ffe.org/", "Financial support reference for eligible professional-course students. Check current programme rules.")
        ]
        cur.executemany("""INSERT INTO scholarships
            (name,provider,min_marks,max_income,deadline,link,description)
            VALUES (?,?,?,?,?,?,?)""", scholarships)

    if cur.execute("SELECT COUNT(*) FROM placements").fetchone()[0] == 0:
        placements = [
            ("TCS", "Graduate Trainee", "Job", "Relevant degree; check current hiring notice", "As per official notification", "Check company portal", "https://www.tcs.com/careers", "Entry-level technology and business roles. Requirements vary by drive."),
            ("Infosys", "Systems Engineer", "Job", "Relevant degree; check current hiring notice", "As per official notification", "Check company portal", "https://career.infosys.com/", "Explore current graduate hiring opportunities."),
            ("Internshala", "Multiple Internships", "Internship", "Depends on individual internship", "Varies", "Rolling listings", "https://internshala.com/", "Search internships by skill, location and duration."),
            ("Wipro", "Entry-level Technology Roles", "Job", "Check current graduate hiring notice", "As per official notification", "Check company portal", "https://careers.wipro.com/", "Explore current technology and business role listings."),
            ("Google", "Student Internships", "Internship", "Depends on role and location", "Varies", "Check company portal", "https://www.google.com/about/careers/applications/", "Explore internship and early-career opportunities.")
        ]
        cur.executemany("""INSERT INTO placements
            (company,role,type,eligibility,package,deadline,link,description)
            VALUES (?,?,?,?,?,?,?,?)""", placements)

    conn.commit()
    conn.close()

def register_user(name, email, password, education, cgpa, interests, backlogs=False):
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO users (name,email,password_hash,education,marks,interests,cgpa,backlogs)
               VALUES (?,?,?,?,?,?,?,?)""",
            (name.strip(), email.strip().lower(), hash_password(password), education, float(cgpa)*10, interests.strip(), float(cgpa), int(bool(backlogs)))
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

def save_test_result(user_id, score, total, stage=1):
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO test_results (user_id,score,total,stage) VALUES (?,?,?,?)",
        (int(user_id), int(score), int(total), int(stage))
    )
    attempt_id = cur.lastrowid
    conn.commit()
    conn.close()
    return attempt_id


def get_test_results(user_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT id,score,total,taken_at,stage FROM test_results WHERE user_id=? ORDER BY id DESC",
        (int(user_id),)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_completed_stages(user_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT DISTINCT stage FROM test_results WHERE user_id=?",
        (int(user_id),)
    ).fetchall()
    conn.close()
    return {int(row["stage"]) for row in rows}


def save_test_review(attempt_id, user_id, review_items):
    conn = get_connection()
    conn.executemany("""INSERT INTO test_answer_reviews
        (attempt_id,user_id,question_no,category,question,selected_answer,correct_answer,explanation,is_correct)
        VALUES (?,?,?,?,?,?,?,?,?)""", [(
            int(attempt_id), int(user_id), int(item["question_no"]), item["category"], item["question"],
            item["selected_answer"], item["correct_answer"], item["explanation"], int(bool(item["is_correct"]))
        ) for item in review_items])
    conn.commit()
    conn.close()


def get_test_review(attempt_id, user_id):
    conn = get_connection()
    rows = conn.execute("""SELECT question_no,category,question,selected_answer,correct_answer,explanation,is_correct
        FROM test_answer_reviews WHERE attempt_id=? AND user_id=? ORDER BY question_no""",
        (int(attempt_id), int(user_id))).fetchall()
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


def get_all_students():
    conn = get_connection()
    rows = conn.execute("SELECT id,name,email,education,cgpa,backlogs,interests FROM users WHERE email != ? ORDER BY id DESC", ("admin@careerpath.com",)).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def delete_student(user_id):
    conn = get_connection()
    conn.execute("DELETE FROM test_answer_reviews WHERE user_id = ?", (int(user_id),))
    conn.execute("DELETE FROM test_results WHERE user_id = ?", (int(user_id),))
    conn.execute("DELETE FROM users WHERE id = ? AND email != ?", (int(user_id), "admin@careerpath.com"))
    conn.commit()
    conn.close()


def delete_record(table, record_id):
    allowed = {"courses", "scholarships", "placements"}
    if table not in allowed:
        raise ValueError("Invalid table")
    conn = get_connection()
    conn.execute(f"DELETE FROM {table} WHERE id = ?", (int(record_id),))
    conn.commit()
    conn.close()


def get_all_test_results():
    conn = get_connection()
    rows = conn.execute("""SELECT users.name AS student, test_results.score, test_results.total,
        ROUND(100.0 * test_results.score / test_results.total, 1) AS percentage,
        test_results.stage, test_results.taken_at
        FROM test_results JOIN users ON users.id = test_results.user_id
        ORDER BY test_results.id DESC""").fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_student_notifications(user):
    """Current opportunities matching CGPA >= 8 and no active backlogs."""
    if float(user.get("cgpa", 0)) < 8 or bool(user.get("backlogs", 0)):
        return []
    conn=get_connection()
    rows=conn.execute("SELECT * FROM placements ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]
