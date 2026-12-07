CareerPath – Career Guidance and Information Portal

FEATURES
- Student registration and login
- English and Kannada interface labels
- Light and Dark appearance toggle in the sidebar
- Career guidance across multiple interest areas
- Aptitude Stage 1 (Easy) and Stage 2 (Medium), 12 questions each
- Stage 2 unlocks after a Stage 1 attempt; retakes are allowed
- Scores, skill-area breakdowns, attempt history and saved answer explanations
- Course, scholarship and job/internship information
- Student profile and administrator dashboard
- SQLite database with automatic migration from the earlier test-results schema

REQUIREMENTS
- Python 3.10 or later
- Windows PowerShell

SETUP
1. Extract this ZIP.
2. Open PowerShell in the extracted CareerPath folder (the folder containing app.py).
3. Run:
   python -m pip install -r requirements.txt
4. Run:
   python -m streamlit run app.py

DEMO ADMINISTRATOR
Email: admin@careerpath.com
Password: Admin@123
The administrator account is created only if it does not already exist. If you previously changed its password, the existing password remains active.

DATABASE
The careerpath.db file is created automatically in the folder from which the app is launched. Keep launching from this CareerPath folder so the same database is used. Back up this file to preserve student records.

NOTE
This is an academic prototype. Course, scholarship and opportunity details are reference information; verify official eligibility, deadlines and openings before applying.
