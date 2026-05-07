# compute_threshold.py
import numpy as np
import torch
from inference.train_lstm_autoencoder import LSTM_AE  

train = np.load("train_windows.npy")
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
F = train.shape[2]
model = LSTM_AE(input_dim=F)
model.load_state_dict(torch.load("model_lstm.pt", map_location=device))
model.eval()

scores = []
with torch.no_grad():
    for w in train:
        x = torch.from_numpy(w[None].astype('float32')).to(device)
        recon, _ = model(x)
        recon = recon.cpu().numpy()[0]
        mse = float(((recon - w)**2).mean())
        scores.append(mse)

import numpy as np
scores = np.array(scores)
thresh = float(scores.mean() + 3*scores.std())
np.save("train_scores.npy", scores)
print("Suggested threshold (mean+3*std):", thresh)
