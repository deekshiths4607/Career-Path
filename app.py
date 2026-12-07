import re
import pandas as pd
import streamlit as st
from database import (init_db, register_user, authenticate, get_rows, add_course,
    add_scholarship, add_placement, save_test_result, get_test_results,
    get_counts, get_all_students, delete_record, delete_student,
    get_all_test_results, get_completed_stages, save_test_review, get_test_review)

st.set_page_config(page_title="CareerPath | Student Guidance", page_icon="🎓", layout="wide")
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "Light"
DARK = st.session_state.theme_mode == "Dark"
init_db()

# Consistent responsive design for both themes.
if DARK:
    page_bg, panel_bg, text_color, muted, border = "#0b1220", "#111c2e", "#e5edf8", "#9aabc2", "#26364d"
    input_bg, metric_bg = "#17243a", "#142137"
else:
    page_bg, panel_bg, text_color, muted, border = "#f4f7fb", "#ffffff", "#17243b", "#64748b", "#e3eaf3"
    input_bg, metric_bg = "#ffffff", "#ffffff"

st.markdown(f"""
<style>
:root {{ color-scheme: {'dark' if DARK else 'light'}; }}
.stApp {{ background: {page_bg}; color: {text_color}; }}
.block-container {{ padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1240px; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stSidebar"] {{ background: {panel_bg}; border-right: 1px solid {border}; }}
[data-testid="stSidebar"] * {{ color: {text_color}; }}
.hero {{ padding: 1.8rem 2rem; border-radius: 20px; background: linear-gradient(115deg,#102b4e,#176b87); color: white; margin-bottom: 1.2rem; box-shadow: 0 12px 30px rgba(15,45,75,.16); }}
.hero h1 {{ color:white !important; margin:0 0 .4rem 0; font-weight:800; letter-spacing:-.03em; }}
.hero p {{ color:#e5f2fa !important; margin:0; }}
[data-testid="stMetric"] {{ background: {metric_bg}; padding: 16px; border-radius: 16px; border: 1px solid {border}; }}
[data-testid="stMetricLabel"], [data-testid="stMetricValue"] {{ color: {text_color}; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ background: {panel_bg}; border: 1px solid {border}; border-radius: 16px; }}
.stTextInput input, .stTextArea textarea, .stNumberInput input {{ background: {input_bg}; color: {text_color}; border-color: {border}; border-radius: 10px; }}
.stSelectbox [data-baseweb="select"] > div, .stMultiSelect [data-baseweb="select"] > div {{ background: {input_bg}; border-color: {border}; }}
.stButton > button, .stFormSubmitButton > button {{ border-radius: 10px; font-weight: 650; min-height: 2.6rem; }}
.small-note {{ color: {muted}; font-size:.9rem; }}
hr {{ border-color: {border}; }}
</style>
""", unsafe_allow_html=True)

if "user" not in st.session_state: st.session_state.user = None
if "language" not in st.session_state: st.session_state.language = "English"

T = {
    "English": {"login":"Login", "register":"Create student account", "email":"Email address", "password":"Password", "home":"Home", "apt":"Aptitude Test", "career":"Career Guidance", "courses":"Course Information", "scholar":"Scholarship Alerts", "placements":"Placement Information", "profile":"My Profile", "admin":"Admin Dashboard", "logout":"Logout", "welcome":"Your next step starts here", "lang":"Language"},
    "ಕನ್ನಡ": {"login":"ಲಾಗಿನ್", "register":"ವಿದ್ಯಾರ್ಥಿ ಖಾತೆ ರಚಿಸಿ", "email":"ಇಮೇಲ್ ವಿಳಾಸ", "password":"ಪಾಸ್‌ವರ್ಡ್", "home":"ಮುಖಪುಟ", "apt":"ಅಭಿರುಚಿ ಪರೀಕ್ಷೆ", "career":"ವೃತ್ತಿ ಮಾರ್ಗದರ್ಶನ", "courses":"ಕೋರ್ಸ್ ಮಾಹಿತಿ", "scholar":"ವಿದ್ಯಾರ್ಥಿವೇತನ ಮಾಹಿತಿ", "placements":"ಉದ್ಯೋಗ ಮಾಹಿತಿ", "profile":"ನನ್ನ ಪ್ರೊಫೈಲ್", "admin":"ನಿರ್ವಾಹಕ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್", "logout":"ಲಾಗ್‌ಔಟ್", "welcome":"ನಿಮ್ಮ ಮುಂದಿನ ಹೆಜ್ಜೆ ಇಲ್ಲಿಂದ ಪ್ರಾರಂಭವಾಗುತ್ತದೆ", "lang":"ಭಾಷೆ"}
}
def tr(key): return T[st.session_state.language].get(key, key)
def logout():
    st.session_state.user = None
    st.rerun()

EASY_QUESTION_BANK = [
    ("Numerical", "What is 18% of 250?", ["35", "40", "45", "50"], "45", "18% of 250 = 0.18 × 250 = 45."),
    ("Numerical", "A book costs ₹120. What is the cost of 5 books?", ["₹500", "₹550", "₹600", "₹650"], "₹600", "120 × 5 = ₹600."),
    ("Numerical", "Find the average of 12, 18 and 24.", ["16", "18", "20", "22"], "18", "Average = (12 + 18 + 24) ÷ 3 = 18."),
    ("Logical", "Find the next number: 3, 6, 12, 24, __", ["30", "36", "48", "54"], "48", "Each number is multiplied by 2. Therefore, 24 × 2 = 48."),
    ("Logical", "Choose the odd one out.", ["Circle", "Square", "Triangle", "Apple"], "Apple", "Apple is a fruit; the other options are geometric shapes."),
    ("Logical", "If all roses are flowers, which statement is certainly true?", ["All flowers are roses", "Every rose is a flower", "No rose is a flower", "All flowers are red"], "Every rose is a flower", "This is exactly what the given statement says."),
    ("Verbal", "Choose the closest meaning of 'accurate'.", ["Correct", "Quick", "Difficult", "Ordinary"], "Correct", "Accurate means correct or exact."),
    ("Verbal", "Choose the opposite of 'expand'.", ["Increase", "Enlarge", "Contract", "Extend"], "Contract", "Contract means to become smaller, the opposite of expand."),
    ("Verbal", "Complete: She ___ to college every day.", ["go", "goes", "going", "gone"], "goes", "With the singular subject 'She', the simple present verb is 'goes'."),
    ("Analytical", "A is taller than B. B is taller than C. Who is shortest?", ["A", "B", "C", "Cannot say"], "C", "The order is A > B > C, so C is the shortest."),
    ("Analytical", "If today is Tuesday, what day is it after 9 days?", ["Wednesday", "Thursday", "Friday", "Saturday"], "Thursday", "Seven days later is Tuesday; two more days is Thursday."),
    ("Analytical", "A class has 30 students. 40% are girls. How many girls?", ["10", "12", "14", "16"], "12", "40% of 30 = 0.4 × 30 = 12."),
]

MEDIUM_QUESTION_BANK = [
    ("Numerical", "A sum of ₹5000 amounts to ₹6050 in 2 years at simple interest. Find the rate.", ["8%", "10%", "10.5%", "12%"], "10.5%", "SI = 6050 - 5000 = 1050. Rate = (1050 × 100)/(5000 × 2) = 10.5%."),
    ("Numerical", "A shopkeeper gives a 20% discount on an item priced at ₹1500. Find the selling price.", ["₹1100", "₹1150", "₹1200", "₹1250"], "₹1200", "Discount = 20% of 1500 = ₹300. Selling price = 1500 - 300 = ₹1200."),
    ("Numerical", "The ratio of boys to girls is 3:5. If there are 40 students, how many are boys?", ["12", "15", "20", "25"], "15", "Total parts = 3 + 5 = 8. Boys = (3/8) × 40 = 15."),
    ("Logical", "Find the next number: 5, 11, 23, 47, __", ["89", "94", "95", "97"], "95", "Each number is multiplied by 2 and then 1 is added. 47 × 2 + 1 = 95."),
    ("Logical", "If BOOK is coded as CPPL, how is PEN coded?", ["QFO", "ODM", "QEN", "RFO"], "QFO", "Each letter is replaced by the next letter in the alphabet."),
    ("Logical", "Ravi is 7th from the left and 9th from the right in a row. How many people are there?", ["14", "15", "16", "17"], "15", "Total = 7 + 9 - 1 = 15."),
    ("Verbal", "Choose the correctly spelt word.", ["Accomodation", "Accommodation", "Acommodation", "Accommadation"], "Accommodation", "Accommodation is the correct spelling."),
    ("Verbal", "Choose the synonym of 'Reluctant'.", ["Willing", "Unwilling", "Excited", "Confident"], "Unwilling", "Reluctant means hesitant or unwilling to do something."),
    ("Verbal", "Complete: Neither the teacher nor the students ___ present.", ["was", "is", "were", "has"], "were", "With 'neither...nor', the verb agrees with the nearer subject. Students is plural, so 'were' is correct."),
    ("Analytical", "A can complete a job in 10 days and B in 15 days. How long will they take working together?", ["5 days", "6 days", "8 days", "12 days"], "6 days", "Combined work per day = 1/10 + 1/15 = 1/6. Therefore, 6 days."),
    ("Analytical", "The average of five numbers is 20. If one number is removed, the average of the remaining four is 18. Find the removed number.", ["24", "26", "28", "30"], "28", "Original sum = 5 × 20 = 100. Remaining sum = 4 × 18 = 72. Removed number = 100 - 72 = 28."),
    ("Analytical", "A number is increased by 20% and then decreased by 20%. What is the net change?", ["No change", "4% increase", "4% decrease", "2% decrease"], "4% decrease", "Assume 100. After 20% increase = 120. After 20% decrease = 96. Net decrease = 4%."),
]

CAREERS = {
 "Programming": [("Software Developer","Build web, mobile and desktop applications.","Python, Java, C++, DSA, Git"),("Web Developer","Create websites and web services.","HTML, CSS, JavaScript, React, APIs"),("Mobile App Developer","Develop Android and iOS applications.","Kotlin, Java, Flutter, Dart"),("Game Developer","Build interactive games and simulations.","C#, C++, Unity, problem solving")],
 "Data & AI": [("Data Analyst","Turn raw data into useful business insights.","Excel, SQL, Python, statistics, Power BI"),("Data Scientist","Use statistics and machine learning to model data.","Python, SQL, statistics, ML"),("Machine Learning Engineer","Build and deploy machine-learning systems.","Python, ML, model evaluation, APIs"),("AI Engineer","Develop applications using AI techniques and models.","Python, ML, NLP, responsible AI")],
 "Security & Networks": [("Cybersecurity Analyst","Monitor systems and help protect digital assets.","Networking, Linux, security fundamentals"),("Cloud Engineer","Deploy and maintain cloud infrastructure.","Linux, networking, AWS/Azure, scripting"),("Network Engineer","Design and troubleshoot computer networks.","Routing, switching, TCP/IP, network tools")],
 "Design & Media": [("UI/UX Designer","Design accessible and useful digital experiences.","Figma, wireframes, user research, prototyping"),("Graphic Designer","Create visual communication and brand assets.","Typography, layout, Photoshop/Illustrator")],
 "Business & Finance": [("Business Analyst","Translate business needs into practical solutions.","Excel, SQL, documentation, communication"),("Financial Analyst","Study financial information and support decisions.","Accounting, Excel, financial modelling"),("Digital Marketing Specialist","Plan and measure online marketing campaigns.","SEO, analytics, content, advertising")],
 "Science & Education": [("Research Assistant","Support experiments, literature reviews and analysis.","Research methods, statistics, documentation"),("Teacher / Learning Designer","Create learning experiences and support students.","Subject knowledge, communication, pedagogy"),("Biotechnology Associate","Support laboratory and biotechnology workflows.","Biology, lab practices, data recording")],
 "People & Communication": [("Technical Writer","Explain technical products and processes clearly.","Writing, research, documentation"),("HR Specialist","Support recruitment, employee engagement and people processes.","Communication, HR basics, organisation")]
}

# ---------- Authentication ----------
def show_auth():
    st.markdown('<div class="hero"><h1>🎓 CareerPath</h1><p>Career guidance • Aptitude assessment • Courses • Scholarships • Opportunities</p></div>', unsafe_allow_html=True)
    st.session_state.language = st.selectbox("Language / ಭಾಷೆ", ["English","ಕನ್ನಡ"], index=0, key="auth_language")
    login_tab, register_tab = st.tabs([tr("login"), tr("register")])
    with login_tab:
        with st.form("login_form"):
            email = st.text_input(tr("email"))
            password = st.text_input(tr("password"), type="password")
            submitted = st.form_submit_button(tr("login"), width="stretch")
            if submitted:
                user = authenticate(email, password)
                if user:
                    st.session_state.user = user
                    st.rerun()
                st.error("Invalid email or password. / ಇಮೇಲ್ ಅಥವಾ ಪಾಸ್‌ವರ್ಡ್ ತಪ್ಪಾಗಿದೆ.")
    with register_tab:
        with st.form("register_form"):
            name = st.text_input("Full name / ಪೂರ್ಣ ಹೆಸರು")
            email = st.text_input(tr("email"), key="register_email")
            password = st.text_input("Create password / ಪಾಸ್‌ವರ್ಡ್ ರಚಿಸಿ", type="password")
            confirm = st.text_input("Confirm password / ಪಾಸ್‌ವರ್ಡ್ ದೃಢೀಕರಿಸಿ", type="password")
            education = st.selectbox("Current education / ಪ್ರಸ್ತುತ ಶಿಕ್ಷಣ", ["PUC / 12th","Diploma","Undergraduate","Postgraduate","Other"])
            marks = st.number_input("Percentage / ಅಂಕಗಳು (0–100)", 0.0, 100.0, 70.0)
            interests = st.text_input("Interests / ಆಸಕ್ತಿಗಳು", placeholder="coding, design, business")
            submitted = st.form_submit_button("Register / ನೋಂದಣಿ", width="stretch")
            if submitted:
                if not name.strip() or not email.strip() or not password:
                    st.error("Please complete all required fields.")
                elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
                    st.error("Enter a valid email address.")
                elif password != confirm:
                    st.error("Passwords do not match.")
                elif len(password) < 8:
                    st.error("Password must contain at least 8 characters.")
                else:
                    ok, msg = register_user(name, email, password, education, marks, interests)
                    (st.success if ok else st.error)(msg)

# ---------- Student pages ----------
def home_page(user):
    counts = get_counts()
    st.markdown(f'<div class="hero"><h1>Welcome, {user["name"]} 👋</h1><p>{tr("welcome")} — explore opportunities and build your career plan.</p></div>', unsafe_allow_html=True)
    a,b,c,d = st.columns(4)
    a.metric("Courses", counts["courses"]); b.metric("Scholarships", counts["scholarships"]); c.metric("Opportunities", counts["placements"]); d.metric("Your test attempts", len(get_test_results(user["id"])))
    st.subheader("Explore CareerPath")
    cards = [("🧠 Aptitude Test","12 questions across numerical, logical, verbal and analytical reasoning."),("🧭 Career Guidance","Explore 20+ career paths across 7 interest areas."),("📚 Courses","Search course options and eligibility information."),("🎓 Scholarships","Filter reference schemes using basic criteria."),("💼 Opportunities","Explore job and internship reference links.")]
    cols = st.columns(3)
    for i,(title,desc) in enumerate(cards):
        with cols[i%3]:
            with st.container(border=True): st.markdown(f"### {title}"); st.write(desc)
    st.caption("Prototype information may be illustrative. Verify eligibility, deadlines and openings on official websites.")

def aptitude_page(user):
    st.title("🧠 Aptitude Assessment")
    st.write("Two progressive stages • 12 questions per stage • 1 mark per correct answer")
    completed_stages = get_completed_stages(user["id"])
    stage_labels = {1: "Stage 1 — Easy", 2: "Stage 2 — Medium"}
    if 1 not in completed_stages:
        st.info("Complete Stage 1 to unlock Stage 2. You can retake either stage whenever you wish after it is unlocked.")
    else:
        st.success("Stage 2 unlocked! You may retake Stage 1 or Stage 2 at any time.")

    available = [1] + ([2] if 1 in completed_stages else [])
    stage = st.radio("Choose assessment", available, format_func=lambda x: stage_labels[x], horizontal=True, key="aptitude_stage_choice")
    bank = EASY_QUESTION_BANK if stage == 1 else MEDIUM_QUESTION_BANK
    st.caption(f"{stage_labels[stage]} · {len(bank)} questions · all questions are compulsory")
    with st.form(f"aptitude_form_stage_{stage}"):
        answers = {}
        for i, (category, question, options, correct, explanation) in enumerate(bank):
            st.markdown(f"**Q{i + 1}. [{category}] {question}**")
            answers[i] = st.radio("Choose an answer", options, key=f"aptitude_stage_{stage}_{i}", index=None,
                                  horizontal=True, label_visibility="collapsed")
        submitted = st.form_submit_button("Submit assessment", type="primary", width="stretch")

    if submitted:
        unanswered = [i for i, answer in answers.items() if answer is None]
        if unanswered:
            st.warning(f"Please answer all questions. Remaining: {len(unanswered)}")
        else:
            score = sum(answers[i] == bank[i][3] for i in range(len(bank)))
            attempt_id = save_test_result(user["id"], score, len(bank), stage)
            review_items = []
            category_scores = {}
            for i, (category, question, options, correct, explanation) in enumerate(bank):
                selected = answers[i]
                is_correct = selected == correct
                total, correct_count = category_scores.get(category, (0, 0))
                category_scores[category] = (total + 1, correct_count + int(is_correct))
                review_items.append({
                    "question_no": i + 1, "category": category, "question": question,
                    "selected_answer": selected, "correct_answer": correct,
                    "explanation": explanation, "is_correct": is_correct
                })
            save_test_review(attempt_id, user["id"], review_items)
            st.session_state.last_score = (score, len(bank), stage)
            st.success(f"{stage_labels[stage]} completed — your score: {score}/{len(bank)} ({score / len(bank):.0%})")
            cols = st.columns(4)
            for col, (category, (total, correct_count)) in zip(cols, category_scores.items()):
                col.metric(category, f"{correct_count}/{total}")
            weakest = min(category_scores, key=lambda name: category_scores[name][1] / category_scores[name][0])
            st.info(f"Suggested focus area: {weakest}. Review the explanations and practise before your next attempt.")
            with st.expander("Review answers from this attempt", expanded=True):
                for item in review_items:
                    st.markdown(f"**Q{item['question_no']}. {item['question']}**")
                    st.write(f"Your answer: {item['selected_answer']}")
                    st.write(f"Correct answer: {item['correct_answer']}")
                    st.caption(item["explanation"])
                    st.divider()
            if stage == 1:
                st.success("Stage 2 is now unlocked. Select Stage 2 above to begin.")

    st.subheader("Previous attempts")
    results = get_test_results(user["id"])
    if results:
        history = pd.DataFrame(results)
        st.dataframe(history.drop(columns=["id"], errors="ignore"), width="stretch", hide_index=True)
        labels = {r["id"]: f"Attempt #{r['id']} · {stage_labels.get(r.get('stage', 1), 'Stage 1')} · {r['score']}/{r['total']} · {r['taken_at']}" for r in results}
        chosen_id = st.selectbox("View saved answer review", list(labels), format_func=lambda x: labels[x], key="review_attempt_choice")
        saved_review = get_test_review(chosen_id, user["id"])
        if saved_review:
            with st.expander("Open detailed answer review", expanded=False):
                for item in saved_review:
                    st.markdown(
                        f"**Q{item['question_no']}. "
                        f"[{item['category']}] {item['question']}**"
                    )

                    st.write(f"Your answer: {item['selected_answer']}")
                    st.write(f"Correct answer: {item['correct_answer']}")

                    st.caption(item['explanation'])

                    if item['is_correct']:
                        st.success("Correct")
                    else:
                        st.error("Incorrect")

                    st.divider()
        else:
            st.caption("Detailed review is not available for older attempts made before answer-review saving was added.")
    else:
        st.caption("No attempts yet. Complete Stage 1 to get started.")

def career_page(user):
    st.title("🧭 Career Guidance")
    st.write("Select one or more interest areas. Suggestions are rule-based starting points, not a formal psychometric assessment.")
    areas=list(CAREERS.keys())
    selected=st.multiselect("Choose your interest areas", areas)
    if st.button("Generate career recommendations", type="primary"):
        if not selected: st.warning("Select at least one interest area.")
        else:
            seen=set()
            for area in selected:
                st.subheader(area)
                cols=st.columns(2)
                for i,(title,desc,skills) in enumerate(CAREERS[area]):
                    if title in seen: continue
                    seen.add(title)
                    with cols[i%2]:
                        with st.container(border=True):
                            st.markdown(f"### {title}"); st.write(desc); st.markdown(f"**Skills to develop:** {skills}")
    st.subheader("Career preparation checklist")
    for item in ["Build 2–3 practical projects","Create a one-page resume","Practise aptitude and communication","Create a professional portfolio","Speak with faculty, mentors or professionals"]: st.checkbox(item, key="career_"+item)

def courses_page():
    st.title("📚 Course Information")
    rows=get_rows("courses"); query=st.text_input("Search by course name or field")
    if query: rows=[r for r in rows if query.lower() in (r["name"]+" "+r["field"]+" "+r["description"]).lower()]
    if rows:
        for r in rows:
            with st.container(border=True):
                st.markdown(f"### {r['name']}"); st.caption(f"{r['field']} • {r['duration']}"); st.write(f"**Eligibility:** {r['eligibility']}"); st.write(r['description'])
    else: st.info("No matching courses found.")

def scholarships_page(user):
    st.title("🎓 Scholarship Information")
    income=st.number_input("Annual family income (₹)",0,10000000,200000,step=10000)
    marks=st.number_input("Your percentage / marks",0.0,100.0,float(user["marks"]),step=1.0)
    rows=get_rows("scholarships"); eligible=[r for r in rows if marks>=r["min_marks"] and income<=r["max_income"]]
    st.subheader("Potential matches (basic filter only)")
    if eligible:
        for r in eligible:
            with st.container(border=True):
                st.markdown(f"### {r['name']}"); st.write(f"**Provider:** {r['provider']}"); st.write(f"**Reference criteria:** minimum marks {r['min_marks']}% • maximum income ₹{r['max_income']:,.0f}"); st.write(f"**Deadline/status:** {r['deadline']}"); st.write(r['description']); st.link_button("Open official portal",r["link"])
    else: st.info("No reference records match these basic criteria.")
    st.warning("This filter is not an eligibility decision. Check category, state, course, institution, income certificate and current deadline requirements on the official portal.")

def placements_page():
    st.title("💼 Jobs & Internship Information")
    rows=get_rows("placements"); kind=st.selectbox("Opportunity type",["All","Job","Internship"])
    if kind!="All": rows=[r for r in rows if r["type"]==kind]
    if rows:
        for r in rows:
            with st.container(border=True):
                st.markdown(f"### {r['company']} — {r['role']}"); st.caption(f"{r['type']} • Package/stipend: {r['package']}"); st.write(f"**Eligibility:** {r['eligibility']}"); st.write(f"**Deadline/status:** {r['deadline']}"); st.write(r['description']); st.link_button("Visit website",r["link"])
    else: st.info("No records available for this filter.")
    st.subheader("Interview preparation")
    for tip in ["Read the role description carefully.","Practise aptitude and core technical concepts.","Prepare a concise self-introduction.","Be ready to explain your projects.","Ask relevant questions and communicate clearly."]: st.write("• "+tip)

def profile_page(user):
    st.title("👤 My Profile")
    a,b=st.columns(2)
    with a:
        st.write(f"**Name:** {user['name']}"); st.write(f"**Email:** {user['email']}"); st.write(f"**Education:** {user['education']}")
    with b:
        st.write(f"**Marks:** {user['marks']}%"); st.write(f"**Interests:** {user['interests'] or 'Not provided'}")
    st.subheader("Aptitude history"); results=get_test_results(user["id"])
    if results: st.dataframe(pd.DataFrame(results),width="stretch",hide_index=True)
    else: st.caption("No attempts yet.")

# ---------- Admin ----------
def admin_page():
    st.title("🛠️ Administrator Dashboard")
    counts=get_counts(); cols=st.columns(4)
    for col,label,key in zip(cols,["Students","Courses","Scholarships","Opportunities"],["students","courses","scholarships","placements"]): col.metric(label,counts[key])
    students=get_all_students()
    if students:
        st.subheader("Student overview")
        st.dataframe(pd.DataFrame(students),width="stretch",hide_index=True)
        with st.expander("Remove a student account"):
            options={f"{s['name']} — {s['email']} (ID {s['id']})":s['id'] for s in students}
            chosen=st.selectbox("Select student",list(options))
            if st.button("Delete selected student",type="secondary"):
                delete_student(options[chosen]); st.success("Student account deleted."); st.rerun()
    tabs=st.tabs(["Add course","Add scholarship","Add opportunity","Manage records","Aptitude summary"])
    with tabs[0]:
        with st.form("admin_course"):
            name=st.text_input("Course name"); field=st.text_input("Field/category"); eligibility=st.text_area("Eligibility"); duration=st.text_input("Duration"); description=st.text_area("Description")
            if st.form_submit_button("Add course"):
                if all(x.strip() for x in [name,field,eligibility,duration,description]): add_course(name,field,eligibility,duration,description); st.success("Course added."); st.rerun()
                else: st.error("Complete all fields.")
    with tabs[1]:
        with st.form("admin_scholarship"):
            name=st.text_input("Scholarship name"); provider=st.text_input("Provider"); min_marks=st.number_input("Minimum marks (%)",0.0,100.0,50.0); max_income=st.number_input("Maximum annual income (₹)",0,10000000,500000,step=10000); deadline=st.text_input("Deadline/status"); link=st.text_input("Official HTTPS URL"); description=st.text_area("Description")
            if st.form_submit_button("Add scholarship"):
                if all(x.strip() for x in [name,provider,deadline,description]) and link.startswith("https://"): add_scholarship(name,provider,min_marks,max_income,deadline,link,description); st.success("Scholarship added."); st.rerun()
                else: st.error("Complete all fields and provide an HTTPS URL.")
    with tabs[2]:
        with st.form("admin_placement"):
            company=st.text_input("Company/provider"); role=st.text_input("Role"); type_=st.selectbox("Type",["Job","Internship"]); eligibility=st.text_area("Eligibility"); package=st.text_input("Package/stipend"); deadline=st.text_input("Deadline/status"); link=st.text_input("Official HTTPS URL"); description=st.text_area("Description")
            if st.form_submit_button("Add opportunity"):
                if all(x.strip() for x in [company,role,eligibility,package,deadline,description]) and link.startswith("https://"): add_placement(company,role,type_,eligibility,package,deadline,link,description); st.success("Opportunity added."); st.rerun()
                else: st.error("Complete all fields and provide an HTTPS URL.")
    with tabs[3]:
        for label,table in [("Courses","courses"),("Scholarships","scholarships"),("Opportunities","placements")]:
            st.markdown(f"#### {label}"); records=get_rows(table)
            if records:
                st.dataframe(pd.DataFrame(records),width="stretch",hide_index=True)
                opts={f"{r.get('name',r.get('company','Record'))} (ID {r['id']})":r['id'] for r in records}
                selected=st.selectbox(f"Select {label.lower()} record to delete",list(opts),key=f"delete_{table}")
                if st.button(f"Delete selected {label.lower()} record",key=f"delete_btn_{table}"):
                    delete_record(table,opts[selected]); st.success("Record deleted."); st.rerun()
            else: st.caption("No records.")
    with tabs[4]:
        results=get_all_test_results()
        if results:
            df=pd.DataFrame(results); st.dataframe(df,width="stretch",hide_index=True)
            st.metric("Average score",f"{df['percentage'].mean():.1f}%")
            st.bar_chart(df.groupby("student")["percentage"].mean())
        else: st.info("No aptitude test attempts recorded yet.")

def main():
    if st.session_state.user is None:
        show_auth(); return
    user=st.session_state.user
    with st.sidebar:
        st.title("🎓 CareerPath")
        selected_theme = st.radio("Appearance", ["Light", "Dark"], horizontal=True,
                                  index=0 if st.session_state.theme_mode == "Light" else 1,
                                  key="appearance_choice")
        if selected_theme != st.session_state.theme_mode:
            st.session_state.theme_mode = selected_theme
            st.rerun()
        st.session_state.language=st.selectbox(tr("lang"),["English","ಕನ್ನಡ"],index=0 if st.session_state.language=="English" else 1,key="side_language")
        st.caption(f"Signed in: {user['name']}")
        is_admin=user["email"]=="admin@careerpath.com"
        if is_admin: page=st.radio("Navigation",[tr("home"),tr("admin")])
        else: page=st.radio("Navigation",[tr("home"),tr("apt"),tr("career"),tr("courses"),tr("scholar"),tr("placements"),tr("profile")])
        st.divider()
        if st.button(tr("logout"),width="stretch"): logout()
    mapping={tr("home"):home_page,tr("apt"):aptitude_page,tr("career"):career_page,tr("courses"):courses_page,tr("scholar"):scholarships_page,tr("placements"):placements_page,tr("profile"):profile_page,tr("admin"):admin_page}
    target=mapping[page]
    if target in (home_page,aptitude_page,career_page,scholarships_page,profile_page): target(user)
    elif target is admin_page: target()
    else: target()

main()
