"""
Trains a classical ML classifier on ratio features once you have labeled
data (from corrected feedback, or a small manually-labeled set to start).

Why NOT a deep neural net here: the input is 3 numbers per sample
(shoulder_to_hip, waist_to_hip, waist_to_shoulder). A deep net gains you
nothing on 3 features and just overfits faster on a small dataset.
Gradient-boosted trees or even logistic regression are the right tool —
they perform well with as few as 100-300 labeled samples on this few
features, train in seconds on a laptop CPU, and are trivial to explain in
an interview ("here's the confusion matrix, here's feature importance").

Expected input CSV (ml/datasets/labeled_measurements.csv):
    shoulder_to_hip,waist_to_hip,waist_to_shoulder,label
    1.02,0.74,0.72,hourglass
    0.85,0.90,1.05,pear
    ...

Get this CSV by:
    1. Bootstrap with app.services.vision.classifier.classify() over real
       user photos (free labels) — it's rule-based today, so this just
       means logging its output alongside each user's measurements
    2. Replace with the user's own correction wherever the feedback table
       shows they disagreed with the rule's guess
    3. Optionally hand-label ~100-200 photos yourself/friends to seed it
       before you have real users

Once trained, point app/services/vision/classifier.py's classify() at this
saved model instead of the reference-vector distances — same function
signature (takes a BodyMeasurements, returns a ClassificationResult), so
nothing calling it needs to change.
"""
import argparse
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.metrics import classification_report, confusion_matrix

FEATURES = ["shoulder_to_hip", "waist_to_hip", "waist_to_shoulder"]


def train(csv_path: str, model_out: str):
    df = pd.read_csv(csv_path)
    missing = [c for c in FEATURES + ["label"] if c not in df.columns]
    if missing:
        raise ValueError(f"CSV is missing required columns: {missing}")

    X = df[FEATURES]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y if y.nunique() > 1 else None
    )

    clf = RandomForestClassifier(n_estimators=200, max_depth=6, random_state=42, class_weight="balanced")

    # 5-fold cross-validation on the training split — this is your real
    # accuracy signal when the dataset is still small, since a single
    # train/test split on <500 rows is noisy.
    if len(X_train) >= 15:
        scores = cross_val_score(clf, X_train, y_train, cv=5)
        print(f"5-fold CV accuracy: {scores.mean():.3f} (+/- {scores.std():.3f})")
    else:
        print("Dataset too small for 5-fold CV — add more labeled rows before trusting accuracy numbers.")

    clf.fit(X_train, y_train)

    if len(X_test) > 0:
        preds = clf.predict(X_test)
        print("\nHold-out test set report:")
        print(classification_report(y_test, preds))
        print("Confusion matrix (rows=true, cols=predicted):")
        print(confusion_matrix(y_test, preds, labels=clf.classes_))
        print("Labels order:", list(clf.classes_))

    joblib.dump(clf, model_out)
    print(f"\nSaved model to {model_out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="ml/datasets/labeled_measurements.csv")
    parser.add_argument("--out", default="ml/saved_models/body_shape_classifier.joblib")
    args = parser.parse_args()
    train(args.csv, args.out)
