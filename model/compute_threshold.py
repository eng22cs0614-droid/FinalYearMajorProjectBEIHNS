# model/compute_threshold.py
import os
import sys
import numpy as np
import torch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODEL_PY_PATH = os.path.join(PROJECT_ROOT, "model")
sys.path.insert(0, MODEL_PY_PATH)

try:
    from train_lstm_autoencoder import LSTM_AE
except Exception as e:
    raise SystemExit(f"Failed to import LSTM_AE from model/train_lstm_autoencoder.py: {e}")

# Paths
MODEL_PATH = os.path.join(PROJECT_ROOT, "model", "lstm_models", "model_lstm.pt")
TRAIN_WINDOWS_PATH = os.path.join(PROJECT_ROOT, "data", "train_windows.npy")
OUT_SCORES = os.path.join(PROJECT_ROOT, "data", "train_scores.npy")

if not os.path.exists(MODEL_PATH):
    raise SystemExit(f"Model not found at {MODEL_PATH}")
if not os.path.exists(TRAIN_WINDOWS_PATH):
    raise SystemExit(f"train_windows.npy not found at {TRAIN_WINDOWS_PATH}")

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

train = np.load(TRAIN_WINDOWS_PATH)  
N, SEQ_LEN, F = train.shape

model = LSTM_AE(input_dim=F).to(device)
state = torch.load(MODEL_PATH, map_location=device)
model.load_state_dict(state)
model.eval()

scores = []
with torch.no_grad():
    for w in train:
        x = torch.from_numpy(w[None].astype('float32')).to(device)
        recon, _ = model(x)
        recon = recon.cpu().numpy()[0]
        mse = float(((recon - w)**2).mean())
        scores.append(mse)

scores = np.array(scores)
np.save(OUT_SCORES, scores)

mean = float(scores.mean())
std = float(scores.std())
suggested = mean + 3 * std

print("Computed stats on training windows:")
print(f"  windows: {len(scores)}")
print(f"  mean MSE: {mean:.6g}")
print(f"  std  MSE: {std:.6g}")
print(f"  suggested threshold (mean + 3*std): {suggested:.6g}")
print()
print(f"Saved scores to: {OUT_SCORES}")
