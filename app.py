from flask import Flask, request, render_template, redirect, url_for, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from jobs1 import recommend_jobs
import pandas as pd
import os

app = Flask(__name__)
app.secret_key = 'careersense_secret_key'

DATABASE = 'careersense.db'

def create_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def create_tables():
    conn = create_db_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS userinfo (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            experience INTEGER NOT NULL,
            designation TEXT NOT NULL,
            skills TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS companies (
            company_id INTEGER PRIMARY KEY,
            company_pwd TEXT NOT NULL,
            company TEXT NOT NULL,
            domain TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS recommendations (
            rec_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            job_id INTEGER NOT NULL,
            company_id INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES userinfo(id),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        )
    """)

    if os.path.exists('jobs_info.csv'):
        df = pd.read_csv('jobs_info.csv')

        if 'company id' in df.columns:
            company_ids = df['company id'].dropna().unique()

            for company_id in company_ids:
                company_id = int(company_id)

                cur.execute(
                    "SELECT company_id FROM companies WHERE company_id = ?",
                    (company_id,)
                )

                if cur.fetchone() is None:
                    cur.execute(
                        """
                        INSERT INTO companies
                        (company_id, company_pwd, company, domain)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            company_id,
                            'demo123',
                            f'Company {company_id}',
                            'Technology'
                        )
                    )

    conn.commit()
    conn.close()

@app.route('/')
@app.route('/welcome')
def welcome():
    return render_template('welcome.html')

@app.route('/choice')
def choice():
    return render_template('choice.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if not username or not password:
            return render_template('login.html', error='missing_fields')

        conn = create_db_connection()
        cur = conn.cursor()

        cur.execute(
            """
            SELECT password, name, email, experience, designation, skills
            FROM userinfo
            WHERE username = ?
            """,
            (username,)
        )

        user = cur.fetchone()
        conn.close()

        if user is None:
            return render_template('login.html', error='username_not_found')

        if not check_password_hash(user['password'], password):
            return render_template('login.html', error='incorrect_password')

        session['username'] = username

        return redirect(url_for('view_profile', username=username))

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('welcome'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        name = request.form.get('name')
        email = request.form.get('email')
        experience = request.form.get('experience')
        designation = request.form.get('designation')
        skills = request.form.get('skills')

        if not all([username, password, name, email, experience, designation, skills]):
            return render_template('signup.html', error='missing_fields')

        try:
            experience = int(experience)
        except ValueError:
            return render_template('signup.html', error='invalid_experience')

        hashed_password = generate_password_hash(
            password,
            method='pbkdf2:sha256'
        )

        conn = create_db_connection()
        cur = conn.cursor()

        try:
            cur.execute(
                "SELECT id FROM userinfo WHERE username = ?",
                (username,)
            )

            if cur.fetchone():
                conn.close()
                return render_template('signup.html', error='username_exists')

            cur.execute(
                """
                INSERT INTO userinfo
                (username, password, name, email, experience, designation, skills)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    username,
                    hashed_password,
                    name,
                    email,
                    experience,
                    designation,
                    skills
                )
            )

            user_id = cur.lastrowid

            conn.commit()
            conn.close()

            session['user_id'] = user_id
            session['username'] = username

            return redirect(
                url_for('view_profile', username=username)
            )

        except sqlite3.IntegrityError:
            conn.rollback()
            conn.close()
            return render_template('signup.html', error='email_exists')

    return render_template('signup.html')

@app.route('/view_profile/<username>')
def view_profile(username):
    conn = create_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT username, name, email, experience, designation, skills
        FROM userinfo
        WHERE username = ?
        """,
        (username,)
    )

    user_details = cur.fetchone()
    conn.close()

    if user_details:
        return render_template(
            'viewprofile.html',
            username=user_details['username'],
            name=user_details['name'],
            email=user_details['email'],
            experience=user_details['experience'],
            designation=user_details['designation'],
            skills=user_details['skills']
        )

    return redirect(url_for('signup'))

@app.route('/recommend_jobs')
def recommend_jobs_route():
    username = session.get('username')

    if not username:
        return redirect(url_for('login'))

    skills = request.args.get('skills', '')
    designation = request.args.get('designation', '')
    experience = request.args.get('experience', '0')

    try:
        experience = int(experience)
    except ValueError:
        experience = 0

    recommendations = recommend_jobs(
        skills,
        designation,
        experience
    )

    return render_template(
        'recommendations.html',
        recommendations=recommendations,
        username=username
    )

@app.route('/recruiter_login', methods=['GET', 'POST'])
def recruiter_login():
    if request.method == 'POST':
        company_id = request.form.get('companyid')
        company_password = request.form.get('companypassword')

        if not company_id or not company_password:
            return render_template(
                'recruiter_login.html',
                error='missing_fields'
            )

        conn = create_db_connection()
        cur = conn.cursor()

        cur.execute(
            """
            SELECT company_pwd, company, domain
            FROM companies
            WHERE company_id = ?
            """,
            (company_id,)
        )

        company_info = cur.fetchone()
        conn.close()

        if company_info is None:
            return render_template(
                'recruiter_login.html',
                error='id_not_found'
            )

        if company_password != company_info['company_pwd']:
            return render_template(
                'recruiter_login.html',
                error='incorrect_password'
            )

        session['company_id'] = company_id
        session['company'] = company_info['company']
        session['domain'] = company_info['domain']

        return redirect(url_for('dashboard'))

    return render_template('recruiter_login.html')

@app.route('/dashboard')
def dashboard():
    company = session.get('company')
    domain = session.get('domain')

    return render_template(
        'dashboard.html',
        company=company,
        domain=domain
    )

@app.route('/job_postings')
def job_postings():
    company = session.get('company')
    company_id = session.get('company_id')

    if not company_id:
        return redirect(url_for('recruiter_login'))

    df = pd.read_csv('jobs_info.csv')

    filtered_jobs = df[
        df['company id'] == int(company_id)
    ]

    jobs_list = filtered_jobs.to_dict('records')

    return render_template(
        'job_postings.html',
        jobs=jobs_list,
        company=company
    )

@app.route('/candidates')
def candidates():
    company_id = session.get('company_id')

    if not company_id:
        return redirect(url_for('recruiter_login'))

    conn = create_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT
            u.id,
            u.name,
            u.email,
            u.experience,
            u.designation,
            u.skills,
            r.job_id
        FROM recommendations r
        JOIN userinfo u
        ON r.user_id = u.id
        WHERE r.company_id = ?
        """,
        (company_id,)
    )

    candidates_info = cur.fetchall()

    conn.close()

    return render_template(
        'candidates.html',
        candidates_info=candidates_info
    )

if __name__ == '__main__':
    create_tables()
    app.run(debug=True)