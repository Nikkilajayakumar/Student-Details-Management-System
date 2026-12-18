"""MongoDB storage for the browser-based student management app."""

import os
import re

from pymongo import ASCENDING, MongoClient

from student_management import COLUMNS


SAMPLE_STUDENTS = (
    ("23AD078", "Aarav Kumar", "AI & DS", "3rd", "aarav@example.com"),
    ("23CS041", "Diya Sharma", "CSE", "3rd", "9876543210"),
    ("24EC016", "Rohan Patel", "ECE", "2nd", "rohan@example.com"),
)


class MongoStudentDatabase:
    """Store student records in MongoDB Atlas with a small in-memory read cache."""

    def __init__(self, client=None, database_name=None):
        if client is None:
            connection_string = os.environ.get("MONGODB_URI", "").strip()
            if not connection_string:
                raise RuntimeError("Set the MONGODB_URI environment variable to connect to MongoDB Atlas.")
            client = MongoClient(connection_string, serverSelectionTimeoutMS=10000)

        self.client = client
        selected_database = database_name or os.environ.get("MONGODB_DATABASE", "student_management")
        self.collection = self.client[selected_database]["students"]
        self._students_cache = {}

        self.collection.create_index([("register_number", ASCENDING)], unique=True)
        if self.collection.count_documents({}) == 0:
            self.collection.insert_many(
                [dict(zip(COLUMNS, student)) for student in SAMPLE_STUDENTS]
            )

    def add_student(self, student):
        self.collection.insert_one(dict(zip(COLUMNS, student)))
        self._students_cache.clear()

    def update_student(self, original_register_number, student):
        result = self.collection.update_one(
            {"register_number": original_register_number},
            {"$set": dict(zip(COLUMNS, student))},
        )
        if result.matched_count == 0:
            raise LookupError("The selected student no longer exists.")
        self._students_cache.clear()

    def delete_student(self, register_number):
        result = self.collection.delete_one({"register_number": register_number})
        if result.deleted_count == 0:
            raise LookupError("The selected student no longer exists.")
        self._students_cache.clear()

    def get_students(self, search_text=""):
        search_text = search_text.strip()
        cache_key = search_text.casefold()
        if cache_key in self._students_cache:
            return list(self._students_cache[cache_key])

        if search_text:
            pattern = re.escape(search_text)
            query = {
                "$or": [
                    {"register_number": {"$regex": pattern, "$options": "i"}},
                    {"student_name": {"$regex": pattern, "$options": "i"}},
                ]
            }
        else:
            query = {}

        projection = {column: 1 for column in COLUMNS}
        projection["_id"] = 0
        documents = self.collection.find(query, projection).sort("register_number", 1)
        students = tuple(
            tuple(document.get(column, "") for column in COLUMNS)
            for document in documents
        )
        self._students_cache[cache_key] = students
        return list(students)

    def close(self):
        self.client.close()