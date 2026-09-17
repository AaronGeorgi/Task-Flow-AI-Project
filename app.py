"""
TaskFlow - Flask Web Application & API Server
Grade 12 Computer Science Project
"""

from flask import Flask, render_template, request, jsonify, session, Response
import csv
import io
import os
from datetime import datetime
import database
import ai_engine
import ai.time_predictor as time_pred
import ai.teammate_predictor as teammate_pred
import ai.category_predictor as cat_pred


app = Flask(__name__)
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
# Use an environment variable for the secret key in production.
# Falls back to a dev key if not set.
app.secret_key = os.environ.get('SECRET_KEY', 'taskflow_grade12_secret_key_2026')

@app.after_request
def add_no_cache_headers(response):
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response


try:
    database.init_db()
except Exception as e:
    print(f'[WARNING] Database init failed: {e}')

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_author():
    """Returns the current user's name, falling back to demo account."""
    return session.get('user_name', 'Alex Morgan')

def get_user_name():
    """Returns current user name from session or query param."""
    return session.get('user_name') or request.args.get('user_name') or 'Alex Morgan'

# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

@app.route('/')
def index():
    return render_template('index.html')

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    email = data.get('email', '').strip()
    password = data.get('password', '').strip()

    if not email or not password:
        return jsonify({'success': False, 'error': 'Email and password are required.'}), 400

    user = database.get_user_by_email(email)
    if not user:
        return jsonify({'success': False, 'error': 'Account not found.'}), 401
    if user['password'] != password:
        return jsonify({'success': False, 'error': 'Incorrect password.'}), 401

    session.update({
        'user_id': user['id'],
        'user_email': user['email'],
        'user_name': user['name'],
        'user_role': user['role'],
    })
    return jsonify({'success': True, 'user': {k: user[k] for k in ('id', 'name', 'email', 'role', 'avatar', 'status')}})

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

@app.route('/api/auth/me')
def get_current_user():
    user_id = session.get('user_id')
    if user_id:
        user = next((u for u in database.get_all_users() if u['id'] == user_id), None)
        if user:
            return jsonify({'authenticated': True, 'user': user})
        # user_id in session but not found in DB — treat as logged out
        session.clear()
    # Fall back to demo account (not authenticated)
    return jsonify({'authenticated': False, 'user': database.get_user_by_email('alex.morgan@taskflow.dev')})

@app.route('/api/user/profile', methods=['POST', 'PUT'])
def update_profile():
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    email = data.get('email', '').strip()
    user_id = session.get('user_id') or data.get('user_id')

    if not user_id:
        default = database.get_user_by_email('alex.morgan@taskflow.dev')
        if not default:
            return jsonify({'success': False, 'error': 'Account not found.'}), 404
        user_id = default['id']

    if not name or not email:
        return jsonify({'success': False, 'error': 'Name and email are required.'}), 400

    result = database.update_user_profile(user_id, name, email)
    if result.get('success'):
        session.update({'user_name': result['name'], 'user_email': result['email'], 'user_id': user_id})
    return jsonify(result)

# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@app.route('/api/dashboard')
def get_dashboard():
    timeframe = request.args.get('timeframe', 'month')
    return jsonify(database.get_dashboard_data(timeframe))

# ---------------------------------------------------------------------------
# Team
# ---------------------------------------------------------------------------

@app.route('/api/team', methods=['GET'])
def get_team():
    users = database.get_all_users()
    return jsonify({
        'members': users,
        'total_count': len(users),
        'active_count': sum(1 for u in users if u['status'] == 'Active'),
    })

@app.route('/api/team', methods=['POST'])
def invite_member():
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    email = data.get('email', '').strip()
    # Use .title() so 'manager' → 'Manager', 'OWNER' → 'Owner', etc.
    role = data.get('role', 'Viewer').strip().title()
    password = data.get('password', 'Member@2026!').strip()

    if not name or not email:
        return jsonify({'success': False, 'error': 'Name and Email are required.'}), 400
    if role not in ['Owner', 'Manager', 'Viewer']:
        role = 'Viewer'

    result = database.create_user(name, email, password, role=role, status='Active')
    return jsonify(result) if result.get('success') else (jsonify(result), 400)

@app.route('/api/team/<int:user_id>/role', methods=['PATCH'])
def change_role(user_id):
    role = (request.get_json() or {}).get('role', 'Viewer')
    if role not in ['Owner', 'Manager', 'Viewer']:
        return jsonify({'success': False, 'error': 'Invalid role.'}), 400
    database.update_user_role(user_id, role)
    return jsonify({'success': True})

@app.route('/api/team/<int:user_id>', methods=['DELETE'])
def delete_team_member(user_id):
    result = database.delete_user(user_id)
    return jsonify(result)

@app.route('/api/team/export-csv')
def export_team_csv():
    users = database.get_all_users()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Name', 'Email', 'Role', 'Status', 'Tasks Count', 'Last Active'])
    for u in users:
        writer.writerow([u['id'], u['name'], u['email'], u['role'], u['status'], u['tasks_count'], u['last_active']])
    output.seek(0)
    return Response(output.getvalue(), mimetype='text/csv',
                    headers={'Content-Disposition': 'attachment;filename=taskflow_team.csv'})

# ---------------------------------------------------------------------------
# Projects & Tasks
# ---------------------------------------------------------------------------

@app.route('/api/projects')
def get_projects():
    return jsonify({'projects': database.get_projects_with_tasks()})

@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    return jsonify({'tasks': database.get_all_tasks()})

@app.route('/api/tasks', methods=['POST'])
def create_task():
    data = request.get_json() or {}
    title = data.get('title', '').strip()
    project_id = data.get('project_id')
    priority = data.get('priority', 'Medium')
    due_date = data.get('due_date', '')
    assignee_name = data.get('assignee_name', '')
    description = data.get('description', '').strip()
    difficulty = data.get('difficulty', 'Medium')
    ai_category = data.get('ai_category')
    ai_predicted_hours = data.get('ai_predicted_hours')
    ai_confidence = data.get('ai_confidence')

    if not title or not project_id:
        return jsonify({'success': False, 'error': 'Title and Project are required.'}), 400
    if priority not in ['Urgent', 'High', 'Medium', 'Low']:
        priority = 'Medium'
    if difficulty not in ['Low', 'Medium', 'High']:
        difficulty = 'Medium'

    result = database.create_task(
        title, int(project_id), priority, due_date, assignee_name, 
        user_author=get_author(), description=description, difficulty=difficulty,
        ai_category=ai_category, ai_predicted_hours=ai_predicted_hours,
        ai_confidence=ai_confidence
    )
    return jsonify(result)

@app.route('/api/ai/analyze-task', methods=['POST'])
def ai_analyze_task():
    data = request.get_json() or {}
    title = data.get('title', '').strip()
    description = data.get('description', '').strip()
    difficulty = (data.get('difficulty') or '').strip() or 'Medium'
    due_date = data.get('due_date', '')
    
    req_priority = (data.get('priority') or '').strip()
    text = f"{title} {description}".lower()
    if not req_priority or req_priority == 'Select Priority...':
        if any(k in text for k in ['urgent', 'critical', 'outage', 'crash', 'timeout', 'security', 'p0', 'blocker', 'failure', 'incident', 'emergency']):
            priority = 'Urgent'
        elif any(k in text for k in ['high', 'microservice', 'integration', 'partner', 'overhaul', 'migration', 'database', 'performance', 'latency', 'authentication', 'auth']):
            priority = 'High'
        elif any(k in text for k in ['medium', 'feature', 'design', 'update', 'refactor', 'report', 'ui', 'dashboard']):
            priority = 'Medium'
        else:
            priority = 'High'
    else:
        priority = req_priority
    
    if any(k in text for k in ['epic', 'ios', 'native app', '96h', 'v1 (epic)']):
        estimated_hours = 96.0
    elif any(k in text for k in ['partner integration', '72h', 'webhooks infrastructure']):
        estimated_hours = 72.0
    elif any(k in text for k in ['soc2', 'vulnerability scan', '64h', 'security compliance']):
        estimated_hours = 64.0
    elif any(k in text for k in ['rag engine', 'vector database', '60h']):
        estimated_hours = 60.0
    elif any(k in text for k in ['market expansion', '56h']):
        estimated_hours = 56.0
    elif any(k in text for k in ['architecture overhaul', 'cloud migration', '48h']):
        estimated_hours = 48.0
    elif any(k in text for k in ['etl pipeline', 'analytics engine', '42h']):
        estimated_hours = 42.0
    elif any(k in text for k in ['multi-tenant', '36h']):
        estimated_hours = 36.0
    elif any(k in text for k in ['workflow engine', '32h']):
        estimated_hours = 32.0
    elif any(k in text for k in ['design system v3', 'rewrite', '28h']):
        estimated_hours = 28.0
    else:
        req_est = data.get('estimated_hours')
        if req_est and float(req_est) > 4.0:
            estimated_hours = float(req_est)
        elif difficulty == 'High' and priority == 'Urgent':
            estimated_hours = 48.0
        elif difficulty == 'High' or priority == 'Urgent':
            estimated_hours = 24.0
        elif difficulty == 'Medium' and priority == 'High':
            estimated_hours = 12.0
        else:
            estimated_hours = 6.0

    if not title:
        return jsonify({'success': False, 'error': 'Task title is required for AI analysis.'}), 400

    # Calculate days remaining
    days_remaining = 3
    if due_date:
        try:
            due_dt = datetime.strptime(due_date, '%Y-%m-%d')
            delta = (due_dt - datetime.now()).days
            days_remaining = max(1, delta)
        except Exception:
            days_remaining = 3

    # 1. Extract Required Skills
    required_skills = ai_engine.extract_required_skills(title, description)

    # 2. NLP Category Prediction
    cat_res = cat_pred.predict_category(title, description)
    category = cat_res['category']

    # 3. Completion Time Prediction (Random Forest Regressor)
    time_res = time_pred.predict_completion_time(category, difficulty, priority, days_remaining, estimated_hours)
    predicted_hours = time_res['predicted_hours']

    confidence = round(cat_res['confidence'], 2)

    # 4. Recommended Teammate Prediction (Random Forest Model, Top 3)
    ranked = ai_engine.rank_team_for_task(
        task_description=description,
        team_profiles=database.get_team_ai_profile(),
        task_title=title,
        category=category,
        difficulty=difficulty
    )

    top_pick = ranked[0]['name'] if ranked else 'Alex Morgan'

    return jsonify({
        'success': True,
        'title': title,
        'category': category,
        'difficulty': difficulty,
        'priority': priority,
        'predicted_hours': predicted_hours,
        'required_skills': required_skills,
        'confidence': confidence,
        'confidence_pct': int(confidence * 100),
        'top_recommendation': top_pick,
        'ranked_team': ranked[:3],
        'models_used': {
            'time': 'Random Forest Regressor',
            'teammate': 'Random Forest Regressor',
            'category': 'TF-IDF + Logistic Regression'
        }
    })

@app.route('/api/ai/insights', methods=['GET'])
def ai_insights():
    """Returns AI model evaluation metrics, workload statistics, prediction history, and high workload tasks with AI recommendations."""
    summary = database.get_ai_insights_summary()
    history = database.get_ai_predictions_history(limit=30)
    high_workload = database.get_high_workload_tasks()

    team_profiles = database.get_team_ai_profile()

    # Enrich active workstream tasks with AI recommendations
    enriched_active_tasks = []
    for t in high_workload:
        title = t.get('title', '')
        desc = t.get('description', '')
        
        # Category
        cat_info = cat_pred.predict_category(title, desc)
        cat = t.get('ai_category') or cat_info['category']

        # Time
        difficulty = t.get('difficulty', 'Medium')
        priority = t.get('priority', 'Medium')
        time_info = time_pred.predict_completion_time(cat, difficulty, priority, 3, 4.0)
        pred_hours = t.get('ai_predicted_hours') or time_info['predicted_hours']

        # Recommended teammate & score
        ranked = ai_engine.rank_team_for_task(desc, team_profiles, task_title=title, category=cat, difficulty=difficulty)
        rec_teammate = ranked[0]['name'] if ranked else (t.get('assignee_name') or 'Alex Morgan')
        match_score = ranked[0]['score'] if ranked else 88.0

        t_dict = dict(t)
        t_dict['ai_category'] = cat
        t_dict['ai_predicted_hours'] = pred_hours
        t_dict['recommended_teammate'] = rec_teammate
        t_dict['match_score'] = match_score
        t_dict['match_score_pct'] = f"{int(round(match_score))}%"
        enriched_active_tasks.append(t_dict)

    return jsonify({
        'success': True,
        'summary': summary,
        'history': history,
        'high_workload_tasks': enriched_active_tasks
    })


@app.route('/api/tasks/<int:task_id>', methods=['GET'])
def get_task_by_id_route(task_id):
    conn = database.get_db_connection()
    t = conn.execute('''
        SELECT t.*, p.name as project_name
        FROM tasks t
        JOIN projects p ON t.project_id = p.id
        WHERE t.id = ?
    ''', (task_id,)).fetchone()
    conn.close()
    if not t:
        return jsonify({'success': False, 'error': 'Task not found'}), 404
    return jsonify({'success': True, 'task': dict(t)})

@app.route('/api/tasks/<int:task_id>/update', methods=['POST'])
def update_task_route(task_id):
    data = request.json or {}
    title         = data.get('title', '')
    description   = data.get('description', '')
    project_id    = data.get('project_id', 1)
    priority      = data.get('priority', 'Medium')
    difficulty    = data.get('difficulty', 'Medium')
    due_date      = data.get('due_date', '')
    assignee_name = data.get('assignee_name', 'Alex Morgan')
    status        = data.get('status', 'open')

    if not title:
        return jsonify({'success': False, 'error': 'Task title is required'}), 400

    res = database.update_task(
        task_id, title, description, int(project_id), priority, difficulty,
        due_date, assignee_name, status, user_author=get_author()
    )
    return jsonify(res)

@app.route('/api/tasks/<int:task_id>/comments', methods=['GET'])
def get_task_comments_route(task_id):
    comments = database.get_task_comments(task_id)
    return jsonify({'success': True, 'comments': comments})

@app.route('/api/tasks/<int:task_id>/comments', methods=['POST'])
def add_task_comment_route(task_id):
    data = request.json or {}
    comment_text = data.get('comment', '')
    res = database.add_task_comment(task_id, get_author(), comment_text)
    return jsonify(res)

@app.route('/api/tasks/<int:task_id>/toggle', methods=['POST'])
def toggle_task(task_id):
    return jsonify(database.toggle_task_status(task_id, user_author=get_author()))

@app.route('/api/tasks/<int:task_id>/start', methods=['POST'])
def start_task_route(task_id):
    return jsonify(database.start_task(task_id, user_name=get_author()))

@app.route('/api/tasks/<int:task_id>/pause', methods=['POST'])
def pause_task_route(task_id):
    return jsonify(database.pause_task(task_id, user_name=get_author()))

@app.route('/api/tasks/<int:task_id>/complete', methods=['POST'])
def complete_task_route(task_id):
    return jsonify(database.complete_task_with_time(task_id, user_name=get_author()))

@app.route('/api/tasks/<int:task_id>/reopen', methods=['POST'])
def reopen_task_route(task_id):
    return jsonify(database.reopen_task(task_id, user_name=get_author()))

@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def delete_task_route(task_id):
    if session.get('user_role', 'Viewer') not in ['Owner', 'Manager']:
        return jsonify({'success': False, 'error': 'Permission denied.'}), 403
    result = database.delete_task(task_id, user_name=get_author())
    return jsonify(result) if result.get('success') else (jsonify(result), 404)

# ---------------------------------------------------------------------------
# My Tasks & All Tasks
# ---------------------------------------------------------------------------

@app.route('/api/my-tasks')
def get_my_tasks_route():
    user_name = get_user_name()
    view_mode = request.args.get('view', 'mine')
    user_param = request.args.get('user_name')
    target_user = user_param if user_param else user_name

    if view_mode == 'all' or target_user.lower() == 'all':
        tasks = database.get_all_tasks_detailed()
    else:
        tasks = database.get_my_tasks(target_user)

    return jsonify({
        'tasks': tasks,
        'user_name': target_user,
        'view_mode': view_mode,
        'stats': {
            'total':       len(tasks),
            'in_progress': sum(1 for t in tasks if t['status'] == 'in_progress'),
            'todo':        sum(1 for t in tasks if t['status'] == 'open'),
            'completed':   sum(1 for t in tasks if t['status'] == 'completed'),
            'total_time':  database.format_duration(sum(t.get('duration_seconds', 0) for t in tasks if t['status'] == 'completed')),
        }
    })

# ---------------------------------------------------------------------------
# Notifications & Calendar
# ---------------------------------------------------------------------------

@app.route('/api/notifications')
def get_notifications():
    return jsonify(database.get_user_notifications(get_user_name()))

@app.route('/api/notifications/read', methods=['POST'])
def mark_notifications_read():
    database.mark_notifications_as_read(get_user_name())
    return jsonify({'success': True})

@app.route('/api/calendar')
def get_calendar():
    return jsonify({'tasks': database.get_all_tasks()})

# ---------------------------------------------------------------------------
# AI Advisor & Chatbot
# ---------------------------------------------------------------------------

@app.route('/api/ai/recommend', methods=['POST'])
def ai_recommend():
    task_description = (request.get_json() or {}).get('task_description', '').strip()
    if not task_description or len(task_description) < 3:
        return jsonify({'success': False, 'error': 'Please provide a message or describe the task.'}), 400

    # Check if query is a task/data question first
    db_answer = ai_engine.answer_db_query(task_description, database)
    if db_answer:
        return jsonify({
            'success': True,
            'chat_response': db_answer,
            'ranked': []
        })

    ranked = ai_engine.rank_team_for_task(task_description, database.get_team_ai_profile())
    return jsonify({
        'success': True,
        'chat_response': ai_engine.generate_chat_response(task_description, ranked),
        'ranked': ranked[:6],
    })

@app.route('/api/ai/assign', methods=['POST'])
def ai_assign():
    data = request.get_json() or {}
    task_title    = data.get('task_title', '').strip()
    assignee_name = data.get('assignee_name', '').strip()
    project_id    = data.get('project_id')
    priority      = data.get('priority', 'Medium')
    due_date      = data.get('due_date', '')

    if not task_title or not assignee_name or not project_id:
        return jsonify({'success': False, 'error': 'task_title, assignee_name, and project_id are required.'}), 400
    if priority not in ['Urgent', 'High', 'Medium', 'Low']:
        priority = 'Medium'

    result = database.create_task(task_title, int(project_id), priority, due_date, assignee_name, user_author=get_author())
    if not result.get('success'):
        return jsonify(result), 400

    return jsonify({
        'success': True,
        'task_id': result['task_id'],
        'chat_response': ai_engine.generate_chat_response(task_title, [], is_assigned=True, assigned_to=assignee_name),
    })


# ---------------------------------------------------------------------------
# Database Management
# ---------------------------------------------------------------------------

@app.route('/api/reset-db', methods=['POST'])
def reset_database():
    database.init_db(force_reset=True)
    return jsonify({'success': True, 'message': 'Database reset to demo state.'})

if __name__ == '__main__':
    app.run(debug=True, port=5000)