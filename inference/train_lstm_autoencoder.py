import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
import argparse


class LSTM_AE(nn.Module):
    def __init__(self, input_dim, hidden_dim=64, latent_dim=32, num_layers=1):
        super().__init__()
        self.encoder = nn.LSTM(input_dim, hidden_dim, num_layers=num_layers, batch_first=True)
        self.fc_enc = nn.Linear(hidden_dim, latent_dim)
        self.fc_dec = nn.Linear(latent_dim, hidden_dim)
        self.decoder = nn.LSTM(hidden_dim, hidden_dim, num_layers=num_layers, batch_first=True)
        self.output_fc = nn.Linear(hidden_dim, input_dim)

    def forward(self, x):
        batch_size, seq_len, _ = x.size()

        enc_out, _ = self.encoder(x)
        last = enc_out[:, -1, :]
        z = self.fc_enc(last)

        dec_h = self.fc_dec(z).unsqueeze(0)
        dec_c = torch.zeros_like(dec_h)

        dec_in = torch.zeros(batch_size, seq_len, dec_h.size(-1), device=x.device)
        dec_out, _ = self.decoder(dec_in, (dec_h, dec_c))
        recon = self.output_fc(dec_out)

        return recon, z


if __name__ == "__main__":

    from sklearn.preprocessing import StandardScaler

    parser = argparse.ArgumentParser()
    parser.add_argument('--epochs', type=int, default=30)
    parser.add_argument('--batch', type=int, default=32)
    parser.add_argument('--lr', type=float, default=1e-3)
    parser.add_argument('--save', type=str, default='model_lstm.pt')
    args = parser.parse_args()

    train = np.load("train_windows.npy")
    N, SEQ_LEN, F = train.shape

    scaler = StandardScaler()
    train_2d = train.reshape(-1, F)
    train_scaled = scaler.fit_transform(train_2d)
    train_scaled = train_scaled.reshape(N, SEQ_LEN, F)

    np.save("scaler_mean.npy", scaler.mean_)
    np.save("scaler_scale.npy", scaler.scale_)

    train_tensor = torch.from_numpy(train_scaled).float()
    loader = DataLoader(TensorDataset(train_tensor), batch_size=args.batch, shuffle=True)

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = LSTM_AE(input_dim=F).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=args.lr)
    criterion = nn.MSELoss()

    # Training loop
    for epoch in range(args.epochs):
        model.train()
        total = 0.0
        for (batch,) in loader:
            batch = batch.to(device)
            recon, _ = model(batch)
            loss = criterion(recon, batch)
            opt.zero_grad()
            loss.backward()
            opt.step()
            total += float(loss.detach()) * batch.size(0)

        avg = total / len(train_tensor)
        if (epoch+1) % 5 == 0 or epoch == 0:
            print(f"epoch {epoch+1}/{args.epochs} loss {avg:.6f}")

    # Save model
    torch.save(model.state_dict(), args.save)
    print("Saved model to", args.save)

    model.eval()
    with torch.no_grad():
        recon, _ = model(train_tensor.to(device))

    recon = recon.cpu().numpy()
    errors = ((recon - train_scaled) ** 2).mean(axis=(1,2))
    threshold = float(errors.mean() + 3 * errors.std())

    np.save("threshold.npy", threshold)
    print("Suggested threshold:", threshold)