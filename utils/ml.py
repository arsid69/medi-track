import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.cluster import KMeans
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
import streamlit as st

FEATURE_COLS = ["dept_enc", "day_of_week", "appointment_hour",
                "patient_type_enc", "lead_days", "previous_noshows"]
LABEL_COL    = "no_show"

DEPARTMENTS  = ["Cardiology", "Orthopedics", "Neurology", "Pediatrics", "General", "Dermatology", "ENT"]
PATIENT_TYPES = ["New", "Returning"]

dept_enc_map  = {d: i for i, d in enumerate(DEPARTMENTS)}
ptype_enc_map = {p: i for i, p in enumerate(PATIENT_TYPES)}


def _prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["no_show"]          = (df["status"] == "No-show").astype(int)
    df["dept_enc"]         = df["department"].map(dept_enc_map).fillna(0).astype(int)
    df["patient_type_enc"] = df["patient_type"].map(ptype_enc_map).fillna(0).astype(int)
    return df


@st.cache_resource(show_spinner="Training no-show model…")
def train_model(df: pd.DataFrame):
    df = _prepare(df)
    X  = df[FEATURE_COLS]
    y  = df[LABEL_COL]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    model = RandomForestClassifier(
        n_estimators=200, max_depth=8,
        class_weight="balanced", random_state=42, n_jobs=-1
    )
    model.fit(X_train, y_train)

    y_pred  = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    metrics = {
        "accuracy":  round(accuracy_score(y_test, y_pred)   * 100, 2),
        "precision": round(precision_score(y_test, y_pred, zero_division=0) * 100, 2),
        "recall":    round(recall_score(y_test, y_pred, zero_division=0)    * 100, 2),
        "f1":        round(f1_score(y_test, y_pred, zero_division=0)        * 100, 2),
        "roc_auc":   round(roc_auc_score(y_test, y_proba) * 100, 2),
    }
    importances = dict(zip(
        ["Department", "Day of Week", "Hour", "Patient Type", "Lead Days", "Prev No-shows"],
        model.feature_importances_
    ))
    return model, metrics, importances


def predict_single(model, dept: str, dow: int, hour: int,
                   pat_type: str, lead_days: int, prev_ns: int) -> float:
    x = np.array([[
        dept_enc_map.get(dept, 0),
        dow, hour,
        ptype_enc_map.get(pat_type, 0),
        lead_days, prev_ns
    ]])
    return float(model.predict_proba(x)[0][1])


def predict_batch(model, df: pd.DataFrame) -> pd.DataFrame:
    df = _prepare(df)
    df["noshow_prob"] = model.predict_proba(df[FEATURE_COLS])[:, 1]
    return df


@st.cache_data(show_spinner="Segmenting patients…")
def segment_patients(df: pd.DataFrame) -> pd.DataFrame:
    pat = df.groupby("patient_id").agg(
        total_appointments = ("appointment_id", "count"),
        total_revenue      = ("revenue", "sum"),
        noshow_count       = ("status", lambda x: (x == "No-show").sum()),
        cancel_count       = ("status", lambda x: (x == "Cancelled").sum()),
    ).reset_index()

    pat["noshow_rate"] = pat["noshow_count"] / pat["total_appointments"]
    pat["avg_revenue"] = pat["total_revenue"] / pat["total_appointments"]

    features = pat[["total_appointments", "noshow_rate", "avg_revenue"]].copy()
    for col in features.columns:
        rng = features[col].max() - features[col].min()
        features[col] = (features[col] - features[col].min()) / (rng if rng > 0 else 1)

    km = KMeans(n_clusters=3, random_state=42, n_init=10)
    pat["cluster_raw"] = km.fit_predict(features)

    centers = pd.DataFrame(km.cluster_centers_, columns=features.columns)
    order   = centers["noshow_rate"].argsort().values
    remap   = {order[0]: 0, order[1]: 1, order[2]: 2}
    pat["segment"]      = pat["cluster_raw"].map(remap)
    pat["segment_label"] = pat["segment"].map({0: "🟢 Reliable", 1: "🟡 At-Risk", 2: "🔴 High-Risk"})
    return pat


def revenue_forecast(df: pd.DataFrame, days_ahead: int = 90):
    from sklearn.linear_model import LinearRegression

    daily = (
        df[df["status"] == "Completed"]
        .groupby("appointment_date")["revenue"]
        .sum()
        .reset_index()
        .sort_values("appointment_date")
    )
    daily["day_idx"] = (daily["appointment_date"] - daily["appointment_date"].min()).dt.days

    X = daily[["day_idx"]].values
    y = daily["revenue"].values

    model = LinearRegression()
    model.fit(X, y)

    last_idx  = int(daily["day_idx"].max())
    last_date = daily["appointment_date"].max()

    future_idx   = np.arange(last_idx + 1, last_idx + days_ahead + 1).reshape(-1, 1)
    future_dates = [last_date + pd.Timedelta(days=int(i)) for i in range(1, days_ahead + 1)]
    future_rev   = model.predict(future_idx)

    residuals = y - model.predict(X)
    std_err   = residuals.std()

    forecast_df = pd.DataFrame({
        "date":    future_dates,
        "revenue": np.maximum(future_rev, 0),
        "lower":   np.maximum(future_rev - 1.96 * std_err, 0),
        "upper":   future_rev + 1.96 * std_err,
        "type":    "Forecast",
    })
    history_df = pd.DataFrame({
        "date":    daily["appointment_date"],
        "revenue": daily["revenue"],
        "lower":   daily["revenue"],
        "upper":   daily["revenue"],
        "type":    "Historical",
    })
    return pd.concat([history_df, forecast_df], ignore_index=True)
