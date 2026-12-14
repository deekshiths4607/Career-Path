import re
import pandas as pd
import streamlit as st
from database import (init_db, register_user, authenticate, get_rows, add_course,
    add_scholarship, add_placement, save_test_result, get_test_results,
    get_counts, get_all_students, delete_record, delete_student,
    get_all_test_results, get_completed_stages, save_test_review, get_test_review, get_connection)

st.set_page_config(page_title="CareerPath | Student Guidance", page_icon="🎓", layout="wide")
init_db()

# Light-only theme for clear contrast and readable content.
page_bg, panel_bg, text_color, muted, border = "#f4f7fb", "#ffffff", "#17243b", "#64748b", "#e3eaf3"
input_bg, metric_bg = "#ffffff", "#ffffff"
st.markdown(f"""
<style>
:root {{ color-scheme: light !important; }}
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"],
[data-testid="stMain"], [data-testid="stHeader"], [data-testid="stSidebar"],
[data-testid="stBottom"], .stApp {{
    color-scheme: light !important;
    background-color: #f4f7fb !important;
    color: #17243b !important;
}}
[data-testid="stSidebar"] {{ background-color: #ffffff !important; }}
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"],
[data-testid="stCaptionContainer"], label, p, li, h1, h2, h3, h4, h5, h6 {{
    color: #17243b;
}}
input, textarea, [data-baseweb="select"], [data-baseweb="input"] {{
    color-scheme: light !important;
    background-color: #ffffff !important;
    color: #17243b !important;
}}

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
    "English": {"login":"Login", "register":"Create student account", "email":"Email address", "password":"Password", "home":"Home", "apt":"Aptitude Test", "career":"Career Guidance", "courses":"Course Information", "scholar":"Scholarship Alerts", "placements":"Placement Information", "profile":"My Profile", "admin":"Admin Dashboard", "leetcode":"LeetCode Practice", "logout":"Logout", "welcome":"Your next step starts here", "lang":"Language"},
    "ಕನ್ನಡ": {"login":"ಲಾಗಿನ್", "register":"ವಿದ್ಯಾರ್ಥಿ ಖಾತೆ ರಚಿಸಿ", "email":"ಇಮೇಲ್ ವಿಳಾಸ", "password":"ಪಾಸ್‌ವರ್ಡ್", "home":"ಮುಖಪುಟ", "apt":"ಅಭಿರುಚಿ ಪರೀಕ್ಷೆ", "career":"ವೃತ್ತಿ ಮಾರ್ಗದರ್ಶನ", "courses":"ಕೋರ್ಸ್ ಮಾಹಿತಿ", "scholar":"ವಿದ್ಯಾರ್ಥಿವೇತನ ಮಾಹಿತಿ", "placements":"ಉದ್ಯೋಗ ಮಾಹಿತಿ", "profile":"ನನ್ನ ಪ್ರೊಫೈಲ್", "admin":"ನಿರ್ವಾಹಕ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್", "leetcode":"LeetCode ಅಭ್ಯಾಸ", "logout":"ಲಾಗ್‌ಔಟ್", "welcome":"ನಿಮ್ಮ ಮುಂದಿನ ಹೆಜ್ಜೆ ಇಲ್ಲಿಂದ ಪ್ರಾರಂಭವಾಗುತ್ತದೆ", "lang":"ಭಾಷೆ"}
}
def tr(key): return T[st.session_state.language].get(key, key)
def logout():
    st.session_state.user = None
    st.rerun()

# Each stage contains equal numbers of Numerical, Logical and Verbal questions.
STAGE_QUESTION_BANKS = {
    1: [
        ("Numerical", "What is 15% of 200?", ["20", "25", "30", "35"], "30", "15% × 200 = 30."),
        ("Numerical", "A pen costs ₹12. What is the cost of 5 pens?", ["₹50", "₹55", "₹60", "₹65"], "₹60", "12 × 5 = ₹60."),
        ("Numerical", "Find the average of 10, 20 and 30.", ["15", "20", "25", "30"], "20", "(10 + 20 + 30) ÷ 3 = 20."),
        ("Numerical", "What is 3/4 of 40?", ["20", "25", "30", "35"], "30", "40 × 3/4 = 30."),
        ("Numerical", "A train travels 60 km in 1 hour. How far in 3 hours at the same speed?", ["120 km", "150 km", "180 km", "200 km"], "180 km", "Distance = speed × time = 60 × 3."),
        ("Logical", "Find the next number: 2, 4, 8, 16, __", ["20", "24", "30", "32"], "32", "Each number is doubled."),
        ("Logical", "Which is the odd one out?", ["Rose", "Lotus", "Mango", "Lily"], "Mango", "Mango is a fruit; the others are flowers."),
        ("Logical", "If all cats are animals, which statement must be true?", ["All animals are cats", "Every cat is an animal", "No cats are animals", "All animals are pets"], "Every cat is an animal", "This repeats the given condition."),
        ("Logical", "Complete the pattern: A, C, E, G, __", ["H", "I", "J", "K"], "I", "The pattern skips one letter each time."),
        ("Logical", "Ravi is older than Sam. Sam is older than Kim. Who is youngest?", ["Ravi", "Sam", "Kim", "Cannot say"], "Kim", "Ravi > Sam > Kim in age."),
        ("Verbal", "Choose the synonym of 'happy'.", ["Sad", "Joyful", "Angry", "Tired"], "Joyful", "Happy means joyful."),
        ("Verbal", "Choose the antonym of 'ancient'.", ["Old", "Historic", "Modern", "Past"], "Modern", "Modern is the opposite of ancient."),
        ("Verbal", "Choose the correctly spelt word.", [" recieve", "receive", "receeve", "receve"], "receive", "Receive is the correct spelling."),
        ("Verbal", "Complete: They ___ playing cricket.", ["is", "am", "are", "was"], "are", "The plural subject 'They' takes 'are'."),
        ("Verbal", "What does 'brief' mean?", ["Short", "Loud", "Late", "Wide"], "Short", "Brief means short in duration or length."),
    ],
    2: [
        ("Numerical", "A sum of ₹4000 earns ₹800 simple interest in 2 years. Find the annual rate.", ["8%", "10%", "12%", "15%"], "10%", "Rate = (800 × 100)/(4000 × 2) = 10%."),
        ("Numerical", "An item marked ₹1500 is discounted by 20%. Find its selling price.", ["₹1100", "₹1150", "₹1200", "₹1250"], "₹1200", "20% of 1500 = 300; 1500 − 300 = 1200."),
        ("Numerical", "The ratio of boys to girls is 3:5 in a class of 40. How many are boys?", ["12", "15", "20", "25"], "15", "Boys = 3/8 × 40 = 15."),
        ("Numerical", "A car covers 150 km in 3 hours. Find its average speed.", ["40 km/h", "45 km/h", "50 km/h", "60 km/h"], "50 km/h", "Speed = 150 ÷ 3 = 50 km/h."),
        ("Numerical", "Find the compound amount on ₹1000 at 10% for 2 years, compounded annually.", ["₹1100", "₹1200", "₹1210", "₹1220"], "₹1210", "1000 × 1.1 × 1.1 = ₹1210."),
        ("Logical", "Find the next number: 5, 11, 23, 47, __", ["89", "93", "95", "97"], "95", "Multiply by 2 and add 1."),
        ("Logical", "If TABLE is coded as UBCMF, how is CHAIR coded?", ["DIBJS", "DIBIR", "BGAHQ", "EJCKT"], "DIBJS", "Each letter is replaced by the next alphabet letter."),
        ("Logical", "A person is 8th from the left and 12th from the right. How many people are in the row?", ["18", "19", "20", "21"], "19", "Total = 8 + 12 − 1 = 19."),
        ("Logical", "If yesterday was Monday, what day will it be the day after tomorrow?", ["Tuesday", "Wednesday", "Thursday", "Friday"], "Thursday", "Today is Tuesday; the day after tomorrow is Thursday."),
        ("Logical", "Find the missing number: 4, 9, 16, 25, __", ["30", "32", "36", "49"], "36", "These are squares: 2², 3², 4², 5², 6²."),
        ("Verbal", "Choose the synonym of 'reluctant'.", ["Willing", "Unwilling", "Excited", "Certain"], "Unwilling", "Reluctant means unwilling or hesitant."),
        ("Verbal", "Choose the antonym of 'generous'.", ["Kind", "Helpful", "Selfish", "Giving"], "Selfish", "Selfish is the opposite of generous."),
        ("Verbal", "Choose the correctly spelt word.", ["Accomodation", "Accommodation", "Acommodation", "Accommadation"], "Accommodation", "Accommodation is the correct spelling."),
        ("Verbal", "Complete: Neither the teacher nor the students ___ absent.", ["was", "is", "were", "has"], "were", "The verb agrees with the nearer plural subject, students."),
        ("Verbal", "Choose the meaning of 'accurate'.", ["Exact", "Careless", "Unclear", "Rapid"], "Exact", "Accurate means exact or correct."),
    ],
    3: [
        ("Numerical", "A and B can finish a task in 12 and 18 days respectively. How long together?", ["6 days", "7.2 days", "8 days", "9 days"], "7.2 days", "Combined rate = 1/12 + 1/18 = 5/36; time = 36/5 = 7.2 days."),
        ("Numerical", "A price is increased by 25% and then reduced by 20%. What is the net change?", ["5% increase", "No change", "5% decrease", "10% increase"], "No change", "100 becomes 125, then 125 × 0.8 = 100."),
        ("Numerical", "The average of 6 numbers is 18. If 28 is removed, what is the average of the remaining five?", ["16", "18", "20", "22"], "16", "Total = 108; remaining total = 80; average = 80/5 = 16."),
        ("Numerical", "A sum doubles in 8 years at simple interest. What is the annual rate?", ["10%", "12.5%", "15%", "20%"], "12.5%", "Interest equals principal in 8 years; rate = 100/8 = 12.5%."),
        ("Numerical", "A shopkeeper buys an item for ₹800 and sells it for ₹920. Find the profit percentage.", ["10%", "12%", "15%", "20%"], "15%", "Profit = 120; profit % = 120/800 × 100 = 15%."),
        ("Logical", "Find the next number: 2, 6, 12, 20, 30, __", ["36", "40", "42", "44"], "42", "Differences are 4, 6, 8, 10, then 12."),
        ("Logical", "All engineers are graduates. Some graduates are artists. Which conclusion is certain?", ["All engineers are artists", "Some artists are engineers", "All engineers are graduates", "No graduates are engineers"], "All engineers are graduates", "Only the first statement is directly guaranteed."),
        ("Logical", "In a code, NORTH is written as OPSUI. How is SOUTH written?", ["TPVUI", "RNTUG", "TPVTH", "TQVUI"], "TPVUI", "Each letter is shifted forward by one."),
        ("Logical", "Five people stand in a line. P is before Q, R is after Q, and S is before P. Who is definitely before R?", ["Only Q", "P and Q", "S, P and Q", "Only S"], "S, P and Q", "The order constraints give S before P before Q before R."),
        ("Logical", "A clock shows 3:00. What is the angle between its hands?", ["60°", "75°", "90°", "120°"], "90°", "At 3:00 the hands are perpendicular."),
        ("Verbal", "Choose the synonym of 'mitigate'.", ["Worsen", "Reduce", "Ignore", "Delay"], "Reduce", "Mitigate means to make less severe or reduce."),
        ("Verbal", "Choose the antonym of 'obscure'.", ["Hidden", "Unclear", "Famous", "Vague"], "Famous", "In this context, obscure means not well-known; famous is its opposite."),
        ("Verbal", "Complete: If I ___ enough time, I would learn another language.", ["have", "had", "has", "having"], "had", "The second conditional uses 'if + past simple'."),
        ("Verbal", "Choose the sentence with correct grammar.", ["She don't like tea.", "She doesn't likes tea.", "She doesn't like tea.", "She not like tea."], "She doesn't like tea.", "After 'doesn't', use the base verb 'like'."),
        ("Verbal", "What does the idiom 'once in a blue moon' mean?", ["Every day", "Very rarely", "At night", "Unexpectedly"], "Very rarely", "The idiom means something happens very rarely."),
    ],
}

CAREERS = {
 "Programming": [("Software Developer","Build software products and services.","Python, Java, C++, DSA, Git"),("Web Developer","Create websites and web applications.","HTML, CSS, JavaScript, React, APIs"),("Mobile App Developer","Build Android and iOS applications.","Kotlin, Swift, Flutter, Dart"),("Game Developer","Create games and interactive experiences.","C#, C++, Unity, Unreal"),("Backend Developer","Build server-side systems and APIs.","Python, Java, SQL, REST, databases"),("Frontend Developer","Build accessible user interfaces.","JavaScript, TypeScript, React, CSS"),("Full-Stack Developer","Work across frontend and backend systems.","JavaScript, APIs, SQL, deployment"),("Embedded Systems Engineer","Develop software for connected devices.","C/C++, microcontrollers, RTOS"),("DevOps Engineer","Automate software delivery and operations.","Linux, Docker, CI/CD, cloud"),("QA Automation Engineer","Design automated software tests.","Python/Java, Selenium, testing"),("Solutions Architect","Design scalable software solutions.","Architecture, cloud, APIs, security")],
 "Data & AI": [("Data Analyst","Turn data into business insights.","SQL, Excel, Python, Power BI"),("Data Scientist","Build statistical and predictive models.","Python, statistics, ML, SQL"),("Machine Learning Engineer","Deploy machine-learning systems.","Python, ML, MLOps, APIs"),("AI Engineer","Build AI-powered applications.","Python, LLMs, evaluation, APIs"),("NLP Engineer","Work on language and text systems.","Python, NLP, transformers"),("Computer Vision Engineer","Build image and video intelligence systems.","Python, OpenCV, deep learning"),("Data Engineer","Build reliable data pipelines.","SQL, Python, Spark, warehouses"),("MLOps Engineer","Operate and monitor ML systems.","Docker, MLflow, cloud, CI/CD"),("Business Intelligence Developer","Create dashboards and reporting systems.","SQL, Power BI, Tableau"),("AI Research Assistant","Explore and evaluate AI methods.","Maths, Python, research methods"),("Analytics Engineer","Transform data for analytics teams.","SQL, dbt, testing, warehouses")],
 "Security & Networks": [("Cybersecurity Analyst","Monitor and protect digital systems.","Networking, Linux, SIEM"),("Cloud Engineer","Deploy and maintain cloud infrastructure.","Linux, AWS/Azure, scripting"),("Network Engineer","Design and troubleshoot networks.","TCP/IP, routing, switching"),("Penetration Tester","Assess systems with authorised security tests.","Web security, Linux, ethical testing"),("Security Operations Analyst","Investigate security alerts and incidents.","SIEM, incident response"),("Cloud Security Engineer","Secure cloud platforms and workloads.","IAM, cloud security, networking"),("Digital Forensics Analyst","Analyse digital evidence lawfully.","Forensics tools, operating systems"),("Application Security Engineer","Improve software security.","Secure coding, threat modelling"),("Identity and Access Specialist","Manage identity and access controls.","IAM, SSO, directory services"),("Network Security Engineer","Protect enterprise networks.","Firewalls, VPN, IDS/IPS"),("GRC Analyst","Support governance, risk and compliance.","Risk, audits, security frameworks")],
 "Design & Media": [("UI/UX Designer","Design useful digital experiences.","Figma, research, prototyping"),("Graphic Designer","Create visual communication.","Typography, layout, Illustrator"),("Product Designer","Shape end-to-end product experiences.","UX research, Figma, systems thinking"),("Motion Graphics Designer","Create animated visual content.","After Effects, storytelling"),("3D Artist","Create 3D assets and scenes.","Blender, modelling, lighting"),("Game UI Designer","Design interfaces for games.","Figma, game UX, visual design"),("Video Editor","Edit video for digital platforms.","Premiere Pro, storytelling"),("Content Designer","Make product content clear and usable.","UX writing, content strategy"),("Brand Designer","Build consistent brand identities.","Identity systems, typography"),("Interaction Designer","Design interactive behaviours.","Prototyping, interaction patterns"),("Creative Technologist","Combine code and creative experiences.","Web, creative coding, design")],
 "Business & Finance": [("Business Analyst","Translate business needs into solutions.","Excel, SQL, documentation"),("Financial Analyst","Analyse financial information.","Accounting, Excel, modelling"),("Digital Marketing Specialist","Plan measurable online campaigns.","SEO, analytics, content"),("Product Manager","Guide product strategy and delivery.","Research, prioritisation, communication"),("Project Coordinator","Coordinate project delivery.","Planning, reporting, collaboration"),("Investment Research Associate","Research markets and companies.","Finance, valuation, research"),("Risk Analyst","Identify and assess business risks.","Statistics, risk methods"),("Operations Analyst","Improve operational processes.","Excel, SQL, process mapping"),("Management Consultant","Help organisations solve business problems.","Analysis, presentations, research"),("FinTech Associate","Support technology-enabled financial services.","Finance, APIs, data"),("Supply Chain Analyst","Improve supply and logistics decisions.","Forecasting, Excel, analytics")],
 "Science & Education": [("Research Assistant","Support experiments and research.","Research methods, statistics"),("Teacher / Learning Designer","Create learning experiences.","Subject knowledge, pedagogy"),("Biotechnology Associate","Support laboratory workflows.","Biology, lab practices"),("Bioinformatics Analyst","Analyse biological data computationally.","Python, biology, statistics"),("Environmental Analyst","Study environmental measurements and impacts.","Science, GIS, data"),("Clinical Data Associate","Support clinical research data quality.","Documentation, data management"),("Science Communicator","Explain science to broad audiences.","Writing, research, media"),("EdTech Specialist","Support technology-enabled learning.","LMS, instructional design"),("Laboratory Technician","Perform routine laboratory procedures.","Lab safety, measurement"),("Quality Control Analyst","Check products and processes against standards.","Testing, documentation"),("GIS Analyst","Analyse geographic information.","GIS, spatial data, mapping")],
 "People & Communication": [("Technical Writer","Explain technical products clearly.","Writing, research, documentation"),("HR Specialist","Support recruitment and people processes.","Communication, HR basics"),("Recruiter","Find and assess candidates.","Sourcing, interviewing"),("Learning and Development Specialist","Plan employee learning programmes.","Facilitation, instructional design"),("Customer Success Associate","Help customers achieve product outcomes.","Communication, product knowledge"),("Public Relations Associate","Manage organisational communication.","Writing, media relations"),("Community Manager","Build and support communities.","Engagement, moderation"),("Corporate Communications Executive","Coordinate internal and external messaging.","Writing, planning"),("Talent Acquisition Analyst","Use data to improve hiring.","Analytics, recruiting systems"),("Training Coordinator","Organise training activities.","Scheduling, communication"),("UX Researcher","Study user needs and behaviours.","Interviews, usability research")]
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
            education = st.selectbox("Current education / ಪ್ರಸ್ತುತ ಶಿಕ್ಷಣ", ["Undergraduate","Postgraduate","Other"])
            cgpa = st.number_input("Current CGPA (0–10)", 0.0, 10.0, 7.0, step=0.1)
            backlogs = st.radio("Do you currently have any active backlogs?", ["No", "Yes"], horizontal=True)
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
                    ok, msg = register_user(name, email, password, education, cgpa, interests, backlogs == "Yes")
                    (st.success if ok else st.error)(msg)

# ---------- Student pages ----------
def navigate_to(destination):
    """Select a page from a home dashboard shortcut, respecting the UI language."""
    key_by_english_label = {
        "Home": "home", "Aptitude Test": "apt", "Career Guidance": "career",
        "Course Information": "courses", "Scholarship Alerts": "scholar",
        "Placement Information": "placements", "My Profile": "profile",
        "LeetCode Practice": "leetcode", "Admin Dashboard": "admin"
    }
    st.session_state.navigation_choice = tr(key_by_english_label[destination])


def home_page(user):
    counts = get_counts()
    st.markdown(f'<div class="hero"><h1>Welcome, {user["name"]} 👋</h1><p>{tr("welcome")} — explore opportunities and build your career plan.</p></div>', unsafe_allow_html=True)
    scholarship_notices = get_rows("scholarships")
    placement_notices = get_rows("placements")
    eligible_placement_notices = placement_notices if float(user.get("cgpa",0)) >= 8.0 and not bool(user.get("backlogs",0)) else []
    with st.expander(f"🔔 Notifications · {len(scholarship_notices)+len(eligible_placement_notices)} updates", expanded=True):
        st.markdown("**🎓 Scholarships and opportunities**")
        if scholarship_notices:
            for n in scholarship_notices[:8]:
                st.markdown(f"- **{n['name']}** — {n['provider']} · {n['deadline']} · [Details]({n['link']})")
        else: st.caption("No scholarship updates yet.")
        st.markdown("**💼 Placement and internship notifications**")
        if eligible_placement_notices:
            for n in eligible_placement_notices[:8]:
                st.markdown(f"- **{n['company']} — {n['role']}** ({n['type']}) · {n['deadline']} · [Details]({n['link']})")
        elif placement_notices:
            st.caption("Opportunities are available, but placement alerts require CGPA 8.0+ and no active backlogs. Browse all listings in Placement Information.")
        else: st.caption("No placement updates yet.")
        st.markdown("**💻 LeetCode problem updates**")
        st.caption("New curated practice problems are available in LeetCode Practice. Open that section to see the latest problem list.")
    a,b,c,d = st.columns(4)
    a.metric("Courses", counts["courses"]); b.metric("Scholarships", counts["scholarships"]); c.metric("Opportunities", counts["placements"]); d.metric("Your test attempts", len(get_test_results(user["id"])))
    st.subheader("Explore CareerPath")
    cards = [
        ("🧠 Aptitude Test", "", "Practise numerical, logical and verbal reasoning across 3 stages.", "Aptitude Test"),
        ("🧭 Career Guidance", "", "Explore 70+ career paths across 7 interest areas.", "Career Guidance"),
        ("📚 Courses", "", "Search course options and eligibility information.", "Course Information"),
        ("🎓 Scholarships", "", "Filter reference schemes using basic criteria.", "Scholarship Alerts"),
        ("💼 Opportunities", "", "Explore job and internship reference links.", "Placement Information"),
        ("💻 LeetCode", "", "Practise coding problems by topic and track your progress.", "LeetCode Practice"),
    ]
    cols = st.columns(3)
    for i, (title, _unused, desc, destination) in enumerate(cards):
        with cols[i % 3]:
            with st.container(border=True):
                st.markdown(f"### {title}")
                st.write(desc)
                st.button("Open section →", key=f"home_open_{i}", use_container_width=True,
                          on_click=navigate_to, args=(destination,))
    if float(user.get("cgpa", 0)) >= 8.0 and not bool(user.get("backlogs", 0)):
        notices=get_rows("placements")
        if notices:
            st.subheader("🔔 Placement notifications")
            st.success(f"{len(notices)} job/internship listing(s) match the current student filter: CGPA 8.0+ and no active backlogs.")
            for notice in notices[:5]:
                st.markdown(f"**{notice['company']} — {notice['role']}** · {notice['type']} · [View opportunity]({notice['link']})")
    st.caption("Prototype information may be illustrative. Verify eligibility, deadlines and openings on official websites.")

def make_assessment_set(stage, set_name):
    """Return 45 checked questions: 15 Numerical, 15 Logical, 15 Verbal."""
    seed = (stage - 1) * 4 + (ord(set_name) - 65)
    bank = []

    # Numerical questions use exact arithmetic and include the correct option.
    numerical = [
        ("A library has {a} shelves with {b} books on each shelf. How many books are there?", lambda n: (20+n, 3+n%5, (20+n)*(3+n%5), "Multiply the number of shelves by books per shelf."), "product"),
        ("What is {p}% of {a}?", lambda n: (None, None, (100+5*n)*(p:=10+5*(n%5))//100, "Multiply the number by the percentage and divide by 100."), "percent"),
        ("A class has {a} boys and {b} girls. What fraction are girls?", lambda n: (12+n%8, 15+n%7, None, "Divide the number of girls by the total number of students."), "fraction"),
        ("Find the mean of {a}, {b} and {c}.", lambda n: (10+n, 14+n, 18+n, None, "Add all three values and divide by 3."), "average"),
        ("A train travels at {a} km/h for {b} hours. Find the distance.", lambda n: (35+n, 2+n%4, None, "Distance = speed × time."), "distance"),
        ("A shirt marked ₹{a} is discounted by {p}%. Find the discount amount.", lambda n: (400+20*n, 10+5*(n%5), None, "Discount = marked price × discount rate ÷ 100."), "discount"),
        ("A sum of ₹{a} earns {p}% simple interest in one year. Find the interest.", lambda n: (500+50*n, 4+n%5, None, "Simple interest for one year = principal × rate ÷ 100."), "interest"),
        ("If {a} workers complete a task in {b} days, how many worker-days are required?", lambda n: (4+n%5, 6+n%4, None, "Worker-days = workers × days."), "work"),
        ("A product costs ₹{a} and is sold for ₹{b}. Find the profit.", lambda n: (120+10*n, 160+10*n, None, "Profit = selling price − cost price."), "profit"),
        ("Simplify the ratio {a}:{b}.", lambda n: (6+2*n, 9+3*n, None, "Divide both terms by their greatest common divisor."), "ratio"),
        ("A number is increased from {a} to {b}. What is the increase?", lambda n: (30+3*n, 50+4*n, None, "Increase = new value − original value."), "increase"),
        ("A tank holds {a} litres. If {p}% is filled, how many litres are in it?", lambda n: (200+20*n, 25+5*(n%4), None, "Filled quantity = capacity × percentage ÷ 100."), "capacity"),
        ("Convert {a} minutes into hours and minutes.", lambda n: (75+5*n, None, None, "Divide minutes by 60; the quotient is hours and remainder is minutes."), "time"),
        ("A shop sells {a} notebooks at ₹{b} each. Find the total cost.", lambda n: (5+n%8, 18+2*n, None, "Total cost = quantity × price per notebook."), "cost"),
        ("A student scores {a} marks out of {b}. What percentage is this?", lambda n: (30+5*n, 50+10*n, None, "Percentage = marks obtained ÷ total marks × 100."), "score"),
    ]
    for i,(template,fn,kind) in enumerate(numerical):
        n=seed*3+i
        if kind=="product":
            a,b,ans,ex=fn(n); q=template.format(a=a,b=b); correct=str(ans)
        elif kind=="percent":
            a=None;b=None; _,_,ans,ex=fn(n); p=10+5*(n%5); base=100+5*n; q=template.format(p=p,a=base); correct=str(ans)
        elif kind=="fraction":
            a,b,_,ex=fn(n); total=a+b; q=template.format(a=a,b=b); correct=f"{b}/{total}"
        elif kind=="average":
            a,b,c,_,ex=fn(n); ans=(a+b+c)//3; q=template.format(a=a,b=b,c=c); correct=str(ans)
        elif kind=="distance":
            a,b,_,ex=fn(n); q=template.format(a=a,b=b); correct=f"{a*b} km"
        elif kind=="discount":
            a,p,*_=fn(n); ans=a*p//100; q=template.format(a=a,p=p); correct=f"₹{ans}"
        elif kind=="interest":
            a,p,*_=fn(n); ans=a*p//100; q=template.format(a=a,p=p); correct=f"₹{ans}"
        elif kind=="work":
            a,b,*_=fn(n); ans=a*b; q=template.format(a=a,b=b); correct=str(ans)
        elif kind=="profit":
            a,b,*_=fn(n); ans=b-a; q=template.format(a=a,b=b); correct=f"₹{ans}"
        elif kind=="ratio":
            import math
            a,b,*_=fn(n); g=math.gcd(a,b); q=template.format(a=a,b=b); correct=f"{a//g}:{b//g}"
        elif kind=="increase":
            a,b,*_=fn(n); correct=str(b-a); q=template.format(a=a,b=b)
        elif kind=="capacity":
            a,p,*_=fn(n); ans=a*p//100; q=template.format(a=a,p=p); correct=f"{ans} litres"
        elif kind=="time":
            a=fn(n)[0]; q=template.format(a=a); correct=f"{a//60} hour(s) {a%60} minute(s)"
        elif kind=="cost":
            a,b,*_=fn(n); q=template.format(a=a,b=b); correct=f"₹{a*b}"
        else:
            a,b,*_=fn(n); ans=a/b*100; q=template.format(a=a,b=b); correct=f"{ans:g}%"
        distractors = [correct]
        if correct.startswith("₹"):
            val=int(correct[1:]); distractors += [f"₹{val+10}",f"₹{max(0,val-10)}",f"₹{val+20}"]
        elif correct.endswith(" km"):
            val=int(correct[:-3]); distractors += [f"{val+5} km",f"{val-5} km",f"{val+10} km"]
        elif "/" in correct:
            distractors += [f"{a}/{total}",f"{b}/{total+1}",f"{a}/{total+1}"]
        elif ":" in correct:
            distractors += [f"{a}:{b}",f"{a//g+1}:{b//g}",f"{a//g}:{b//g+1}"]
        elif correct.endswith("%"):
            val=float(correct[:-1]); distractors += [f"{val+5:g}%",f"{val-5:g}%",f"{val+10:g}%"]
        elif "hour(s)" in correct:
            distractors += [f"{a//60+1} hour(s) {a%60} minute(s)",f"{a//60} hour(s) {max(0,a%60-5)} minute(s)",f"{a//60+2} hour(s) {a%60} minute(s)"]
        elif correct.endswith(" litres"):
            val=int(correct.split()[0]); distractors += [f"{val+5} litres",f"{val-5} litres",f"{val+10} litres"]
        else:
            val=int(correct); distractors += [str(val+3),str(max(0,val-3)),str(val+7)]
        opts=list(dict.fromkeys(distractors))
        while len(opts)<4: opts.append(f"Option {len(opts)+1}")
        bank.append(("Numerical",q,opts[:4],correct,ex))

    logical_items = [
        ("Find the next number: {a}, {b}, {c}, {d}, __", lambda n: (2+n,5+n,8+n,11+n,14+n,"Add 3 at each step.")),
        ("Find the next number: {a}, {b}, {c}, {d}, __", lambda n: (3+n,6+n,12+n,24+n,48+n,"Each term is multiplied by 2.")),
        ("Find the next number: {a}, {b}, {c}, {d}, __", lambda n: (1+n,4+n,9+n,16+n,25+n,"These are consecutive square numbers.")),
        ("Which is the odd one out: {a}, {b}, {c}, {d}?", lambda n: (2+n,4+n,6+n,9+n,"The first three are even; the last is odd.")),
        ("If CAT is coded as DBU, how is DOG coded?", lambda n: None),
        ("A is older than B. B is older than C. Who is youngest?", lambda n: None),
        ("All engineers are graduates. Ravi is an engineer. What must be true?", lambda n: None),
        ("A person faces north, turns right, then turns right again. Which direction now?", lambda n: None),
        ("Complete the letter series: A, C, E, G, __", lambda n: None),
        ("If yesterday was Monday, what day is tomorrow?", lambda n: None),
        ("Which shape has no sides and no vertices?", lambda n: None),
        ("Arrange from smallest to largest: 0.5, 0.05, 0.505, 0.55. Which is smallest?", lambda n: None),
        ("If 5 machines make 5 parts in 5 minutes, how long will 1 machine take to make 1 part?", lambda n: None),
        ("Some books are novels. All novels are fiction. Which conclusion follows?", lambda n: None),
        ("Find the missing number: 4, 9, 16, 25, __", lambda n: None),
    ]
    for i,(template,fn) in enumerate(logical_items):
        n=seed+i
        if i==0:
            a,b,c,d,ans,ex=fn(n); q=template.format(a=a,b=b,c=c,d=d); correct=str(ans)
        elif i==1:
            a,b,c,d,ans,ex=fn(n); q=template.format(a=a,b=b,c=c,d=d); correct=str(ans)
        elif i==2:
            a,b,c,d,ans,ex=fn(n); q=template.format(a=a,b=b,c=c,d=d); correct=str(ans)
        elif i==3:
            a,b,c,d,ex=fn(n); q=template.format(a=a,b=b,c=c,d=d); correct=str(d)
        else:
            q=template
            logical_answers=[
                ("Eph",["Eph","EOG","CNG","DPH"],"Eph","Each letter is shifted one position forward: D→E, O→P, G→H."),
                ("C",["A","B","C","Cannot determine"],"C","If A is older than B and B older than C, C is youngest."),
                ("Ravi is a graduate",["Ravi is a graduate","All graduates are engineers","Ravi is not an engineer","No conclusion"],"Ravi is a graduate","Ravi belongs to the engineer group, and all engineers are graduates."),
                ("South",["East","West","North","South"],"South","North → right turn = East → right turn = South."),
                ("I",["H","I","J","K"],"I","The sequence advances two letters each time."),
                ("Wednesday",["Monday","Tuesday","Wednesday","Thursday"],"Wednesday","If yesterday was Monday, today is Tuesday and tomorrow is Wednesday."),
                ("Circle",["Square","Triangle","Circle","Cube"],"Circle","A circle has no straight sides or vertices."),
                ("0.05",["0.5","0.05","0.505","0.55"],"0.05","Compare decimal place values: 0.050 is the smallest."),
                ("5 minutes",["1 minute","5 minutes","10 minutes","25 minutes"],"5 minutes","Each machine makes one part in five minutes."),
                ("Some books are fiction",["All books are fiction","Some books are fiction","No books are fiction","All fiction are novels"],"Some books are fiction","The books that are novels are fiction, so some books are fiction."),
                ("36",["30","35","36","49"],"36","These are squares: 2², 3², 4², 5²; next is 6² = 36.")
            ]
            correct,opts,_,ex=logical_answers[i-4]
        if i<4:
            opts=[correct,str(int(correct)+2),str(max(0,int(correct)-2)),str(int(correct)+4)]
        else:
            opts=logical_answers[i-4][1]
        bank.append(("Logical",q,opts,correct,ex))

    verbal = [
      ("Choose the synonym of 'rapid'.",["Slow","Fast","Weak","Late"],"Fast","Rapid means fast or quick."),
      ("Choose the antonym of 'expand'.",["Enlarge","Extend","Contract","Increase"],"Contract","Contract means become smaller; it is the opposite of expand."),
      ("Choose the correctly spelt word.",["Necessary","Neccessary","Necesary","Necessery"],"Necessary","Necessary is the standard spelling."),
      ("Complete: She ___ to college every day.",["go","goes","going","gone"],"goes","A singular third-person subject takes the verb 'goes'."),
      ("What does 'concise' mean?",["Brief","Confusing","Lengthy","Unclear"],"Brief","Concise means brief but clear."),
      ("Choose the synonym of 'assist'.",["Hinder","Help","Ignore","Refuse"],"Help","Assist means help."),
      ("Choose the antonym of 'scarce'.",["Rare","Limited","Abundant","Small"],"Abundant","Abundant means plentiful."),
      ("Complete: Neither of the answers ___ correct.",["are","were","is","be"],"is","'Neither' is singular in this construction."),
      ("Choose the correctly spelt word.",["Separate","Seperate","Seperete","Seprate"],"Separate","Separate is the correct spelling."),
      ("What does 'reluctant' mean?",["Unwilling","Eager","Certain","Careless"],"Unwilling","Reluctant means unwilling or hesitant."),
      ("Choose the antonym of 'optimistic'.",["Hopeful","Positive","Pessimistic","Confident"],"Pessimistic","Pessimistic is the opposite of optimistic."),
      ("Complete: The students ___ completed the task.",["has","have","is","was"],"have","A plural subject takes 'have'."),
      ("Choose the synonym of 'accurate'.",["Exact","Vague","Wrong","Rough"],"Exact","Accurate means exact or correct."),
      ("Choose the correctly spelt word.",["Environment","Enviroment","Environmant","Envirnoment"],"Environment","Environment is the standard spelling."),
      ("What does 'interpret' mean?",["Explain the meaning","Destroy","Repeat loudly","Delay"],"Explain the meaning","Interpret means explain or establish the meaning.")
    ]
    # Rotate the verbal set by stage/set so different questions appear first.
    for i in range(15):
        q,opts,correct,exp=verbal[(i+seed*3)%15]
        bank.append(("Verbal",q,opts,correct,exp))
    return bank

def aptitude_page(user):
    st.title("🧠 Aptitude Assessment")
    st.write("3 stages • Sets A–D • 45 questions per set: 15 Numerical, 15 Logical and 15 Verbal • Pass mark: 20/45")
    conn=get_connection()
    conn.execute("CREATE TABLE IF NOT EXISTS aptitude_passes (user_id INTEGER, stage INTEGER, PRIMARY KEY(user_id,stage))")
    conn.commit()
    passed={r["stage"] for r in conn.execute("SELECT stage FROM aptitude_passes WHERE user_id=?",(user["id"],)).fetchall()}
    conn.close()
    unlocked=1
    while unlocked<3 and unlocked in passed: unlocked+=1
    st.caption("Passed stages: "+(", ".join(map(str,sorted(passed))) if passed else "None"))
    stage=st.selectbox("Choose stage",list(range(1,unlocked+1)),format_func=lambda x:{1:"Stage 1 — Foundation",2:"Stage 2 — Intermediate",3:"Stage 3 — Advanced"}[x])
    set_name=st.selectbox("Choose question set",["A","B","C","D"],format_func=lambda x:f"Set {x}")
    bank=make_assessment_set(stage,set_name)
    with st.form(f"aptitude_{stage}_{set_name}"):
        answers={}
        for category in ["Numerical","Logical","Verbal"]:
            st.markdown(f"### {category} Reasoning — 15 questions")
            indices=[i for i,x in enumerate(bank) if x[0]==category]
            for idx in indices:
                cat,q,opts,correct,exp=bank[idx]
                st.markdown(f"**Q{idx+1}. {q}**")
                answers[idx]=st.radio("Select answer",opts,key=f"apt_{user['id']}_{stage}_{set_name}_{idx}",index=None,horizontal=True,label_visibility="collapsed")
        submitted=st.form_submit_button("Submit assessment",type="primary",width="stretch")
    if submitted:
        missing=[i for i,a in answers.items() if a is None]
        if missing: st.warning(f"Answer all 45 questions. Unanswered: {len(missing)}")
        else:
            score=sum(answers[i]==bank[i][3] for i in range(45))
            attempt=save_test_result(user["id"],score,45,stage)
            reviews=[]
            for i,(cat,q,opts,correct,exp) in enumerate(bank):
                reviews.append({"question_no":i+1,"category":cat,"question":q,"selected_answer":answers[i],"correct_answer":correct,"explanation":exp,"is_correct":answers[i]==correct})
            save_test_review(attempt,user["id"],reviews)
            st.metric("Your score",f"{score}/45")
            if score>=20:
                conn=get_connection(); conn.execute("INSERT OR IGNORE INTO aptitude_passes(user_id,stage) VALUES (?,?)",(user["id"],stage)); conn.commit(); conn.close()
                st.success("Passed! The next stage is now unlocked." if stage<3 else "Congratulations! You completed all three stages.")
            else:
                st.error("Not passed yet. Stage progression remains locked. Try another set (A, B, C or D).")
            with st.expander("Review answers",expanded=True):
                for r in reviews:
                    st.markdown(f"**Q{r['question_no']} [{r['category']}]** {r['question']}")
                    st.write(f"Your answer: {r['selected_answer']} · Correct answer: {r['correct_answer']}")
                    st.caption(r["explanation"])
            st.rerun()
    st.subheader("Answer key and explanations")
    results=get_test_results(user["id"])
    if results:
        st.dataframe(pd.DataFrame(results),width="stretch",hide_index=True)
        review_attempt = st.selectbox("Choose an attempt to review", results,
            format_func=lambda r: f"Stage {r['stage']} · {r['score']}/{r['total']} · {r['taken_at']}",
            key="aptitude_review_attempt")
        saved_review = get_test_review(review_attempt["id"], user["id"])
        saved_by_number = {int(r["question_no"]): r for r in saved_review}
        if len(saved_by_number) < 45:
            st.warning(f"This attempt has only {len(saved_by_number)} saved student responses. The complete answer key is shown for all 45 questions; missing historic responses are labelled as not recorded.")
            fallback_bank = make_assessment_set(int(review_attempt["stage"]), "A")
        else:
            fallback_bank = []
        for qno in range(1, 46):
            r = saved_by_number.get(qno)
            if r is None:
                cat, question, opts, correct, explanation = fallback_bank[qno-1]
                selected = "Not recorded in this older attempt"
                is_correct = False
            else:
                cat, question, correct, explanation = r["category"], r["question"], r["correct_answer"], r["explanation"]
                selected, is_correct = r["selected_answer"], bool(r["is_correct"])
            with st.container(border=True):
                st.markdown(f"**Q{qno} · {cat}** — {question}")
                st.write(f"Your answer: {selected}")
                st.write(f"Correct answer: **{correct}**")
                st.caption("Explanation: " + explanation)
                if r is None:
                    st.info("Historical response was not saved.")
                else:
                    if is_correct:
                        st.success("Correct")
                    else:
                        st.error("Incorrect")
    else: st.caption("No attempts yet.")


CAREER_ROLE_DETAILS = {
 "Software Developer":{"work":"Develops and maintains applications, services and platforms that solve user or business problems.","responsibilities":"Translate requirements into designs; write readable code; test and debug; review code; maintain releases and documentation.","tools":"Python, Java, C++, JavaScript/TypeScript, Git, SQL, REST APIs, testing frameworks and CI/CD.","roadmap":"Choose one language; learn DSA, OOP, databases and APIs; build a CRUD application; add tests and deployment; practise code reviews.","industries":"SaaS, fintech, healthcare, e-commerce, enterprise IT, gaming and public-sector technology.","related":"Backend, frontend, full-stack, platform and application engineer."},
 "AI/ML Engineer":{"work":"Builds systems that learn from data, make predictions or support generative-AI applications.","responsibilities":"Prepare data; train and evaluate models; build inference pipelines; monitor model quality, bias, latency and cost.","tools":"Python, NumPy, pandas, scikit-learn, PyTorch/TensorFlow, SQL, notebooks, APIs and MLOps.","roadmap":"Study Python, linear algebra, probability and statistics; learn ML; build and evaluate projects; deploy a model API.","industries":"AI products, healthcare, finance, retail, manufacturing, research and enterprise automation.","related":"Machine-learning engineer, applied scientist, data scientist and MLOps engineer."},
 "Data Engineer":{"work":"Builds reliable data pipelines and platforms used by analytics and machine-learning teams.","responsibilities":"Ingest, transform and validate data; design warehouses; orchestrate pipelines; monitor data quality and access.","tools":"SQL, Python, Spark, dbt, Airflow, Kafka, cloud storage and data warehouses.","roadmap":"Master SQL and Python; learn ETL/ELT; build a batch pipeline; add orchestration and cloud deployment.","industries":"Finance, retail, telecom, healthcare, SaaS and analytics consulting.","related":"Analytics engineer, platform data engineer and data architect."},
 "Cybersecurity Analyst":{"work":"Protects systems and information by identifying vulnerabilities, investigating alerts and improving security controls.","responsibilities":"Review logs; triage incidents; assess vulnerabilities; document risks; support response and compliance.","tools":"Networking, Linux, SIEM platforms, scripting, vulnerability scanners and security frameworks.","roadmap":"Learn networks, operating systems and security basics; practise in legal labs; study incident response and security monitoring.","industries":"Banks, IT services, government, telecom, cloud providers and security consultancies.","related":"SOC analyst, security engineer, penetration tester and incident responder."},
 "Cloud Engineer":{"work":"Designs, deploys and operates applications and infrastructure on cloud platforms.","responsibilities":"Provision infrastructure; automate deployments; monitor reliability; manage identity, networking, backup and cost.","tools":"AWS/Azure/GCP, Linux, Docker, Kubernetes, Terraform, CI/CD and monitoring.","roadmap":"Learn Linux and networking; choose one cloud; deploy an app; containerise it; automate infrastructure and monitoring.","industries":"Cloud providers, SaaS, enterprise IT, fintech and digital transformation teams.","related":"DevOps engineer, site reliability engineer and cloud architect."},
 "DevOps Engineer":{"work":"Improves software delivery by automating build, test, release and infrastructure operations.","responsibilities":"Maintain CI/CD; automate environments; monitor services; improve deployment reliability and incident response.","tools":"Git, Linux, Docker, Kubernetes, Terraform, Jenkins/GitHub Actions and observability tools.","roadmap":"Learn scripting and Linux; create CI pipelines; containerise an app; deploy to cloud; add monitoring and rollback.","industries":"Product engineering, IT services, fintech, telecom and cloud-native startups.","related":"Platform engineer, SRE, release engineer and cloud engineer."},
 "Frontend Developer":{"work":"Builds the interactive user-facing parts of websites and web applications.","responsibilities":"Implement responsive interfaces; manage state; integrate APIs; improve accessibility, performance and browser compatibility.","tools":"HTML, CSS, JavaScript, TypeScript, React/Vue/Angular, browser tools and testing.","roadmap":"Learn HTML/CSS/JS; build responsive pages; learn a framework; integrate APIs; test accessibility and performance.","industries":"SaaS, e-commerce, media, education, fintech and agencies.","related":"UI engineer, design systems engineer and full-stack developer."},
 "Backend Developer":{"work":"Builds server-side logic, APIs, databases and integrations behind applications.","responsibilities":"Design APIs; model data; implement authentication; optimise queries; test reliability and security.","tools":"Java/Python/Node.js, SQL, Redis, REST/GraphQL, Docker and cloud services.","roadmap":"Learn one backend language; practise SQL; build authenticated APIs; add tests, caching and deployment.","industries":"Fintech, SaaS, e-commerce, logistics, healthcare and enterprise platforms.","related":"API engineer, distributed systems engineer and full-stack developer."},
 "Mobile App Developer":{"work":"Creates applications for Android and iOS devices.","responsibilities":"Build screens and app flows; connect APIs; manage local data; test device compatibility; publish releases.","tools":"Kotlin, Swift, Flutter/Dart, React Native, mobile SDKs and app testing tools.","roadmap":"Choose native Android/iOS or cross-platform; build a small app; add API integration, storage, tests and release workflow.","industries":"Consumer apps, banking, healthcare, travel, retail and enterprise mobility.","related":"Android engineer, iOS engineer and cross-platform developer."},
 "Game Developer":{"work":"Creates gameplay systems, interactive worlds and real-time experiences.","responsibilities":"Implement mechanics; optimise frame performance; integrate assets and audio; debug gameplay; collaborate with artists and designers.","tools":"C#, C++, Unity, Unreal Engine, physics, shaders and version control.","roadmap":"Learn programming fundamentals; build small 2D games; learn an engine; create a polished playable project.","industries":"Game studios, simulation, education, AR/VR and interactive media.","related":"Gameplay programmer, graphics programmer and tools engineer."},
}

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
                            st.markdown(f"### {title}")
                            st.write(desc)
                            st.markdown(f"**Core skills:** {skills}")
                            with st.expander(f"More about {title}"):
                                detail = CAREER_ROLE_DETAILS.get(title, {})
                                st.markdown("**What the role involves**")
                                st.write(detail.get("work", desc))
                                st.markdown("**Typical responsibilities**")
                                st.write(detail.get("responsibilities", "Design, build, test, document and maintain solutions; collaborate with product and engineering teams."))
                                st.markdown("**Tools and technologies**")
                                st.write(detail.get("tools", skills))
                                st.markdown("**Learning roadmap**")
                                st.write(detail.get("roadmap", "Learn fundamentals, build small projects, practise problem-solving, then create a role-focused portfolio project."))
                                st.markdown("**Where you can work**")
                                st.write(detail.get("industries", "Product companies, IT services, startups, consulting firms and research teams."))
                                st.markdown("**Related roles**")
                                st.write(detail.get("related", "Junior engineer, associate engineer, specialist and technical lead pathways."))

COURSE_DETAILS = {
 "M.Sc. Data Science": {"duration":"2 years","eligibility":"A recognised bachelor's degree in Computer Science, Mathematics, Statistics, Engineering or a related discipline. Many institutions require mathematics/statistics; exact rules vary.","overview":"MSc Data Science develops skills to collect, clean, analyse and model data and communicate evidence-based insights.","subjects":"Statistics, Python/R, SQL, machine learning, data visualisation, big data, research methods and a capstone project.","uses":"Analytics, product decision-making, forecasting, fraud detection, healthcare research, recommendation systems and scientific discovery.","trends":"Growing use of responsible AI, generative AI evaluation, data engineering, privacy-aware analytics and MLOps. Verify current programme modules with each university.","careers":"Data analyst, data scientist, data engineer, BI analyst, machine-learning associate and research analyst."},
 "M.Sc. Computer Science": {"duration":"2 years","eligibility":"A recognised bachelor's degree, usually in Computer Science, IT, Mathematics or a related field; subject prerequisites vary by university.","overview":"Advanced study of computing theory, software systems, algorithms and specialised computing areas.","subjects":"Advanced algorithms, operating systems, databases, networks, distributed systems, AI electives and dissertation/project.","uses":"Advanced software engineering, research, systems development, technical leadership and preparation for doctoral study.","trends":"Cloud-native systems, cybersecurity, AI-assisted development, distributed computing and privacy engineering.","careers":"Software engineer, systems engineer, security analyst, research associate and technical consultant."},
 "MSc Mathematics": {"duration":"2 years","eligibility":"A recognised bachelor's degree with Mathematics as a major or required subject; institution-specific minimum marks apply.","overview":"Builds advanced mathematical reasoning and quantitative modelling skills.","subjects":"Real analysis, algebra, topology, differential equations, numerical methods, statistics and electives.","uses":"Modelling, quantitative finance, scientific computing, analytics, teaching and research.","trends":"Computational mathematics, optimisation, statistical learning and mathematical modelling.","careers":"Quantitative analyst, statistician, research assistant, lecturer (subject to qualifications) and modelling analyst."},
 "MSc Physics": {"duration":"2 years","eligibility":"A recognised bachelor's degree with Physics and required supporting subjects; check university-specific prerequisites.","overview":"Advanced study of physical principles, experimentation and mathematical models.","subjects":"Quantum mechanics, electromagnetism, condensed matter, electronics, computational physics and laboratory work.","uses":"Research, instrumentation, materials, energy, electronics and scientific computing.","trends":"Semiconductors, quantum technologies, photonics, materials science and renewable energy research.","careers":"Research assistant, lab scientist, instrumentation associate and technical analyst."},
 "B.Tech Information Technology": {"duration":"4 years","eligibility":"10+2 with Physics and Mathematics and required entrance/admission criteria; eligible 10+ diploma holders may apply through lateral entry where the institution/state admission rules permit.","overview":"A professional undergraduate programme focused on computing, information systems and digital infrastructure.","subjects":"Programming, data structures, databases, operating systems, networks, web technologies, cloud and security.","uses":"Builds foundations for software, infrastructure, data and IT services careers.","trends":"AI-enabled applications, cloud platforms, cybersecurity, data engineering and automation.","careers":"Software developer, IT analyst, cloud associate, network engineer, data analyst and security associate."},
 "B.E. Computer Science": {"duration":"4 years","eligibility":"10+2 with Physics and Mathematics and required entrance/admission criteria; eligible 10+ diploma holders may apply through lateral entry as per applicable rules.","overview":"Broad engineering programme covering computation, software and computer systems.","subjects":"Programming, algorithms, computer architecture, operating systems, databases, networks, AI and software engineering.","uses":"Software products, infrastructure, AI, research and technology entrepreneurship.","trends":"AI engineering, secure software, cloud-native computing and intelligent devices.","careers":"Software engineer, AI associate, backend developer, security analyst and systems engineer."},
 "B.Sc. Computer Science": {"duration":"3 years (varies by university and programme structure)","eligibility":"10+2 with relevant science/mathematics subjects as specified by the university.","overview":"Undergraduate study of programming, computing principles and information systems.","subjects":"Programming, mathematics, data structures, databases, networks and software development.","uses":"Preparation for IT roles, postgraduate study and applied computing.","trends":"Applied AI, data analytics, cloud services and cybersecurity fundamentals.","careers":"Junior developer, QA associate, IT support analyst and data operations associate."},
 "B.Sc. Mathematics": {"duration":"3 years (varies by university)","eligibility":"10+2 with Mathematics and institution-specific admission requirements.","overview":"Develops mathematical foundations, proof skills and quantitative reasoning.","subjects":"Calculus, algebra, analysis, probability, statistics and computational methods.","uses":"Analytics, finance, research, education and further study.","trends":"Statistics, optimisation, computational modelling and data science.","careers":"Statistics assistant, data associate, research assistant and teaching pathways."},
 "M.Sc. Cybersecurity": {"duration":"2 years (varies by university)","eligibility":"A recognised bachelor's degree in computing, IT, engineering or a related discipline; some institutions accept other degrees with prerequisites.","overview":"Specialised study of protecting systems, networks, applications and information.","subjects":"Network security, cryptography, secure software, digital forensics, governance and incident response.","uses":"Protecting organisations, investigating incidents and designing secure systems.","trends":"Cloud security, identity security, AI-enabled threat detection and software supply-chain security.","careers":"Security analyst, SOC analyst, GRC associate and security engineer (experience-dependent)."},
 "M.Sc. Artificial Intelligence": {"duration":"2 years (varies by university)","eligibility":"A recognised bachelor's degree with computing, mathematics, statistics or engineering preparation; prerequisites vary.","overview":"Advanced study of intelligent systems, machine learning and AI applications.","subjects":"Machine learning, deep learning, optimisation, NLP, computer vision, ethics and research project.","uses":"Automation, decision support, language technology, vision systems and intelligent products.","trends":"Generative AI, multimodal models, AI safety, evaluation and efficient deployment.","careers":"AI developer, ML associate, research assistant and data scientist (skills-dependent)."},
 "M.Des": {"duration":"2 years","eligibility":"A recognised bachelor's degree; portfolio, aptitude test or entrance examination may be required by the institute.","overview":"Postgraduate design study focused on research-led design practice and solving complex user and product problems.","subjects":"Design research, interaction design, service design, product systems, prototyping and a major project.","uses":"Digital products, services, user experience, design strategy and innovation.","trends":"Inclusive design, AI-enabled workflows, sustainable design and service experiences.","careers":"Product designer, UX designer, service designer and design researcher."},
}
def courses_page():
    st.title("📚 Course Information")
    rows=get_rows("courses")
    level=st.selectbox("Study level",["All","Undergraduate","Postgraduate","Other"])
    q=st.text_input("Search courses")
    filtered=[]
    for r in rows:
        name=r["name"]
        inferred="Postgraduate" if name.startswith(("MSc", "M.Sc.")) else ("Undergraduate" if name.startswith(("BTech","B.Tech","B.E.","BSc","B.Sc.","B.Des")) else "Other")
        if (level=="All" or inferred==level) and (not q or q.lower() in (name+" "+r["field"]+" "+r["description"]).lower()): filtered.append(r)
    for r in filtered:
        name=r["name"]
        with st.expander(f"{name} · {r['duration']}"):
            d=COURSE_DETAILS.get(name)
            if d:
                st.markdown("#### Overview"); st.write(d["overview"])
                st.markdown("#### Eligibility"); st.write(d["eligibility"])
                st.markdown("#### Duration and subjects"); st.write(d["duration"]); st.write(d["subjects"])
                st.markdown("#### Uses and applications"); st.write(d["uses"])
                st.markdown("#### Current direction and trends"); st.write(d["trends"])
                st.markdown("#### Career pathways"); st.write(d["careers"])
            else:
                st.write(r["description"]); st.write("**Eligibility:** "+r["eligibility"]); st.caption("Confirm detailed admission criteria and current syllabus on the university's official website.")
    if not filtered: st.info("No matching courses found.")

def scholarships_page(user):
    st.title("🎓 Scholarship Information")
    income=st.number_input("Annual family income (₹)",0,10000000,200000,step=10000)
    marks=st.number_input("Your CGPA",0.0,10.0,float(user.get("cgpa", user.get("marks",0)/10)),step=0.1)
    rows=get_rows("scholarships"); eligible=[r for r in rows if marks>=r["min_marks"]/10 and income<=r["max_income"]]
    st.subheader("Potential matches (basic filter only)")
    if eligible:
        for r in eligible:
            with st.container(border=True):
                st.markdown(f"### {r['name']}"); st.write(f"**Provider:** {r['provider']}"); st.write(f"**Reference criteria:** minimum CGPA {r['min_marks']/10:.1f} • maximum income ₹{r['max_income']:,.0f}"); st.write(f"**Deadline/status:** {r['deadline']}"); st.write(r['description']); st.link_button("Open official portal",r["link"])
    else: st.info("No reference records match these basic criteria.")
    st.warning("This filter is not an eligibility decision. Check category, state, course, institution, income certificate and current deadline requirements on the official portal.")

def placements_page(user):
    st.title("💼 Jobs & Internship Information")
    cgpa=float(user.get("cgpa",0)); backlogs=bool(user.get("backlogs",0))
    st.info(f"Your placement profile: CGPA {cgpa:.1f}/10 · Active backlogs: {'Yes' if backlogs else 'No'}")
    rows=get_rows("placements"); eligible_rows=[r for r in rows if cgpa >= 8.0 and not backlogs]
    if eligible_rows: st.success(f"You have {len(eligible_rows)} opportunity notification(s) matching the CGPA 8.0+ and no-active-backlogs rule.")
    elif cgpa < 8.0 or backlogs: st.warning("New placement notifications are shown only to students with CGPA 8.0 or above and no active backlogs. You can still browse all listings below.")
    kind=st.selectbox("Opportunity type",["All","Job","Internship"])
    if kind!="All": rows=[r for r in rows if r["type"]==kind]
    if rows:
        for r in rows:
            with st.container(border=True):
                st.markdown(f"### {r['company']} — {r['role']}"); st.caption(f"{r['type']} • Package/stipend: {r['package']}"); st.write(f"**Eligibility:** {r['eligibility']}"); st.write(f"**Deadline/status:** {r['deadline']}"); st.write(r['description']); st.link_button("Visit website",r["link"])
    else: st.info("No records available for this filter.")
    st.subheader("Interview preparation")
    for tip in ["Read the role description carefully.","Practise aptitude and core technical concepts.","Prepare a concise self-introduction.","Be ready to explain your projects.","Ask relevant questions and communicate clearly."]: st.write("• "+tip)

def leetcode_page(user):
    st.title("💻 LeetCode Practice")
    st.write("Build problem-solving skills for coding interviews. To have completion counted as verified, submit the accepted LeetCode submission URL for administrator review.")
    st.info("LeetCode does not provide a supported public API for this app to independently verify every student's accepted submission. A pasted problem link or checkbox is not proof. This version records the student's accepted-submission URL and marks it verified only after an administrator reviews it.")
    conn = get_connection()
    conn.execute("""CREATE TABLE IF NOT EXISTS leetcode_submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, problem_slug TEXT NOT NULL,
        problem_title TEXT NOT NULL, proof_url TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Pending',
        submitted_at TEXT DEFAULT CURRENT_TIMESTAMP, reviewed_at TEXT, reviewed_by TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id))""")
    conn.commit()
    conn.close()
    st.link_button("Open LeetCode Problemset", "https://leetcode.com/problemset/")
    st.link_button("Open LeetCode Daily Challenge", "https://leetcode.com/problem-of-the-day/")

    problems = [
        ("Two Sum", "Array / Hash Table", "Easy", "https://leetcode.com/problems/two-sum/"),
        ("Contains Duplicate", "Array / Hash Table", "Easy", "https://leetcode.com/problems/contains-duplicate/"),
        ("Valid Anagram", "String / Hash Table", "Easy", "https://leetcode.com/problems/valid-anagram/"),
        ("Best Time to Buy and Sell Stock", "Array", "Easy", "https://leetcode.com/problems/best-time-to-buy-and-sell-stock/"),
        ("Valid Parentheses", "Stack", "Easy", "https://leetcode.com/problems/valid-parentheses/"),
        ("Binary Search", "Binary Search", "Easy", "https://leetcode.com/problems/binary-search/"),
        ("Maximum Subarray", "Dynamic Programming", "Medium", "https://leetcode.com/problems/maximum-subarray/"),
        ("Product of Array Except Self", "Array", "Medium", "https://leetcode.com/problems/product-of-array-except-self/"),
        ("3Sum", "Two Pointers", "Medium", "https://leetcode.com/problems/3sum/"),
        ("Longest Substring Without Repeating Characters", "Sliding Window", "Medium", "https://leetcode.com/problems/longest-substring-without-repeating-characters/"),
        ("Group Anagrams", "Hash Table", "Medium", "https://leetcode.com/problems/group-anagrams/"),
        ("Number of Islands", "Graph / DFS", "Medium", "https://leetcode.com/problems/number-of-islands/"),
        ("Trapping Rain Water", "Two Pointers", "Hard", "https://leetcode.com/problems/trapping-rain-water/"),
        ("Median of Two Sorted Arrays", "Binary Search", "Hard", "https://leetcode.com/problems/median-of-two-sorted-arrays/"),
    ]
    # Curated interview practice list (canonical LeetCode problem slugs).
    extra_problems = [
      ("Remove Duplicates from Sorted Array","Array","Easy","remove-duplicates-from-sorted-array"),("Remove Element","Array","Easy","remove-element"),("Search Insert Position","Binary Search","Easy","search-insert-position"),("Plus One","Array","Easy","plus-one"),("Merge Sorted Array","Array","Easy","merge-sorted-array"),("Move Zeroes","Array","Easy","move-zeroes"),("Majority Element","Array","Easy","majority-element"),("Single Number","Bit Manipulation","Easy","single-number"),("Missing Number","Array / Math","Easy","missing-number"),("Find Pivot Index","Array","Easy","find-pivot-index"),("Running Sum of 1d Array","Array","Easy","running-sum-of-1d-array"),("Richest Customer Wealth","Array","Easy","richest-customer-wealth"),("Kids With the Greatest Number of Candies","Array","Easy","kids-with-the-greatest-number-of-candies"),("Fizz Buzz","String","Easy","fizz-buzz"),("Length of Last Word","String","Easy","length-of-last-word"),("Longest Common Prefix","String","Easy","longest-common-prefix"),("Roman to Integer","String","Easy","roman-to-integer"),("Is Subsequence","Two Pointers","Easy","is-subsequence"),("Merge Two Sorted Lists","Linked List","Easy","merge-two-sorted-lists"),("Reverse Linked List","Linked List","Easy","reverse-linked-list"),("Linked List Cycle","Linked List","Easy","linked-list-cycle"),("Middle of the Linked List","Linked List","Easy","middle-of-the-linked-list"),("Palindrome Linked List","Linked List","Easy","palindrome-linked-list"),("Remove Linked List Elements","Linked List","Easy","remove-linked-list-elements"),("Implement Queue using Stacks","Stack / Queue","Easy","implement-queue-using-stacks"),("Min Stack","Stack","Medium","min-stack"),("Evaluate Reverse Polish Notation","Stack","Medium","evaluate-reverse-polish-notation"),("Daily Temperatures","Stack","Medium","daily-temperatures"),("Next Greater Element I","Stack","Easy","next-greater-element-i"),("Kth Largest Element in an Array","Heap","Medium","kth-largest-element-in-an-array"),("Top K Frequent Elements","Heap / Hash Table","Medium","top-k-frequent-elements"),("Find Median from Data Stream","Heap","Hard","find-median-from-data-stream"),("Search a 2D Matrix","Binary Search","Medium","search-a-2d-matrix"),("Search in Rotated Sorted Array","Binary Search","Medium","search-in-rotated-sorted-array"),("Find Minimum in Rotated Sorted Array","Binary Search","Medium","find-minimum-in-rotated-sorted-array"),("Koko Eating Bananas","Binary Search","Medium","koko-eating-bananas"),("Time Based Key-Value Store","Binary Search / Design","Medium","time-based-key-value-store"),("Container With Most Water","Two Pointers","Medium","container-with-most-water"),("Sort Colors","Two Pointers","Medium","sort-colors"),("Remove Nth Node From End of List","Linked List","Medium","remove-nth-node-from-end-of-list"),("Add Two Numbers","Linked List","Medium","add-two-numbers"),("Reorder List","Linked List","Medium","reorder-list"),("Copy List with Random Pointer","Linked List","Medium","copy-list-with-random-pointer"),("Merge k Sorted Lists","Linked List / Heap","Hard","merge-k-sorted-lists"),("Invert Binary Tree","Tree","Easy","invert-binary-tree"),("Maximum Depth of Binary Tree","Tree","Easy","maximum-depth-of-binary-tree"),("Same Tree","Tree","Easy","same-tree"),("Subtree of Another Tree","Tree","Easy","subtree-of-another-tree"),("Binary Tree Level Order Traversal","Tree / BFS","Medium","binary-tree-level-order-traversal"),("Validate Binary Search Tree","Tree","Medium","validate-binary-search-tree"),("Kth Smallest Element in a BST","Tree","Medium","kth-smallest-element-in-a-bst"),("Lowest Common Ancestor of a BST","Tree","Medium","lowest-common-ancestor-of-a-binary-search-tree"),("Construct Binary Tree from Preorder and Inorder Traversal","Tree","Medium","construct-binary-tree-from-preorder-and-inorder-traversal"),("Binary Tree Maximum Path Sum","Tree","Hard","binary-tree-maximum-path-sum"),("Serialize and Deserialize Binary Tree","Tree","Hard","serialize-and-deserialize-binary-tree"),("Number of Islands","Graph / DFS","Medium","number-of-islands"),("Clone Graph","Graph / DFS","Medium","clone-graph"),("Pacific Atlantic Water Flow","Graph / DFS","Medium","pacific-atlantic-water-flow"),("Rotting Oranges","Graph / BFS","Medium","rotting-oranges"),("Course Schedule","Graph / Topological Sort","Medium","course-schedule"),("Course Schedule II","Graph / Topological Sort","Medium","course-schedule-ii"),("Graph Valid Tree","Graph","Medium","graph-valid-tree"),("Word Ladder","Graph / BFS","Hard","word-ladder"),("Climbing Stairs","Dynamic Programming","Easy","climbing-stairs"),("House Robber","Dynamic Programming","Medium","house-robber"),("House Robber II","Dynamic Programming","Medium","house-robber-ii"),("Coin Change","Dynamic Programming","Medium","coin-change"),("Longest Increasing Subsequence","Dynamic Programming","Medium","longest-increasing-subsequence"),("Word Break","Dynamic Programming","Medium","word-break"),("Unique Paths","Dynamic Programming","Medium","unique-paths"),("Decode Ways","Dynamic Programming","Medium","decode-ways"),("Partition Equal Subset Sum","Dynamic Programming","Medium","partition-equal-subset-sum"),("Edit Distance","Dynamic Programming","Medium","edit-distance"),("Longest Palindromic Substring","Dynamic Programming","Medium","longest-palindromic-substring"),("Regular Expression Matching","Dynamic Programming","Hard","regular-expression-matching"),("Jump Game","Greedy","Medium","jump-game"),("Jump Game II","Greedy","Medium","jump-game-ii"),("Gas Station","Greedy","Medium","gas-station"),("Candy","Greedy","Hard","candy"),("Insert Interval","Intervals","Medium","insert-interval"),("Merge Intervals","Intervals","Medium","merge-intervals"),("Non-overlapping Intervals","Intervals","Medium","non-overlapping-intervals"),("Meeting Rooms II","Intervals / Heap","Medium","meeting-rooms-ii"),("Subsets","Backtracking","Medium","subsets"),("Combination Sum","Backtracking","Medium","combination-sum"),("Permutations","Backtracking","Medium","permutations"),("Word Search","Backtracking","Medium","word-search"),("N-Queens","Backtracking","Hard","n-queens"),("Letter Combinations of a Phone Number","Backtracking","Medium","letter-combinations-of-a-phone-number"),("Generate Parentheses","Backtracking","Medium","generate-parentheses"),("Palindrome Partitioning","Backtracking","Medium","palindrome-partitioning"),("LRU Cache","Design","Medium","lru-cache"),("Insert Delete GetRandom O(1)","Design","Medium","insert-delete-getrandom-o1"),("Design Add and Search Words Data Structure","Trie / Design","Medium","design-add-and-search-words-data-structure"),("Implement Trie (Prefix Tree)","Trie","Medium","implement-trie-prefix-tree"),("Word Search II","Trie / Backtracking","Hard","word-search-ii"),("Rotate Image","Matrix","Medium","rotate-image"),("Set Matrix Zeroes","Matrix","Medium","set-matrix-zeroes"),("Spiral Matrix","Matrix","Medium","spiral-matrix"),("Valid Sudoku","Matrix","Medium","valid-sudoku"),("Game of Life","Matrix","Medium","game-of-life"),("Pow(x, n)","Math","Medium","powx-n"),("Multiply Strings","Math / String","Medium","multiply-strings"),("Happy Number","Math","Easy","happy-number"),("Sqrt(x)","Binary Search / Math","Easy","sqrtx"),("Reverse Integer","Math","Medium","reverse-integer"),("Count Primes","Math","Medium","count-primes"),("Single Number II","Bit Manipulation","Medium","single-number-ii"),("Number of 1 Bits","Bit Manipulation","Easy","number-of-1-bits"),("Counting Bits","Bit Manipulation","Easy","counting-bits"),("Reverse Bits","Bit Manipulation","Easy","reverse-bits"),("Subarray Sum Equals K","Prefix Sum","Medium","subarray-sum-equals-k"),("Continuous Subarray Sum","Prefix Sum","Medium","continuous-subarray-sum"),("Find All Anagrams in a String","Sliding Window","Medium","find-all-anagrams-in-a-string"),("Permutation in String","Sliding Window","Medium","permutation-in-string"),("Minimum Window Substring","Sliding Window","Hard","minimum-window-substring"),("Sliding Window Maximum","Sliding Window","Hard","sliding-window-maximum"),("Find the Duplicate Number","Two Pointers","Medium","find-the-duplicate-number"),("Sort List","Linked List","Medium","sort-list"),("Reverse Nodes in k-Group","Linked List","Hard","reverse-nodes-in-k-group"),("Largest Rectangle in Histogram","Stack","Hard","largest-rectangle-in-histogram"),("Basic Calculator","Stack","Hard","basic-calculator"),("LRU Cache","Design","Medium","lru-cache")]
    problems.extend([(n,t,d,f"https://leetcode.com/problems/{slug}/") for n,t,d,slug in extra_problems if slug not in {x[3].rstrip('/').split('/')[-1] for x in problems}])

    conn = get_connection()
    conn.execute("""CREATE TABLE IF NOT EXISTS leetcode_progress (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
        problem_slug TEXT NOT NULL, solved INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(user_id, problem_slug),
        FOREIGN KEY(user_id) REFERENCES users(id))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS leetcode_submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, problem_slug TEXT NOT NULL,
        problem_title TEXT NOT NULL, proof_url TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Pending',
        submitted_at TEXT DEFAULT CURRENT_TIMESTAMP, reviewed_at TEXT, reviewed_by TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id))""")
    conn.commit()
    verified = {row["problem_slug"] for row in conn.execute(
        "SELECT problem_slug FROM leetcode_submissions WHERE user_id=? AND status='Verified'", (user["id"],)).fetchall()}
    pending = {row["problem_slug"] for row in conn.execute(
        "SELECT problem_slug FROM leetcode_submissions WHERE user_id=? AND status='Pending'", (user["id"],)).fetchall()}
    conn.close()

    topic_options = ["All topics"] + sorted({p[1] for p in problems})
    c1, c2 = st.columns(2)
    with c1:
        topic = st.selectbox("Filter by topic", topic_options)
    with c2:
        difficulty = st.selectbox("Filter by difficulty", ["All", "Easy", "Medium", "Hard"])

    filtered = [p for p in problems if (topic == "All topics" or p[1] == topic) and (difficulty == "All" or p[2] == difficulty)]
    total_solved = sum(1 for p in problems if p[3].rstrip("/").split("/")[-1] in verified)
    m1, m2, m3 = st.columns(3)
    m1.metric("Problems in this list", len(problems))
    m2.metric("Verified solved", f"{total_solved}/{len(problems)}")
    m3.metric("Completion", f"{total_solved / len(problems) * 100:.0f}%")
    st.progress(total_solved / len(problems))
    st.caption(f"Pending verification: {len(pending)} · Only administrator-verified submissions count toward completion.")

    st.subheader("Practice problems")
    for name, problem_topic, level, url in filtered:
        slug = url.rstrip("/").split("/")[-1]
        with st.container(border=True):
            st.markdown(f"**{name}** · `{level}`")
            st.caption(problem_topic)
            st.link_button("Solve on LeetCode ↗", url)
            if slug in verified:
                st.success("Verified submission")
            elif slug in pending:
                st.warning("Submission proof pending administrator review")
            else:
                with st.form(f"lc_proof_{user['id']}_{slug}"):
                    proof = st.text_input("Paste your accepted submission URL", placeholder="https://leetcode.com/submissions/detail/...")
                    submitted = st.form_submit_button("Submit proof for verification")
                    if submitted:
                        if not proof.startswith("https://leetcode.com/"):
                            st.error("Enter a valid LeetCode HTTPS submission URL.")
                        else:
                            conn = get_connection()
                            conn.execute("""INSERT INTO leetcode_submissions
                                (user_id, problem_slug, problem_title, proof_url, status)
                                VALUES (?, ?, ?, ?, 'Pending')""",
                                (user["id"], slug, name, proof.strip()))
                            conn.commit()
                            conn.close()
                            st.success("Proof submitted. It will count after administrator verification.")
                            st.rerun()
    st.subheader("My submission history")
    conn = get_connection()
    history = conn.execute("""SELECT problem_title, proof_url, status, submitted_at, reviewed_at
        FROM leetcode_submissions WHERE user_id=? ORDER BY id DESC""", (user["id"],)).fetchall()
    conn.close()
    if history:
        st.dataframe(pd.DataFrame([dict(r) for r in history]), width="stretch", hide_index=True)
    else:
        st.caption("No LeetCode submissions have been sent for verification yet.")


def profile_page(user):
    st.title("👤 My Profile")
    a,b=st.columns(2)
    with a:
        st.write(f"**Name:** {user['name']}"); st.write(f"**Email:** {user['email']}"); st.write(f"**Education:** {user['education']}")
    with b:
        st.write(f"**CGPA:** {user.get('cgpa',0):.1f}/10"); st.write(f"**Active backlogs:** {'Yes' if user.get('backlogs',0) else 'No'}"); st.write(f"**Interests:** {user['interests'] or 'Not provided'}")
    st.subheader("Aptitude history"); results=get_test_results(user["id"])
    if results: st.dataframe(pd.DataFrame(results),width="stretch",hide_index=True)
    else: st.caption("No attempts yet.")
    st.subheader("LeetCode history")
    conn=get_connection()
    lc_history=conn.execute("""SELECT problem_title, status, submitted_at, reviewed_at
        FROM leetcode_submissions WHERE user_id=? ORDER BY id DESC""",(user["id"],)).fetchall()
    conn.close()
    if lc_history: st.dataframe(pd.DataFrame([dict(r) for r in lc_history]),width="stretch",hide_index=True)
    else: st.caption("No LeetCode submissions yet.")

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
    tabs=st.tabs(["Add course","Add scholarship","Add opportunity","Manage records","Aptitude summary","LeetCode verification"])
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
    with tabs[5]:
        conn=get_connection()
        submissions=conn.execute("""SELECT s.id, u.name AS student, u.email, s.problem_title, s.proof_url,
            s.status, s.submitted_at FROM leetcode_submissions s JOIN users u ON u.id=s.user_id
            ORDER BY CASE s.status WHEN 'Pending' THEN 0 ELSE 1 END, s.id DESC""").fetchall()
        conn.close()
        if submissions:
            st.dataframe(pd.DataFrame([dict(x) for x in submissions]),width="stretch",hide_index=True)
            pending_rows=[dict(x) for x in submissions if x["status"]=="Pending"]
            if pending_rows:
                choices={f"{x['student']} · {x['problem_title']} · #{x['id']}":x for x in pending_rows}
                chosen=st.selectbox("Select submission to review",list(choices))
                review=choices[chosen]
                st.link_button("Open submitted proof",review["proof_url"])
                decision=st.radio("Verification decision",["Verified","Rejected"],horizontal=True,key=f"lc_decision_{review['id']}")
                if st.button("Save review decision",key=f"lc_review_{review['id']}"):
                    conn=get_connection()
                    conn.execute("UPDATE leetcode_submissions SET status=?, reviewed_at=CURRENT_TIMESTAMP, reviewed_by=? WHERE id=?",
                        (decision, "admin@careerpath.com", review["id"]))
                    conn.commit(); conn.close()
                    st.success(f"Submission marked {decision.lower()}."); st.rerun()
            else: st.caption("No pending LeetCode proofs.")
        else: st.info("No LeetCode proofs submitted yet.")

def main():
    if st.session_state.user is None:
        show_auth()
        return
    user = st.session_state.user
    with st.sidebar:
        st.title("🎓 CareerPath")
        st.session_state.language = st.selectbox(tr("lang"), ["English", "ಕನ್ನಡ"],
            index=0 if st.session_state.language == "English" else 1, key="side_language")
        st.caption(f"Signed in: {user['name']}")
        is_admin = user["email"] == "admin@careerpath.com"
        page_options = [tr("home"), tr("admin")] if is_admin else [tr("home"), tr("apt"), tr("career"), tr("courses"), tr("scholar"), tr("placements"), tr("leetcode"), tr("profile")]
        current = st.session_state.get("navigation_choice", page_options[0])
        if current not in page_options:
            current = page_options[0]
        page = st.radio("Navigation", page_options, index=page_options.index(current), key="navigation_choice")
        st.divider()
        if st.button(tr("logout"), width="stretch"):
            logout()
    mapping = {tr("home"): home_page, tr("apt"): aptitude_page, tr("career"): career_page,
        tr("courses"): courses_page, tr("scholar"): scholarships_page,
        tr("placements"): lambda u: placements_page(u), tr("leetcode"): leetcode_page, tr("profile"): profile_page, tr("admin"): admin_page}
    target = mapping[page]
    if target in (home_page, aptitude_page, career_page, scholarships_page, profile_page, leetcode_page) or page == tr("placements"):
        target(user)
    elif target is admin_page:
        target()
    else:
        target()

main()
