# SmartLearn – Smart Learning Management & Skill Recommendation Platform

A beginner-friendly Flask + SQLite web application prototype.

## Features
- Learner registration and login
- Learner profile and target career role
- Current skill selection
- Rule-based skill gap analysis
- Course recommendations for missing skills
- Course status and assessment score tracking
- Learning report with print option

## Requirements
- Python 3.10 or newer
- VS Code (recommended)

## Run on Windows PowerShell

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 in your browser.

The SQLite database `smartlearn.db` is created automatically when the application starts.

## Prototype note
The target-role skill lists and course catalogue are sample data stored in `database.py`. They can be expanded or replaced with verified course/job-market data. This prototype uses rule-based matching, not machine learning.

For deployment, change `app.secret_key`, disable Flask debug mode, and use a production WSGI server.
