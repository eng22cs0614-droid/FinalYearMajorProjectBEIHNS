import numpy as np
import pandas as pd

np.random.seed(42)

TOTAL_POINTS = 1000

def normal_row(t):
    return {
        "timestamp": t,
        "heart_rate": 80 + np.random.normal(0, 2),
        "spo2": 98 + np.random.normal(0, 0.3),
        "bp_sys": 120 + np.random.normal(0, 3),
        "bp_dia": 80 + np.random.normal(0, 2),
        "resp_rate": 16 + np.random.normal(0, 1),
        "temp_c": 36.8 + np.random.normal(0, 0.1)
    }

def inject_anomaly(row):
    feature = np.random.choice(["heart_rate", "spo2", "bp_sys", "resp_rate", "temp_c"])
    
    if feature == "heart_rate":
        row["heart_rate"] = np.random.choice([180, 40])
    elif feature == "spo2":
        row["spo2"] = 85
    elif feature == "bp_sys":
        row["bp_sys"] = 180
    elif feature == "resp_rate":
        row["resp_rate"] = 35
    elif feature == "temp_c":
        row["temp_c"] = 39

    row["injected_feature"] = feature
    return row

rows = []

for t in range(TOTAL_POINTS):
    r = normal_row(t)
    
    # Inject anomaly randomly (5% chance)
    if np.random.rand() < 0.05:
        r = inject_anomaly(r)
    else:
        r["injected_feature"] = ""

    rows.append(r)

df = pd.DataFrame(rows)
df.to_csv("streaming/patient_case.csv", index=False)

print("Generated patient_case.csv with injected anomalies.")