from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier


def train_xgb(
    features_dir: str, model_out: str = "model/saved_models/xgb_sentiment.joblib"
):
    features_dir = Path(features_dir)
    X = np.load(features_dir / "X_fasttext_tfidf.npy")
    y = np.load(features_dir / "y.npy")
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    clf = XGBClassifier(
        n_estimators=100,
        max_depth=6,
        learning_rate=0.1,
        objective="multi:softmax",
        num_class=len(np.unique(y)),
        random_state=42,
        early_stopping_rounds=10,
        eval_metric="mlogloss",
    )
    clf.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)

    Path(model_out).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(clf, model_out)
    preds = clf.predict(X_val)
    report = classification_report(y_val, preds, output_dict=False)
    return {"model_path": model_out, "report": report}
