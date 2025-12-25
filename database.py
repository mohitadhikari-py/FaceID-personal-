# database.py
import sqlite3
import pickle
from datetime import datetime, timedelta
import pandas as pd
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

DB_NAME = "attendance_system.db"


def init_db():
    """Initialize the SQLite database with necessary tables."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # Table for storing student data and face encodings (BLOB)
    # ADDED: student_id and course fields
    c.execute('''CREATE TABLE IF NOT EXISTS students
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  student_id TEXT,           -- New: Student ID/roll number
                  course TEXT,               -- New: Course/class name
                  encoding BLOB NOT NULL,
                  registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')

    # Table for attendance logs
    c.execute('''CREATE TABLE IF NOT EXISTS attendance
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  student_id INTEGER,
                  timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY(student_id) REFERENCES students(id))''')

    # Create index for faster queries
    c.execute('''CREATE INDEX IF NOT EXISTS idx_students_id ON students(id)''')
    c.execute('''CREATE INDEX IF NOT EXISTS idx_attendance_student_time 
                 ON attendance(student_id, timestamp)''')

    conn.commit()
    conn.close()


def add_student(name, encoding, student_id=None, course=None):
    """Add a new student to the database with optional ID and course."""
    try:
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        # Serialize encoding to store in DB
        encoding_blob = pickle.dumps(encoding)

        # Insert with new fields (student_id and course can be NULL)
        c.execute("INSERT INTO students (name, student_id, course, encoding) VALUES (?, ?, ?, ?)",
                  (name, student_id, course, encoding_blob))

        conn.commit()
        conn.close()
        return True, None
    except Exception as e:
        return False, str(e)


def get_all_students():
    """Retrieve all student encodings, names, IDs, and courses."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, name, student_id, course, encoding FROM students ORDER BY name")
    data = c.fetchall()
    conn.close()

    students = []
    for row in data:
        # Deserialize the numpy array from BLOB
        encoding = pickle.loads(row[4])
        students.append({
            'id': row[0],
            'name': row[1],
            'student_id': row[2],
            'course': row[3],
            'encoding': encoding
        })
    return students


def mark_attendance(student_id):
    """Log attendance ensuring no duplicate entries within a short timeframe (e.g., 1 minute)."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # Get strict Local Time from PC
    now = datetime.now()
    one_minute_ago = now - timedelta(minutes=1)

    # Check for recent attendance using python datetime objects
    # We compare against the actual stored timestamp
    c.execute("""SELECT id FROM attendance 
                 WHERE student_id = ? 
                 AND timestamp > ?""", (student_id, one_minute_ago))

    if not c.fetchone():
        # Insert explicit LOCAL time instead of UTC default
        c.execute("INSERT INTO attendance (student_id, timestamp) VALUES (?, ?)", (student_id, now))
        conn.commit()
        conn.close()
        return True

    conn.close()
    return False


def get_attendance_logs():
    """Fetch attendance logs joined with student names, IDs, and courses."""
    conn = sqlite3.connect(DB_NAME)
    query = """
        SELECT 
            a.id, 
            s.name, 
            s.student_id,
            s.course,
            a.timestamp 
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        ORDER BY a.timestamp DESC
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def delete_student(student_id):
    """Delete a student from the database."""
    try:
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()

        # First delete attendance records for this student
        c.execute("DELETE FROM attendance WHERE student_id = ?", (student_id,))

        # Then delete the student
        c.execute("DELETE FROM students WHERE id = ?", (student_id,))

        conn.commit()
        conn.close()
        return True, None
    except Exception as e:
        return False, str(e)


def get_student_count():
    """Get total number of registered students."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM students")
    count = c.fetchone()[0]
    conn.close()
    return count


def get_total_attendance_count():
    """Get total number of attendance records."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM attendance")
    count = c.fetchone()[0]
    conn.close()
    return count