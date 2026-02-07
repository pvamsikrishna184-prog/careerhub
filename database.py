import sqlite3
import json
import datetime
import os
import uuid

DB_NAME = "interviews_v3.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Interviews Table
    c.execute('''CREATE TABLE IF NOT EXISTS interviews
                 (id TEXT PRIMARY KEY, 
                  date TIMESTAMP, 
                  candidate_name TEXT,
                  candidate_role TEXT,
                  round_type TEXT, 
                  overall_score REAL, 
                  pass_fail TEXT, 
                  recommendation TEXT,
                  strengths TEXT,
                  weaknesses TEXT,
                  transcript_json TEXT, 
                  dimension_scores_json TEXT,
                  summary TEXT,
                  user_id TEXT)''')
                  
    # Users Table
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id TEXT PRIMARY KEY, 
                  email TEXT UNIQUE, 
                  password TEXT, 
                  name TEXT,
                  resume_text TEXT,
                  resume_score REAL,
                  skills TEXT)''')
                  
    conn.commit()
    conn.close()

def create_user(email, password, name):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    user_id = str(uuid.uuid4())
    try:
        c.execute("INSERT INTO users (id, email, password, name) VALUES (?, ?, ?, ?)",
                  (user_id, email, password, name))
        conn.commit()
        return user_id
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def verify_user(email, password):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT id, name, resume_score, skills FROM users WHERE email=? AND password=?", (email, password))
    row = c.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def update_user_resume(user_id, resume_text, score, skills):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE users SET resume_text=?, resume_score=?, skills=? WHERE id=?",
              (resume_text, score, json.dumps(skills), user_id))
    conn.commit()
    conn.close()

def get_user_resume(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT resume_text FROM users WHERE id=?", (user_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else ""

def save_interview(session_data):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Extract data
    s_id = session_data.get('session_id')
    date = datetime.datetime.now()
    c_name = session_data.get('candidate_name', 'Unknown')
    c_role = session_data.get('candidate_role', 'General')
    round_type = session_data.get('round_type', 'General')
    overall = session_data.get('overall_score', 0.0)
    user_id = session_data.get('user_id', None)
    
    # Pass/Fail (computed if not present)
    pass_fail = session_data.get('pass_fail')
    if not pass_fail:
        pass_fail = "Pass" if overall >= 7.0 else "Fail"
    
    rec = session_data.get('recommendation', 'Review')
    strengths = json.dumps(session_data.get('strengths', []))
    weaknesses = json.dumps(session_data.get('weaknesses', []))
    
    transcript = json.dumps(session_data.get('transcript', []))
    dimensions = json.dumps(session_data.get('dimension_averages', {}))
    summary = session_data.get('summary', '')

    c.execute("INSERT OR REPLACE INTO interviews VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
              (s_id, date, c_name, c_role, round_type, overall, pass_fail, rec, strengths, weaknesses, transcript, dimensions, summary, user_id))
    conn.commit()
    conn.close()
    return pass_fail

def get_history(user_id=None):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    if user_id:
        c.execute("SELECT id, date, candidate_name, candidate_role, round_type, overall_score, pass_fail, recommendation FROM interviews WHERE user_id=? ORDER BY date DESC", (user_id,))
    else:
        c.execute("SELECT id, date, candidate_name, candidate_role, round_type, overall_score, pass_fail, recommendation FROM interviews ORDER BY date DESC")
    
    rows = c.fetchall()
    history = [dict(row) for row in rows]
    conn.close()
    return history

def get_session_from_db(session_id):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM interviews WHERE id=?", (session_id,))
    row = c.fetchone()
    conn.close()
    
    if row:
        d = dict(row)
        # Parse JSON fields back
        d['transcript'] = json.loads(d['transcript_json'])
        d['dimension_averages'] = json.loads(d['dimension_scores_json'])
        d['strengths'] = json.loads(d['strengths']) if d.get('strengths') else []
        d['weaknesses'] = json.loads(d['weaknesses']) if d.get('weaknesses') else []
        return d
    return None

# Initialize on module load
init_db()
