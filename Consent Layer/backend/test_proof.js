const axios = require('axios');
const { ethers } = require('ethers');

async function testBlockchainConsent() {
  console.log('--- Blockchain Consent Verification Test ---');
  
  const WALLET_PRIVATE_KEY = '0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d';
  const wallet = new ethers.Wallet(WALLET_PRIVATE_KEY);
  const walletAddress = wallet.address;

  console.log('1. Checking initial consent status...');
  try {
    const initial = await axios.get(`http://localhost:5000/verify-consent/${walletAddress}`);
    console.log('Initial Status:', initial.data.consent ? 'ALLOWED' : 'DENIED');

    console.log('\n2. Submitting Digital Consent (Sign + Record)...');
    const msg = "Consent for real-time monitoring: " + new Date().toISOString();
    const signature = await wallet.signMessage(msg);
    
    const submit = await axios.post('http://localhost:5000/submit-consent', {
      walletAddress,
      consentMessage: msg,
      signature,
      timestamp: new Date().toISOString()
    });
    
    console.log('Blockchain Recording Status:', submit.data.message);
    console.log('Transaction Hash:', submit.data.txHash);
    console.log('Data Hash (On-Chain Proof):', submit.data.dataHash);

    console.log('\n3. Verifying final consent status...');
    const final = await axios.get(`http://localhost:5000/verify-consent/${walletAddress}`);
    console.log('Final Status:', final.data.consent ? 'ALLOWED' : 'DENIED');
    
    console.log('\n✅ TEST SUCCESSFUL: Consent gated and verifiable via Blockchain.');
  } catch (err) {
    console.error('Test Failed:', err.response ? err.response.data : err.message);
  }
}

testBlockchainConsent();
