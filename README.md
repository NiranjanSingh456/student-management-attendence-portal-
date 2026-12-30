# Team 1 | College Student Management & Attendance Portal
JBAS internship edition • FastAPI, SQLAlchemy, SQLite, HTML, CSS and JavaScript

## Run from VS Code on Windows
Extract the entire ZIP into a writable folder. Install Python 3.11–3.13 with pip. Open the folder containing Start.bat in VS Code. Open Terminal > New Terminal. In PowerShell run each line separately:

    py -3 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
    .\.venv\Scripts\python.exe backend\main.py

If py is unavailable use python instead of py -3. Alternatively double-click Start.bat. Internet is needed to install the dependencies. Wait for Uvicorn to start and open http://127.0.0.1:8001 in Chrome or Edge. Do not open index.html directly. The same server hosts the pages and API. Keep the terminal open. Stop with Ctrl+C. On later runs only the last command is needed.

On macOS/Linux:

    python3 -m venv .venv
    .venv/bin/python -m pip install -r backend/requirements.txt
    .venv/bin/python backend/main.py

If the port is occupied change 8001 in backend/main.py and open the matching URL. Check /health for database connectivity and /docs for API documentation.

## Demonstration accounts
Shared password Team1Demo! for these fictional users.

| Email | Access |
| --- | --- |
| admin@example.com | Academic records, profiles, login linking, marking, corrections and reports |
| hod@example.com | Academic and profile directories, marking, corrections and reports |
| faculty@example.com | Directories and reports, marking assigned subjects as Ravi Das |
| student@example.com | Asha Rao's own history and reports |

## Classroom walkthrough
1. Sign in as admin. Reports show Asha at 75%, Nikhil at 50%, Meera at 100% and Arun at 100%. Filter by subject or dates. Export CSV or print the report.
2. Sign out. As faculty select Mark attendance, Python, section A, today and period 1. Choose Present for all four students and save. History should contain four new entries. Saving the same period again is blocked.
3. As student verify Asha's percentage rose to 80%. Students cannot see classmates' attendance. Use separate browser tabs with independent logins or sign out before switching.
4. As HOD open History and correct Asha's new entry to Absent with a reason. Reports should now show 60%. Corrections append a reason to the record.
5. As admin add a student using a unique admission number and fictional phone numbers of at least 10 digits. Choose the matching course, year, semester and section. Under Accounts create the student's login. A new student starts with no attendance data.
6. To set up another class create department, course, academic year, semester, section and subject in order. Create faculty in the same department, link a login and add the faculty-subject assignment. Academic years cannot overlap.

## How attendance works
One session per section, date and period. Every active student in the current section must have one status. Present and Late count as attended. Approved leave is excluded. Percentage = 100 × (Present + Late) / (Present + Late + Absent). The minimum is 75%, inclusive. Empty denominators show No data. Reports use the selected date range and subject. History supports corrections by administrators and HODs. Use fictional data only.

## Implementation and testing
The uploaded FastAPI models, schemas, authentication, routers, login page and styles form the basis of this version. backend/portal.py supplies new demo data, role-specific dashboard records, account linking and corrections. frontend/portal.js replaces the disconnected dashboard scripts. The session-to-record relationship now persists all attendance rows. The student-facing report is filtered by account on the server.

From the project root after installing dependencies run:

    .\.venv\Scripts\python.exe backend\test_portal.py

This runs in-process API checks with a separate temporary database. Expected ending: All portal integration checks passed. No live server is required for the tests.

## Scope and data handling
This is a local classroom build for student records and manual attendance. Staff reports span the demo college. Parent access, timetable scheduling, notifications and self-service password recovery were empty placeholders in the original and are outside this build. CSV and browser print are provided for reporting. The previous .env, database, uploads and virtual environment are excluded. Start from the clean archive without merging an old database. SQLite creates database/college.db automatically. To reset, stop the server and move that file to a private backup folder. Restarting invalidates existing tokens by default. Do not publish this demo server or use real student information.
