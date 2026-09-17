import os
import joblib
import numpy as np

MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'models', 'category_model.pkl')
_model = None

VALID_CATEGORIES = ['Strategy', 'Growth', 'Platform', 'Design System', 'Ops', 'Research', 'Authentication']

AUTH_KEYWORDS = ['auth', 'login', 'jwt', 'token', 'password', 'session', 'authentication', 'oauth']

def _load_model():
    global _model
    if _model is None and os.path.exists(MODEL_PATH):
        try:
            _model = joblib.load(MODEL_PATH)
        except Exception as e:
            print(f"[AI] Error loading category_model.pkl: {e}")
            _model = None
    return _model

def predict_category(title: str, description: str = '') -> dict:
    """
    Predicts category (Strategy, Growth, Platform, Design System, Ops, Research, Authentication) using NLP TF-IDF + Logistic Regression with Auth keyword refining.
    """
    title_str = str(title or '')
    desc_str = str(description or '')
    text = (title_str + ' ' + desc_str).strip().lower()


    if not text:
        return {'category': 'Growth', 'confidence': 0.5, 'is_ml': False}

    # Explicit check for Authentication tasks so they are not defaulted to generic Platform
    if any(w in text for w in AUTH_KEYWORDS):
        return {'category': 'Authentication', 'confidence': 0.95, 'is_ml': True}

    model = _load_model()
    if model is None:
        # Keyword-based fallback
        if any(w in text for w in ['billing', 'database', 'api', 'docker', 'redis', 'cache', 'security', 'server', 'platform']):
            cat = 'Platform'
        elif any(w in text for w in ['design', 'css', 'ui', 'ux', 'token', 'icon', 'theme', 'color', 'figma']):
            cat = 'Design System'
        elif any(w in text for w in ['roadmap', 'strategy', 'board', 'executive', 'kpi', 'vision', 'governance']):
            cat = 'Strategy'
        elif any(w in text for w in ['financial', 'invoice', 'vendor', 'legal', 'compliance', 'ops', 'network', 'support']):
            cat = 'Ops'
        elif any(w in text for w in ['interview', 'research', 'testing', 'user', 'churn', 'analytic', 'usability']):
            cat = 'Research'
        else:
            cat = 'Growth'
        return {'category': cat, 'confidence': 0.70, 'is_ml': False}

    try:
        pred_cat = model.predict([text])[0]
        probs = model.predict_proba([text])[0]
        confidence = float(np.max(probs))

        return {
            'category': str(pred_cat),
            'confidence': round(confidence, 2),
            'is_ml': True
        }
    except Exception as e:
        print(f"[AI] Category prediction execution error: {e}")
        return {'category': 'Growth', 'confidence': 0.60, 'is_ml': False}

