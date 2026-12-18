"""Student Details Management System v2.0

A small desktop CRUD application built with Python's standard library.
"""

import csv
import os
import sqlite3
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import messagebox, ttk
except ImportError:
    tk = None
    messagebox = None
    ttk = None


APP_TITLE = "Student Details Management System v2.0"
DEPARTMENTS = ("AI & DS", "CSE", "ECE", "EEE", "MECH", "IT")
YEARS = ("1st", "2nd", "3rd", "4th")
COLUMNS = ("register_number", "student_name", "department", "year", "contact")
COLUMN_LABELS = ("Register Number", "Student Name", "Department", "Year", "Email or Phone")
DATABASE_PATH = Path(
    os.environ.get("STUDENT_DB_PATH", Path(__file__).resolve().with_name("students.db"))
).expanduser()
EXPORT_PATH = Path(__file__).resolve().with_name("students_export.csv")


class StudentDatabase:
    """Create and access the local SQLite database."""

    def __init__(self, database_path=DATABASE_PATH):
        self.database_path = database_path
        self._create_table()
        self._seed_sample_data()
        self._students_cache = {}

    def _connect(self):
        return sqlite3.connect(self.database_path)

    def _create_table(self):
        with self._connect() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS students (
                    register_number TEXT PRIMARY KEY,
                    student_name TEXT NOT NULL,
                    department TEXT NOT NULL,
                    year TEXT NOT NULL,
                    contact TEXT DEFAULT ''
                )"""
            )

    def _seed_sample_data(self):
        samples = (
            ("23AD078", "Aarav Kumar", "AI & DS", "3rd", "aarav@example.com"),
            ("23CS041", "Diya Sharma", "CSE", "3rd", "9876543210"),
            ("24EC016", "Rohan Patel", "ECE", "2nd", "rohan@example.com"),
        )
        with self._connect() as connection:
            count = connection.execute("SELECT COUNT(*) FROM students").fetchone()[0]
            if count == 0:
                connection.executemany(
                    """INSERT INTO students
                       (register_number, student_name, department, year, contact)
                       VALUES (?, ?, ?, ?, ?)""",
                    samples,
                )

    def add_student(self, student):
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO students
                   (register_number, student_name, department, year, contact)
                   VALUES (?, ?, ?, ?, ?)""",
                student,
            )
            self._students_cache.clear()

    def update_student(self, original_register_number, student):
        with self._connect() as connection:
            cursor = connection.execute(
                """UPDATE students
                   SET register_number = ?, student_name = ?, department = ?,
                       year = ?, contact = ?
                   WHERE register_number = ?""",
                (*student, original_register_number),
            )
            if cursor.rowcount == 0:
                raise LookupError("The selected student no longer exists.")
        self._students_cache.clear()

    def delete_student(self, register_number):
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM students WHERE register_number = ?", (register_number,)
            )
            if cursor.rowcount == 0:
                raise LookupError("The selected student no longer exists.")
        self._students_cache.clear()

    def get_students(self, search_text=""):
        search_text = search_text.strip()
        cache_key = search_text.casefold()
        # Reuse each query result until a successful write clears stale rows.
        if cache_key in self._students_cache:
            return list(self._students_cache[cache_key])

        with self._connect() as connection:
            if search_text:
                pattern = f"%{search_text}%"
                rows = connection.execute(
                    """SELECT register_number, student_name, department, year, contact
                       FROM students
                       WHERE register_number LIKE ? COLLATE NOCASE
                          OR student_name LIKE ? COLLATE NOCASE
                       ORDER BY register_number""",
                    (pattern, pattern),
                ).fetchall()
            else:
                rows = connection.execute(
                    """SELECT register_number, student_name, department, year, contact
                       FROM students ORDER BY register_number"""
                ).fetchall()
            self._students_cache[cache_key] = tuple(rows)
            return list(rows)


class StudentManagementApp:
    """Build the GUI and connect its controls to the database."""

    def __init__(self, root):
        self.root = root
        self.database = StudentDatabase()
        self.selected_register_number = None

        self.root.title(APP_TITLE)
        self.root.geometry("1180x760")
        self.root.minsize(920, 620)
        self.root.configure(bg="#edf3f4")
        self._configure_styles()
        self._build_interface()
        self.refresh_table()

    def _configure_styles(self):
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TFrame", background="#edf3f4")
        style.configure("Panel.TFrame", background="#ffffff")
        style.configure("TLabel", background="#edf3f4", foreground="#263746", font=("Segoe UI", 10))
        style.configure("Panel.TLabel", background="#ffffff", foreground="#263746", font=("Segoe UI", 10))
        style.configure("Section.TLabel", background="#edf3f4", foreground="#173b43", font=("Segoe UI", 15, "bold"))
        style.configure("Subtitle.TLabel", background="#edf3f4", foreground="#62777b", font=("Segoe UI", 10))
        style.configure("Cache.TLabel", background="#d9eee8", foreground="#12675f", font=("Segoe UI", 9, "bold"), padding=(10, 5))
        style.configure("TLabelframe", background="#ffffff", bordercolor="#d5e0e1", relief="solid", borderwidth=1)
        style.configure("TLabelframe.Label", background="#ffffff", foreground="#173b43", font=("Segoe UI", 11, "bold"))
        style.configure("TEntry", padding=7)
        style.configure("TCombobox", padding=6)
        style.configure("TButton", padding=(10, 8), font=("Segoe UI", 9, "bold"), borderwidth=0)
        style.configure("Primary.TButton", background="#087f75", foreground="#ffffff")
        style.map("Primary.TButton", background=[("active", "#066b63")], foreground=[("disabled", "#d8e1e2")])
        style.configure("Danger.TButton", background="#f5e5e1", foreground="#9b4537")
        style.map("Danger.TButton", background=[("active", "#eed4ce")])
        style.configure("Quiet.TButton", background="#e8eff0", foreground="#26474c")
        style.map("Quiet.TButton", background=[("active", "#d8e5e6")])
        style.configure(
            "Treeview", rowheight=34, background="#ffffff", fieldbackground="#ffffff",
            foreground="#263746", font=("Segoe UI", 9), borderwidth=0, relief="flat",
        )
        style.configure("Treeview.Heading", background="#e5eeee", foreground="#173b43", font=("Segoe UI", 9, "bold"), padding=9)
        style.map("Treeview", background=[("selected", "#bfe4dc")], foreground=[("selected", "#173b43")])

    def _build_interface(self):
        page = ttk.Frame(self.root, padding=20)
        page.pack(fill="both", expand=True)

        header = tk.Frame(page, bg="#173b43", height=112)
        header.pack(fill="x", pady=(0, 18))
        header.pack_propagate(False)
        tk.Label(
            header, text="PYTHON DEVELOPMENT  /  COLLEGE RECORDS",
            bg="#173b43", fg="#7dd7c2", font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", padx=22, pady=(17, 3))
        tk.Label(
            header, text="Student Details Management",
            bg="#173b43", fg="#ffffff", font=("Segoe UI", 21, "bold"),
        ).pack(anchor="w", padx=22)
        tk.Label(
            header, text="A simple, fast workspace for student records",
            bg="#173b43", fg="#c5d8d8", font=("Segoe UI", 10),
        ).pack(anchor="w", padx=22, pady=(1, 0))

        content = ttk.Frame(page)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=0, minsize=300)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        form = ttk.LabelFrame(content, text="Student Details", padding=16)
        form.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        form.columnconfigure(0, weight=1)

        self.register_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.department_var = tk.StringVar()
        self.year_var = tk.StringVar()
        self.contact_var = tk.StringVar()

        self._add_form_field(form, "Register Number *", self.register_var, 0)
        self._add_form_field(form, "Student Name *", self.name_var, 1)
        self._add_form_field(form, "Department *", self.department_var, 2, values=DEPARTMENTS)
        self._add_form_field(form, "Year *", self.year_var, 3, values=YEARS)
        self._add_form_field(form, "Email or Phone", self.contact_var, 4)

        form_buttons = ttk.Frame(form, style="Panel.TFrame")
        form_buttons.grid(row=5, column=0, sticky="ew", pady=(16, 5))
        form_buttons.columnconfigure(0, weight=1)
        form_buttons.columnconfigure(1, weight=1)
        ttk.Button(form_buttons, text="Add Student", style="Primary.TButton", command=self.add_student).grid(row=0, column=0, sticky="ew", padx=(0, 5), pady=4)
        ttk.Button(form_buttons, text="Update Selected", style="Quiet.TButton", command=self.update_student).grid(row=0, column=1, sticky="ew", padx=(5, 0), pady=4)
        ttk.Button(form_buttons, text="Delete Selected", style="Danger.TButton", command=self.delete_student).grid(row=1, column=0, sticky="ew", padx=(0, 5), pady=4)
        ttk.Button(form_buttons, text="Clear Form", style="Quiet.TButton", command=self.clear_form).grid(row=1, column=1, sticky="ew", padx=(5, 0), pady=4)
        ttk.Button(form, text="Export to CSV", style="Quiet.TButton", command=self.export_csv).grid(row=6, column=0, sticky="ew", pady=(8, 0))
        ttk.Label(form, text="* Required fields", style="Panel.TLabel").grid(row=7, column=0, sticky="w", pady=(12, 0))

        records = ttk.Frame(content)
        records.grid(row=0, column=1, sticky="nsew")
        records.columnconfigure(0, weight=1)
        records.rowconfigure(2, weight=1)

        directory_header = ttk.Frame(records)
        directory_header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(directory_header, text="Student Directory", style="Section.TLabel").pack(side="left")
        ttk.Label(directory_header, text="MEMORY CACHE ON", style="Cache.TLabel").pack(side="right")

        search_bar = ttk.Frame(records)
        search_bar.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        search_bar.columnconfigure(0, weight=1)
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_bar, textvariable=self.search_var)
        search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        search_entry.bind("<Return>", lambda _event: self.search_students())
        ttk.Button(search_bar, text="Search", style="Primary.TButton", command=self.search_students).grid(row=0, column=1, padx=(0, 6))
        ttk.Button(search_bar, text="Show All", style="Quiet.TButton", command=self.show_all).grid(row=0, column=2)

        table_frame = ttk.Frame(records)
        table_frame.grid(row=2, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(table_frame, columns=COLUMNS, show="headings", selectmode="browse")
        self.tree.tag_configure("evenrow", background="#ffffff")
        self.tree.tag_configure("oddrow", background="#f3f8f7")
        widths = (125, 180, 110, 75, 190)
        for column, label, width in zip(COLUMNS, COLUMN_LABELS, widths):
            self.tree.heading(column, text=label)
            self.tree.column(column, width=width, minwidth=75, anchor="w")
        vertical_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        horizontal_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vertical_scroll.set, xscrollcommand=horizontal_scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical_scroll.grid(row=0, column=1, sticky="ns")
        horizontal_scroll.grid(row=1, column=0, sticky="ew")
        self.tree.bind("<<TreeviewSelect>>", self.load_selected_student)

        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(page, textvariable=self.status_var, style="Subtitle.TLabel").pack(anchor="w", pady=(10, 0))

    def _add_form_field(self, parent, label, variable, row, values=None):
        ttk.Label(parent, text=label, style="Panel.TLabel").grid(row=row * 2, column=0, sticky="w", pady=(8 if row else 0, 4))
        if values:
            field = ttk.Combobox(parent, textvariable=variable, values=values, state="readonly")
        else:
            field = ttk.Entry(parent, textvariable=variable)
        field.grid(row=row * 2 + 1, column=0, sticky="ew")

    def _form_values(self):
        register_number = self.register_var.get().strip().upper()
        student_name = self.name_var.get().strip()
        department = self.department_var.get().strip()
        year = self.year_var.get().strip()
        contact = self.contact_var.get().strip()
        if not register_number or not student_name or not department or not year:
            raise ValueError("Please complete all required fields.")
        if department not in DEPARTMENTS:
            raise ValueError("Please select a department from the list.")
        if year not in YEARS:
            raise ValueError("Please select a year from the list.")
        return register_number, student_name, department, year, contact

    def add_student(self):
        try:
            self.database.add_student(self._form_values())
        except ValueError as error:
            messagebox.showerror("Missing or invalid details", str(error), parent=self.root)
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate register number", "That Register Number already exists.", parent=self.root)
        except sqlite3.Error as error:
            messagebox.showerror("Database error", f"The student could not be added.\n\n{error}", parent=self.root)
        else:
            messagebox.showinfo("Student added", "The student record was added successfully.", parent=self.root)
            self.clear_form()
            self.refresh_table()

    def update_student(self):
        if not self.selected_register_number:
            messagebox.showwarning("Select a student", "Select a row in the table before updating.", parent=self.root)
            return
        try:
            student = self._form_values()
            self.database.update_student(self.selected_register_number, student)
        except ValueError as error:
            messagebox.showerror("Missing or invalid details", str(error), parent=self.root)
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate register number", "Another student already uses that Register Number.", parent=self.root)
        except (sqlite3.Error, LookupError) as error:
            messagebox.showerror("Update failed", str(error), parent=self.root)
        else:
            messagebox.showinfo("Student updated", "The student record was updated successfully.", parent=self.root)
            self.clear_form()
            self.refresh_table()

    def delete_student(self):
        register_number = self.selected_register_number
        if not register_number:
            messagebox.showwarning("Select a student", "Select a row in the table before deleting.", parent=self.root)
            return
        confirmed = messagebox.askyesno(
            "Confirm deletion", f"Delete student {register_number}? This cannot be undone.", parent=self.root
        )
        if not confirmed:
            return
        try:
            self.database.delete_student(register_number)
        except (sqlite3.Error, LookupError) as error:
            messagebox.showerror("Delete failed", str(error), parent=self.root)
        else:
            self.clear_form()
            self.refresh_table()
            messagebox.showinfo("Student deleted", "The student record was deleted.", parent=self.root)

    def load_selected_student(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            return
        values = self.tree.item(selection[0], "values")
        self.selected_register_number = values[0]
        self.register_var.set(values[0])
        self.name_var.set(values[1])
        self.department_var.set(values[2])
        self.year_var.set(values[3])
        self.contact_var.set(values[4])
        self.status_var.set(f"Selected {values[0]} for update or deletion")

    def refresh_table(self, search_text=""):
        try:
            students = self.database.get_students(search_text)
        except sqlite3.Error as error:
            messagebox.showerror("Database error", f"Could not load student records.\n\n{error}", parent=self.root)
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        for index, student in enumerate(students):
            row_style = "evenrow" if index % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=student, tags=(row_style,))
        self.status_var.set(f"{len(students)} student record(s) shown")

    def search_students(self):
        self.clear_form()
        self.refresh_table(self.search_var.get().strip())

    def show_all(self):
        self.search_var.set("")
        self.clear_form()
        self.refresh_table()

    def clear_form(self):
        self.selected_register_number = None
        self.register_var.set("")
        self.name_var.set("")
        self.department_var.set("")
        self.year_var.set("")
        self.contact_var.set("")
        for item in self.tree.selection():
            self.tree.selection_remove(item)

    def export_csv(self):
        try:
            students = self.database.get_students()
            with EXPORT_PATH.open("w", newline="", encoding="utf-8-sig") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(COLUMN_LABELS)
                writer.writerows(students)
        except (OSError, sqlite3.Error, csv.Error) as error:
            messagebox.showerror("Export failed", f"Could not export the records.\n\n{error}", parent=self.root)
        else:
            messagebox.showinfo("Export complete", f"All records were saved to:\n{EXPORT_PATH}", parent=self.root)


def main():
    if tk is None:
        print("Tkinter is unavailable. Use web_app.py to run the browser version.")
        return
    root = tk.Tk()
    try:
        StudentManagementApp(root)
    except (sqlite3.Error, OSError) as error:
        messagebox.showerror("Startup error", f"The application could not start.\n\n{error}", parent=root)
        root.destroy()
        return
    root.mainloop()


if __name__ == "__main__":
    main()
