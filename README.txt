# CareerPath – Career Guidance and Information Portal

## Requirements
- Python 3.10 or later
- VS Code (recommended)

## Setup on Windows PowerShell
```powershell
cd path\to\CareerPath
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks activation:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

## Demo administrator login
- Email: admin@careerpath.com
- Password: Admin@123

Change the demo password and add stronger account-management controls before any real deployment.
The database file `careerpath.db` is created automatically on first run.

## Notes
This is a college prototype. Scholarship eligibility rules, deadlines, course admissions and job openings are sample/reference data. Verify current information on official websites before applying.
