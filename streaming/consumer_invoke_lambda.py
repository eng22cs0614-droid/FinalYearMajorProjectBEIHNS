import os
import json
import logging
import requests
from kafka import KafkaConsumer
from collections import deque


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOPIC = os.environ.get("KAFKA_TOPIC", "patient-stream")
BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "localhost:9092")
LAMBDA_URL = os.environ.get("LAMBDA_URL", "http://localhost:9000/2015-03-31/functions/function/invocations")
GROUP_ID = os.environ.get("KAFKA_GROUP_ID", "vitals-consumer-group")

NUMERIC_COLS = [
    "heart_rate",
    "spo2",
    "bp_sys",
    "bp_dia",
    "resp_rate",
    "temp_c"
]

SEQ_LEN = 32

logger.info(f"Consumer started. Connecting to {BOOTSTRAP}...")

consumer = KafkaConsumer(
    TOPIC,
    bootstrap_servers=BOOTSTRAP,
    auto_offset_reset="latest",
    enable_auto_commit=True,
    group_id=GROUP_ID,
    value_deserializer=lambda m: json.loads(m.decode("utf-8"))
)

window = deque(maxlen=SEQ_LEN)
previous_state = False  

print("Monitoring stream...\n")

for msg in consumer:
    data = msg.value

    vals = [float(data.get(k, 0)) for k in NUMERIC_COLS]
    window.append(vals)

    if len(window) == SEQ_LEN:
        payload = {
            "window": list(window),
            "previous_state": previous_state,
            "timestamp": data.get("timestamp", "unknown"),
            "patient_name": data.get("patient_name", "Unknown")
        }

        try:
            response = requests.post(LAMBDA_URL, json=payload)
            
            # If the Brain returns an error, let's see what it is
            if response.status_code != 200:
                print(f"❌ Brain Error ({response.status_code}): {response.text}")
                continue

            outer = response.json()
            result = json.loads(outer["body"])

            current_state = result.get("is_anomaly")

            if current_state and not previous_state:
                timestamp = data.get("timestamp", "unknown")
                most_critical = result.get("most_critical", "Unknown")

                logger.warning(
                    f"\n🚨 [CRITICAL ALERT] Anomaly detected at Record #{timestamp}!"
                )
                logger.warning(f"   Primary Trigger: Abnormal {most_critical}\n")

            previous_state = current_state

        except Exception as e:
            print(f"Error calling Brain: {e}")