
import hashlib
import mysql.connector

DB = {'host': 'localhost', 'user': 'root', 'password': '', 'database': 'exam_pm05', 'charset': 'utf8mb4', 'use_unicode': True}
MAX_FAILED_ATTEMPTS = 3

def hash_password(password):
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def get_connection(with_db=True):
    cfg = dict(DB)
    if not with_db:
        cfg.pop('database')
    return mysql.connector.connect(**cfg)

def _one(sql, params=()):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params)
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row

def _all(sql, params=()):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def _run(sql, params=()):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql, params)
    conn.commit()
    last_id = cur.lastrowid
    cur.close()
    conn.close()
    return last_id

def get_user_by_login(login):
    return _one('SELECT * FROM users WHERE login = %s', (login,))

def list_users():
    return _all('SELECT id, login, role, failed_attempts, is_blocked FROM users ORDER BY id')

def create_user(login, password, role):
    if get_user_by_login(login):
        return None
    return _run('INSERT INTO users (login, password_hash, role) VALUES (%s, %s, %s)', (login, hash_password(password), role))

def update_user(user_id, login, password, role, is_blocked):
    old = get_user_by_login(login)
    if old and old['id'] != user_id:
        return False
    if password:
        _run('UPDATE users SET login = %s, password_hash = %s, role = %s, is_blocked = %s WHERE id = %s', (login, hash_password(password), role, 1 if is_blocked else 0, user_id))
    else:
        _run('UPDATE users SET login = %s, role = %s, is_blocked = %s WHERE id = %s', (login, role, 1 if is_blocked else 0, user_id))
    if not is_blocked:
        reset_failed_attempts(user_id)
    return True

def register_failed_attempt(user_id):
    _run('UPDATE users SET failed_attempts = failed_attempts + 1 WHERE id = %s', (user_id,))
    user = _one('SELECT failed_attempts FROM users WHERE id = %s', (user_id,))
    if user['failed_attempts'] >= MAX_FAILED_ATTEMPTS:
        _run('UPDATE users SET is_blocked = 1 WHERE id = %s', (user_id,))
        return True
    return False

def reset_failed_attempts(user_id):
    _run('UPDATE users SET failed_attempts = 0 WHERE id = %s', (user_id,))

def get_notes_with_login():
    return _all('SELECT notes.id, notes.title, notes.content, notes.created_at, users.login FROM notes JOIN users ON users.id = notes.id_user ORDER BY notes.id')
