# BEIHNS: Blockchain-Enabled Intelligent Healthcare Notification System

A sophisticated healthcare anomaly detection system that enforces patient data privacy using a Blockchain Consent Layer.

## Core Features
- **Blockchain Consent Layer**: Ethereum-based (Hardhat) consent recording for patient data access.
- **Gated Ingestion**: Real-time data streaming (Kafka) that idles until on-chain consent is verified.
- **Intelligent Detection**: ML-based anomaly detection for vital signs.
- **Real-time Alerts**: Automated AWS SNS notifications triggered by detected anomalies.

## Tech Stack
- **Blockchain**: Solidity, Ethers.js, Hardhat
- **Backend**: Node.js, Express, MongoDB (Docker)
- **Streaming**: Kafka, KafkaJS (Node), Kafka-Python
- **ML & Inference**: Python, AWS Lambda Runtime (Docker)
- **Frontend**: HTML5, Vanilla CSS, MetaMask Integration

## Getting Started
Refer to the documentation for setup and execution order.
