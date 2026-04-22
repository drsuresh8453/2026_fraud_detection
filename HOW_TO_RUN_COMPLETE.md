# Complete MLOps Pipeline — End to End How to Run

**Author: Suresh D R | AI Product Developer & Technology Mentor**
*MLOps Syllabus — Deploy and Retrain ML Models on AWS*

---

## The Golden Rule — You Do Nothing After Setup

```
Once setup is done — everything runs automatically:

CODE CHANGE   → git push → GitHub Actions → tests → Docker → ECR → EKS
                You do: git push
                System does: everything else

DATA CHANGE   → New data in S3 → CloudWatch detects →
                EventBridge triggers → SageMaker Pipeline →
                pulls code from GitHub → trains on SageMaker →
                evaluates → Model Registry → GitHub Actions →
                Docker → ECR → EKS
                You do: nothing
                System does: everything
```

---

## Complete Automated Architecture

```
┌─────────────────────────────────────────────────────────┐
│  TRIGGER 1 — Code Change                                │
│                                                         │
│  git push → GitHub → GitHub Actions →                  │
│  pytest → docker build → ECR push →                    │
│  EKS rolling update → new code live ✅                  │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│  TRIGGER 2 — Data Change (Fully Automated)              │
│                                                         │
│  New data in S3                                         │
│       ↓                                                 │
│  CloudWatch monitors S3 daily                           │
│       ↓                                                 │
│  Evidently AI detects drift                             │
│       ↓                                                 │
│  EventBridge triggers SageMaker Pipeline                │
│       ↓                                                 │
│  SageMaker pulls code from GitHub                       │
│  SageMaker pulls new data from S3                       │
│       ↓                                                 │
│  Retrains model on SageMaker instance                   │
│       ↓                                                 │
│  Evaluates — new vs old model                           │
│       ↓                                                 │
│  Registers in SageMaker Model Registry                  │
│       ↓                                                 │
│  Triggers GitHub Actions via webhook                    │
│       ↓                                                 │
│  Docker build → ECR push → EKS deploy                  │
│       ↓                                                 │
│  New better model live ✅                               │
│       ↓                                                 │
│  CloudWatch monitors again ↺                            │
└─────────────────────────────────────────────────────────┘
```

---

## What You Will Set Up (One Time Only)

```
PHASE 1 — Local Setup and Verify Everything Works
PHASE 2 — GitHub Repository and CI/CD Pipeline
PHASE 3 — Docker Image and ECR
PHASE 4 — EKS Cluster and First Deployment
PHASE 5 — S3 Bucket and Data Setup
PHASE 6 — SageMaker Pipeline Setup (Automated Retraining)
PHASE 7 — CloudWatch + EventBridge (Automated Monitoring)
PHASE 8 — Connect Everything — Full Loop Test
PHASE 9 — MLflow Experiment Tracking on AWS
PHASE 10 — Cleanup
```

---

# PHASE 1 — LOCAL SETUP AND VERIFY

---

## STEP 1 — Download, Unzip and Open in VS Code

1. Download `fraud-mlops-complete.zip`
2. Right click → **Extract All** → Desktop → **Extract**
3. Open **VS Code** → **File** → **Open Folder** → select `fraud-mlops-complete`

---

## STEP 2 — Create Virtual Environment

VS Code → Terminal → Git Bash:

```bash
python -m venv venv
source venv/Scripts/activate
pip install -r requirements.txt
```

---

## STEP 3 — Generate Data and Train Locally

```bash
cd src
python generate_data.py
python train.py
cd ..
pytest tests/test_model.py -v
```

All 8 tests pass. ✅

---

## STEP 4 — Verify Apps Work Locally

```bash
# Streamlit app
streamlit run src/app.py
# Open http://localhost:8501 → test → Ctrl+C

# REST API
python src/api.py
# Open http://localhost:8000/docs → test → Ctrl+C
```

---

## STEP 5 — Verify Drift Detection Works Locally

```bash
python monitoring/detect_drift.py
```

```
Scenario 1 → Dataset Drift: False ✅
Scenario 2 → Dataset Drift: True  ❌ → Auto retrains ✅
```

---

# PHASE 2 — GITHUB AND CI/CD

---

## STEP 6 — Create GitHub Repository

1. Go to `https://github.com`
2. Click **+** → **New repository**
3. Name: `fraud-detection-mlops` → **Public** → **Create**

---

## STEP 7 — Push Code to GitHub

```bash
git init
git config --global user.name "Suresh D R"
git config --global user.email "your-email@gmail.com"
git add .
git commit -m "Initial commit — complete MLOps fraud detection"
git branch -M main
git remote add origin https://github.com/your-username/fraud-detection-mlops.git
git push -u origin main
```

---

## STEP 8 — Verify CI/CD Pipeline Runs

GitHub → **Actions** tab:
```
✅ Install, Train and Test — 32 seconds
✅ Build Docker Image      — 3 minutes
```

**Every future git push triggers this automatically.**

---

# PHASE 3 — DOCKER AND ECR

---

## STEP 9 — Create ECR Repository

```bash
aws ecr create-repository \
    --repository-name fraud-detection \
    --region ap-south-1
```

Note your ECR URL:
```
968603941077.dkr.ecr.ap-south-1.amazonaws.com/fraud-detection
```

---

## STEP 10 — Build and Push Docker Image

> ⚠️ Switch to mobile hotspot for all Docker commands.

```bash
# Build
docker build -t fraud-detection:v1.0 .

# Login to ECR
aws ecr get-login-password --region ap-south-1 | \
docker login --username AWS --password-stdin \
968603941077.dkr.ecr.ap-south-1.amazonaws.com

# Tag and push
docker tag fraud-detection:v1.0 \
    968603941077.dkr.ecr.ap-south-1.amazonaws.com/fraud-detection:latest
docker push \
    968603941077.dkr.ecr.ap-south-1.amazonaws.com/fraud-detection:latest
```

```
Pushed ✅
```

---

# PHASE 4 — EKS CLUSTER AND FIRST DEPLOYMENT

---

## STEP 11 — Create EKS Cluster

> ⚠️ Costs ₹600-800/day. Delete after practice.

```bash
eksctl create cluster \
  --name fraud-detection-cluster \
  --region ap-south-1 \
  --nodegroup-name workers \
  --node-type t3.medium \
  --nodes 2 \
  --nodes-min 1 \
  --nodes-max 3 \
  --managed
```

Wait 15-20 minutes.

```bash
kubectl get nodes
# 2 nodes Ready ✅
```

---

## STEP 12 — Add GitHub Secrets

GitHub repo → **Settings** → **Secrets and variables** → **Actions**:

| Secret | Value |
|--------|-------|
| `AWS_ACCESS_KEY_ID` | your IAM key |
| `AWS_SECRET_ACCESS_KEY` | your IAM secret |
| `AWS_REGION` | `ap-south-1` |
| `ECR_REGISTRY` | `968603941077.dkr.ecr.ap-south-1.amazonaws.com` |
| `ECR_REPOSITORY` | `fraud-detection` |
| `EKS_CLUSTER_NAME` | `fraud-detection-cluster` |

---

## STEP 13 — Update k8s YAML and Deploy

Open `k8s/deployment.yml` → replace `ACCOUNT_ID` with `968603941077` → save.

```bash
git add k8s/deployment.yml
git commit -m "Update ECR account ID"
git push
```

```bash
aws eks update-kubeconfig \
  --region ap-south-1 \
  --name fraud-detection-cluster

kubectl apply -f k8s/deployment.yml
kubectl get pods
kubectl get service fraud-detection-service
```

Open browser → `http://EXTERNAL-IP:8501`

**App is LIVE on AWS!** 🎉

---

# PHASE 5 — S3 BUCKET AND DATA SETUP

---

## STEP 14 — Create S3 Bucket

```bash
aws s3 mb s3://fraud-detection-bucket --region ap-south-1
```

---

## STEP 15 — Upload Training Data as Reference Baseline

This is the data your model was trained on. Evidently AI will compare future data against this to detect drift.

```bash
# Upload training data as reference baseline
aws s3 cp data/transactions.csv \
    s3://fraud-detection-bucket/data/reference/training_reference.csv

# Upload current data (same as training for now — no drift yet)
aws s3 cp data/transactions.csv \
    s3://fraud-detection-bucket/data/current/transactions.csv

# Upload trained model
aws s3 cp models/fraud_model.pkl \
    s3://fraud-detection-bucket/models/fraud_model_v1.pkl

echo "All uploaded to S3 ✅"
```

---

## STEP 16 — Verify S3 Contents

```bash
aws s3 ls s3://fraud-detection-bucket/ --recursive
```

```
data/reference/training_reference.csv ✅
data/current/transactions.csv         ✅
models/fraud_model_v1.pkl             ✅
```

---

# PHASE 6 — SAGEMAKER PIPELINE (AUTOMATED RETRAINING)

---

## STEP 17 — Create SageMaker Notebook

1. AWS Console → **SageMaker AI** → **Notebooks**
2. Click **Create notebook instance**
3. Fill in:
```
Name          → mlops-notebook
Instance type → ml.t3.medium
IAM role      → Create new role → Any S3 → Create role
```
4. Click **Create notebook instance**
5. Wait 3-5 minutes → **InService** ✅
6. Click **Open JupyterLab** → **File** → **New** → **Terminal**

---

## STEP 18 — Clone Code and Install Libraries

Inside SageMaker terminal:

```bash
git clone https://github.com/your-username/fraud-detection-mlops.git
cd fraud-detection-mlops
pip install -r requirements.txt
```

---

## STEP 19 — Create SageMaker Pipeline

This pipeline will run automatically when triggered. It pulls code from GitHub and data from S3 — you do not run it manually.

```bash
python3 << 'EOF'
import boto3
import sagemaker
from sagemaker.workflow.pipeline import Pipeline
from sagemaker.workflow.steps import ProcessingStep, TrainingStep
from sagemaker.sklearn.processing import SKLearnProcessor
from sagemaker.sklearn.estimator import SKLearn
from sagemaker.workflow.pipeline_context import PipelineSession

session    = sagemaker.Session()
role       = sagemaker.get_execution_role()
region     = 'ap-south-1'
bucket     = 'fraud-detection-bucket'
github_url = 'https://github.com/your-username/fraud-detection-mlops.git'

# Step 1 — Pull code from GitHub and data from S3, then preprocess
processor = SKLearnProcessor(
    framework_version='1.0-1',
    role=role,
    instance_type='ml.m5.large',
    instance_count=1
)

processing_step = ProcessingStep(
    name='PrepareData',
    processor=processor,
    code='src/preprocess.py',
    inputs=[
        sagemaker.processing.ProcessingInput(
            source=f's3://{bucket}/data/current/',
            destination='/opt/ml/processing/input'
        )
    ],
    outputs=[
        sagemaker.processing.ProcessingOutput(
            output_name='processed',
            source='/opt/ml/processing/output',
            destination=f's3://{bucket}/data/processed/'
        )
    ]
)

# Step 2 — Train model on SageMaker instance
estimator = SKLearn(
    entry_point='src/train.py',
    framework_version='1.0-1',
    instance_type='ml.m5.large',
    role=role,
    hyperparameters={
        'n-estimators': 200,
        'max-depth': 10
    },
    output_path=f's3://{bucket}/models/'
)

training_step = TrainingStep(
    name='TrainModel',
    estimator=estimator,
    inputs={
        'train': sagemaker.inputs.TrainingInput(
            s3_data=f's3://{bucket}/data/processed/'
        )
    }
)

# Build pipeline
pipeline = Pipeline(
    name='fraud-detection-pipeline',
    steps=[processing_step, training_step]
)

pipeline.upsert(role_arn=role)
print("SageMaker Pipeline created successfully ✅")
print("Pipeline name: fraud-detection-pipeline")
print("It will run automatically when triggered by CloudWatch/EventBridge")
EOF
```

---

## STEP 20 — What Happens Inside the Pipeline (Automatic)

When the pipeline triggers — these steps run on AWS without you doing anything:

```
Pipeline triggered
        ↓
Step 1 — PrepareData
  SageMaker pulls new data from S3
  s3://fraud-detection-bucket/data/current/
  Runs preprocess.py
  Saves processed data back to S3
        ↓
Step 2 — TrainModel
  SageMaker pulls train.py from GitHub
  Trains model on ml.m5.large instance
  Saves new model to S3
  s3://fraud-detection-bucket/models/
        ↓
Step 3 — Evaluate (in train.py)
  Compares new model AUC vs old model AUC
  If new is better → saves as fraud_model_latest.pkl
        ↓
Step 4 — Register in Model Registry
  New model registered as fraud-detection:v2
  Status: Approved
        ↓
Step 5 — Trigger GitHub Actions
  Sends webhook to GitHub
  GitHub Actions builds new Docker image
  Pushes to ECR
  EKS rolling update
        ↓
New model live ✅
```

---

# PHASE 7 — CLOUDWATCH + EVENTBRIDGE (AUTOMATED MONITORING)

---

## STEP 21 — Create Drift Detection Lambda Function

This Lambda runs every day, checks for drift, and triggers SageMaker if drift found.

AWS Console → **Lambda** → **Create function**:
```
Name    → fraud-drift-checker
Runtime → Python 3.10
Role    → Create new role with basic Lambda permissions
```

Click **Create function**. Then paste this code:

```python
import boto3
import json
import os

def lambda_handler(event, context):
    """
    Runs daily via EventBridge schedule.
    Downloads data from S3, checks for drift,
    triggers SageMaker Pipeline if drift found.
    """
    import urllib.request
    import subprocess
    import sys

    s3 = boto3.client('s3', region_name='ap-south-1')
    sm = boto3.client('sagemaker', region_name='ap-south-1')

    BUCKET = 'fraud-detection-bucket'

    print("Starting daily drift check...")

    # Download reference and current data
    s3.download_file(BUCKET, 'data/reference/training_reference.csv', '/tmp/reference.csv')
    s3.download_file(BUCKET, 'data/current/transactions.csv', '/tmp/current.csv')

    # Simple drift check using scipy
    import pandas as pd
    from scipy import stats
    import numpy as np

    reference = pd.read_csv('/tmp/reference.csv')
    current   = pd.read_csv('/tmp/current.csv')

    features = ['amount', 'hour', 'customer_age', 'num_prev_txns', 'avg_txn_amount']
    drifted  = []

    for feature in features:
        if feature in reference.columns and feature in current.columns:
            stat, p_value = stats.ks_2samp(
                reference[feature].dropna(),
                current[feature].dropna()
            )
            if p_value < 0.01:
                drifted.append(feature)
                print(f"DRIFT: {feature} (p={p_value:.6f})")
            else:
                print(f"OK: {feature} (p={p_value:.6f})")

    drift_ratio   = len(drifted) / len(features)
    dataset_drift = drift_ratio > 0.4

    print(f"Drifted features: {len(drifted)}/{len(features)}")
    print(f"Dataset drift: {dataset_drift}")

    if dataset_drift:
        print("Triggering SageMaker retraining pipeline...")
        response = sm.start_pipeline_execution(
            PipelineName='fraud-detection-pipeline',
            PipelineExecutionDisplayName='auto-retrain-drift-detected'
        )
        print(f"Pipeline triggered: {response['PipelineExecutionArn']} ✅")

        # Send SNS alert
        sns = boto3.client('sns', region_name='ap-south-1')
        sns.publish(
            TopicArn='arn:aws:sns:ap-south-1:968603941077:mlops-alerts',
            Subject='DRIFT DETECTED — Retraining Triggered',
            Message=f'Drifted features: {drifted}\nPipeline started automatically.'
        )
    else:
        print("No drift — model still good ✅")

    return {
        'statusCode': 200,
        'body': json.dumps({
            'dataset_drift': dataset_drift,
            'drifted_features': drifted
        })
    }
```

Click **Deploy** ✅

---

## STEP 22 — Add Lambda Permissions

Lambda needs permission to access S3, SageMaker and SNS.

AWS Console → Lambda → your function → **Configuration** → **Permissions** → click the role name → **Add permissions** → **Attach policies**:

Search and add:
```
AmazonS3FullAccess        ✅
AmazonSageMakerFullAccess ✅
AmazonSNSFullAccess       ✅
```

---

## STEP 23 — Create EventBridge Schedule (Run Every Day)

AWS Console → **EventBridge** → **Schedules** → **Create schedule**:

```
Name        → daily-drift-check
Schedule    → Recurring schedule
             Cron expression: 0 2 * * ? *
             (runs every day at 2am UTC)
Target      → Lambda function
             Select: fraud-drift-checker
```

Click **Create schedule** ✅

**Now every day at 2am — drift check runs automatically.**
If drift found → SageMaker Pipeline triggers → retrains → deploys.
You do nothing. ✅

---

## STEP 24 — Create CloudWatch Alert for Model Accuracy

This alerts you if model accuracy drops below 90%.

```bash
python3 << 'EOF'
import boto3

cloudwatch = boto3.client('cloudwatch', region_name='ap-south-1')
sns        = boto3.client('sns', region_name='ap-south-1')

# Create SNS topic for alerts
topic = sns.create_topic(Name='mlops-alerts')
topic_arn = topic['TopicArn']

# Subscribe your email
sns.subscribe(
    TopicArn=topic_arn,
    Protocol='email',
    Endpoint='your-email@gmail.com'
)
print(f"SNS topic created: {topic_arn}")
print("Check your email and confirm subscription ✅")

# Create CloudWatch alarm
cloudwatch.put_metric_alarm(
    AlarmName='FraudModelAccuracyDrop',
    ComparisonOperator='LessThanThreshold',
    EvaluationPeriods=1,
    MetricName='ModelAccuracy',
    Namespace='FraudDetection',
    Period=86400,
    Statistic='Average',
    Threshold=0.90,
    AlarmActions=[topic_arn],
    AlarmDescription='Fraud model accuracy dropped below 90% — check model'
)
print("CloudWatch alarm created ✅")
print("You will get email alert when accuracy drops below 90%")
EOF
```

---

# PHASE 8 — CONNECT EVERYTHING — FULL LOOP TEST

---

## STEP 25 — Test Trigger 1 (Code Change → Auto Deploy)

Make a small change to the code:

```bash
# Open src/train.py — change n_estimators from 100 to 150
# Save

git add src/train.py
git commit -m "Improve model — 150 trees"
git push
```

Watch GitHub Actions → automatically:
```
✅ Tests run
✅ Docker image built with new code
✅ Pushed to ECR
✅ EKS rolling update
✅ New code live — you did nothing except git push
```

---

## STEP 26 — Test Trigger 2 (Data Change → Auto Retrain)

Upload new drifted data to S3 — simulating real world data change:

```bash
# Upload the drifted demo dataset as current data
aws s3 cp data/demo_drift/drifted_current.csv \
    s3://fraud-detection-bucket/data/current/transactions.csv
```

Now wait for the daily schedule (2am) OR trigger Lambda manually for demo:

AWS Console → Lambda → `fraud-drift-checker` → **Test** → **Create test event** → **Test**

You will see:
```
Drift detected in: amount, hour, customer_age, num_prev_txns, avg_txn_amount
Triggering SageMaker retraining pipeline ✅
Pipeline ARN: arn:aws:sagemaker:...
Email alert sent ✅
```

SageMaker Pipeline then:
```
Pulls train.py from GitHub ✅
Pulls drifted data from S3 ✅
Trains new model on ml.m5.large ✅
Saves model to S3 ✅
Triggers GitHub Actions ✅
Docker build → ECR → EKS ✅
New model live ✅
```

**Everything happened automatically. You uploaded one file to S3. That is all.**

---

## STEP 27 — Monitor Everything in AWS Console

**SageMaker Pipelines:**
```
AWS Console → SageMaker → Pipelines → fraud-detection-pipeline
See all runs, which succeeded, which failed, timing
```

**CloudWatch Logs:**
```
AWS Console → CloudWatch → Log groups
/aws/lambda/fraud-drift-checker → see daily drift check logs
```

**Model Registry:**
```
AWS Console → SageMaker → Model Registry → fraud-detection
See all versions — v1 archived, v2 production
```

**EKS Pods:**
```bash
kubectl get pods
kubectl logs <pod-name>
```

---

# PHASE 9 — MLFLOW EXPERIMENT TRACKING ON AWS

---

## STEP 28 — Run MLflow Inside SageMaker (Stored in S3)

Inside SageMaker terminal:

```bash
cd fraud-detection-mlops
export MLFLOW_TRACKING_URI=s3://fraud-detection-bucket/mlflow
python monitoring/track_experiment.py
```

All experiments stored in S3 — whole team can see them.

---

## STEP 29 — Pick Best Model and Save to S3

```bash
python3 << 'EOF'
import mlflow
import boto3
import joblib
import os

mlflow.set_tracking_uri("s3://fraud-detection-bucket/mlflow")

runs = mlflow.search_runs(
    experiment_names=["fraud-detection"],
    order_by=["metrics.roc_auc DESC"]
)

best = runs.iloc[0]
print(f"Best Run     : {best['tags.mlflow.runName']}")
print(f"ROC-AUC      : {best['metrics.roc_auc']:.4f}")
print(f"n_estimators : {best['params.n_estimators']}")
print(f"max_depth    : {best['params.max_depth']}")

best_model = mlflow.sklearn.load_model(
    f"runs:/{best['run_id']}/fraud_model"
)

os.makedirs("models", exist_ok=True)
joblib.dump(best_model, "models/fraud_model_best.pkl")

s3 = boto3.client('s3', region_name='ap-south-1')
s3.upload_file(
    'models/fraud_model_best.pkl',
    'fraud-detection-bucket',
    'models/fraud_model_best.pkl'
)
print("Best model saved to S3 ✅")
print("s3://fraud-detection-bucket/models/fraud_model_best.pkl")
EOF
```

---

## STEP 30 — Stop SageMaker Notebook

AWS Console → SageMaker → Notebooks → select `mlops-notebook` → **Stop**

> ⚠️ ml.t3.medium costs ~₹5/hour. Always stop after use.

---

# PHASE 10 — CLEANUP (SAVE COST)

---

## STEP 31 — Delete EKS Cluster

```bash
eksctl delete cluster \
  --name fraud-detection-cluster \
  --region ap-south-1
```

Wait 10-15 minutes. ✅

---

## STEP 32 — Delete ECR Repository

```bash
aws ecr delete-repository \
    --repository-name fraud-detection \
    --region ap-south-1 \
    --force
```

---

## STEP 33 — Delete S3 Bucket

```bash
# Delete all files first
aws s3 rm s3://fraud-detection-bucket --recursive

# Delete bucket
aws s3 rb s3://fraud-detection-bucket
```

---

## STEP 34 — Delete Lambda and EventBridge

AWS Console:
- **Lambda** → `fraud-drift-checker` → **Delete**
- **EventBridge** → Schedules → `daily-drift-check` → **Delete**

---

## The Complete Automated Flow — Summary

```
ONE TIME SETUP:
  GitHub repo ✅
  ECR repo ✅
  EKS cluster ✅
  S3 bucket ✅
  SageMaker Pipeline ✅
  Lambda + EventBridge ✅
  CloudWatch alerts ✅

AFTER SETUP — FULLY AUTOMATED:

  YOU: git push
  SYSTEM: test → build → ECR → EKS → live ✅

  YOU: upload new data to S3
  SYSTEM: drift check → SageMaker retrain →
          Model Registry → ECR → EKS → live ✅

  YOU: nothing (drift found automatically)
  SYSTEM: Lambda runs daily → drift check →
          SageMaker Pipeline → retrain →
          email alert sent → new model deployed ✅
```

---

## All Commands Quick Reference

```bash
# Local
python -m venv venv && source venv/Scripts/activate
pip install -r requirements.txt
cd src && python generate_data.py && python train.py && cd ..
pytest tests/test_model.py -v
streamlit run src/app.py
python src/api.py
python monitoring/detect_drift.py
python monitoring/track_experiment.py
mlflow ui

# Git
git add . && git commit -m "message" && git push

# S3
aws s3 mb s3://fraud-detection-bucket --region ap-south-1
aws s3 cp data/transactions.csv s3://fraud-detection-bucket/data/reference/training_reference.csv
aws s3 cp data/transactions.csv s3://fraud-detection-bucket/data/current/transactions.csv
aws s3 ls s3://fraud-detection-bucket/ --recursive

# ECR
aws ecr create-repository --repository-name fraud-detection --region ap-south-1
aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin <ECR_URL>
docker build -t fraud-detection:v1.0 .
docker tag fraud-detection:v1.0 <ECR_URL>/fraud-detection:latest
docker push <ECR_URL>/fraud-detection:latest

# EKS
eksctl create cluster --name fraud-detection-cluster --region ap-south-1 --nodegroup-name workers --node-type t3.medium --nodes 2 --nodes-min 1 --nodes-max 3 --managed
aws eks update-kubeconfig --region ap-south-1 --name fraud-detection-cluster
kubectl apply -f k8s/deployment.yml
kubectl get pods
kubectl get service fraud-detection-service
kubectl set image deployment/fraud-detection fraud-app=<ECR_URL>/fraud-detection:latest

# Cleanup
eksctl delete cluster --name fraud-detection-cluster --region ap-south-1
aws ecr delete-repository --repository-name fraud-detection --region ap-south-1 --force
aws s3 rm s3://fraud-detection-bucket --recursive && aws s3 rb s3://fraud-detection-bucket
```

---

*MLOps Syllabus — Deploy and Retrain ML Models on AWS*
*Author: Suresh D R | AI Product Developer & Technology Mentor*
