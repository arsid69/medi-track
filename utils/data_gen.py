import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

CITIES = ["Karachi", "Lahore", "Islamabad", "Peshawar", "Quetta"]
DEPARTMENTS = ["Cardiology", "Orthopedics", "Neurology", "Pediatrics", "General", "Dermatology", "ENT"]
STATUSES = ["Completed", "Cancelled", "No-show"]
PATIENT_TYPES = ["New", "Returning"]

DOCTORS = {
    "Cardiology":    ["Dr. Ahmed Raza", "Dr. Sara Malik", "Dr. Bilal Qureshi"],
    "Orthopedics":   ["Dr. Usman Khan", "Dr. Nadia Farouk", "Dr. Hassan Ali"],
    "Neurology":     ["Dr. Zara Shah", "Dr. Imran Butt", "Dr. Ayesha Noor"],
    "Pediatrics":    ["Dr. Kamran Siddiqui", "Dr. Hira Baig", "Dr. Faisal Mir"],
    "General":       ["Dr. Tariq Mehmood", "Dr. Sobia Akhtar", "Dr. Rizwan Ahmed"],
    "Dermatology":   ["Dr. Amna Cheema", "Dr. Junaid Iqbal", "Dr. Maria Yusuf"],
    "ENT":           ["Dr. Shahid Anwar", "Dr. Lubna Pasha", "Dr. Asif Nawaz"],
}

FEES = {
    "Cardiology": (3000, 6000),
    "Orthopedics": (2500, 5000),
    "Neurology": (3500, 7000),
    "Pediatrics": (1500, 3000),
    "General": (800, 2000),
    "Dermatology": (2000, 4000),
    "ENT": (1800, 3500),
}

CITY_NOSHOWBIAS = {
    "Karachi": 0.18,
    "Lahore": 0.15,
    "Islamabad": 0.10,
    "Peshawar": 0.22,
    "Quetta": 0.25,
}

DEPT_NOSHOWBIAS = {
    "Cardiology": 0.10,
    "Orthopedics": 0.14,
    "Neurology": 0.12,
    "Pediatrics": 0.20,
    "General": 0.25,
    "Dermatology": 0.18,
    "ENT": 0.16,
}

def _compute_status(city, dept, day_of_week, hour, lead_days, prev_noshows, patient_type):
    base_noshow = (CITY_NOSHOWBIAS[city] + DEPT_NOSHOWBIAS[dept]) / 2
    if day_of_week in [0, 4]:   base_noshow += 0.05
    if hour < 9 or hour > 16:   base_noshow += 0.06
    if lead_days > 14:           base_noshow += 0.07
    if prev_noshows >= 2:        base_noshow += 0.10
    if patient_type == "New":    base_noshow += 0.04
    base_noshow = min(base_noshow, 0.60)
    cancel_prob = base_noshow * 0.4
    r = random.random()
    if r < base_noshow:   return "No-show"
    if r < base_noshow + cancel_prob: return "Cancelled"
    return "Completed"


def generate_data(n: int = 5000, seed: int = 42) -> pd.DataFrame:
    random.seed(seed)
    np.random.seed(seed)

    start_date = datetime(2024, 1, 1)
    end_date   = datetime(2025, 3, 31)
    date_range = (end_date - start_date).days

    patient_ids      = [f"P{str(i).zfill(5)}" for i in range(1, 1501)]
    patient_history  = {pid: 0 for pid in patient_ids}

    rows = []
    for i in range(n):
        city       = random.choice(CITIES)
        dept       = random.choice(DEPARTMENTS)
        doctor     = random.choice(DOCTORS[dept])
        date       = start_date + timedelta(days=random.randint(0, date_range))
        hour       = random.choices(range(8, 20), weights=[5,8,10,12,10,8,6,5,5,4,3,2], k=1)[0]
        lead_days  = random.randint(0, 30)
        pid        = random.choice(patient_ids)
        prev_ns    = patient_history[pid]
        pat_type   = "Returning" if prev_ns > 0 or random.random() > 0.4 else "New"
        fee_lo, fee_hi = FEES[dept]
        fee        = round(random.uniform(fee_lo, fee_hi), -1)
        dow        = date.weekday()
        status     = _compute_status(city, dept, dow, hour, lead_days, prev_ns, pat_type)

        if status == "No-show":
            patient_history[pid] += 1

        rows.append({
            "appointment_id":    f"A{str(i+1).zfill(6)}",
            "patient_id":        pid,
            "city":              city,
            "department":        dept,
            "doctor_name":       doctor,
            "appointment_date":  date.strftime("%Y-%m-%d"),
            "appointment_hour":  hour,
            "day_of_week":       dow,
            "day_name":          date.strftime("%A"),
            "month":             date.month,
            "month_name":        date.strftime("%B"),
            "year":              date.year,
            "status":            status,
            "consultation_fee":  fee,
            "patient_type":      pat_type,
            "lead_days":         lead_days,
            "previous_noshows":  prev_ns,
        })

    df = pd.DataFrame(rows)
    df["appointment_date"] = pd.to_datetime(df["appointment_date"])
    df["revenue"] = df.apply(
        lambda r: r["consultation_fee"] if r["status"] == "Completed" else 0, axis=1
    )
    return df
