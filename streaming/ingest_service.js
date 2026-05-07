const fs = require('fs');
const { parse } = require('csv-parse');
const { Kafka } = require('kafkajs');
const axios = require('axios');

const KAFKA_BOOTSTRAP = process.env.KAFKA_BOOTSTRAP || 'localhost:9092';
const KAFKA_TOPIC = process.env.KAFKA_TOPIC || 'patient-stream';
const CONSENT_API = process.env.CONSENT_API || 'http://localhost:5000/verify-consent';
const MOCK_WALLET = '0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC';

const kafka = new Kafka({
  clientId: 'ingest-service',
  brokers: [KAFKA_BOOTSTRAP]
});

const producer = kafka.producer();

async function run() {
  console.log('\n==========================================================');
  console.log('🛡️  [INGESTION LAYER - STANDBY MODE]');
  console.log('==========================================================');
  console.log(`📡 MONITORING FOR PATIENT: ${MOCK_WALLET}`);
  console.log('⏳ STATUS: Waiting for On-Chain Privacy Consent...');
  console.log('----------------------------------------------------------\n');


  let consented = false;
  let patientName = "Unknown";
  const sessionStartTime = Date.now(); // Mark the exact time this service started

  while (!consented) {
    try {
      // Pass 'since' parameter to ignore old records in MongoDB
      const response = await axios.get(`${CONSENT_API}/${MOCK_WALLET}?since=${sessionStartTime}`);
      
      if (response.data.success && response.data.consent) {
        consented = true;
        patientName = response.data.patientName || "Unknown";
        console.log('✅ [PRIVACY KEY UNLOCKED]');
        console.log('🔗 Verified FRESH On-Chain Consent Record Found.');
        console.log(`👤 Patient Identity: ${patientName}`);
      } else {
        // Still waiting...
        await new Promise(resolve => setTimeout(resolve, 2000));
      }
    } catch (err) {
      console.error('Connection to backend failed. Retrying...');
      await new Promise(resolve => setTimeout(resolve, 3000));
    }
  }

  // Connect to Kafka only after we have the key
  console.log('\n🚀 [IGNITION] Starting Real-Time Kafka Stream...');
  await producer.connect();
  console.log('Connected to Kafka cluster at', KAFKA_BOOTSTRAP);


  const stream = fs.createReadStream('streaming/patient_case.csv')
    .pipe(parse({ columns: true, trim: true }));

  console.log('\n📈 [STREAMING VITALS] Reading Simulation Data...');

  for await (const row of stream) {
    try {
      // Inject patient name into each record
      row.patient_name = patientName;

      await producer.send({
        topic: KAFKA_TOPIC,
        messages: [{ value: JSON.stringify(row) }],
      });
      console.log(`  -> Record Pushed [HR: ${row.heart_rate}, O2: ${row.spo2}]`);


      await new Promise(resolve => setTimeout(resolve, 1000));
    } catch (err) {
      console.error('Streaming Error:', err.message);
    }
  }

  console.log('\n🏁 [STREAM COMPLETE]');
  await producer.disconnect();
}

run().catch(console.error);
