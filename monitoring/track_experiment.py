"""
MLflow Experiment Tracking — Fraud Detection
Author: Suresh D R | AI Product Developer & Technology Mentor

Runs 3 experiments with different settings.
Picks best model automatically.
Saves best model to local models/ folder.
"""
import mlflow
import mlflow.sklearn
import pandas as pd
import numpy as np
import os
import sys
import joblib

# Fix path so preprocess.py can be found
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../src'))

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from preprocess import preprocess


def get_data_path():
    """Find transactions.csv regardless of where script is run from"""
    candidates = [
        os.path.join(os.path.dirname(__file__), '../data/transactions.csv'),
        'data/transactions.csv',
        '../data/transactions.csv',
    ]
    for path in candidates:
        if os.path.exists(path):
            return os.path.abspath(path)
    raise FileNotFoundError(
        "transactions.csv not found. Run: cd src && python generate_data.py"
    )


def train_and_track(n_estimators=100, max_depth=5,
                    experiment_name='fraud-detection'):
    """Train one model run and log to MLflow"""

    mlflow.set_experiment(experiment_name)

    run_name = f"n{n_estimators}-depth{max_depth}"

    with mlflow.start_run(run_name=run_name):

        data_path = get_data_path()

        # Log parameters
        mlflow.log_param("n_estimators", n_estimators)
        mlflow.log_param("max_depth",    max_depth)
        mlflow.log_param("data_path",    data_path)

        # Load and prepare data
        X, y = preprocess(data_path)
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        mlflow.log_param("train_size", len(X_train))
        mlflow.log_param("test_size",  len(X_test))

        # Train
        print(f"\n  Training: n_estimators={n_estimators}, max_depth={max_depth}")
        model = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=42,
            n_jobs=-1
        )
        model.fit(X_train, y_train)

        # Evaluate
        y_pred = model.predict(X_test)
        y_prob = model.predict_proba(X_test)[:, 1]

        accuracy = accuracy_score(y_test, y_pred)
        f1       = f1_score(y_test, y_pred, zero_division=0)
        roc_auc  = roc_auc_score(y_test, y_prob)

        # Log metrics
        mlflow.log_metric("accuracy",  accuracy)
        mlflow.log_metric("f1_score",  f1)
        mlflow.log_metric("roc_auc",   roc_auc)

        # Save model to MLflow
        mlflow.sklearn.log_model(model, "fraud_model")

        run_id = mlflow.active_run().info.run_id

        print(f"  Run Name : {run_name}")
        print(f"  Run ID   : {run_id}")
        print(f"  Accuracy : {accuracy:.4f}")
        print(f"  F1 Score : {f1:.4f}")
        print(f"  ROC-AUC  : {roc_auc:.4f}")

        return run_id, roc_auc, model


def pick_best_and_save(experiment_name='fraud-detection'):
    """Find best run by ROC-AUC and save model to models/ folder"""

    runs = mlflow.search_runs(
        experiment_names=[experiment_name],
        order_by=["metrics.roc_auc DESC"]
    )

    if runs.empty:
        print("No runs found.")
        return None

    print("\n\n======== ALL EXPERIMENT RUNS ========")
    cols = ['tags.mlflow.runName', 'params.n_estimators',
            'params.max_depth', 'metrics.accuracy', 'metrics.roc_auc']
    available = [c for c in cols if c in runs.columns]
    print(runs[available].to_string(index=False))

    best = runs.iloc[0]
    best_run_id  = best['run_id']
    best_auc     = best['metrics.roc_auc']
    best_n       = best['params.n_estimators']
    best_depth   = best['params.max_depth']

    print("\n\n======== BEST MODEL ========")
    print(f"  Run ID       : {best_run_id}")
    print(f"  n_estimators : {best_n}")
    print(f"  max_depth    : {best_depth}")
    print(f"  ROC-AUC      : {best_auc:.4f}")
    print("============================")

    # Load best model from MLflow
    best_model = mlflow.sklearn.load_model(
        f"runs:/{best_run_id}/fraud_model"
    )

    # Save to models/ folder
    models_dir = os.path.join(os.path.dirname(__file__), '../models')
    os.makedirs(models_dir, exist_ok=True)
    save_path = os.path.join(models_dir, 'fraud_model.pkl')
    joblib.dump(best_model, save_path)
    print(f"\n  Best model saved to: {save_path} ✅")
    print("  This model will be used when Docker image is rebuilt.")

    return best_model


if __name__ == "__main__":

    print("=" * 55)
    print("  MLFLOW EXPERIMENT TRACKING")
    print("  Running 3 experiments with different settings")
    print("=" * 55)

    run1, auc1, _ = train_and_track(n_estimators=100, max_depth=5)
    run2, auc2, _ = train_and_track(n_estimators=200, max_depth=10)
    run3, auc3, _ = train_and_track(n_estimators=300, max_depth=15)

    print("\n\n======== EXPERIMENT SUMMARY ========")
    print(f"  Run 1: n=100, depth=5  → AUC: {auc1:.4f}")
    print(f"  Run 2: n=200, depth=10 → AUC: {auc2:.4f}")
    print(f"  Run 3: n=300, depth=15 → AUC: {auc3:.4f}")
    print("=====================================")

    # Pick best and save
    pick_best_and_save()

    print("\n  To view MLflow dashboard:")
    print("  mlflow ui")
    print("  Open: http://localhost:5000")
    print("\n  To deploy best model:")
    print("  docker build -t fraud-detection:v2.0 .")
    print("  docker push <ECR_URL>/fraud-detection:latest")
    print("  kubectl set image deployment/fraud-detection fraud-app=<ECR_URL>/fraud-detection:latest")
