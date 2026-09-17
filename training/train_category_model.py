import os
import json
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
import joblib

DATA_PATH = os.path.join(os.path.dirname(__file__), 'tasks_training_data.csv')
MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'models', 'category_model.pkl')
METRICS_PATH = os.path.join(os.path.dirname(__file__), '..', 'models', 'metrics.json')

def train_category_model():
    print("--- Training NLP Task Categorization Model (TF-IDF + Logistic Regression) ---")
    df = pd.read_csv(DATA_PATH)

    df['text'] = df['task_title'].fillna('') + ' ' + df['description'].fillna('')
    X = df['text']
    y = df['category']

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    pipeline = Pipeline(steps=[
        ('tfidf', TfidfVectorizer(ngram_range=(1, 2), max_features=1000, stop_words='english')),
        ('classifier', LogisticRegression(C=1.5, max_iter=200, random_state=42))
    ])

    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    accuracy = float(accuracy_score(y_test, y_pred))

    prec, rec, f1, _ = precision_recall_fscore_support(y_test, y_pred, average='weighted', zero_division=0)

    print(f"NLP Category Model Evaluation Results:")
    print(f"  Accuracy:  {accuracy*100:.1f}%")
    print(f"  Precision: {prec:.3f}")
    print(f"  Recall:    {rec:.3f}")
    print(f"  F1 Score:  {f1:.3f}")

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)
    print(f"Saved model artifact to {MODEL_PATH}")

    metrics = {}
    if os.path.exists(METRICS_PATH):
        try:
            with open(METRICS_PATH, 'r') as f:
                metrics = json.load(f)
        except Exception:
            metrics = {}

    metrics['category_model'] = {
        'name': 'NLP Task Category Classifier',
        'algorithm': 'TF-IDF + Logistic Regression',
        'type': 'NLP Text Classifier',
        'accuracy': round(accuracy * 100, 1),
        'precision': round(float(prec), 3),
        'recall': round(float(rec), 3),
        'f1': round(float(f1), 3),
        'train_samples': len(X_train),
        'test_samples': len(X_test),
        'version': 'v1.2-tf',
        'last_trained_at': pd.Timestamp.now().strftime('%b %d, %Y %H:%M')
    }

    with open(METRICS_PATH, 'w') as f:
        json.dump(metrics, f, indent=2)

    return pipeline

if __name__ == '__main__':
    train_category_model()

