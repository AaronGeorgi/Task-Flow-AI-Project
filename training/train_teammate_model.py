import os
import json
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
import joblib

DATA_PATH = os.path.join(os.path.dirname(__file__), 'employee_task_history.csv')
MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'models', 'teammate_model.pkl')
METRICS_PATH = os.path.join(os.path.dirname(__file__), '..', 'models', 'metrics.json')

def train_teammate_model():
    print("--- Training Recommended Teammate Prediction Model (Random Forest Regressor) ---")
    df = pd.read_csv(DATA_PATH)

    cat_cols = ['category', 'difficulty']
    num_cols = [
        'skill_match_ratio', 'category_match', 'experience_years', 
        'similar_tasks_count', 'historical_success_rate', 
        'workload_active_tasks', 'availability_pct'
    ]

    # Split by unique task_id to prevent data leakage and allow recommendation accuracy evaluation
    unique_tasks = df['task_id'].unique()
    train_task_ids, test_task_ids = train_test_split(unique_tasks, test_size=0.2, random_state=42)

    train_df = df[df['task_id'].isin(train_task_ids)]
    test_df = df[df['task_id'].isin(test_task_ids)].copy()

    X_train = train_df[cat_cols + num_cols]
    y_train = train_df['suitability_score']
    X_test = test_df[cat_cols + num_cols]
    y_test = test_df['suitability_score']

    preprocessor = ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cat_cols),
            ('num', StandardScaler(), num_cols)
        ]
    )

    pipeline = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('regressor', RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42))
    ])

    pipeline.fit(X_train, y_train)

    test_df['predicted_score'] = pipeline.predict(X_test)
    y_pred = test_df['predicted_score'].values

    mae = float(mean_absolute_error(y_test, y_pred))
    r2 = float(r2_score(y_test, y_pred))

    # Calculate Top-1 and Top-3 Recommendation Accuracy per task
    top1_hits = 0
    top3_hits = 0
    total_test_tasks = len(test_task_ids)

    for tid in test_task_ids:
        group = test_df[test_df['task_id'] == tid]
        actual_top = group.sort_values(by='suitability_score', ascending=False).iloc[0]['employee_name']
        pred_sorted = group.sort_values(by='predicted_score', ascending=False)
        pred_top1 = pred_sorted.iloc[0]['employee_name']
        pred_top3 = list(pred_sorted.iloc[:3]['employee_name'])

        if pred_top1 == actual_top:
            top1_hits += 1
        if actual_top in pred_top3:
            top3_hits += 1

    top1_acc = round((top1_hits / total_test_tasks) * 100.0, 1)
    top3_acc = round((top3_hits / total_test_tasks) * 100.0, 1)

    print(f"Teammate Recommendation Model Evaluation Results:")
    print(f"  Top-1 Recommendation Accuracy: {top1_acc}%")
    print(f"  Top-3 Recommendation Accuracy: {top3_acc}%")
    print(f"  MAE: {mae:.2f} score points")
    print(f"  R² Score: {r2:.3f}")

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

    # Purge deadline risk model from metrics if present
    if 'risk_model' in metrics:
        del metrics['risk_model']

    metrics['teammate_model'] = {
        'name': 'Teammate Recommendation Model',
        'algorithm': 'Random Forest Regressor',
        'type': 'Supervised Learning',
        'top1_accuracy': top1_acc,
        'top3_accuracy': top3_acc,
        'mae': round(mae, 2),
        'r2': round(r2, 3),
        'train_samples': len(X_train),
        'test_samples': len(X_test),
        'num_employees_evaluated': 10,
        'version': 'v1.2-rf',
        'last_trained_at': pd.Timestamp.now().strftime('%b %d, %Y %H:%M')
    }

    with open(METRICS_PATH, 'w') as f:
        json.dump(metrics, f, indent=2)

    return pipeline

if __name__ == '__main__':
    train_teammate_model()

