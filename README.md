# Student Details Management System v2.0

A beginner-friendly student records project built with Python 3, SQLite, and the Python standard library. Use the browser-based frontend or the Tkinter desktop app.

## Features

- Add, view, search, update, and delete student records
- Validate required fields and prevent duplicate Register Numbers
- Store records locally in `students.db`; add three demo records on first run
- Cache student list and search reads in memory; successful changes refresh the cache
- Export all records to `students_export.csv`
- Responsive browser interface served by a local Python web server

## Requirements

- Python 3.8 or newer
- No third-party packages required

## Run the Web App on Windows

Open this folder in VS Code, open the integrated terminal, and run:

```powershell
py web_app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. The server uses only Python's built-in modules.

## Run the Desktop App

```powershell
py student_management.py
```

The web and desktop apps use the same `students.db`. The database and exported CSV are created next to the Python files.
