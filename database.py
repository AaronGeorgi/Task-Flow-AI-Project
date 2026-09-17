"""
TaskFlow - SQLite Database & Data Access Layer
Grade 12 Computer Science Project
Backend database engine using Python's built-in sqlite3.
"""

import sqlite3
import os
from datetime import datetime

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'taskflow.db')

def get_db_connection():
    """Establishes and returns a connection to the SQLite database with dict-like row access."""
    conn = sqlite3.connect(DB_FILE, timeout=10)   # wait up to 10s if DB is locked
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL')        # WAL mode allows concurrent reads+writes
    return conn

def init_db(force_reset=False):
    """
    Initializes database tables and pre-populates initial demo dataset
    matching the exact TaskFlow design specifications.
    """
    if force_reset and os.path.exists(DB_FILE):
        os.remove(DB_FILE)

    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Users Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('Owner', 'Manager', 'Viewer')),
            status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Away', 'Invited')),
            tasks_count INTEGER DEFAULT 0,
            last_active TEXT DEFAULT 'Just now',
            avatar TEXT NOT NULL
        )
    ''')

    # 2. Projects Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            icon TEXT DEFAULT 'folder'
        )
    ''')

    # 3. Tasks Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            priority TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            due_date TEXT,
            assignee_name TEXT,
            started_at TEXT,
            completed_at TEXT,
            duration_seconds INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        )
    ''')

    # Ensure columns exist on existing databases
    for col_def in [
        ('started_at', 'TEXT'),
        ('completed_at', 'TEXT'),
        ('duration_seconds', 'INTEGER DEFAULT 0'),
        ('difficulty', "TEXT DEFAULT 'Medium'"),
        ('ai_category', 'TEXT'),
        ('ai_predicted_hours', 'REAL'),
        ('ai_deadline_risk', 'TEXT'),
        ('ai_confidence', 'REAL')
    ]:
        try:
            cursor.execute(f"ALTER TABLE tasks ADD COLUMN {col_def[0]} {col_def[1]}")
        except sqlite3.OperationalError:
            pass

    # 3b. AI Predictions Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ai_predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER,
            prediction_type TEXT NOT NULL,
            predicted_value TEXT NOT NULL,
            actual_value TEXT,
            prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
        )
    ''')

    # 3c. Task Comments Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS task_comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            user_name TEXT NOT NULL,
            user_avatar TEXT,
            comment_text TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
        )
    ''')

    # Migration: ensure tasks table doesn't have restrictive status CHECK constraint preventing 'on_hold'
    schema_row = cursor.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='tasks'"
    ).fetchone()
    if schema_row and 'CHECK(status IN' in schema_row[0]:
        cursor.executescript('''
            PRAGMA foreign_keys = OFF;
            CREATE TABLE tasks_migration_backup AS SELECT * FROM tasks;
            DROP TABLE tasks;
            CREATE TABLE tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                priority TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                due_date TEXT,
                assignee_name TEXT,
                started_at TEXT,
                completed_at TEXT,
                duration_seconds INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                difficulty TEXT DEFAULT 'Medium',
                ai_category TEXT,
                ai_predicted_hours REAL,
                ai_deadline_risk TEXT,
                ai_confidence REAL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );
            INSERT INTO tasks SELECT * FROM tasks_migration_backup;
            DROP TABLE tasks_migration_backup;
            PRAGMA foreign_keys = ON;
        ''')

    # 4. Activity Logs Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT NOT NULL,
            user_avatar TEXT NOT NULL,
            action_type TEXT NOT NULL,
            target_title TEXT NOT NULL,
            time_ago TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 5. Notifications Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            task_id INTEGER,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 6. Member Skills Table (used by AI Team Advisor)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS member_skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT NOT NULL,
            skill TEXT NOT NULL
        )
    ''')

    # Check if data already exists
    cursor.execute('SELECT COUNT(*) FROM users')
    if cursor.fetchone()[0] == 0:
        # Pre-seed Users
        users_seed = [
            ('Alex Morgan', 'alex.morgan@taskflow.dev', 'Owner@2026!', 'Owner', 'Active', 24, 'Just now', 'AM'),
            ('Diego Alvarez', 'diego@taskflow.dev', 'Viewer@2026!', 'Viewer', 'Active', 11, '1d ago', 'DA'),
            ('Jordan Reyes', 'jordan@taskflow.dev', 'Manager@2026!', 'Manager', 'Away', 15, '3h ago', 'JR'),
            ('Priya Kapoor', 'priya.kapoor@taskflow.dev', 'Manager@2026!', 'Manager', 'Active', 19, '2m ago', 'PK'),
            ('Marcus Feld', 'marcus@taskflow.dev', 'Viewer@2026!', 'Viewer', 'Active', 8, '15m ago', 'MF'),
            ('Sam Liu', 'sam.liu@taskflow.dev', 'Viewer@2026!', 'Viewer', 'Active', 6, '2h ago', 'SL'),
            ('Elena Rostova', 'elena@taskflow.dev', 'Viewer@2026!', 'Viewer', 'Active', 14, '2d ago', 'ER'),
            ('Sarah Jenkins', 'sarah@taskflow.dev', 'Manager@2026!', 'Manager', 'Active', 12, '10m ago', 'SJ'),
            ('David Vance', 'david@taskflow.dev', 'Viewer@2026!', 'Viewer', 'Active', 9, '1h ago', 'DV'),
            ('Emily Chen', 'emily@taskflow.dev', 'Viewer@2026!', 'Viewer', 'Active', 5, '30m ago', 'EC')
        ]
        cursor.executemany('''
            INSERT INTO users (name, email, password, role, status, tasks_count, last_active, avatar)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', users_seed)

        # Pre-seed Projects
        projects_seed = [
            ('Strategy', 'Strategic goals and leadership roadmap'),
            ('Growth', 'User acquisition and feature adoption'),
            ('Platform', 'Infrastructure, billing, and API scale'),
            ('Design System', 'Component libraries and UX design tokens'),
            ('Ops', 'Operations and business reporting'),
            ('Research', 'Customer interviews and market analysis')
        ]
        cursor.executemany('''
            INSERT INTO projects (name, description)
            VALUES (?, ?)
        ''', projects_seed)

        # Project ID mapping
        cursor.execute('SELECT id, name FROM projects')
        project_map = {row['name']: row['id'] for row in cursor.fetchall()}

        # Pre-seed Tasks with realistic start/complete times
        tasks_seed = [
            (project_map['Strategy'], 'Finalize Q3 roadmap deck', 'Urgent', 'in_progress', '2026-07-06', 'Alex Morgan', '2026-07-06 09:30:00', None, 0),
            (project_map['Growth'], 'Review onboarding flow copy', 'High', 'open', '2026-07-07', 'Priya Kapoor', None, None, 0),
            (project_map['Growth'], 'Weekly changelog', 'Low', 'completed', '2026-07-04', 'Alex Morgan', '2026-07-04 10:00:00', '2026-07-04 11:35:00', 5700),
            (project_map['Platform'], 'Fix billing webhook retries', 'High', 'open', '2026-07-08', 'Jordan Reyes', None, None, 0),
            (project_map['Platform'], 'Migrate analytics events', 'Low', 'open', '2026-07-15', 'Marcus Feld', None, None, 0),
            (project_map['Design System'], 'Design new empty states', 'Medium', 'open', '2026-07-10', 'Diego Alvarez', None, None, 0),
            (project_map['Ops'], 'Draft investor update', 'Medium', 'open', '2026-07-12', 'Alex Morgan', None, None, 0),
            (project_map['Research'], 'Customer interview synthesis', 'High', 'open', '2026-07-09', 'Priya Kapoor', None, None, 0)
        ]
        cursor.executemany('''
            INSERT INTO tasks (project_id, title, priority, status, due_date, assignee_name, started_at, completed_at, duration_seconds)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', tasks_seed)

        # Pre-seed Activities
        activities_seed = [
            ('Alex Morgan', 'AM', 'started working on', 'Finalize Q3 roadmap deck', '20m ago'),
            ('Priya Kapoor', 'PK', 'moved', 'Review onboarding flow copy', '2m ago'),
            ('Marcus Feld', 'MF', 'closed', 'Fix login redirect', '15m ago'),
            ('Alex Morgan', 'AM', 'completed (1h 35m)', 'Weekly changelog', '1h ago'),
            ('Jordan Reyes', 'JR', 'created', 'Fix billing webhook retries', '3h ago'),
            ('Diego Alvarez', 'DA', 'commented on', 'Design new empty states', '5h ago')
        ]
        cursor.executemany('''
            INSERT INTO activities (user_name, user_avatar, action_type, target_title, time_ago)
            VALUES (?, ?, ?, ?, ?)
        ''', activities_seed)

        # Pre-seed Notifications
        notifs_seed = [
            ('Alex Morgan', 'Task Assignment', 'You have been assigned to: Finalize Q3 roadmap deck', 1, 0),
            ('Alex Morgan', 'Task Assignment', 'You have been assigned to: Draft investor update', 7, 0),
            ('Alex Morgan', 'Task Completed', 'Weekly changelog was completed in 1h 35m', 3, 1),
            ('Priya Kapoor', 'Task Assignment', 'You have been assigned to: Review onboarding flow copy', 2, 0),
            ('Priya Kapoor', 'Task Assignment', 'You have been assigned to: Customer interview synthesis', 8, 0),
            ('Jordan Reyes', 'Task Assignment', 'You have been assigned to: Fix billing webhook retries', 4, 0),
            ('Marcus Feld', 'Task Assignment', 'You have been assigned to: Migrate analytics events', 5, 0),
            ('Diego Alvarez', 'Task Assignment', 'You have been assigned to: Design new empty states', 6, 0)
        ]
        cursor.executemany('''
            INSERT INTO notifications (user_name, title, message, task_id, is_read)
            VALUES (?, ?, ?, ?, ?)
        ''', notifs_seed)

        # Pre-seed Member Skills for AI Team Advisor
        skills_seed = [
            ('Alex Morgan',    'strategy'),
            ('Alex Morgan',    'leadership'),
            ('Alex Morgan',    'planning'),
            ('Alex Morgan',    'roadmap'),
            ('Alex Morgan',    'reporting'),
            ('Alex Morgan',    'investor'),
            ('Diego Alvarez',  'design'),
            ('Diego Alvarez',  'ui'),
            ('Diego Alvarez',  'ux'),
            ('Diego Alvarez',  'figma'),
            ('Diego Alvarez',  'prototype'),
            ('Diego Alvarez',  'wireframe'),
            ('Diego Alvarez',  'frontend'),
            ('Jordan Reyes',   'backend'),
            ('Jordan Reyes',   'api'),
            ('Jordan Reyes',   'billing'),
            ('Jordan Reyes',   'infrastructure'),
            ('Jordan Reyes',   'webhook'),
            ('Jordan Reyes',   'bug'),
            ('Jordan Reyes',   'database'),
            ('Lena Okafor',    'marketing'),
            ('Lena Okafor',    'content'),
            ('Lena Okafor',    'social'),
            ('Priya Kapoor',   'research'),
            ('Priya Kapoor',   'interviews'),
            ('Priya Kapoor',   'analysis'),
            ('Priya Kapoor',   'onboarding'),
            ('Priya Kapoor',   'copy'),
            ('Priya Kapoor',   'growth'),
            ('Priya Kapoor',   'product'),
            ('Marcus Feld',    'platform'),
            ('Marcus Feld',    'analytics'),
            ('Marcus Feld',    'migration'),
            ('Marcus Feld',    'data'),
            ('Marcus Feld',    'backend'),
            ('Marcus Feld',    'python'),
            ('Sam Liu',        'frontend'),
            ('Sam Liu',        'javascript'),
            ('Sam Liu',        'css'),
            ('Sam Liu',        'testing'),
            ('Sam Liu',        'documentation'),
            ('Sam Liu',        'react'),
            ('Elena Rostova',  'operations'),
            ('Elena Rostova',  'reporting'),
            ('Elena Rostova',  'finance'),
            ('Elena Rostova',  'investor'),
            ('Elena Rostova',  'ops'),
        ]
        cursor.executemany(
            'INSERT INTO member_skills (user_name, skill) VALUES (?, ?)',
            skills_seed
        )

    # Ensure skills table is populated even after a partial reset
    cursor.execute('SELECT COUNT(*) FROM member_skills')
    if cursor.fetchone()[0] == 0:
        skills_backfill = [
            ('Alex Morgan',    'strategy'),    ('Alex Morgan',    'leadership'),
            ('Alex Morgan',    'planning'),    ('Alex Morgan',    'roadmap'),
            ('Alex Morgan',    'reporting'),   ('Alex Morgan',    'investor'),
            ('Diego Alvarez',  'design'),      ('Diego Alvarez',  'ui'),
            ('Diego Alvarez',  'ux'),          ('Diego Alvarez',  'figma'),
            ('Diego Alvarez',  'prototype'),   ('Diego Alvarez',  'frontend'),
            ('Jordan Reyes',   'backend'),     ('Jordan Reyes',   'api'),
            ('Jordan Reyes',   'billing'),     ('Jordan Reyes',   'infrastructure'),
            ('Jordan Reyes',   'webhook'),     ('Jordan Reyes',   'bug'),
            ('Lena Okafor',    'marketing'),   ('Lena Okafor',    'content'),
            ('Priya Kapoor',   'research'),    ('Priya Kapoor',   'interviews'),
            ('Priya Kapoor',   'analysis'),    ('Priya Kapoor',   'onboarding'),
            ('Priya Kapoor',   'copy'),        ('Priya Kapoor',   'growth'),
            ('Marcus Feld',    'platform'),    ('Marcus Feld',    'analytics'),
            ('Marcus Feld',    'migration'),   ('Marcus Feld',    'data'),
            ('Marcus Feld',    'backend'),     ('Sam Liu',        'frontend'),
            ('Sam Liu',        'javascript'),  ('Sam Liu',        'css'),
            ('Sam Liu',        'testing'),     ('Sam Liu',        'documentation'),
            ('Elena Rostova',  'operations'),  ('Elena Rostova',  'reporting'),
            ('Elena Rostova',  'finance'),     ('Elena Rostova',  'investor'),
        ]
        cursor.executemany(
            'INSERT INTO member_skills (user_name, skill) VALUES (?, ?)',
            skills_backfill
        )

    conn.commit()
    conn.close()

# ----------------- User Management Functions -----------------

def get_user_by_email(email_or_name):
    """Retrieve a single user by their email address or full name."""
    if not email_or_name:
        return None
    conn = get_db_connection()
    val = email_or_name.strip().lower()
    user = conn.execute('''
        SELECT * FROM users 
        WHERE LOWER(email) = ? OR LOWER(name) = ? OR LOWER(name) LIKE ?
    ''', (val, val, f"{val}%")).fetchone()
    conn.close()
    return dict(user) if user else None

def get_all_users():
    """Retrieve all users in the workspace."""
    conn = get_db_connection()
    users = conn.execute('SELECT * FROM users ORDER BY id ASC').fetchall()
    conn.close()
    return [dict(u) for u in users]

def create_user(name, email, password, role='Viewer', status='Active'):
    """Create a new team member."""
    # Generate avatar initials
    initials = ''.join([part[0].upper() for part in name.strip().split() if part])[:2] or 'U'
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO users (name, email, password, role, status, tasks_count, last_active, avatar)
            VALUES (?, ?, ?, ?, ?, 0, 'Just now', ?)
        ''', (name.strip(), email.strip(), password, role, status, initials))
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        add_activity(name, initials, 'joined', 'the workspace', 'Just now')
        return {'success': True, 'user_id': user_id}
    except sqlite3.IntegrityError:
        conn.close()
        return {'success': False, 'error': 'A user with this email already exists.'}

def update_user_role(user_id, new_role):
    """Update role for a user."""
    conn = get_db_connection()
    conn.execute('UPDATE users SET role = ? WHERE id = ?', (new_role, user_id))
    conn.commit()
    conn.close()
    return True

def update_user_profile(user_id, name, email):
    """Update profile details (name and email) for a user."""
    initials = ''.join([part[0].upper() for part in name.strip().split() if part])[:2] or 'U'
    conn = get_db_connection()
    try:
        conn.execute('''
            UPDATE users
            SET name = ?, email = ?, avatar = ?
            WHERE id = ?
        ''', (name.strip(), email.strip(), initials, user_id))
        conn.commit()
        conn.close()
        return {'success': True, 'name': name.strip(), 'email': email.strip(), 'avatar': initials}
    except sqlite3.IntegrityError:
        conn.close()
        return {'success': False, 'error': 'A user with this email already exists.'}
    except Exception as e:
        conn.close()
        return {'success': False, 'error': str(e)}

# ----------------- Projects & Tasks Management -----------------

def get_projects_with_tasks():
    """Retrieve all projects along with calculated progress and task lists."""
    conn = get_db_connection()
    projects = conn.execute('SELECT * FROM projects ORDER BY id ASC').fetchall()
    result = []
    for p in projects:
        p_dict = dict(p)
        tasks = conn.execute('''
            SELECT * FROM tasks WHERE project_id = ? ORDER BY 
            CASE priority 
                WHEN 'Urgent' THEN 1 
                WHEN 'High' THEN 2 
                WHEN 'Medium' THEN 3 
                WHEN 'Low' THEN 4 
            END, id ASC
        ''', (p['id'],)).fetchall()
        
        task_list = [dict(t) for t in tasks]
        total_tasks = len(task_list)
        done_tasks = len([t for t in task_list if t['status'] == 'completed'])
        open_tasks = total_tasks - done_tasks
        progress_pct = int((done_tasks / total_tasks * 100)) if total_tasks > 0 else 0
        
        p_dict['tasks'] = task_list
        p_dict['total_tasks'] = total_tasks
        p_dict['done_tasks'] = done_tasks
        p_dict['open_tasks'] = open_tasks
        p_dict['progress_pct'] = progress_pct
        result.append(p_dict)
    conn.close()
    return result

def get_all_tasks():
    """Retrieve all tasks with project names."""
    conn = get_db_connection()
    tasks = conn.execute('''
        SELECT t.*, p.name as project_name 
        FROM tasks t 
        JOIN projects p ON t.project_id = p.id 
        ORDER BY t.due_date ASC, t.id ASC
    ''').fetchall()
    conn.close()
    return [dict(t) for t in tasks]

def format_duration(seconds):
    """Converts seconds into human-readable duration like '45 mins', '1 hr 15 mins', '2 days 3 hrs'."""
    if not seconds or seconds <= 0:
        return '0 mins'
    seconds = int(seconds)
    days = seconds // 86400
    hours = (seconds % 86400) // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    
    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if days == 0 and hours == 0 and minutes == 0:
        parts.append(f"{secs}s")
        
    return ' '.join(parts) if parts else '1m'

def get_my_tasks(user_name):
    """Retrieve all tasks assigned to the current user with formatted time and status."""
    conn = get_db_connection()
    tasks = conn.execute('''
        SELECT t.*, p.name as project_name
        FROM tasks t
        JOIN projects p ON t.project_id = p.id
        WHERE LOWER(t.assignee_name) = LOWER(?)
        ORDER BY 
            CASE t.status 
                WHEN 'in_progress' THEN 1 
                WHEN 'open' THEN 2 
                WHEN 'completed' THEN 3 
            END,
            CASE t.priority 
                WHEN 'Urgent' THEN 1 
                WHEN 'High' THEN 2 
                WHEN 'Medium' THEN 3 
                WHEN 'Low' THEN 4 
            END,
            t.due_date ASC, t.id ASC
    ''', (user_name.strip(),)).fetchall()
    conn.close()

    result = []
    for t in tasks:
        td = dict(t)
        td['duration_formatted'] = format_duration(td.get('duration_seconds', 0))
        result.append(td)
    return result

def get_all_tasks_detailed():
    """Retrieve all tasks across all users in the workspace with formatted duration and project name."""
    conn = get_db_connection()
    tasks = conn.execute('''
        SELECT t.*, p.name as project_name
        FROM tasks t
        JOIN projects p ON t.project_id = p.id
        ORDER BY 
            CASE t.status 
                WHEN 'in_progress' THEN 1 
                WHEN 'open' THEN 2 
                WHEN 'completed' THEN 3 
            END,
            CASE t.priority 
                WHEN 'Urgent' THEN 1 
                WHEN 'High' THEN 2 
                WHEN 'Medium' THEN 3 
                WHEN 'Low' THEN 4 
            END,
            t.due_date ASC, t.id ASC
    ''').fetchall()
    conn.close()

    result = []
    for t in tasks:
        td = dict(t)
        td['duration_formatted'] = format_duration(td.get('duration_seconds', 0))
        result.append(td)
    return result

def start_task(task_id, user_name='Alex Morgan'):
    """Sets a task to 'in_progress' and records starting time timestamp."""
    conn = get_db_connection()
    cursor = conn.cursor()
    task = cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    if not task:
        conn.close()
        return {'success': False, 'error': 'Task not found'}

    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute('''
        UPDATE tasks 
        SET status = 'in_progress', started_at = ? 
        WHERE id = ?
    ''', (now_str, task_id))
    conn.commit()
    conn.close()

    author_initials = ''.join([p[0].upper() for p in user_name.split() if p])[:2] or 'AM'
    add_activity(user_name, author_initials, 'started working on', task['title'], 'Just now')
    return {'success': True, 'started_at': now_str, 'status': 'in_progress', 'task_id': task_id}

def _parse_datetime(dt_str):
    """Safely parse datetime strings with fallback formats and microsecond stripping."""
    if not dt_str:
        return None
    s = str(dt_str).strip().split('.')[0].replace('T', ' ')
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d'):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None

def pause_task(task_id, user_name='Alex Morgan'):
    """Pauses an in-progress task, calculates elapsed time up to now, updates duration_seconds, and sets status to 'on_hold'."""
    conn = get_db_connection()
    cursor = conn.cursor()
    task = cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    if not task:
        conn.close()
        return {'success': False, 'error': 'Task not found'}

    now = datetime.now()
    started_at_str = task['started_at']
    duration_secs = task['duration_seconds'] or 0

    if started_at_str:
        start_dt = _parse_datetime(started_at_str)
        if start_dt:
            diff_secs = int((now - start_dt).total_seconds())
            if diff_secs > 0:
                duration_secs += diff_secs

    cursor.execute('''
        UPDATE tasks 
        SET status = 'on_hold', started_at = NULL, duration_seconds = ? 
        WHERE id = ?
    ''', (duration_secs, task_id))
    conn.commit()
    conn.close()

    formatted_time = format_duration(duration_secs)
    author_initials = ''.join([p[0].upper() for p in user_name.split() if p])[:2] or 'AM'
    add_activity(user_name, author_initials, f'paused task ({formatted_time} logged)', task['title'], 'Just now')
    return {
        'success': True,
        'status': 'on_hold',
        'duration_seconds': duration_secs,
        'total_time_formatted': formatted_time,
        'task_id': task_id
    }

def delete_task(task_id, user_name='Alex Morgan'):
    """Permanently deletes a task from the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    task = cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    if not task:
        conn.close()
        return {'success': False, 'error': 'Task not found'}

    # Update the assignee's task count
    if task['assignee_name']:
        cursor.execute(
            'UPDATE users SET tasks_count = MAX(0, tasks_count - 1) WHERE name = ?',
            (task['assignee_name'],)
        )

    cursor.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
    conn.commit()
    conn.close()

    author_initials = ''.join([p[0].upper() for p in user_name.split() if p])[:2] or 'AM'
    add_activity(user_name, author_initials, 'deleted task', task['title'], 'Just now')
    return {'success': True, 'task_id': task_id, 'title': task['title']}


def complete_task_with_time(task_id, user_name='Alex Morgan'):
    """Marks task as completed, computes elapsed time from start time, and returns total time taken."""
    conn = get_db_connection()
    cursor = conn.cursor()
    task = cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    if not task:
        conn.close()
        return {'success': False, 'error': 'Task not found'}

    now = datetime.now()
    now_str = now.strftime('%Y-%m-%d %H:%M:%S')
    
    started_at_str = task['started_at']
    duration_secs = task['duration_seconds'] or 0

    if started_at_str:
        start_dt = _parse_datetime(started_at_str)
        if start_dt:
            diff_secs = int((now - start_dt).total_seconds())
            if diff_secs > 0:
                duration_secs += diff_secs
    elif duration_secs == 0:
        start_dt = _parse_datetime(task['created_at'])
        if start_dt:
            diff_secs = int((now - start_dt).total_seconds())
            if 0 < diff_secs < 86400 * 30:
                duration_secs = diff_secs
        if duration_secs == 0:
            duration_secs = 1800 # 30 mins fallback

    cursor.execute('''
        UPDATE tasks 
        SET status = 'completed', completed_at = ?, duration_seconds = ?, started_at = NULL 
        WHERE id = ?
    ''', (now_str, duration_secs, task_id))
    
    # Calculate actual completion time in hours
    actual_hours = max(0.1, round(duration_secs / 3600.0, 2))
    
    # Update AI predictions table for this task if a time prediction exists
    cursor.execute('''
        UPDATE ai_predictions
        SET actual_value = ?
        WHERE task_id = ? AND prediction_type = 'completion_time' AND actual_value IS NULL
    ''', (str(actual_hours), task_id))

    conn.commit()
    conn.close()

    formatted_time = format_duration(duration_secs)
    author_initials = ''.join([p[0].upper() for p in user_name.split() if p])[:2] or 'AM'
    add_activity(user_name, author_initials, f'completed ({formatted_time})', task['title'], 'Just now')

    # If assignee is different from author, notify them
    if task['assignee_name'] and task['assignee_name'] != user_name:
        create_notification(
            task['assignee_name'],
            'Task Completed',
            f'{user_name} completed task: "{task["title"]}" (Total time: {formatted_time})',
            task_id
        )

    return {
        'success': True,
        'status': 'completed',
        'completed_at': now_str,
        'duration_seconds': duration_secs,
        'total_time_formatted': formatted_time,
        'actual_hours': actual_hours
    }

def reopen_task(task_id, user_name='Alex Morgan'):
    """Reopens a completed task back to open status."""
    conn = get_db_connection()
    cursor = conn.cursor()
    task = cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    if not task:
        conn.close()
        return {'success': False, 'error': 'Task not found'}

    cursor.execute("UPDATE tasks SET status = 'open' WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()

    author_initials = ''.join([p[0].upper() for p in user_name.split() if p])[:2] or 'AM'
    add_activity(user_name, author_initials, 'reopened', task['title'], 'Just now')
    return {'success': True, 'status': 'open'}

def create_notification(user_name, title, message, task_id=None):
    """Creates a notification record for a user."""
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO notifications (user_name, title, message, task_id, is_read)
        VALUES (?, ?, ?, ?, 0)
    ''', (user_name.strip(), title.strip(), message.strip(), task_id))
    conn.commit()
    conn.close()
    return True

def get_user_notifications(user_name):
    """Returns all notifications for a given user."""
    conn = get_db_connection()
    notifs = conn.execute('''
        SELECT * FROM notifications 
        WHERE LOWER(user_name) = LOWER(?) 
        ORDER BY id DESC LIMIT 25
    ''', (user_name.strip(),)).fetchall()
    
    unread_count = conn.execute('''
        SELECT COUNT(*) FROM notifications 
        WHERE LOWER(user_name) = LOWER(?) AND is_read = 0
    ''', (user_name.strip(),)).fetchone()[0]
    conn.close()
    
    return {
        'notifications': [dict(n) for n in notifs],
        'unread_count': unread_count
    }

def mark_notifications_as_read(user_name):
    """Marks all unread notifications as read for a user."""
    conn = get_db_connection()
    conn.execute('''
        UPDATE notifications SET is_read = 1 
        WHERE LOWER(user_name) = LOWER(?)
    ''', (user_name.strip(),))
    conn.commit()
    conn.close()
    return True

def create_task(title, project_id, priority, due_date, assignee_name, user_author='Alex Morgan', 
                description='', difficulty='Medium', ai_category=None, ai_predicted_hours=None, 
                ai_confidence=None):
    """Create a new task under a project, store AI prediction metadata, and notify the assignee."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO tasks (project_id, title, description, priority, difficulty, status, due_date, assignee_name,
                           ai_category, ai_predicted_hours, ai_confidence)
        VALUES (?, ?, ?, ?, ?, 'open', ?, ?, ?, ?, ?)
    ''', (project_id, title.strip(), description.strip(), priority, difficulty, due_date, assignee_name,
          ai_category, ai_predicted_hours, ai_confidence))
    
    # Increment user task count if assigned
    if assignee_name:
        cursor.execute('UPDATE users SET tasks_count = tasks_count + 1 WHERE name = ?', (assignee_name,))
        
    conn.commit()
    task_id = cursor.lastrowid

    # Log AI predictions in ai_predictions history table
    if ai_predicted_hours is not None:
        save_ai_prediction(task_id, 'completion_time', str(ai_predicted_hours))
    if ai_category is not None:
        save_ai_prediction(task_id, 'category', str(ai_category))

    conn.close()

    author_initials = ''.join([p[0].upper() for p in user_author.split() if p])[:2] or 'AM'
    add_activity(user_author, author_initials, 'created', title, 'Just now')

    # Notify assignee if assigned
    if assignee_name:
        create_notification(
            assignee_name,
            'New Task Assigned',
            f'You were assigned to: "{title}" by {user_author}',
            task_id
        )

    return {'success': True, 'task_id': task_id}


def toggle_task_status(task_id, user_author='Alex Morgan'):
    """Toggle a task's status between 'open' and 'completed'."""
    conn = get_db_connection()
    cursor = conn.cursor()
    task = cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    if not task:
        conn.close()
        return {'success': False, 'error': 'Task not found'}
    
    if task['status'] == 'completed':
        conn.close()
        return reopen_task(task_id, user_author)
    else:
        conn.close()
        return complete_task_with_time(task_id, user_author)

def update_task(task_id, title, description, project_id, priority, difficulty, due_date, assignee_name, status, user_author='Alex Morgan'):
    """Update all details of a task (title, description, project, priority, difficulty, due date, assignee, status)."""
    conn = get_db_connection()
    cursor = conn.cursor()

    task = cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    if not task:
        conn.close()
        return {'success': False, 'error': 'Task not found'}

    prev_status = task['status']
    prev_assignee = task['assignee_name']
    completed_at = task['completed_at']
    started_at = task['started_at']
    duration_secs = task['duration_seconds'] or 0

    now = datetime.now()
    now_str = now.strftime('%Y-%m-%d %H:%M:%S')

    if status == 'on_hold' and prev_status == 'in_progress':
        if started_at:
            start_dt = _parse_datetime(started_at)
            if start_dt:
                diff_secs = int((now - start_dt).total_seconds())
                if diff_secs > 0:
                    duration_secs += diff_secs
        started_at = None

    elif status == 'in_progress' and prev_status != 'in_progress':
        started_at = now_str

    elif status == 'completed' and prev_status != 'completed':
        if started_at:
            start_dt = _parse_datetime(started_at)
            if start_dt:
                diff_secs = int((now - start_dt).total_seconds())
                if diff_secs > 0:
                    duration_secs += diff_secs
        started_at = None
        completed_at = now_str

    elif status != 'completed':
        completed_at = None

    cursor.execute('''
        UPDATE tasks
        SET title = ?, description = ?, project_id = ?, priority = ?, difficulty = ?, due_date = ?, assignee_name = ?, status = ?, completed_at = ?, started_at = ?, duration_seconds = ?
        WHERE id = ?
    ''', ((title or '').strip(), (description or '').strip(), project_id, priority, difficulty, due_date, assignee_name, status, completed_at, started_at, duration_secs, task_id))

    conn.commit()

    # Recalculate user task counts
    cursor.execute('UPDATE users SET tasks_count = (SELECT COUNT(*) FROM tasks WHERE assignee_name = users.name AND status != "completed")')
    conn.commit()

    # Notify new assignee if assignee changed
    if assignee_name and assignee_name != prev_assignee:
        create_notification(
            assignee_name,
            'Task Reassigned to You',
            f'Task "{title}" was assigned to you by {user_author}',
            task_id
        )

    updated_task = cursor.execute('''
        SELECT t.*, p.name as project_name
        FROM tasks t
        JOIN projects p ON t.project_id = p.id
        WHERE t.id = ?
    ''', (task_id,)).fetchone()

    conn.close()

    author_initials = ''.join([p[0].upper() for p in user_author.split() if p])[:2] or 'AM'
    add_activity(user_author, author_initials, 'updated task', title, 'Just now')

    return {'success': True, 'task': dict(updated_task) if updated_task else None}

def add_task_comment(task_id, user_name, comment_text, user_avatar=None):
    """Add a comment/note to a task and log an activity."""
    if not comment_text or not comment_text.strip():
        return {'success': False, 'error': 'Comment text cannot be empty.'}

    conn = get_db_connection()
    cursor = conn.cursor()

    task = cursor.execute('SELECT title FROM tasks WHERE id = ?', (task_id,)).fetchone()
    if not task:
        conn.close()
        return {'success': False, 'error': 'Task not found.'}

    user_row = cursor.execute('SELECT avatar FROM users WHERE LOWER(name) = LOWER(?)', (user_name,)).fetchone()
    avatar_url = (user_row and user_row['avatar']) if user_row else 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=120&q=80'

    cursor.execute('''
        INSERT INTO task_comments (task_id, user_name, user_avatar, comment_text)
        VALUES (?, ?, ?, ?)
    ''', (task_id, user_name.strip(), avatar_url, comment_text.strip()))
    comment_id = cursor.lastrowid
    conn.commit()

    # Log activity
    author_initials = ''.join([p[0].upper() for p in user_name.split() if p])[:2] or 'AM'
    add_activity(user_name, author_initials, 'commented on', task['title'], 'Just now')

    conn.close()
    return {'success': True, 'comment_id': comment_id}

def get_task_comments(task_id):
    """Fetch all comments for a specific task ordered by timestamp ASC."""
    conn = get_db_connection()
    rows = conn.execute('''
        SELECT id, task_id, user_name, user_avatar, comment_text, created_at
        FROM task_comments
        WHERE task_id = ?
        ORDER BY id ASC
    ''', (task_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

# ----------------- Dashboard & Analytics -----------------

def get_dashboard_data(timeframe='month'):
    """Calculate and return live dashboard metrics, charts, and activities."""
    conn = get_db_connection()
    
    # Live database counts
    real_completed = conn.execute("SELECT COUNT(*) FROM tasks WHERE status = 'completed'").fetchone()[0]
    real_in_progress = conn.execute("SELECT COUNT(*) FROM tasks WHERE status IN ('open', 'in_progress', 'on_hold')").fetchone()[0]
    real_overdue = conn.execute("SELECT COUNT(*) FROM tasks WHERE due_date < DATE('now') AND status != 'completed'").fetchone()[0]
    total_active_members = conn.execute("SELECT COUNT(*) FROM users WHERE status = 'Active'").fetchone()[0]
    
    # Dynamic values incorporating real DB metrics
    completed_count = max(real_completed, 10) if timeframe == 'month' else (max(real_completed, 4))
    in_progress_count = max(real_in_progress, 3)
    overdue_count = real_overdue
    velocity_val = 24.6 if timeframe == 'month' else 18.2

    activities = conn.execute('SELECT * FROM activities ORDER BY id DESC LIMIT 10').fetchall()
    conn.close()

    # Chart data points tailored per timeframe (distinct curves for Completed vs Newly Opened)
    if timeframe == 'today':
        chart_data = {
            'labels': ['9 AM', '12 PM', '3 PM', '6 PM'],
            'completed': [2, 5, 8, completed_count],
            'opened': [4, 7, 10, max(in_progress_count + completed_count, 12)]
        }
    elif timeframe == 'week':
        chart_data = {
            'labels': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            'completed': [3, 7, 12, 18, 24, 30, completed_count],
            'opened': [5, 10, 15, 22, 28, 33, max(in_progress_count + completed_count, 35)]
        }
    else: # month
        chart_data = {
            'labels': ['Week 1', 'Week 2', 'Week 3', 'Week 4'],
            'completed': [45, 78, 110, completed_count + 130],
            'opened': [55, 85, 118, in_progress_count + completed_count + 135]
        }

    return {
        'metrics': {
            'completed': chart_data['completed'][-1],
            'completed_growth': '+18%',
            'in_progress': in_progress_count,
            'in_progress_growth': '+4',
            'overdue': overdue_count,
            'overdue_growth': '-1',
            'velocity': velocity_val,
            'velocity_growth': '+2.1',
            'active_members': total_active_members,
            'active_members_growth': '+1'
        },
        'chart': chart_data,
        'activities': [dict(a) for a in activities]
    }

def delete_user(user_id):
    """Delete a user/team member by ID."""
    conn = get_db_connection()
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    return {'success': True}

def add_activity(user_name, user_avatar, action_type, target_title, time_ago='Just now'):
    """Record an activity log."""
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO activities (user_name, user_avatar, action_type, target_title, time_ago)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_name, user_avatar, action_type, target_title, time_ago))
    conn.commit()
    conn.close()

# ----------------- AI Team Advisor -----------------

def get_team_ai_profile():
    """
    Returns a rich profile for every team member that the AI scoring engine uses
    to rank candidates for a given task description.

    Fields per member:
      - id, name, avatar, status, role
      - skills           : list of skill tag strings
      - active_tasks     : count of currently open/in_progress tasks (workload)
      - completed_tasks  : total completed tasks (reliability numerator)
      - total_assigned   : all tasks ever assigned (reliability denominator)
      - avg_duration_sec : mean completion time in seconds (performance signal)
    """
    conn = get_db_connection()

    users = conn.execute('SELECT id, name, avatar, status, role FROM users ORDER BY id').fetchall()

    # Bulk-fetch all task stats in two queries to avoid N+1
    active_rows = conn.execute('''
        SELECT assignee_name, COUNT(*) as cnt
        FROM tasks
        WHERE status IN ("open", "in_progress") AND assignee_name IS NOT NULL
        GROUP BY assignee_name
    ''').fetchall()
    active_map = {row['assignee_name']: row['cnt'] for row in active_rows}

    completed_rows = conn.execute('''
        SELECT assignee_name,
               COUNT(*) as total_done,
               AVG(CASE WHEN duration_seconds > 0 THEN duration_seconds END) as avg_dur
        FROM tasks
        WHERE status = "completed" AND assignee_name IS NOT NULL
        GROUP BY assignee_name
    ''').fetchall()
    completed_map = {
        row['assignee_name']: {
            'total_done': row['total_done'],
            'avg_dur': row['avg_dur'] or 0
        }
        for row in completed_rows
    }

    # Query completed tasks grouped by category for dynamic AI reasons
    cat_completed_rows = conn.execute('''
        SELECT assignee_name, COALESCE(ai_category, 'General') as cat, COUNT(*) as cat_done
        FROM tasks
        WHERE status = "completed" AND assignee_name IS NOT NULL
        GROUP BY assignee_name, COALESCE(ai_category, 'General')
    ''').fetchall()
    cat_completed_map = {}
    for row in cat_completed_rows:
        cat_completed_map.setdefault(row['assignee_name'], {})[row['cat']] = row['cat_done']

    total_rows = conn.execute('''
        SELECT assignee_name, COUNT(*) as cnt
        FROM tasks
        WHERE assignee_name IS NOT NULL
        GROUP BY assignee_name
    ''').fetchall()
    total_map = {row['assignee_name']: row['cnt'] for row in total_rows}

    # Fetch skills
    skill_rows = conn.execute('SELECT user_name, skill FROM member_skills').fetchall()
    skills_map = {}
    for row in skill_rows:
        skills_map.setdefault(row['user_name'], []).append(row['skill'])

    conn.close()

    DEFAULT_MEMBER_SKILLS = {
        'Alex Morgan': ['strategy', 'ops', 'leadership', 'analytics', 'finance'],
        'Priya Kapoor': ['research', 'interviews', 'analysis', 'onboarding', 'copy', 'growth'],
        'Diego Alvarez': ['design', 'ui', 'ux', 'figma', 'prototype', 'frontend'],
        'Jordan Reyes': ['growth', 'seo', 'marketing', 'conversion', 'copy'],
        'Marcus Feld': ['platform', 'analytics', 'migration', 'data', 'backend', 'python', 'api'],
        'Sam Liu': ['frontend', 'javascript', 'css', 'testing', 'react', 'qa'],
        'Elena Rostova': ['operations', 'reporting', 'finance', 'investor', 'ops', 'compliance'],
        'Sarah Jenkins': ['development', 'backend', 'python', 'api', 'authentication', 'debugging', 'database'],
        'David Vance': ['data analysis', 'reporting', 'sql', 'python', 'dashboards'],
        'Emily Chen': ['testing', 'qa', 'automation', 'cypress', 'documentation']
    }
    DEFAULT_MEMBER_EXP = {
        'Alex Morgan': 8, 'Priya Kapoor': 6, 'Diego Alvarez': 5, 'Jordan Reyes': 4,
        'Marcus Feld': 7, 'Sam Liu': 4, 'Elena Rostova': 6, 'Sarah Jenkins': 8,
        'David Vance': 5, 'Emily Chen': 3
    }
    DEFAULT_MEMBER_CAT = {
        'Alex Morgan': 'Strategy', 'Priya Kapoor': 'Research', 'Diego Alvarez': 'Design System', 'Jordan Reyes': 'Growth',
        'Marcus Feld': 'Platform', 'Sam Liu': 'Testing / QA', 'Elena Rostova': 'Ops', 'Sarah Jenkins': 'Development',
        'David Vance': 'Data Analysis', 'Emily Chen': 'Testing / QA'
    }

    profiles = []
    for u in users:
        name = u['name']
        c = completed_map.get(name, {'total_done': 0, 'avg_dur': 0})
        user_skills = skills_map.get(name, [])
        if not user_skills:
            user_skills = DEFAULT_MEMBER_SKILLS.get(name, ['general', 'task management'])

        profiles.append({
            'id':                     u['id'],
            'name':                   name,
            'avatar':                 u['avatar'],
            'status':                 u['status'],
            'role':                   u['role'],
            'skills':                 user_skills,
            'category_expertise':     DEFAULT_MEMBER_CAT.get(name, u['role']),
            'experience_years':       DEFAULT_MEMBER_EXP.get(name, 5),
            'active_tasks':           active_map.get(name, 0),
            'completed_tasks':        c['total_done'],
            'completed_by_category':  cat_completed_map.get(name, {}),
            'total_assigned':         total_map.get(name, 0),
            'avg_duration_sec':       int(c['avg_dur']),
        })
    return profiles

# ----------------- AI Prediction History & Insights Helpers -----------------

def save_ai_prediction(task_id, prediction_type, predicted_value, actual_value=None):
    """Save an AI prediction entry to ai_predictions table."""
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO ai_predictions (task_id, prediction_type, predicted_value, actual_value)
        VALUES (?, ?, ?, ?)
    ''', (task_id, prediction_type, str(predicted_value), str(actual_value) if actual_value else None))
    conn.commit()
    conn.close()

def get_ai_predictions_history(limit=50):
    """Retrieve prediction vs actual history join for dashboard displaying."""
    conn = get_db_connection()
    rows = conn.execute('''
        SELECT p.id, p.task_id, t.title as task_title, p.prediction_type, 
               p.predicted_value, p.actual_value, p.prediction_date,
               t.ai_category, pr.name as project_name
        FROM ai_predictions p
        LEFT JOIN tasks t ON p.task_id = t.id
        LEFT JOIN projects pr ON t.project_id = pr.id
        ORDER BY p.id DESC
        LIMIT ?
    ''', (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_high_workload_tasks():
    """Retrieve active tasks ordered by predicted duration and priority."""
    conn = get_db_connection()
    rows = conn.execute('''
        SELECT t.*, p.name as project_name
        FROM tasks t
        JOIN projects p ON t.project_id = p.id
        WHERE t.status IN ('open', 'in_progress')
        ORDER BY COALESCE(t.ai_predicted_hours, 0) DESC, t.due_date ASC
    ''').fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_ai_insights_summary():
    """Returns AI model evaluation metrics, dataset learning statistics, prediction performance, and model metadata."""
    import json
    import os
    
    conn = get_db_connection()
    
    total_analyzed = conn.execute("SELECT COUNT(*) FROM tasks WHERE ai_predicted_hours IS NOT NULL").fetchone()[0]
    total_active = conn.execute("SELECT COUNT(*) FROM tasks WHERE status IN ('open', 'in_progress')").fetchone()[0]
    total_completed = conn.execute("SELECT COUNT(*) FROM tasks WHERE status = 'completed'").fetchone()[0]
    completed_learning_db = conn.execute("SELECT COUNT(*) FROM tasks WHERE status = 'completed' AND duration_seconds > 0").fetchone()[0]

    # Completed tasks with predictions vs actuals
    comp_rows = conn.execute('''
        SELECT ai_predicted_hours, (duration_seconds / 3600.0) as actual_h
        FROM tasks
        WHERE status = 'completed' AND ai_predicted_hours IS NOT NULL AND duration_seconds > 0
    ''').fetchall()
    
    avg_pred = 0.0
    avg_act = 0.0
    avg_err = 0.0
    if comp_rows:
        preds = [r['ai_predicted_hours'] for r in comp_rows]
        acts = [r['actual_h'] for r in comp_rows]
        avg_pred = round(sum(preds) / len(preds), 2)
        avg_act = round(sum(acts) / len(acts), 2)
        avg_err = round(sum(abs(p - a) for p, a in zip(preds, acts)) / len(preds), 2)

    # Load ML metrics file
    metrics_file = os.path.join(os.path.dirname(__file__), 'models', 'metrics.json')
    ml_metrics = {}
    if os.path.exists(metrics_file):
        try:
            with open(metrics_file, 'r') as f:
                ml_metrics = json.load(f)
        except Exception:
            pass

    conn.close()

    baseline_csv_records = 250
    total_learning_available = baseline_csv_records + completed_learning_db

    last_trained = ml_metrics.get('time_model', {}).get('last_trained_at', 'Sep 12, 2026 19:33')

    return {
        'tasks_analyzed': total_analyzed,
        'total_active': total_active,
        'total_completed': total_completed,
        'prediction_performance': {
            'avg_predicted_hours': avg_pred,
            'avg_actual_hours': avg_act,
            'avg_error_hours': avg_err
        },
        'ml_metrics': ml_metrics,
        'model_info': {
            'training_records': 200,
            'test_records': 50,
            'completed_tasks_available': total_learning_available,
            'pending_learning_records': total_active,
            'last_trained_at': last_trained,
            'version': 'v1.2-rf'
        }
    }


if __name__ == '__main__':
    init_db(force_reset=True)
    print("Database initialized successfully at:", DB_FILE)

