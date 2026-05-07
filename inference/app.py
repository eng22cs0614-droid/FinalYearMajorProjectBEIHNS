import os
import json
import logging
import numpy as np
import torch
import boto3
from inference.train_lstm_autoencoder import LSTM_AE

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Config from environment variables
ANOMALY_THRESH = float(os.environ.get("ANOMALY_THRESH", 15.0))
FEATURE_THRESH = float(os.environ.get("FEATURE_THRESH", 2.0))
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "")

SEQ_LEN = 32

NUMERIC_COLS = [
    "heart_rate",
    "spo2",
    "bp_sys",
    "bp_dia",
    "resp_rate",
    "temp_c"
]

_model = None
_scaler_mean = None
_scaler_scale = None


def load_artifacts():
    global _model, _scaler_mean, _scaler_scale

    if _model is not None:
        return

    _scaler_mean = np.load("scaler_mean.npy")
    _scaler_scale = np.load("scaler_scale.npy")

    model = LSTM_AE(input_dim=len(NUMERIC_COLS))
    model.load_state_dict(torch.load("model_lstm.pt", map_location="cpu"))
    model.eval()

    _model = model


def score_window(window):
    scaled = (window - _scaler_mean) / _scaler_scale
    x = torch.from_numpy(scaled[None].astype("float32"))

    with torch.no_grad():
        recon, _ = _model(x)

    recon = recon.numpy()[0]

    mse = float(((recon - scaled) ** 2).mean())
    feature_errors = ((recon - scaled) ** 2).mean(axis=0)

    return mse, feature_errors


def handler(event, context):
    try:
        load_artifacts()

        if "window" in event:
            window = np.array(event["window"], dtype=float)
        else:
            vals = np.array([float(event.get(k, 0)) for k in NUMERIC_COLS])
            window = np.tile(vals, (SEQ_LEN, 1)).astype(float)

        score, feature_errors = score_window(window)

        is_anom = score > ANOMALY_THRESH
        triggered_features = []

        if is_anom:
            for i, err in enumerate(feature_errors):
                if err > FEATURE_THRESH:
                    triggered_features.append(NUMERIC_COLS[i])

        # Send SNS alert if anomaly and state changed (state passed from consumer)
        previous_state = event.get("previous_state", False)
        timestamp = event.get("timestamp", "unknown")
        patient_name = event.get("patient_name", "Unknown")

        if is_anom and not previous_state and SNS_TOPIC_ARN:
            try:
                sns = boto3.client("sns")
                message = (
                    f"⚠️ HEALTHCARE ALERT ⚠️\n\n"
                    f"Patient: {patient_name}\n"
                    f"Time: {timestamp}\n"
                    f"Status: Vitals crossed safe thresholds (Score: {score:.2f})\n"
                    f"Triggered Vitals: {', '.join(triggered_features)}\n"
                )
                sns.publish(
                    TopicArn=SNS_TOPIC_ARN,
                    Message=message,
                    Subject="Healthcare Anomaly Alert"
                )
                logger.info(f"SNS alert sent for {patient_name} at timestamp {timestamp}")
            except Exception as e:
                logger.error(f"Failed to send SNS alert: {e}")

        result = {
            "score": score,
            "is_anomaly": bool(is_anom),
            "triggered_features": triggered_features,
            "timestamp": timestamp
        }

        logger.info(f"Inference result: {json.dumps(result)}")

        return {
            "statusCode": 200,
            "body": json.dumps(result)
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "body": str(e)
        }