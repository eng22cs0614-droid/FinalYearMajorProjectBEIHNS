const axios = require('axios');
const { ethers } = require('ethers');

// Mock data for demo
const WALLET_PRIVATE_KEY = '0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d'; // Hardhat Account #1
const wallet = new ethers.Wallet(WALLET_PRIVATE_KEY);

const consentData = {
  walletAddress: wallet.address,
  consentMessage: "I, Patient Alpha, consent to real-time vitals monitoring for clinical judgment.",
  timestamp: new Date().toISOString()
};

async function submitMock() {
  console.log('--- Submitting Mock Consent ---');
  console.log('Wallet Address:', wallet.address);

  // Signing as the patient
  const signature = await wallet.signMessage(consentData.consentMessage);
  console.log('Message Signed. Signature created.');

  const payload = {
    ...consentData,
    signature: signature
  };

  try {
    const response = await axios.post('http://localhost:5000/submit-consent', payload);
    console.log('Response from Backend:', response.data);
    console.log('\n✅ Consent successfully recorded on Blockchain and MongoDB.');
    console.log('The Ingest Service will now allow streaming for this patient.');
  } catch (err) {
    console.error('Submission failed:', err.response ? err.response.data : err.message);
  }
}

submitMock();
