CAREERPATH - UPDATED PROJECT

FEATURES
- Light, readable Streamlit interface and dashboard navigation.
- Aptitude assessment: 3 stages (Foundation, Intermediate, Advanced), Sets A-D, 45 questions per set (15 Numerical, 15 Logical, 15 Verbal). A score of 20/45 passes and unlocks the next stage. Failed attempts can retry another set.
- Career guidance: 70+ role suggestions across programming, data/AI, security/networks, design/media, business/finance, science/education, and people/communication.
- Course information: Undergraduate, Postgraduate and Other filters with expanded details for selected programmes.
- Scholarships retained, with student profile CGPA used in the basic matching filter.
- Placement profile records CGPA and active backlog status. The app displays opportunity notifications to students with CGPA >= 8.0 and no active backlogs. Admin-added opportunities appear on the next app refresh/page load.
- LeetCode practice: 130+ curated problem links, topic and difficulty filters, per-account progress.

IMPORTANT LIMITATIONS
- LeetCode completion is self-reported in this version. The public LeetCode problem URLs do not provide a reliable way for this app to verify a student's submission automatically. An authenticated supported integration or proof-review workflow would be needed for automatic verification.
- Course eligibility, admission rules, scholarship criteria and job openings change. Confirm current requirements on the official institution/provider website.
- Placement notification matching currently applies the app-wide rule of CGPA >= 8.0 and no active backlogs. Employers may set additional criteria in their listing descriptions.
- Existing student CGPA values are migrated from the old percentage field as percentage/10, which is an approximation. Students should update their profile data if this does not reflect their actual CGPA.

RUN LOCALLY
1. Extract the ZIP.
2. Open the inner CareerPath folder (the one containing app.py and requirements.txt) in VS Code or PowerShell.
3. Install dependencies:
   python -m pip install -r requirements.txt
4. Start the app:
   python -m streamlit run app.py
5. Open http://localhost:8501

DEMO ADMIN LOGIN
Email: admin@careerpath.com
Password: Admin@123
Change the demo password before deploying for real users.
