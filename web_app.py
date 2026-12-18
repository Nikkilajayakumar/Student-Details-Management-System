"""Local browser interface for the Student Details Management System."""

import csv
import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from dotenv import load_dotenv
from pymongo.errors import DuplicateKeyError, PyMongoError

from mongo_database import MongoStudentDatabase
from student_management import (
    COLUMNS,
    COLUMN_LABELS,
    DEPARTMENTS,
    EXPORT_PATH,
    YEARS,
)


WEB_ROOT = Path(__file__).resolve().with_name("web")
load_dotenv(Path(__file__).resolve().with_name(".env"))
HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", os.environ.get("STUDENT_APP_PORT", "8000")))


class StudentManagementHandler(BaseHTTPRequestHandler):
    """Serve the web files and a small JSON API backed by MongoDB."""

    def do_GET(self):
        request = urlsplit(self.path)
        if request.path == "/api/students":
            self._get_students(request.query)
        elif request.path == "/api/export":
            self._export_csv()
        elif request.path.startswith("/api/"):
            self._send_json(404, {"error": "API route not found."})
        else:
            self._serve_file(request.path)

    def do_POST(self):
        if urlsplit(self.path).path != "/api/students":
            self._send_json(404, {"error": "API route not found."})
            return
        try:
            student = self._validated_student(self._read_json())
            self.server.database.add_student(student)
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
        except DuplicateKeyError:
            self._send_json(409, {"error": "That Register Number already exists."})
        except PyMongoError:
            self._send_json(500, {"error": "The student could not be saved to the database."})
        else:
            self._send_json(201, {"message": "Student added."})

    def do_PUT(self):
        register_number = self._student_id_from_path()
        if register_number is None:
            self._send_json(404, {"error": "Student route not found."})
            return
        try:
            student = self._validated_student(self._read_json())
            self.server.database.update_student(register_number, student)
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
        except DuplicateKeyError:
            self._send_json(409, {"error": "Another student already uses that Register Number."})
        except LookupError as error:
            self._send_json(404, {"error": str(error)})
        except PyMongoError:
            self._send_json(500, {"error": "The student could not be updated."})
        else:
            self._send_json(200, {"message": "Student updated."})

    def do_DELETE(self):
        register_number = self._student_id_from_path()
        if register_number is None:
            self._send_json(404, {"error": "Student route not found."})
            return
        try:
            self.server.database.delete_student(register_number)
        except LookupError as error:
            self._send_json(404, {"error": str(error)})
        except PyMongoError:
            self._send_json(500, {"error": "The student could not be deleted."})
        else:
            self._send_json(200, {"message": "Student deleted."})

    def _get_students(self, query_string):
        search_text = parse_qs(query_string).get("q", [""])[0].strip()
        try:
            database = self.server.database
            students = database.get_students(search_text)
            all_students = database.get_students()
        except PyMongoError:
            self._send_json(500, {"error": "Could not load student records."})
            return

        summary = {
            "total": len(all_students),
            "departments": len({student[2] for student in all_students}),
            "first_year": sum(student[3] == "1st" for student in all_students),
        }
        records = [dict(zip(COLUMNS, student)) for student in students]
        self._send_json(200, {"students": records, "summary": summary})

    def _export_csv(self):
        try:
            with EXPORT_PATH.open("w", newline="", encoding="utf-8-sig") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(COLUMN_LABELS)
                writer.writerows(self.server.database.get_students())
            content = EXPORT_PATH.read_bytes()
        except (OSError, PyMongoError, csv.Error):
            self._send_json(500, {"error": "Could not export the student records."})
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", 'attachment; filename="students_export.csv"')
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _read_json(self):
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            if content_length <= 0 or content_length > 65536:
                raise ValueError("Please send a valid student form.")
            payload = json.loads(self.rfile.read(content_length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("The request body must contain valid JSON.")
        if not isinstance(payload, dict):
            raise ValueError("Student details must be sent as an object.")
        return payload

    @staticmethod
    def _validated_student(payload):
        student = tuple(
            str(payload.get(key, "")).strip()
            for key in COLUMNS
        )
        register_number, student_name, department, year, _contact = student
        student = (register_number.upper(), student_name, department, year, student[4])
        if not all(student[:4]):
            raise ValueError("Register Number, name, department, and year are required.")
        if department not in DEPARTMENTS:
            raise ValueError("Choose a department from the list.")
        if year not in YEARS:
            raise ValueError("Choose a year from the list.")
        return student

    def _student_id_from_path(self):
        parts = urlsplit(self.path).path.split("/")
        if len(parts) != 4 or parts[1] != "api" or parts[2] != "students" or not parts[3]:
            return None
        return unquote(parts[3])

    def _serve_file(self, request_path):
        relative_path = unquote(request_path.lstrip("/")) or "index.html"
        web_root = WEB_ROOT.resolve()
        file_path = (web_root / relative_path).resolve()
        if file_path != web_root and web_root not in file_path.parents:
            self._send_json(403, {"error": "That file is not available."})
            return
        if not file_path.is_file():
            self._send_json(404, {"error": "Page not found."})
            return
        content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
        content = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def _send_json(self, status, payload):
        content = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format_string, *args):
        print(f"{self.address_string()} - {format_string % args}")


def main():
    database = None
    try:
        database = MongoStudentDatabase()
        server = ThreadingHTTPServer((HOST, PORT), StudentManagementHandler)
        server.database = database
    except (OSError, PyMongoError, RuntimeError) as error:
        print(f"Could not start the student web app: {error}")
        if database is not None:
            database.close()
        return

    print(f"Student Details Management System is running at http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping the student web app...")
    finally:
        server.server_close()
        database.close()


if __name__ == "__main__":
    main()
