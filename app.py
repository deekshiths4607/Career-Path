import streamlit as st
import pandas as pd
from database import (
    init_db, register_user, authenticate, get_rows, add_course,
    add_scholarship, add_placement, save_test_result, get_test_results,
    get_counts
)

st.set_page_config(page_title="CareerPath", page_icon="🎓", layout="wide")
init_db()

st.markdown("""
<style>
.main {background-color: #f7f9fc;}
.block-container {padding-top: 1.5rem;}
.hero {padding: 1.4rem; border-radius: 16px; background: linear-gradient(110deg,#123b67,#2878a8); color: white;}
.small-note {color:#64748b; font-size:0.9rem;}
</style>
""", unsafe_allow_html=True)

if "user" not in st.session_state:
    st.session_state.user = None
if "page" not in st.session_state:
    st.session_state.page = "Home"

QUESTIONS = [
    {"q":"What is 15% of 200?", "options":["20","25","30","35"], "answer":"30"},
    {"q":"Find the next number: 2, 4, 8, 16, __", "options":["18","24","32","36"], "answer":"32"},
    {"q":"If 5 pens cost ₹50, what is the cost of 8 pens?", "options":["₹60","₹70","₹80","₹90"], "answer":"₹80"},
    {"q":"Choose the odd one out.", "options":["Apple","Mango","Carrot","Banana"], "answer":"Carrot"},
    {"q":"A train travels 60 km in 1 hour. How far in 3 hours at the same speed?", "options":["120 km","150 km","180 km","200 km"], "answer":"180 km"},
    {"q":"Which is the smallest number?", "options":["0.5","0.05","0.55","0.505"], "answer":"0.05"},
    {"q":"Complete the pattern: A, C, E, G, __", "options":["H","I","J","K"], "answer":"I"},
    {"q":"If today is Monday, what day will it be after 10 days?", "options":["Wednesday","Thursday","Friday","Saturday"], "answer":"Thursday"},
    {"q":"A product costs ₹800 after a 20% discount. What was its original price?", "options":["₹900","₹960","₹1000","₹1200"], "answer":"₹1000"},
    {"q":"Which word is closest in meaning to 'brief'?", "options":["Short","Huge","Late","Complex"], "answer":"Short"}
]

def logout():
    st.session_state.user = None
    st.session_state.page = "Home"
    st.rerun()

def show_auth():
    st.markdown('<div class="hero"><h1>🎓 CareerPath</h1><p>Your one-stop portal for career guidance, courses, scholarships and placements.</p></div>', unsafe_allow_html=True)
    st.write("")
    login_tab, register_tab = st.tabs(["Login", "Create student account"])
    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email address")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True)
            if submitted:
                user = authenticate(email, password)
                if user:
                    st.session_state.user = user
                    st.session_state.page = "Home"
                    st.rerun()
                else:
                    st.error("Invalid email or password.")
        st.caption("Demo administrator: admin@careerpath.com | Password: Admin@123")
    with register_tab:
        with st.form("register_form"):
            name = st.text_input("Full name")
            email = st.text_input("Email address", key="reg_email")
            password = st.text_input("Create password", type="password", key="reg_password")
            confirm = st.text_input("Confirm password", type="password")
            education = st.selectbox("Current education", ["PUC / 12th", "Diploma", "Undergraduate", "Postgraduate", "Other"])
            marks = st.number_input("Percentage / marks (0–100)", min_value=0.0, max_value=100.0, value=70.0)
            interests = st.text_input("Your interests (e.g. coding, design, business)")
            submitted = st.form_submit_button("Register", use_container_width=True)
            if submitted:
                if not name.strip() or not email.strip() or not password:
                    st.error("Please fill in all required fields.")
                elif password != confirm:
                    st.error("Passwords do not match.")
                elif len(password) < 8:
                    st.error("Use a password with at least 8 characters.")
                else:
                    ok, message = register_user(name, email, password, education, marks, interests)
                    if ok:
                        st.success(message)
                    else:
                        st.error(message)

def home_page(user):
    counts = get_counts()
    st.markdown(f'<div class="hero"><h1>Welcome, {user["name"]} 👋</h1><p>Explore opportunities and plan your next career step.</p></div>', unsafe_allow_html=True)
    st.write("")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Courses", counts["courses"])
    c2.metric("Scholarships", counts["scholarships"])
    c3.metric("Opportunities", counts["placements"])
    c4.metric("Your aptitude tests", len(get_test_results(user["id"])))
    st.subheader("Explore CareerPath")
    cards = [
        ("🧠 Aptitude Test","Practice reasoning and quantitative questions."),
        ("🧭 Career Guidance","Explore career paths based on your interests."),
        ("📚 Course Information","Discover courses and eligibility requirements."),
        ("🎓 Scholarship Alerts","Check sample scholarships and eligibility."),
        ("💼 Placement Information","Explore jobs, internships and interview tips.")
    ]
    cols = st.columns(3)
    for i,(title,desc) in enumerate(cards):
        with cols[i%3]:
            st.info(f"**{title}**\n\n{desc}")
    st.caption("Information in this prototype includes sample records. Always verify current eligibility, deadlines and openings on official websites.")

def aptitude_page(user):
    st.title("🧠 Aptitude Test")
    st.write("Answer the 10 multiple-choice questions. Each correct answer carries 1 mark.")
    with st.form("aptitude_form"):
        answers = {}
        for i,item in enumerate(QUESTIONS):
            st.markdown(f"**Q{i+1}. {item['q']}**")
            answers[i] = st.radio("Select an answer", item["options"], key=f"apt_{i}", index=None, horizontal=True, label_visibility="collapsed")
        submitted = st.form_submit_button("Submit test", use_container_width=True)
    if submitted:
        unanswered = [i for i,a in answers.items() if a is None]
        if unanswered:
            st.warning(f"Please answer all questions. Remaining: {len(unanswered)}")
        else:
            score = sum(answers[i] == QUESTIONS[i]["answer"] for i in range(len(QUESTIONS)))
            save_test_result(user["id"], score, len(QUESTIONS))
            st.session_state.last_score = score
            st.success(f"Your score: {score}/10 ({score*10}%)")
            if score >= 8:
                st.write("Excellent performance! Keep practising to maintain your skills.")
            elif score >= 5:
                st.write("Good effort. Practise regularly to improve.")
            else:
                st.write("Keep learning. Review basic quantitative and reasoning concepts.")
    if "last_score" in st.session_state:
        st.metric("Latest score", f"{st.session_state.last_score}/10")
    st.subheader("Previous attempts")
    results = get_test_results(user["id"])
    if results:
        st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)
    else:
        st.caption("No test attempts yet.")

def career_page(user):
    st.title("🧭 Career Guidance")
    st.write("Choose your interests and explore suggested career paths. These are general suggestions, not a formal career assessment.")
    interest_options = ["Programming", "Mathematics", "Design", "Business", "Communication", "Science", "Data analysis", "Helping people"]
    selected = st.multiselect("Select your interests", interest_options, default=[x.strip() for x in user["interests"].split(",") if x.strip() in interest_options])
    career_map = {
        "Programming":[("Software Developer","Build websites, applications and software systems.","Python, Java, C++, Data Structures, Git"),
                       ("Cybersecurity Analyst","Help protect systems and data.","Networking, Linux, Security fundamentals")],
        "Mathematics":[("Data Analyst","Use data and statistics to support decisions.","Excel, SQL, Python, Statistics"),
                       ("Actuarial / Quantitative Analyst","Apply mathematics and statistics to risk and finance.","Probability, Statistics, Finance")],
        "Design":[("UI/UX Designer","Design useful and accessible digital experiences.","Figma, User research, Prototyping")],
        "Business":[("Business Analyst","Understand business needs and improve processes.","Excel, SQL, Communication, Analysis"),
                    ("Product Manager","Coordinate product goals, users and development teams.","Communication, Research, Product thinking")],
        "Communication":[("Technical Writer","Explain technical topics clearly.","Writing, Research, Documentation")],
        "Science":[("Research Assistant","Support experiments, analysis and research.","Scientific methods, Statistics, Documentation")],
        "Data analysis":[("Data Scientist","Analyse data and build predictive models.","Python, SQL, Statistics, Machine Learning")],
        "Helping people":[("Teacher / Learning Designer","Support learning and create educational content.","Subject knowledge, Communication, Teaching methods")]
    }
    if st.button("Get career recommendations"):
        matches = []
        for interest in selected:
            matches.extend(career_map.get(interest, []))
        if matches:
            for title,desc,skills in matches:
                with st.container(border=True):
                    st.subheader(title)
                    st.write(desc)
                    st.write(f"**Skills to develop:** {skills}")
        else:
            st.info("Select at least one interest to see recommendations.")
    st.subheader("General career preparation")
    st.write("- Build small projects to demonstrate your skills.")
    st.write("- Create a clear resume and professional profile.")
    st.write("- Practise aptitude, communication and interview skills.")
    st.write("- Seek guidance from faculty, mentors and professionals.")

def courses_page():
    st.title("📚 Course Information")
    rows = get_rows("courses")
    query = st.text_input("Search courses by name or field")
    if query:
        rows = [r for r in rows if query.lower() in (r["name"]+" "+r["field"]).lower()]
    if rows:
        for r in rows:
            with st.container(border=True):
                st.subheader(r["name"])
                st.caption(f'{r["field"]} | Duration: {r["duration"]}')
                st.write(f'**Eligibility:** {r["eligibility"]}')
                st.write(r["description"])
    else:
        st.info("No matching courses found.")

def scholarships_page(user):
    st.title("🎓 Scholarship Alerts")
    st.write("Enter your details to find sample scholarships whose listed criteria you may meet.")
    income = st.number_input("Annual family income (₹)", min_value=0, max_value=10000000, value=200000, step=10000)
    marks = st.number_input("Your percentage / marks", min_value=0.0, max_value=100.0, value=float(user["marks"]), step=1.0)
    rows = get_rows("scholarships")
    eligible = [r for r in rows if marks >= r["min_marks"] and income <= r["max_income"]]
    st.subheader("Potential matches")
    if eligible:
        for r in eligible:
            with st.container(border=True):
                st.subheader(r["name"])
                st.write(f'**Provider:** {r["provider"]}')
                st.write(f'**Prototype criteria:** Minimum marks {r["min_marks"]}% | Maximum family income ₹{r["max_income"]:,.0f}')
                st.write(f'**Deadline:** {r["deadline"]}')
                st.write(r["description"])
                st.link_button("Visit official website", r["link"])
    else:
        st.info("No sample scholarships match the entered criteria.")
    st.warning("This is only a basic prototype filter. Actual scholarship eligibility may depend on category, state, course, institution, income certificates and other scheme-specific conditions. Verify everything on the official portal.")

def placements_page():
    st.title("💼 Placement & Internship Information")
    rows = get_rows("placements")
    kind = st.selectbox("Filter opportunity type", ["All", "Job", "Internship"])
    if kind != "All":
        rows = [r for r in rows if r["type"] == kind]
    if rows:
        for r in rows:
            with st.container(border=True):
                st.subheader(f'{r["company"]} – {r["role"]}')
                st.caption(f'{r["type"]} | Package / stipend: {r["package"]}')
                st.write(f'**Eligibility:** {r["eligibility"]}')
                st.write(f'**Deadline:** {r["deadline"]}')
                st.write(r["description"])
                st.link_button("Visit opportunity website", r["link"])
    else:
        st.info("No opportunities available for this filter.")
    st.subheader("Interview preparation tips")
    st.write("1. Understand the job description and required skills.")
    st.write("2. Practise aptitude and basic technical questions.")
    st.write("3. Prepare a short self-introduction.")
    st.write("4. Be ready to explain your academic and personal projects.")
    st.write("5. Ask thoughtful questions and communicate clearly.")

def admin_page():
    st.title("🛠️ Administrator Dashboard")
    counts = get_counts()
    a,b,c,d = st.columns(4)
    a.metric("Students", counts["students"])
    b.metric("Courses", counts["courses"])
    c.metric("Scholarships", counts["scholarships"])
    d.metric("Placements", counts["placements"])
    tab1,tab2,tab3 = st.tabs(["Add course","Add scholarship","Add placement"])
    with tab1:
        with st.form("add_course_form"):
            name = st.text_input("Course name")
            field = st.text_input("Field / category")
            eligibility = st.text_area("Eligibility")
            duration = st.text_input("Duration")
            description = st.text_area("Description")
            if st.form_submit_button("Add course"):
                if all([name.strip(),field.strip(),eligibility.strip(),duration.strip(),description.strip()]):
                    add_course(name,field,eligibility,duration,description)
                    st.success("Course added successfully.")
                    st.rerun()
                else:
                    st.error("Please complete all fields.")
    with tab2:
        with st.form("add_scholarship_form"):
            name = st.text_input("Scholarship name")
            provider = st.text_input("Provider")
            min_marks = st.number_input("Minimum marks (%)",0.0,100.0,50.0)
            max_income = st.number_input("Maximum annual family income (₹)",0,10000000,500000,step=10000)
            deadline = st.text_input("Deadline / status")
            link = st.text_input("Official URL")
            description = st.text_area("Description")
            if st.form_submit_button("Add scholarship"):
                if all([name.strip(),provider.strip(),deadline.strip(),link.startswith("https://"),description.strip()]):
                    add_scholarship(name,provider,min_marks,max_income,deadline,link,description)
                    st.success("Scholarship added successfully.")
                    st.rerun()
                else:
                    st.error("Complete all fields and provide an HTTPS URL.")
    with tab3:
        with st.form("add_placement_form"):
            company = st.text_input("Company / provider")
            role = st.text_input("Role / opportunity")
            type_ = st.selectbox("Type",["Job","Internship"])
            eligibility = st.text_area("Eligibility")
            package = st.text_input("Package / stipend")
            deadline = st.text_input("Deadline / status")
            link = st.text_input("Official URL")
            description = st.text_area("Description")
            if st.form_submit_button("Add placement"):
                if all([company.strip(),role.strip(),eligibility.strip(),package.strip(),deadline.strip(),link.startswith("https://"),description.strip()]):
                    add_placement(company,role,type_,eligibility,package,deadline,link,description)
                    st.success("Placement added successfully.")
                    st.rerun()
                else:
                    st.error("Complete all fields and provide an HTTPS URL.")
    st.subheader("Current records")
    for label,table in [("Courses","courses"),("Scholarships","scholarships"),("Placements","placements")]:
        with st.expander(label):
            records = get_rows(table)
            if records:
                st.dataframe(pd.DataFrame(records), use_container_width=True, hide_index=True)
            else:
                st.caption("No records yet.")

def main():
    if st.session_state.user is None:
        show_auth()
        return

    user = st.session_state.user
    with st.sidebar:
        st.title("🎓 CareerPath")
        st.write(f'Logged in as **{user["name"]}**')
        if user["email"] == "admin@careerpath.com":
            pages = ["Home","Admin Dashboard"]
        else:
            pages = ["Home","Aptitude Test","Career Guidance","Course Information","Scholarship Alerts","Placement Information","My Profile"]
        page = st.radio("Navigation", pages, key="navigation")
        st.divider()
        if st.button("Logout", use_container_width=True):
            logout()

    if page == "Home":
        home_page(user)
    elif page == "Aptitude Test":
        aptitude_page(user)
    elif page == "Career Guidance":
        career_page(user)
    elif page == "Course Information":
        courses_page()
    elif page == "Scholarship Alerts":
        scholarships_page(user)
    elif page == "Placement Information":
        placements_page()
    elif page == "Admin Dashboard":
        admin_page()
    elif page == "My Profile":
        st.title("👤 My Profile")
        st.write(f'**Name:** {user["name"]}')
        st.write(f'**Email:** {user["email"]}')
        st.write(f'**Education:** {user["education"]}')
        st.write(f'**Marks:** {user["marks"]}%')
        st.write(f'**Interests:** {user["interests"] or "Not provided"}')
        st.subheader("Aptitude test history")
        results = get_test_results(user["id"])
        if results:
            st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)
        else:
            st.caption("You have not taken an aptitude test yet.")

main()
