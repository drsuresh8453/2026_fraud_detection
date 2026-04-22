"""
Data Drift Detection — Fraud Detection MLOps
Author: Suresh D R | AI Product Developer & Technology Mentor

How it works:
  1. Loads reference data (training data saved as baseline)
  2. Loads current data (new live transactions)
  3. Runs KS Test on each feature
  4. If drift detected → triggers retraining automatically
"""
import pandas as pd
import numpy as np
import os
import sys
import json
import subprocess
from datetime import date
from scipy import stats

# ── Threshold Settings ────────────────────────────────────────────────
# p_value < 0.01  → feature has drifted (tighter threshold = fewer false alarms)
# dataset_drift   → if >40% features drifted → retrain needed
P_VALUE_THRESHOLD    = 0.01
DRIFT_RATIO_THRESHOLD = 0.4
# ─────────────────────────────────────────────────────────────────────

FEATURES = ['amount', 'hour', 'customer_age', 'num_prev_txns', 'avg_txn_amount']


def generate_reference_data():
    """Reference data — matches training distribution"""
    np.random.seed(42)
    n = 1000
    return pd.DataFrame({
        'amount':         np.random.lognormal(6.5, 0.8, n).round(2),
        'hour':           np.random.choice(range(8, 22), n),
        'day_of_week':    np.random.randint(0, 7, n),
        'customer_age':   np.random.randint(25, 60, n),
        'num_prev_txns':  np.random.randint(20, 200, n),
        'avg_txn_amount': np.random.lognormal(6.2, 0.6, n).round(2),
    })


def generate_normal_data():
    """Normal current data — similar to training, no drift expected"""
    np.random.seed(10)
    n = 500
    return pd.DataFrame({
        'amount':         np.random.lognormal(6.6, 0.85, n).round(2),
        'hour':           np.random.choice(range(8, 22), n),
        'day_of_week':    np.random.randint(0, 7, n),
        'customer_age':   np.random.randint(25, 61, n),
        'num_prev_txns':  np.random.randint(20, 205, n),
        'avg_txn_amount': np.random.lognormal(6.25, 0.62, n).round(2),
    })


def generate_drifted_data():
    """Drifted data — fraud patterns changed completely"""
    np.random.seed(99)
    n = 500
    return pd.DataFrame({
        'amount':         np.random.lognormal(10.5, 1.2, n).round(2),
        'hour':           np.random.choice([0, 1, 2, 3, 22, 23], n),
        'day_of_week':    np.random.randint(0, 7, n),
        'customer_age':   np.random.randint(18, 28, n),
        'num_prev_txns':  np.random.randint(0, 5, n),
        'avg_txn_amount': np.random.lognormal(9.0, 1.0, n).round(2),
    })


def run_drift_check(reference_data, current_data, label='check'):
    """
    Run KS Test on each feature.
    Returns drift result dict.
    """
    drifted_features = []
    results = {}

    print("\n" + "=" * 55)
    print("  DRIFT DETECTION REPORT")
    print("=" * 55)
    print(f"  Reference data : {len(reference_data)} rows")
    print(f"  Current data   : {len(current_data)} rows")
    print(f"  P-value cutoff : {P_VALUE_THRESHOLD}")
    print("=" * 55)

    for feature in FEATURES:
        ref_vals  = reference_data[feature].dropna().values
        curr_vals = current_data[feature].dropna().values

        ks_stat, p_value = stats.ks_2samp(ref_vals, curr_vals)

        ref_mean  = round(float(np.mean(ref_vals)), 2)
        curr_mean = round(float(np.mean(curr_vals)), 2)
        pct_change = round(abs(curr_mean - ref_mean) / (ref_mean + 1e-9) * 100, 1)

        drifted = p_value < P_VALUE_THRESHOLD

        results[feature] = {
            'ks_statistic' : round(ks_stat, 4),
            'p_value'      : round(p_value, 6),
            'drift'        : drifted,
            'ref_mean'     : ref_mean,
            'curr_mean'    : curr_mean,
            'pct_change'   : pct_change
        }

        icon   = "X" if drifted else "+"
        status = "DRIFT DETECTED" if drifted else "OK"
        print(f"\n  [{icon}] {feature}")
        print(f"      Training mean  : {ref_mean}")
        print(f"      Current mean   : {curr_mean}  ({pct_change}% change)")
        print(f"      KS Statistic   : {ks_stat:.4f}")
        print(f"      P-value        : {p_value:.6f}")
        print(f"      Status         : {status}")

        if drifted:
            drifted_features.append(feature)

    ratio         = len(drifted_features) / len(FEATURES)
    dataset_drift = ratio > DRIFT_RATIO_THRESHOLD

    print("\n" + "=" * 55)
    print(f"  Drifted features : {len(drifted_features)}/{len(FEATURES)}")
    print(f"  Drifted list     : {drifted_features}")

    if dataset_drift:
        print(f"  Dataset drift    : YES — RETRAIN NEEDED ❌")
    else:
        print(f"  Dataset drift    : NO — Model still good ✅")
    print("=" * 55)

    return {
        'dataset_drift'    : dataset_drift,
        'drifted_features' : drifted_features,
        'feature_results'  : results
    }


def retrain_model():
    """
    Triggered automatically when drift is detected.
    Retrains model with latest data.
    In production — this would call SageMaker Pipeline.
    For demo — retrains locally.
    """
    print("\n" + "=" * 55)
    print("  AUTO RETRAINING TRIGGERED")
    print("=" * 55)
    print("  Drift detected — starting retraining...")

    src_path = os.path.join(os.path.dirname(__file__), '../src/train.py')
    src_path = os.path.abspath(src_path)

    if os.path.exists(src_path):
        print(f"  Running: {src_path}")
        result = subprocess.run(
            [sys.executable, src_path],
            capture_output=True, text=True
        )
        if result.returncode == 0:
            print("  Model retrained successfully ✅")
            print(result.stdout)
        else:
            print("  Retraining failed ❌")
            print(result.stderr)
    else:
        print(f"  train.py not found at: {src_path}")
        print("  In production — SageMaker Pipeline would trigger here")

    print("\n  Next steps in production:")
    print("  1. Evaluate new model vs old model")
    print("  2. If better → register in Model Registry")
    print("  3. GitHub Actions → docker build → ECR → EKS deploy")
    print("=" * 55)


def trigger_sagemaker_pipeline():
    """
    In production — call this to trigger SageMaker Pipeline.
    Requires SageMaker Pipeline to be set up first.
    """
    try:
        import boto3
        sm = boto3.client('sagemaker', region_name='ap-south-1')
        response = sm.start_pipeline_execution(
            PipelineName='fraud-detection-pipeline'
        )
        print(f"  SageMaker Pipeline triggered ✅")
        print(f"  Execution ARN: {response['PipelineExecutionArn']}")
    except Exception as e:
        print(f"  SageMaker trigger skipped (pipeline not set up): {e}")
        print("  Falling back to local retraining...")
        retrain_model()


if __name__ == "__main__":

    print("Generating demo datasets...")

    reference = generate_reference_data()
    normal    = generate_normal_data()
    drifted   = generate_drifted_data()

    # Save datasets
    ref_dir   = os.path.join(os.path.dirname(__file__), '../data/reference')
    drift_dir = os.path.join(os.path.dirname(__file__), '../data/demo_drift')
    os.makedirs(ref_dir,   exist_ok=True)
    os.makedirs(drift_dir, exist_ok=True)

    reference.to_csv(os.path.join(ref_dir,   'training_reference.csv'), index=False)
    normal.to_csv(os.path.join(drift_dir,    'normal_current.csv'),     index=False)
    drifted.to_csv(os.path.join(drift_dir,   'drifted_current.csv'),    index=False)

    # ── SCENARIO 1: Normal data — no drift expected ──
    print("\n\n======== SCENARIO 1: Normal Data (No Drift Expected) ========")
    result1 = run_drift_check(reference, normal, 'normal')

    if result1['dataset_drift']:
        print("\n  WARNING: Unexpected drift in normal data")
        print("  This should NOT happen — check threshold settings")
    else:
        print("\n  Model is healthy — no action needed ✅")

    # ── SCENARIO 2: Drifted data — drift expected ──
    print("\n\n======== SCENARIO 2: Drifted Data (Drift Expected) ========")
    result2 = run_drift_check(reference, drifted, 'drifted')

    if result2['dataset_drift']:
        print("\n  Fraud patterns have changed significantly!")
        print("  Model trained on old patterns will miss new fraud.")
        print("  Triggering automatic retraining...")
        retrain_model()
    else:
        print("\n  No drift detected ✅")

    # ── SUMMARY ──
    print("\n\n======== FINAL SUMMARY ========")
    print(f"  Scenario 1 (Normal)  → Drift: {result1['dataset_drift']} ✅ (expected: False)")
    print(f"  Scenario 2 (Drifted) → Drift: {result2['dataset_drift']} ❌ (expected: True)")
    print("\n  In production:")
    print("  When drift = True → SageMaker Pipeline triggers → retrain → deploy")
    print("=" * 55)
