import os
import sys
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
import joblib

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH = os.path.join(PROJECT_ROOT, "data", "patient_case.csv")
NUMERIC_COLS = ['heart_rate','spo2','bp_sys','bp_dia','resp_rate','temp_c']
SEQ_LEN = 32
NORMAL_FRACTION = 0.3  

def main():
    if not os.path.exists(DATA_PATH):
        print("ERROR: dataset not found at:", DATA_PATH)
        print("Make sure patient_case.csv is located at: <project_root>/data/patient_case.csv")
        sys.exit(2)

    print("Loading CSV from:", DATA_PATH)
    df = pd.read_csv(DATA_PATH, parse_dates=['timestamp'])
    df = df.sort_values('timestamp').reset_index(drop=True)

    for c in NUMERIC_COLS:
        if c not in df.columns:
            print(f"ERROR: required column '{c}' not found in CSV. Available columns:", list(df.columns))
            sys.exit(3)

    data = df[NUMERIC_COLS].astype(float).fillna(method='ffill').fillna(0).values

  
    scaler = StandardScaler()
    data_scaled = scaler.fit_transform(data)

    windows = []
    for i in range(0, len(data_scaled) - SEQ_LEN + 1):
        windows.append(data_scaled[i:i+SEQ_LEN])
    if len(windows) == 0:
        print("ERROR: not enough rows to build any windows. Need at least SEQ_LEN rows (SEQ_LEN={}).".format(SEQ_LEN))
        sys.exit(4)
    windows = np.stack(windows) 

    n_normal = max(1, int(len(windows) * NORMAL_FRACTION))
    train_windows = windows[:n_normal]

    out_train = os.path.join(PROJECT_ROOT, "data", "train_windows.npy")
    out_scaler = os.path.join(PROJECT_ROOT, "data", "scaler.joblib")

    np.save(out_train, train_windows)
    joblib.dump(scaler, out_scaler)

    print("Saved train windows:", out_train, " shape:", train_windows.shape)
    print("Saved scaler:", out_scaler)
    print("Total windows (all):", len(windows), " - train (normal) windows:", len(train_windows))

if __name__ == "__main__":
    main()
