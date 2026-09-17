import os
import joblib
import pandas as pd

MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'models', 'time_model.pkl')
_model = None

def _load_model():
    global _model
    if _model is None and os.path.exists(MODEL_PATH):
        try:
            _model = joblib.load(MODEL_PATH)
        except Exception as e:
            print(f"[AI] Error loading time_model.pkl: {e}")
            _model = None
    return _model

def predict_completion_time(category: str, difficulty: str, priority: str, days_remaining: int, estimated_hours: float) -> dict:
    """
    Predicts estimated completion hours for a task using Random Forest Regressor.
    """
    model = _load_model()
    
    # Safe defaults
    days_remaining = max(1, int(days_remaining)) if days_remaining else 3
    estimated_hours = float(estimated_hours) if estimated_hours and float(estimated_hours) > 0 else 4.0
    category = category if category else 'Growth'
    difficulty = difficulty if difficulty in ['Low', 'Medium', 'High'] else 'Medium'
    priority = priority if priority in ['Low', 'Medium', 'High', 'Urgent'] else 'Medium'

    if model is None:
        # Heuristic fallback if model not trained yet
        mult = 0.85 if difficulty == 'Low' else (1.1 if difficulty == 'Medium' else 1.4)
        pred_hours = round(estimated_hours * mult, 1)
        return {
            'predicted_hours': pred_hours,
            'is_ml': False
        }

    input_df = pd.DataFrame([{
        'category': category,
        'difficulty': difficulty,
        'priority': priority,
        'days_remaining': days_remaining,
        'estimated_hours': estimated_hours
    }])

    try:
        pred = model.predict(input_df)[0]
        pred_hours = max(0.5, round(float(pred), 1))
        return {
            'predicted_hours': pred_hours,
            'is_ml': True
        }
    except Exception as e:
        print(f"[AI] Time prediction execution error: {e}")
        mult = 0.85 if difficulty == 'Low' else (1.1 if difficulty == 'Medium' else 1.4)
        return {
            'predicted_hours': round(estimated_hours * mult, 1),
            'is_ml': False
        }
