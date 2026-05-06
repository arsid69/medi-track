# 🏥 MediTrack Analytics Dashboard

A full-featured healthcare analytics dashboard built with **Streamlit**, **Plotly**, **Scikit-learn**, and **SQLite**.

---

## 📁 Project Structure

```
meditrack/
├── app.py                        ← Entry point & home page
├── requirements.txt              ← Exact dependencies
├── .gitignore
├── pages/
│   ├── 1_Overview.py             ← KPIs, revenue, weekly trends
│   ├── 2_Appointments.py         ← Heatmaps, slot analysis, lead days
│   ├── 3_Doctors.py              ← Scorecards, drilldown, workload
│   ├── 4_Departments.py          ← Bottleneck detector, lost revenue
│   ├── 5_Cities.py               ← Radar chart, city × dept heatmap
│   ├── 6_Predictor.py            ← ML no-show predictor + feature importance
│   ├── 7_Forecast.py             ← Revenue forecast with confidence band
│   ├── 8_Operations.py           ← Daily snapshot, overbooking, segmentation
│   ├── 9_Anomaly_Detection.py    ← IsolationForest anomaly detection
│   ├── 10_Patient_Journey.py     ← Full patient profile & timeline
│   └── 11_Data_Upload.py         ← Upload real CSV data
└── utils/
    ├── data_gen.py               ← Synthetic Pakistani hospital data generator
    ├── db.py                     ← SQLite connection & queries
    ├── ml.py                     ← Random Forest, KMeans, LinearRegression
    └── helpers.py                ← Shared filters, KPI row, theme constants
```

---

## 🚀 Setup & Run

### 1. Create virtual environment
```bash
python -m venv venv

# Activate — Windows:
venv\Scripts\activate

# Activate — Mac/Linux:
source venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the app
```bash
streamlit run app.py
```

Opens at **http://localhost:8501** — database auto-generates on first run.

---

## 🧠 ML Models Used

| Model | Purpose | Library |
|---|---|---|
| Random Forest Classifier | No-show prediction | scikit-learn |
| KMeans Clustering | Patient segmentation (3 tiers) | scikit-learn |
| Linear Regression | Revenue forecasting | scikit-learn |
| Isolation Forest | Anomaly detection on daily data | scikit-learn |

---

## 📊 Dataset

- **5,000 synthetic appointments** across 15 months (Jan 2024 – Mar 2025)
- **5 Pakistani cities:** Karachi, Lahore, Islamabad, Peshawar, Quetta
- **7 departments:** Cardiology, Orthopedics, Neurology, Pediatrics, General, Dermatology, ENT
- **21 doctors** with realistic fee ranges per department

---

## 📦 Tech Stack

```
streamlit==1.45.1
pandas==2.2.3
numpy==2.2.5
plotly==6.0.1
scikit-learn==1.6.1
sqlite3 (built-in Python)
```

---

## 🔄 Using Real Data

Go to **📤 Data Upload** page → download the CSV template → fill with real data → upload → confirm load. All pages update instantly.

To reset back to synthetic data: delete `meditrack.db` and restart the app.
