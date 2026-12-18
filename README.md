# Student Details Management System v2.0

A beginner-friendly student records project with a browser app backed by MongoDB Atlas and a Tkinter desktop app backed by local SQLite.

## Features

- Add, view, search, update, and delete student records
- Validate required fields and prevent duplicate Register Numbers
- Seed three demo records when the selected database is empty
- Cache student list and search reads in memory; successful changes refresh the cache
- Export all records to `students_export.csv`
- Responsive browser interface served by a local Python web server

## Requirements

- Python 3.8 or newer
- PyMongo (installed from `requirements.txt`)

Install the dependency:

```powershell
py -m pip install -r requirements.txt
```

## Run the Web App on Windows

Set `MONGODB_URI` to your MongoDB Atlas connection string, then run:

```powershell
Copy-Item .env.example .env
# Edit .env and set MONGODB_URI to your Atlas connection string.
py web_app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. The web app uses the `student_management` database by default; set `MONGODB_DATABASE` to use another database name.

Install dependencies first with `py -m pip install -r requirements.txt`. Create an Atlas cluster, a database user, and an IP access-list entry for the app's network. Keep `.env` and its connection string private; never commit it to GitHub. Atlas creates the database and `students` collection automatically when the app first starts.

## Run the Desktop App

```powershell
py student_management.py
```

The desktop app continues to use the local `students.db` file. It does not share records with the Atlas-backed browser app.

## Deploy on Render

Create a Render Web Service from the GitHub repository with Python 3, branch `main`, and the root directory left blank. Set these commands:

- Build command: `pip install -r requirements.txt`
- Start command: `python web_app.py`

Add the environment variable `MONGODB_URI` with your Atlas connection string. Optionally add `MONGODB_DATABASE=student_management`. The server reads Render's `PORT` variable automatically. No Render disk is needed for web records because they are stored in Atlas. The committed `.env.example` is only a template; Render should use its Environment settings, not a `.env` file.
