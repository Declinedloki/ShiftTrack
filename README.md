# ShiftTrack

**Antonio Sinues | Final software development project**

ShiftTrack is a local web application for working students and employees with variable schedules. It combines work-hour tracking and personal task management.

## Features
- Registration and login with hashed passwords and user-specific records.
- Add and delete shifts; calculate paid hours after unpaid breaks, including overnight shifts.
- Monday–Sunday weekly totals (shifts are assigned to their starting date).
- Dashboard with upcoming shifts and unfinished tasks.
- Add, complete and delete tasks with optional due dates.
- Responsive interface, server-side form validation and CSRF tokens.

## Run on Windows
Install Python 3.10 or newer from https://www.python.org/downloads/ (enable Add Python to PATH). Extract the ZIP, open the ShiftTrack folder, and double-click `START_WINDOWS.bat`. If the browser opens before Flask is ready, refresh it. Alternatively, open a terminal in this folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

On macOS/Linux use `python3 -m venv .venv`, then `.venv/bin/python -m pip install -r requirements.txt` and `.venv/bin/python app.py`.

Visit http://127.0.0.1:5000 and register an account. The database is created automatically. Stop the server with Ctrl+C. The default session key is randomly generated at startup; optionally set SECRET_KEY in your environment for persistent sessions. This is a local classroom application, not a production deployment.

## Architecture
Browser (HTML/CSS/JavaScript) → Flask routes and Python logic → SQLite database. Flask renders templates with stored data. The users, shifts and tasks tables are linked by user ID.

## Demo
Register a test account. Add a shift dated today from 07:00 to 16:30 with a 30-minute break: expect 9.00 paid hours. Add a task called Complete Final Presentation, then mark it complete. Return to the dashboard to see updated totals and unfinished tasks. Show `hours_for_shift`, `dashboard`, and the shift/task routes in `app.py`.

## Tests
Run `python -m unittest discover -s tests -v` using the virtual environment. GitHub Actions also runs the tests on push. See [test plan](docs/ShiftTrack_Test_Plan.html) and [design document](docs/ShiftTrack_Design_Document.docx). The design document describes the original project plan. All six milestones are reported complete by the student; this package has been syntax checked but Flask runtime tests could not be executed in the packaging environment.

## Repository upload
See [GitHub setup](docs/GITHUB_SETUP.md). Never upload `.venv`, `.env`, or generated databases. GitHub stores the source code; GitHub Pages cannot run this Flask backend.

## Future enhancements
Shift/task editing, payroll estimates, reminders, calendar integration and production hosting.
