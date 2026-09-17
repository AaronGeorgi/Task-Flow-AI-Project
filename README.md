# 🚀 TaskFlow AI — Workspace & AI Task Management System

> **An Intelligent Task Management & Workstream Optimization Platform powered by Machine Learning & NLP**  
> *"Where teams ship the work that matters, guided by AI."*

---

## 📖 1. Executive Overview

**TaskFlow AI** is a full-stack, AI-enhanced task and workspace management platform. It combines traditional collaborative workstream tracking with **three embedded Machine Learning models** and an **interactive AI Team Advisor Chatbot**.

### Key System Capabilities:
- 🧠 **NLP Task Classification**: Automatically categorizes incoming tasks (`Frontend`, `Backend`, `DevOps/Cloud`, `Design`, `QA/Testing`, `Database`) using TF-IDF vectorization and Logistic Regression.
- ⏱️ **Predictive Time Estimation**: Predicts task completion hours with high precision using a Random Forest Regressor trained on historical complexity, priority, and team velocity metrics.
- 👥 **Smart Teammate Matching**: Ranks workspace members for task assignments based on skill vectors, experience, historical completion rates, active workload, and availability.
- 💬 **AI Advisor Chatbot**: Natural language query engine allowing managers and members to ask database questions (*"who is the best performer?"*, *"how many tasks in to-do list?"*, *"show overdue tasks"*), and analyze/assign tasks via conversational cards.
- ⏱️ **Task Pause & Execution Duration Tracking**: Real-time timer tracking with start, pause, resume, and total duration logging for accurate productivity reporting.
- 🔐 **Role-Based Access Control (RBAC)**: Enforces Owner, Manager, and Viewer permissions across the UI and REST API.

---

## 🏗️ 2. System Architecture & Directory Structure

```
Task Management AI/
├── main.py                     # Main application entry point (launches Flask + opens browser)
├── app.py                      # Flask RESTful API server & routing controller
├── ai_engine.py                # Core AI orchestration, query engine & team ranker
├── database.py                 # SQLite database engine, schema migration & CRUD operations
├── taskflow.db                 # SQLite Relational Database file
├── requirements.txt            # Python dependencies (flask, scikit-learn, joblib, numpy, pandas)
├── generate_training_data.py   # Synthetic dataset generator for ML model training
│
├── ai/                         # Machine Learning Modules
│   ├── category_classifier.py  # NLP TF-IDF + Logistic Regression category model
│   └── time_predictor.py       # Random Forest completion time regression model
│
├── models/                     # Serialized Trained ML Models
│   ├── category_model.joblib   # Serialized NLP classifier pipeline
│   └── time_predictor.joblib   # Serialized time predictor regression pipeline
│
├── static/                     # Frontend Assets
│   ├── css/
│   │   └── style.css           # Premium Glassmorphism & Bento Grid CSS styling
│   └── js/
│       ├── main.js             # Core UI state controller & API client
│       ├── ai_chat.js          # AI Advisor floating chatbot & candidate cards
│       └── chart.js            # Dual-spline HTML5 Canvas chart renderer
│
└── templates/
    └── index.html              # Single Page Application (SPA) HTML layout
```

---

## 🧠 3. Machine Learning & AI Architecture

TaskFlow AI integrates three core machine learning pipelines:

```
                  [ Task Input Title & Description ]
                                  │
         ┌────────────────────────┴────────────────────────┐
         ▼                                                 ▼
┌─────────────────────────┐                       ┌─────────────────────────┐
│  Category Classifier    │                       │   Time Predictor        │
│  (TF-IDF + LogisticReg) │                       │ (Random Forest Regressor)│
└────────────┬────────────┘                       └────────────┬────────────┘
             │ Predicted Category                              │ Predicted Hours
             └────────────────────────┬────────────────────────┘
                                      ▼
                      ┌───────────────────────────────┐
                      │    Teammate Matcher           │
                      │  (Multi-factor Skill Ranking) │
                      └───────────────┬───────────────┘
                                      ▼
                      [ Top Teammate Recommendations ]
```

### Model 1: NLP Task Category Classifier
- **Algorithm**: `TfidfVectorizer(ngram_range=(1,2))` + `LogisticRegression()`
- **Input**: Task Title + Description text
- **Output**: Category (`Frontend`, `Backend`, `DevOps/Cloud`, `Design`, `QA/Testing`, `Database`) + Confidence Score (%)
- **File**: [`ai/category_classifier.py`](file:///c:/Users/NIKHITHA/Desktop/AntiGravity%20Projects/Task%20Management%20AI/ai/category_classifier.py)

### Model 2: Completion Time Predictor
- **Algorithm**: `RandomForestRegressor(n_estimators=100, random_state=42)`
- **Input Features**: Category, Difficulty (`Low`/`Medium`/`High`), Priority (`Urgent`/`High`/`Medium`/`Low`), Days Remaining, User Estimate
- **Output**: Predicted completion time in hours
- **File**: [`ai/time_predictor.py`](file:///c:/Users/NIKHITHA/Desktop/AntiGravity%20Projects/Task%20Management%20AI/ai/time_predictor.py)

### Model 3: Teammate Suitability Matcher
- **Algorithm**: Multi-factor scoring engine using experience level, required skill overlap, current active task workload penalty, and historical completion reliability.
- **Output**: Ranked list of workspace members with predicted suitability percentage (`0% - 100%`).
- **File**: [`ai_engine.py`](file:///c:/Users/NIKHITHA/Desktop/AntiGravity%20Projects/Task%20Management%20AI/ai_engine.py#L1-L150)

### Natural Language AI Advisor Engine (`answer_db_query`)
Parses conversational queries from the floating chat drawer without triggering task assignment:
- **Performance Queries**: *"who is the best performer?"*, *"top employee"* ➔ Returns completions & reliability ranking.
- **To-Do Queries**: *"how many tasks in to-do list?"*, *"open tasks"* ➔ Returns task breakdown and open task titles.
- **Overdue Queries**: *"show overdue tasks"* ➔ Identifies tasks past their due date.
- **Project Queries**: *"project status"* ➔ Summarizes workstream completion percentages.

---

## 🗄️ 4. Relational Database Schema (`taskflow.db`)

The application uses **SQLite3** with strict relational integrity constraints:

### 1. `users` Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `id` | `INTEGER PRIMARY KEY` | Auto-incremented User ID |
| `name` | `TEXT NOT NULL` | Full member name |
| `email` | `TEXT UNIQUE NOT NULL` | Login email address |
| `password` | `TEXT NOT NULL` | User password |
| `role` | `TEXT CHECK(...)` | `Owner`, `Manager`, or `Viewer` |
| `status` | `TEXT CHECK(...)` | `Active`, `Away`, or `Invited` |
| `experience_years` | `INTEGER` | Years of technical experience |
| `skills` | `TEXT` | Comma-separated technical skills |

### 2. `tasks` Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `id` | `INTEGER PRIMARY KEY` | Auto-incremented Task ID |
| `project_id` | `INTEGER` | Foreign key referencing `projects(id)` |
| `title` | `TEXT NOT NULL` | Task title |
| `description` | `TEXT` | Task description |
| `priority` | `TEXT` | `Urgent`, `High`, `Medium`, `Low` |
| `difficulty` | `TEXT` | `Low`, `Medium`, `High` |
| `status` | `TEXT` | `open`, `in_progress`, `completed` |
| `due_date` | `TEXT` | ISO date string (`YYYY-MM-DD`) |
| `assignee_name` | `TEXT` | Assigned teammate name |
| `ai_category` | `TEXT` | ML predicted category |
| `ai_predicted_hours`| `REAL` | ML predicted completion time |
| `duration_seconds` | `INTEGER` | Cumulative tracked work duration |
| `paused_at` | `TEXT` | ISO timestamp when timer was paused |

---

## ⚡ 5. REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| **POST** | `/api/auth/login` | Authenticate user & establish session |
| **GET** | `/api/auth/me` | Fetch active logged-in user profile |
| **GET** | `/api/tasks` | Fetch all tasks |
| **POST** | `/api/tasks` | Create new task |
| **POST** | `/api/tasks/<id>/start` | Start task execution timer |
| **POST** | `/api/tasks/<id>/pause` | Pause task execution timer & accumulate duration |
| **POST** | `/api/tasks/<id>/complete` | Finalize task & log total duration |
| **POST** | `/api/ai/analyze-task` | Run NLP classification & time prediction |
| **POST** | `/api/ai/recommend` | Chatbot query parser & teammate matcher |
| **GET** | `/api/ai/insights` | ML model evaluation metrics & workload stats |

---

## 🔑 6. Pre-Configured Demo Accounts

You can click any demo chip on the login page to sign in:

| Role | Email | Password | Permissions |
| :--- | :--- | :--- | :--- |
| **Owner** | `alex.morgan@taskflow.dev` | `Owner@2026!` | Full administrative access, member management, task assignment |
| **Manager** | `priya.kapoor@taskflow.dev` | `Manager@2026!` | Task creation, status toggle, project progress updates |
| **Viewer** | `sam.liu@taskflow.dev` | `Viewer@2026!` | Read-only view of dashboard, team, projects, and calendar |

---

## 🚀 7. How to Run & Retrain

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Launch TaskFlow
```bash
python main.py
```
> Or double-click **`launch.bat`** on Windows to launch the server and open the browser automatically at `http://127.0.0.1:5000`.

### (Optional) Retrain ML Models
If you want to regenerate training data and retrain the ML models:
```bash
python generate_training_data.py
python -m ai.category_classifier
python -m ai.time_predictor
```
