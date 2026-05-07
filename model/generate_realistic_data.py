import numpy as np

np.random.seed(42)

N_WINDOWS = 1000
SEQ_LEN = 32

def generate_window():
    t = np.linspace(0, 2*np.pi, SEQ_LEN)

    heart_rate = 80 + 5*np.sin(t) + np.random.normal(0, 1, SEQ_LEN)
    spo2 = 98 + 0.5*np.sin(t/2) + np.random.normal(0, 0.2, SEQ_LEN)
    bp_sys = 120 + 4*np.sin(t) + np.random.normal(0, 1, SEQ_LEN)
    bp_dia = 80 + 3*np.sin(t) + np.random.normal(0, 1, SEQ_LEN)
    resp_rate = 16 + 2*np.sin(t) + np.random.normal(0, 0.5, SEQ_LEN)
    temp_c = 36.8 + 0.2*np.sin(t/3) + np.random.normal(0, 0.05, SEQ_LEN)

    window = np.stack([
        heart_rate,
        spo2,
        bp_sys,
        bp_dia,
        resp_rate,
        temp_c
    ], axis=1)

    return window

windows = np.array([generate_window() for _ in range(N_WINDOWS)])

np.save("train_windows.npy", windows)
print("Saved realistic training data:", windows.shape)