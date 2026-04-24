from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'scholarship_exam_secret_key'
DATABASE = 'scholarship_exam.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with app.app_context():
        db = get_db()
        # User Table
        db.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            course TEXT NOT NULL,
            score INTEGER DEFAULT 0,
            exam_status TEXT DEFAULT 'Not Attempted'
        )''')
        
        # Staff Table
        db.execute('''CREATE TABLE IF NOT EXISTS staff (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )''')
        
        # Question Table
        db.execute('''CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course TEXT NOT NULL,
            question TEXT NOT NULL,
            option1 TEXT NOT NULL,
            option2 TEXT NOT NULL,
            option3 TEXT NOT NULL,
            option4 TEXT NOT NULL,
            correct_answer TEXT NOT NULL
        )''')
        
        # Answer Table (Optional, for detailed tracking)
        db.execute('''CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            question_id INTEGER,
            selected_answer TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (question_id) REFERENCES questions (id)
        )''')

        # Admin Default (Optional: can be hardcoded or in a table)
        # For simplicity, let's just use a hardcoded admin for now or add a table if needed.
        
        db.commit()

# Initialize database
if not os.path.exists(DATABASE):
    init_db()

@app.context_processor
def inject_now():
    return {'datetime_now': datetime.now()}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        email = request.form['email']
        course = request.form['course']
        
        db = get_db()
        try:
            cursor = db.execute('INSERT INTO users (name, phone, email, course) VALUES (?, ?, ?, ?)', 
                               (name, phone, email, course))
            db.commit()
            user_id = cursor.lastrowid
            session['user_id'] = user_id
            session['course'] = course
            return redirect(url_for('exam'))
        except sqlite3.IntegrityError:
            flash('Email already registered!', 'danger')
            return redirect(url_for('register'))
            
    return render_template('register.html')

@app.route('/exam')
def exam():
    if 'user_id' not in session:
        return redirect(url_for('register'))
    
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    
    if user['exam_status'] == 'Attempted':
        flash('You have already attempted the exam!', 'warning')
        return redirect(url_for('index'))
        
    questions = db.execute('SELECT * FROM questions WHERE course = ?', (session['course'],)).fetchall()
    return render_template('exam.html', questions=questions)

@app.route('/submit_exam', methods=['POST'])
def submit_exam():
    if 'user_id' not in session:
        return redirect(url_for('register'))
        
    user_id = session['user_id']
    course = session['course']
    db = get_db()
    
    questions = db.execute('SELECT * FROM questions WHERE course = ?', (course,)).fetchall()
    score = 0
    
    for q in questions:
        answer = request.form.get(f'q_{q["id"]}')
        if answer == q['correct_answer']:
            score += 1
        # Store answer
        db.execute('INSERT INTO answers (user_id, question_id, selected_answer) VALUES (?, ?, ?)',
                   (user_id, q['id'], answer))
    
    db.execute('UPDATE users SET score = ?, exam_status = "Attempted" WHERE id = ?', (score, user_id))
    db.commit()
    
    session.clear()
    flash('Exam submitted successfully! Your performance will be evaluated.', 'success')
    return redirect(url_for('index'))

# Staff Routes
@app.route('/staff/login', methods=['GET', 'POST'])
def staff_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        staff = db.execute('SELECT * FROM staff WHERE username = ? AND password = ?', (username, password)).fetchone()
        if staff:
            session['staff_id'] = staff['id']
            return redirect(url_for('staff_dashboard'))
        flash('Invalid credentials', 'danger')
    return render_template('staff_login.html')

@app.route('/staff/dashboard')
def staff_dashboard():
    if 'staff_id' not in session:
        return redirect(url_for('staff_login'))
    db = get_db()
    users = db.execute('SELECT * FROM users').fetchall()
    questions = db.execute('SELECT * FROM questions').fetchall()
    return render_template('staff_dashboard.html', users=users, questions=questions)

@app.route('/staff/add_question', methods=['POST'])
def add_question():
    if 'staff_id' not in session:
        return redirect(url_for('staff_login'))
    course = request.form['course']
    question = request.form['question']
    opt1 = request.form['option1']
    opt2 = request.form['option2']
    opt3 = request.form['option3']
    opt4 = request.form['option4']
    correct = request.form['correct_answer']
    
    db = get_db()
    db.execute('INSERT INTO questions (course, question, option1, option2, option3, option4, correct_answer) VALUES (?, ?, ?, ?, ?, ?, ?)',
               (course, question, opt1, opt2, opt3, opt4, correct))
    db.commit()
    return redirect(url_for('staff_dashboard'))

@app.route('/staff/delete_question/<int:id>')
def delete_question(id):
    if 'staff_id' not in session:
        return redirect(url_for('staff_login'))
    db = get_db()
    db.execute('DELETE FROM questions WHERE id = ?', (id,))
    db.commit()
    return redirect(url_for('staff_dashboard'))

@app.route('/staff/update_score/<int:id>', methods=['POST'])
def update_score(id):
    if 'staff_id' not in session:
        return redirect(url_for('staff_login'))
    new_score = request.form['score']
    db = get_db()
    db.execute('UPDATE users SET score = ? WHERE id = ?', (new_score, id))
    db.commit()
    flash('Score updated successfully!', 'success')
    return redirect(url_for('staff_dashboard'))

# Admin Routes
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        if request.form['username'] == 'admin' and request.form['password'] == 'admin123':
            session['admin'] = True
            return redirect(url_for('admin_dashboard'))
        flash('Invalid Admin credentials', 'danger')
    return render_template('admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    db = get_db()
    staff_list = db.execute('SELECT * FROM staff').fetchall()
    users = db.execute('SELECT * FROM users').fetchall()
    return render_template('admin_dashboard.html', staff_list=staff_list, users=users)

@app.route('/admin/delete_user/<int:id>')
def delete_user(id):
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    db = get_db()
    db.execute('DELETE FROM users WHERE id = ?', (id,))
    db.execute('DELETE FROM answers WHERE user_id = ?', (id,))
    db.commit()
    flash('User deleted successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/add_staff', methods=['POST'])
def add_staff():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    username = request.form['username']
    password = request.form['password']
    db = get_db()
    try:
        db.execute('INSERT INTO staff (username, password) VALUES (?, ?)', (username, password))
        db.commit()
    except:
        flash('Username already exists', 'danger')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_staff/<int:id>')
def delete_staff(id):
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    db = get_db()
    db.execute('DELETE FROM staff WHERE id = ?', (id,))
    db.commit()
    return redirect(url_for('admin_dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
