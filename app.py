from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
import secrets
from hmac import compare_digest
from datetime import datetime, timedelta
from pathlib import Path

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')
DB = Path(__file__).with_name('shifttrack.db')

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.executescript('''
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS shifts(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, shift_date TEXT NOT NULL, start_time TEXT NOT NULL, end_time TEXT NOT NULL, break_minutes INTEGER DEFAULT 0, FOREIGN KEY(user_id) REFERENCES users(id));
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, title TEXT NOT NULL, due_date TEXT, completed INTEGER DEFAULT 0, FOREIGN KEY(user_id) REFERENCES users(id));
        ''')

@app.before_request
def protect_forms():
    if 'csrf' not in session:
        session['csrf'] = secrets.token_hex(32)
    if request.method == 'POST' and not compare_digest(session['csrf'], request.form.get('csrf', '')):
        return 'Invalid form token. Reload the page and try again.', 400

def login_required():
    return 'user_id' in session

def hours_for_shift(start, end, break_minutes):
    s = datetime.strptime(start, '%H:%M')
    e = datetime.strptime(end, '%H:%M')
    if e <= s:
        e += timedelta(days=1)
    return max(0, (e-s).total_seconds()/3600 - int(break_minutes or 0)/60)

@app.route('/')
def index():
    return redirect(url_for('dashboard' if login_required() else 'login'))

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        if not username or len(username) > 80 or len(password) < 6:
            flash('Enter a username and a password of at least six characters.')
            return render_template('register.html')
        try:
            with db() as conn:
                conn.execute('INSERT INTO users(username,password_hash) VALUES (?,?)', (username, generate_password_hash(password)))
            flash('Account created. Please log in.')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('That username already exists.')
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        with db() as conn:
            user = conn.execute('SELECT * FROM users WHERE username=?', (request.form['username'].strip(),)).fetchone()
        if user and check_password_hash(user['password_hash'], request.form['password']):
            session.clear()
            session['user_id'], session['username'] = user['id'], user['username']
            return redirect(url_for('dashboard'))
        flash('Incorrect username or password.')
    return render_template('login.html')

@app.post('/logout')
def logout():
    session.clear(); return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if not login_required(): return redirect(url_for('login'))
    with db() as conn:
        shifts = conn.execute('SELECT * FROM shifts WHERE user_id=? ORDER BY shift_date,start_time', (session['user_id'],)).fetchall()
        tasks = conn.execute('SELECT * FROM tasks WHERE user_id=? AND completed=0 ORDER BY due_date', (session['user_id'],)).fetchall()
    today = datetime.now().date()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=7)
    weekly_hours = sum(
        hours_for_shift(s['start_time'], s['end_time'], s['break_minutes'])
        for s in shifts if week_start <= datetime.strptime(s['shift_date'], '%Y-%m-%d').date() < week_end
    )
    upcoming = [s for s in shifts if datetime.strptime(s['shift_date'], '%Y-%m-%d').date() >= today]
    return render_template('dashboard.html', shifts=upcoming, tasks=tasks, weekly_hours=weekly_hours, hours_for_shift=hours_for_shift)

@app.route('/shifts', methods=['GET','POST'])
def shifts():
    if not login_required(): return redirect(url_for('login'))
    if request.method == 'POST':
        try:
            datetime.strptime(request.form['shift_date'], '%Y-%m-%d')
            start, end = request.form['start_time'], request.form['end_time']
            minutes = int(request.form.get('break_minutes') or 0)
            if start == end or minutes < 0 or minutes > hours_for_shift(start, end, 0)*60 + 1e-6:
                raise ValueError()
        except (ValueError, KeyError):
            flash('Enter valid shift times and a break no longer than the shift.')
            return redirect(url_for('shifts'))
        with db() as conn:
            conn.execute('INSERT INTO shifts(user_id,shift_date,start_time,end_time,break_minutes) VALUES (?,?,?,?,?)', (session['user_id'],request.form['shift_date'],request.form['start_time'],request.form['end_time'],minutes))
        return redirect(url_for('shifts'))
    with db() as conn:
        rows=conn.execute('SELECT * FROM shifts WHERE user_id=? ORDER BY shift_date,start_time',(session['user_id'],)).fetchall()
    return render_template('shifts.html', shifts=rows, hours_for_shift=hours_for_shift)

@app.post('/shifts/<int:id>/delete')
def delete_shift(id):
    if not login_required(): return redirect(url_for('login'))
    with db() as conn: conn.execute('DELETE FROM shifts WHERE id=? AND user_id=?',(id,session['user_id']))
    return redirect(url_for('shifts'))

@app.route('/tasks', methods=['GET','POST'])
def tasks():
    if not login_required(): return redirect(url_for('login'))
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        due = request.form.get('due_date', '')
        try:
            if not title or len(title) > 200: raise ValueError()
            if due: datetime.strptime(due, '%Y-%m-%d')
        except ValueError:
            flash('Enter a task title and a valid optional due date.')
            return redirect(url_for('tasks'))
        with db() as conn: conn.execute('INSERT INTO tasks(user_id,title,due_date) VALUES (?,?,?)',(session['user_id'],title,due))
        return redirect(url_for('tasks'))
    with db() as conn: rows=conn.execute('SELECT * FROM tasks WHERE user_id=? ORDER BY completed,due_date',(session['user_id'],)).fetchall()
    return render_template('tasks.html', tasks=rows)

@app.post('/tasks/<int:id>/complete')
def complete_task(id):
    if login_required():
        with db() as conn: conn.execute('UPDATE tasks SET completed=1 WHERE id=? AND user_id=?',(id,session['user_id']))
    return redirect(url_for('tasks'))

@app.post('/tasks/<int:id>/delete')
def delete_task(id):
    if login_required():
        with db() as conn: conn.execute('DELETE FROM tasks WHERE id=? AND user_id=?',(id,session['user_id']))
    return redirect(url_for('tasks'))

init_db()

if __name__ == '__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1')
