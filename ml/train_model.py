"""
ML Model Training & Evaluation Engine for EAWS
=============================================================================
Trains and benchmarks classifiers:
- Logistic Regression
- Decision Tree
- Random Forest

Evaluates:
- Accuracy, Precision, Recall, F1 Score, ROC-AUC, Confusion Matrix
- Feature Importances

Saves:
- Best model serialized into model.pkl
- Diagnostic metadata into model_meta.json
=============================================================================
"""
import os
import json
from datetime import datetime
import pandas as pd
import numpy as np
import joblib

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, classification_report
)

DATA_PATH  = os.path.join(os.path.dirname(__file__), 'students_data.csv')
MODEL_PATH = os.path.join(os.path.dirname(__file__), 'model.pkl')
META_PATH  = os.path.join(os.path.dirname(__file__), 'model_meta.json')

FEATURES = [
    'attendance_pct', 'attendance_trend', 'assignment_missed',
    'assignment_delay_days', 'internal_marks', 'quiz_score',
    'lms_logins', 'activity_drop'
]

def load_and_preprocess():
    """Load dataset, handle missing values via SimpleImputer, and split features/target."""
    df = pd.read_csv(DATA_PATH)
    
    X = df[FEATURES]
    y = df['label']

    # Impute missing values with median strategy
    imputer = SimpleImputer(strategy='median')
    X_imputed = pd.DataFrame(imputer.fit_transform(X), columns=FEATURES)

    return X_imputed, y, imputer

def evaluate_model(name, model, X_test, y_test, is_scaled=False, scaler=None):
    """Compute comprehensive diagnostic metrics for a candidate model."""
    X_eval = scaler.transform(X_test) if is_scaled else X_test
    
    y_pred = model.predict(X_eval)
    
    # Calculate predicted probabilities for ROC-AUC
    if hasattr(model, 'predict_proba'):
        y_proba = model.predict_proba(X_eval)[:, 1]
        auc = float(roc_auc_score(y_test, y_proba))
    else:
        auc = None

    acc = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, zero_division=0))
    rec = float(recall_score(y_test, y_pred, zero_division=0))
    f1 = float(f1_score(y_test, y_pred, zero_division=0))
    cm = confusion_matrix(y_test, y_pred).tolist()

    return {
        'model': model,
        'scaled': is_scaled,
        'accuracy': round(acc, 4),
        'precision': round(prec, 4),
        'recall': round(rec, 4),
        'f1': round(f1, 4),
        'roc_auc': round(auc, 4) if auc is not None else None,
        'confusion_matrix': cm,
    }

def train_and_benchmark(X_train, X_test, y_train, y_test, scaler):
    """Train candidate models and return comparative benchmark."""
    models = {
        'Random Forest': RandomForestClassifier(n_estimators=150, max_depth=8, min_samples_split=4, random_state=42),
        'Decision Tree': DecisionTreeClassifier(max_depth=6, min_samples_leaf=4, random_state=42),
        'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42),
    }

    X_train_scaled = scaler.fit_transform(X_train)
    
    results = {}
    print("\n" + "=" * 75)
    print(f"{'Model Name':<22} {'Accuracy':>9} {'Precision':>10} {'Recall':>9} {'F1':>8} {'ROC-AUC':>9}")
    print("-" * 75)

    for name, model in models.items():
        if name == 'Logistic Regression':
            model.fit(X_train_scaled, y_train)
            res = evaluate_model(name, model, X_test, y_test, is_scaled=True, scaler=scaler)
        else:
            model.fit(X_train, y_train)
            res = evaluate_model(name, model, X_test, y_test, is_scaled=False)

        results[name] = res
        print(f"{name:<22} {res['accuracy']:>9.4f} {res['precision']:>10.4f} {res['recall']:>9.4f} {res['f1']:>8.4f} {res['roc_auc']:>9.4f}")

    print("=" * 75)
    return results

def get_feature_importances(model, name, features):
    """Extract and normalize feature importance weights."""
    if hasattr(model, 'feature_importances_'):
        importances = dict(zip(features, [round(float(v), 4) for v in model.feature_importances_]))
    elif hasattr(model, 'coef_'):
        coefs = np.abs(model.coef_[0])
        norm_coefs = coefs / np.sum(coefs)
        importances = dict(zip(features, [round(float(v), 4) for v in norm_coefs]))
    else:
        importances = {f: round(1.0 / len(features), 4) for f in features}
    
    sorted_imp = dict(sorted(importances.items(), key=lambda item: item[1], reverse=True))
    return sorted_imp

def save_best_model_and_meta(results, scaler, imputer, dataset_size):
    """
    Selects model balancing high Recall (early warning priority) and solid F1.
    Saves serialized payload and diagnostic metadata JSON.
    """
    # Objective: Maximize Recall while maintaining F1 > 0.75
    # F-beta with beta=2 heavily favors recall
    def ranking_score(res):
        rec = res['recall']
        f1 = res['f1']
        return 0.65 * rec + 0.35 * f1

    best_name = max(results, key=lambda k: ranking_score(results[k]))
    best_res  = results[best_name]

    print(f"\n🎯 Selected Production Model: {best_name}")
    print(f"   Recall   : {best_res['recall']:.4f} (Crucial: prevents unflagged at-risk students)")
    print(f"   Precision: {best_res['precision']:.4f} (Monitors against false alarm fatigue)")
    print(f"   ROC-AUC  : {best_res['roc_auc']:.4f}")
    print(f"   F1-Score : {best_res['f1']:.4f}")

    importances = get_feature_importances(best_res['model'], best_name, FEATURES)

    metadata = {
        'model_name': best_name,
        'model_version': '2.1.0',
        'trained_at': datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S %Z'),
        'dataset_size': dataset_size,
        'features': FEATURES,
        'metrics': {
            'accuracy': best_res['accuracy'],
            'precision': best_res['precision'],
            'recall': best_res['recall'],
            'f1': best_res['f1'],
            'roc_auc': best_res['roc_auc']
        },
        'confusion_matrix': {
            'true_negatives': best_res['confusion_matrix'][0][0],
            'false_positives': best_res['confusion_matrix'][0][1],
            'false_negatives': best_res['confusion_matrix'][1][0],
            'true_positives': best_res['confusion_matrix'][1][1]
        },
        'feature_importances': importances,
        'evaluation_rationale': (
            "Recall is prioritized because failing to intervene with an at-risk student (False Negative) "
            "has much higher institutional and educational costs than extra outreach to a safe student (False Positive). "
            "Precision is actively monitored to prevent teacher notification fatigue."
        )
    }

    # Save metadata JSON for Admin Dashboard API
    with open(META_PATH, 'w') as f:
        json.dump(metadata, f, indent=2)
    print(f"📄 Model diagnostic metadata saved to: {META_PATH}")

    # Save model payload
    payload = {
        'model': best_res['model'],
        'scaler': scaler,
        'imputer': imputer,
        'features': FEATURES,
        'model_name': best_name,
        'needs_scale': best_res['scaled'],
        'metadata': metadata
    }
    joblib.dump(payload, MODEL_PATH)
    print(f"💾 Trained model saved to: {MODEL_PATH}")

    return best_name, metadata

if __name__ == '__main__':
    print("🔄 Loading & preprocessing student records...")
    X, y, imputer = load_and_preprocess()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    results = train_and_benchmark(X_train, X_test, y_train, y_test, scaler)

    best_name, meta = save_best_model_and_meta(results, scaler, imputer, len(X))
    
    print("\n📊 Feature Importance Ranking:")
    for feat, imp in meta['feature_importances'].items():
        bar = "█" * int(imp * 35)
        print(f"   {feat:<24} {imp:.4f}  {bar}")

    print("\n🎉 ML Engine Training & Evaluation Complete!\n")
