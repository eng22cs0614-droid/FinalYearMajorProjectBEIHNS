import csv
import json
import time
from kafka import KafkaProducer

TOPIC = "patient-stream"
BOOTSTRAP = "localhost:9092"

producer = KafkaProducer(
    bootstrap_servers=BOOTSTRAP,
    value_serializer=lambda v: json.dumps(v).encode("utf-8")
)

print("Producer started...")

with open("streaming/patient_case.csv") as f:
    reader = csv.DictReader(f)
    for row in reader:
        print("Sending:", row)
        producer.send(TOPIC, row)
        producer.flush()
        time.sleep(0.5)

print("Finished sending data.")