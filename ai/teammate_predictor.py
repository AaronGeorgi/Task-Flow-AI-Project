import os
import joblib
import pandas as pd
import numpy as np

MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'models', 'teammate_model.pkl')
_model = None

def _load_model():
    global _model
    if _model is None and os.path.exists(MODEL_PATH):
        try:
            _model = joblib.load(MODEL_PATH)
        except Exception as e:
            print(f"[AI] Error loading teammate_model.pkl: {e}")
            _model = None
    return _model

def predict_teammate_score(employee_data: dict, task_data: dict) -> float:
    """
    Predicts a suitability score (20-99%) for a single candidate employee on a task
    using the Random Forest Teammate Model.
    """
    model = _load_model()

    category = task_data.get('category', 'Platform')
    difficulty = task_data.get('difficulty', 'Medium')
    
    # Calculate features
    req_skills = task_data.get('required_skills', [])
    emp_skills = [s.strip().lower() for s in employee_data.get('skills', '').split(',') if s.strip()]
    
    matched_count = sum(1 for s in emp_skills if any(r.lower() in s or s in r.lower() for r in req_skills))
    skill_match_ratio = min(1.0, matched_count / max(1, len(emp_skills)))
    
    cat_match = 1 if (employee_data.get('category_expertise') == category or 
                      (employee_data.get('category_expertise') == 'Development' and category == 'Platform')) else 0
    exp_years = float(employee_data.get('experience_years', 5))
    sim_tasks = 12 if cat_match else 3
    hist_success_rate = 0.90
    workload = float(employee_data.get('current_workload', 1))
    avail = float(employee_data.get('availability', 85))

    if model is None:
        # Fallback scoring formula
        score = 50 + (cat_match * 20) + (skill_match_ratio * 15) + (exp_years * 1.5) + (sim_tasks * 0.5) - (workload * 4) + (avail * 0.05)
        return min(98.0, max(25.0, round(score, 1)))

    try:
        input_df = pd.DataFrame([{
            'category': category,
            'difficulty': difficulty,
            'skill_match_ratio': skill_match_ratio,
            'category_match': cat_match,
            'experience_years': exp_years,
            'similar_tasks_count': sim_tasks,
            'historical_success_rate': hist_success_rate,
            'workload_active_tasks': workload,
            'availability_pct': avail
        }])
        
        predicted_score = float(model.predict(input_df)[0])
        return min(98.0, max(25.0, round(predicted_score, 1)))
    except Exception as e:
        print(f"[AI] Teammate prediction error: {e}")
        score = 50 + (cat_match * 20) + (skill_match_ratio * 15) + (exp_years * 1.5) - (workload * 4)
        return min(98.0, max(25.0, round(score, 1)))
