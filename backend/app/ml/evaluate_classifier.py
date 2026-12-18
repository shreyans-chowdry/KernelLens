import os
import sys
import csv
import sklearn

# Ensure repository root is on sys.path
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from backend.app.ml.classifier import AnomalyClassifierPipeline
from backend.app.ml.train_classifier import prepare_training_samples
from sklearn.model_selection import train_test_split

METRICS_CSV_PATH = os.path.join(os.path.dirname(__file__), "evaluation_metrics.csv")
REPORT_TXT_PATH = os.path.join(os.path.dirname(__file__), "evaluation_report.txt")

def evaluate_model():
    print("Loading Loghub benchmark records...")
    events, labels = prepare_training_samples()

    # Preserve the input order. The combined sources do not share a timeline.
    train_events, test_events, train_labels, test_labels = train_test_split(
        events, labels, test_size=0.20, shuffle=False
    )

    print(f"Training on {len(train_labels)} samples...")
    pipeline = AnomalyClassifierPipeline()
    metrics = pipeline.train(
        train_events=train_events,
        train_labels=train_labels,
        val_events=test_events,
        val_labels=test_labels,
    )
    
    print("\nEvaluation Metrics:")
    for k, v in metrics.items():
        print(f"  {k}: {v}")
        
    metrics.update(
        test_positives=sum(test_labels),
        test_negatives=len(test_labels) - sum(test_labels),
    )
    auc = metrics["roc_auc"]
    auc_text = "undefined (one class in holdout)" if auc is None else f"{auc:.4f}"
    # Save to CSV
    with open(METRICS_CSV_PATH, "w", newline="") as csvfile:
        writer = csv.writer(csvfile, lineterminator="\n")
        writer.writerow(["Metric", "Value"])
        for k, v in metrics.items():
            writer.writerow([k, "NA" if v is None else v])
            
    # Save Report
    report_content = f"""# Anomaly Classifier Evaluation Report

Evaluated with scikit-learn {sklearn.__version__}. The first {len(train_labels)} records train the classifier. The final {len(test_labels)} records contain {sum(test_labels)} anomalies and {len(test_labels)-sum(test_labels)} normal events. This split follows file order across datasets and does not establish future performance.

## Performance Metrics
- **Accuracy**: {metrics['accuracy']:.4f}
- **Precision**: {metrics['precision']:.4f}
- **Recall**: {metrics['recall']:.4f}
- **F1-Score**: {metrics['f1']:.4f}
- **ROC AUC**: {auc_text}

## Interpretation
{("The holdout has no class contrast. ROC AUC cannot be calculated. Precision and accuracy here do not establish the false-positive rate. Evaluate on a separate sample containing both normal and anomalous events before comparing detectors." if auc is None else "ROC AUC measures ranking on this holdout only. Check per-source performance before generalising.")}
"""
    with open(REPORT_TXT_PATH, "w") as f:
        f.write(report_content)
        
    print(f"\nSaved metrics to: {METRICS_CSV_PATH}")
    print(f"Saved write-up to: {REPORT_TXT_PATH}")

if __name__ == "__main__":
    evaluate_model()
