import os
import json
import logging
import numpy as np
import torch
import boto3
from train_lstm_autoencoder import LSTM_AE

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Config from environment variables (Lowered for easier demo triggering)
ANOMALY_THRESH = float(os.environ.get("ANOMALY_THRESH", 5.0))
FEATURE_THRESH = float(os.environ.get("FEATURE_THRESH", 1.0))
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
        most_critical_feature = "Unknown"

        if is_anom:
            # Find the index of the feature that deviated the most
            max_err_idx = np.argmax(feature_errors)
            most_critical_feature = NUMERIC_COLS[max_err_idx].replace("_", " ").title()
            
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
                # Professional Medical Alert Message
                message = (
                    f"🚨 HEALTHCARE CRITICAL ALERT 🚨\n\n"
                    f"Patient: {patient_name}\n"
                    f"Timeline: Record #{timestamp} (Time Elapsed: {timestamp}s)\n"
                    f"Primary Concern: Abnormal {most_critical_feature} detected.\n\n"
                    f"Clinical Observation: The system has detected a significant deviation in the patient's {most_critical_feature} "
                    f"from their historical baseline. Immediate clinical review is recommended.\n\n"
                    f"--- BEIHNS Blockchain-Enabled Healthcare System ---"
                )
                sns.publish(
                    TopicArn=SNS_TOPIC_ARN,
                    Message=message,
                    Subject=f"CRITICAL VITAL ALERT: {patient_name}"
                )
                logger.info(f"SNS alert sent for {patient_name} at index {timestamp}")
            except Exception as e:
                logger.error(f"Failed to send SNS alert: {e}")

        result = {
            "score": score,
            "is_anomaly": bool(is_anom),
            "triggered_features": triggered_features,
            "timestamp": timestamp,
            "most_critical": most_critical_feature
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