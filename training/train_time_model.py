import os
import json
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib

DATA_PATH = os.path.join(os.path.dirname(__file__), 'tasks_training_data.csv')
MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'models', 'time_model.pkl')
METRICS_PATH = os.path.join(os.path.dirname(__file__), '..', 'models', 'metrics.json')

def train_time_model():
    print("--- Training Completion-Time Prediction Model (Random Forest Regressor) ---")
    df = pd.read_csv(DATA_PATH)

    X = df[['category', 'difficulty', 'priority', 'days_remaining', 'estimated_hours']]
    y = df['actual_hours']

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    cat_cols = ['category', 'difficulty', 'priority']
    num_cols = ['days_remaining', 'estimated_hours']

    preprocessor = ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cat_cols),
            ('num', StandardScaler(), num_cols)
        ]
    )

    pipeline = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('regressor', RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42))
    ])

    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)

    mae = float(mean_absolute_error(y_test, y_pred))
    mse = float(mean_squared_error(y_test, y_pred))
    rmse = float(np.sqrt(mse))
    r2 = float(r2_score(y_test, y_pred))

    print(f"Time Model Evaluation Results:")
    print(f"  MAE: {mae:.2f} hours")
    print(f"  RMSE: {rmse:.2f} hours")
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

    metrics['time_model'] = {
        'name': 'Completion Time Predictor',
        'algorithm': 'Random Forest Regressor',
        'type': 'Supervised Regression',
        'mae': round(mae, 2),
        'rmse': round(rmse, 2),
        'r2': round(r2, 3),
        'train_samples': len(X_train),
        'test_samples': len(X_test),
        'version': 'v1.2-rf',
        'last_trained_at': pd.Timestamp.now().strftime('%b %d, %Y %H:%M')
    }

    with open(METRICS_PATH, 'w') as f:
        json.dump(metrics, f, indent=2)

    return pipeline

if __name__ == '__main__':
    train_time_model()

