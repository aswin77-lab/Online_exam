import sqlite3
import os

DATABASE = 'scholarship_exam.db'

def seed():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Create tables if they don't exist (app.py does this too but let's be safe)
    cursor.execute('''CREATE TABLE IF NOT EXISTS staff (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        course TEXT NOT NULL,
        question TEXT NOT NULL,
        option1 TEXT NOT NULL,
        option2 TEXT NOT NULL,
        option3 TEXT NOT NULL,
        option4 TEXT NOT NULL,
        correct_answer TEXT NOT NULL
    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            course TEXT NOT NULL,
            score INTEGER DEFAULT 0,
            exam_status TEXT DEFAULT 'Not Attempted'
        )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            question_id INTEGER,
            selected_answer TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (question_id) REFERENCES questions (id)
        )''')

    # Seed Staff
    try:
        cursor.execute("INSERT INTO staff (username, password) VALUES ('staff1', 'staff123')")
    except sqlite3.IntegrityError:
        pass

    # Seed Questions
    questions = [
        ('Python', 'What is the correct file extension for Python files?', '.py', '.python', '.pyt', '.pt', '1'),
        ('Python', 'Which keyword is used to define a function in Python?', 'func', 'def', 'define', 'function', '2'),
        ('Data Science', 'Which library is commonly used for data manipulation in Python?', 'Pandas', 'Matplotlib', 'Scikit-learn', 'Numpy', '1'),
        ('Digital Marketing', 'What does SEO stand for?', 'Search Engine Optimization', 'Social Enterprise Organization', 'System Entry Operation', 'Search Engine Order', '1')
    ]
    
    for q in questions:
        cursor.execute("INSERT INTO questions (course, question, option1, option2, option3, option4, correct_answer) VALUES (?, ?, ?, ?, ?, ?, ?)", q)
    
    conn.commit()
    conn.close()
    print("Database seeded successfully!")

if __name__ == "__main__":
    seed()
