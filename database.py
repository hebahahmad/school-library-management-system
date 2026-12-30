import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','teacher')));
CREATE TABLE IF NOT EXISTS attempts (username TEXT PRIMARY KEY, failures INTEGER NOT NULL, blocked REAL NOT NULL);
CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE COLLATE NOCASE, name TEXT NOT NULL, classroom TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)));
CREATE TABLE IF NOT EXISTS books (id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE COLLATE NOCASE, title TEXT NOT NULL, author TEXT NOT NULL, category TEXT NOT NULL, copies INTEGER NOT NULL CHECK(copies>=1), active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)));
CREATE TABLE IF NOT EXISTS loans (id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id), book_id INTEGER NOT NULL REFERENCES books(id), checked_out TEXT NOT NULL, due TEXT NOT NULL CHECK(due>=checked_out), returned TEXT CHECK(returned>=checked_out));
CREATE INDEX IF NOT EXISTS loans_book ON loans(book_id,returned);
CREATE INDEX IF NOT EXISTS loans_student ON loans(student_id,returned);
"""
def required(value):
    value = str(value).strip()
    if not value or len(value)>150:
        raise ValueError("Enter 1 to 150 characters.")
    return value

def iso(value):
    return date.fromisoformat(str(value)).isoformat()

class Library:
    def __init__(self,path=None):
        self.path = Path(path or os.getenv("LIBRARY_DB_PATH","data/library.sqlite3"))
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def connect(self,write=False):
        db = sqlite3.connect(self.path,timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def rows(self,query,params=()):
        with self.connect() as db:
            return [dict(r) for r in db.execute(query,params)]

    def save_student(self,code,name,classroom,active=True,record_id=None):
        values = (required(code),required(name),required(classroom),int(active))
        with self.connect(True) as db:
            if record_id is None:
                return db.execute("INSERT INTO students(code,name,classroom,active) VALUES(?,?,?,?)",values).lastrowid
            if not active and db.execute("SELECT 1 FROM loans WHERE student_id=? AND returned IS NULL",(record_id,)).fetchone():
                raise ValueError("Return all books before archiving a student.")
            if not db.execute("UPDATE students SET code=?,name=?,classroom=?,active=? WHERE id=?",(*values,record_id)).rowcount:
                raise ValueError("Student not found.")
            return record_id

    def save_book(self,code,title,author,category,copies,active=True,record_id=None):
        copies = int(copies)
        if copies<1:
            raise ValueError("At least one copy is required.")
        values=(required(code),required(title),required(author),required(category),copies,int(active))
        with self.connect(True) as db:
            if record_id is None:
                return db.execute("INSERT INTO books(code,title,author,category,copies,active) VALUES(?,?,?,?,?,?)",values).lastrowid
            count=db.execute("SELECT COUNT(*) FROM loans WHERE book_id=? AND returned IS NULL",(record_id,)).fetchone()[0]
            if copies<count or (not active and count):
                raise ValueError("Copies on loan cannot be removed or archived.")
            if not db.execute("UPDATE books SET code=?,title=?,author=?,category=?,copies=?,active=? WHERE id=?",(*values,record_id)).rowcount:
                raise ValueError("Book not found.")
            return record_id

    def students(self,search=""):
        return [r for r in self.rows("SELECT * FROM students ORDER BY name") if search.lower() in " ".join(str(r[k]) for k in ("code","name","classroom")).lower()]

    def books(self,search=""):
        rows=self.rows("""SELECT b.*, b.copies-(SELECT COUNT(*) FROM loans l WHERE l.book_id=b.id AND l.returned IS NULL) AS available FROM books b ORDER BY title""")
        return [r for r in rows if search.lower() in " ".join(str(r[k]) for k in ("code","title","author","category")).lower()]

    def checkout(self,student_id,book_id,checked_out,due):
        start,end=iso(checked_out),iso(due)
        if end<start:
            raise ValueError("Due date must be on or after checkout.")
        with self.connect(True) as db:
            student=db.execute("SELECT active FROM students WHERE id=?",(student_id,)).fetchone()
            book=db.execute("SELECT active,copies FROM books WHERE id=?",(book_id,)).fetchone()
            if not student or not student["active"] or not book or not book["active"]:
                raise ValueError("Select an active student and book.")
            count=db.execute("SELECT COUNT(*) FROM loans WHERE book_id=? AND returned IS NULL",(book_id,)).fetchone()[0]
            if count>=book["copies"]:
                raise ValueError("No copies are available.")
            return db.execute("INSERT INTO loans(student_id,book_id,checked_out,due) VALUES(?,?,?,?)",(student_id,book_id,start,end)).lastrowid

    def checkin(self,loan_id,returned):
        returned=iso(returned)
        with self.connect(True) as db:
            loan=db.execute("SELECT checked_out,returned FROM loans WHERE id=?",(loan_id,)).fetchone()
            if not loan or loan["returned"]:
                raise ValueError("Select an open loan.")
            if returned<loan["checked_out"]:
                raise ValueError("Return date cannot precede checkout.")
            db.execute("UPDATE loans SET returned=? WHERE id=?",(returned,loan_id))

    def loans(self,status="All",search="",today=None):
        today=iso(today or date.today())
        rows=self.rows("""SELECT l.*,s.name AS student,s.code AS student_code,s.classroom,b.title,b.category,b.code AS book_code,
            CASE WHEN returned IS NOT NULL THEN 'Returned' WHEN due < ? THEN 'Overdue' ELSE 'Open' END AS status
            FROM loans l JOIN students s ON s.id=l.student_id JOIN books b ON b.id=l.book_id ORDER BY l.due,l.id""",(today,))
        return [r for r in rows if (status=="All" or r["status"]==status) and search.lower() in " ".join(str(r[k]) for k in ("student","student_code","title","book_code","classroom")).lower()]
