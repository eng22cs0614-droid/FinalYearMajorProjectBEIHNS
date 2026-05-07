const express = require("express");
const crypto = require("crypto");
const cors = require("cors");
const { ethers } = require("ethers");
const { Consent } = require("./mongo");

const app = express();
app.use(cors());
app.use(express.json());

// --- Blockchain Config ---
const PROVIDER_URL = "http://localhost:8545";
const PRIVATE_KEY = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"; // Hardhat Account #0
const CONTRACT_ADDRESS = "0x5FbDB2315678afecb367f032d93F642f64180aa3";
const CONTRACT_ABI = [
  "function recordConsent(address signer, bytes signature, bytes32 dataHash, string ipfsCid) external returns (uint256)",
  "event ConsentRecorded(uint256 indexed id, address indexed signer, uint256 timestamp, bytes32 dataHash, string ipfsCid)"
];

const provider = new ethers.JsonRpcProvider(PROVIDER_URL);
const wallet = new ethers.Wallet(PRIVATE_KEY, provider);
const contract = new ethers.Contract(CONTRACT_ADDRESS, CONTRACT_ABI, wallet);


const ENCRYPTION_KEY = crypto
  .createHash("sha256")
  .update("super-secret-key-for-demo")
  .digest();

const IV_LENGTH = 16; // AES block size

// Encrypt function
function encrypt(text) {
  const iv = crypto.randomBytes(IV_LENGTH);
  const cipher = crypto.createCipheriv("aes-256-cbc", ENCRYPTION_KEY, iv);

  let encrypted = cipher.update(text, "utf8", "hex");
  encrypted += cipher.final("hex");

  // Store IV + encrypted text together
  return iv.toString("hex") + ":" + encrypted;
}

// Decrypt function (MATCHES encrypt)
function decrypt(encryptedText) {
  const parts = encryptedText.split(":");

  const iv = Buffer.from(parts[0], "hex");
  const encrypted = parts[1];

  const decipher = crypto.createDecipheriv(
    "aes-256-cbc",
    ENCRYPTION_KEY,
    iv
  );

  let decrypted = decipher.update(encrypted, "hex", "utf8");
  decrypted += decipher.final("utf8");

  return decrypted;
}



app.post("/submit-consent", async (req, res) => {
  try {
    const { walletAddress, consentMessage, signature, timestamp } = req.body;

    if (!walletAddress || !consentMessage || !signature) {
      return res
        .status(400)
        .json({ success: false, error: "Missing fields" });
    }

    const encryptedConsent = encrypt(consentMessage);

    // 1. Store in MongoDB
    await Consent.create({
      walletAddress,
      encryptedConsent,
      signature,
      timestamp,
    });

    // 2. Register on Blockchain
    const dataHash = ethers.keccak256(ethers.toUtf8Bytes(consentMessage));
    const tx = await contract.recordConsent(walletAddress, signature, dataHash, "");
    const receipt = await tx.wait();

    console.log('\n==========================================================');
    console.log('🔗 [BLOCKCHAIN PROOF GENERATED]');
    console.log('==========================================================');
    console.log(`👤 Patient: ${walletAddress}`);
    console.log(`📜 Consent Hash: ${dataHash}`);
    console.log(`⚡ Transaction: ${receipt.hash}`);
    console.log(`📦 Status: Confirmed in Block #${receipt.blockNumber}`);
    console.log('==========================================================\n');

    res.json({
      success: true,
      message: "Consent stored securely in MongoDB and recorded on Blockchain",
      txHash: receipt.hash,
      blockNumber: receipt.blockNumber,
      dataHash: dataHash
    });
  } catch (err) {
    console.error(err);
    res.status(500).json({ success: false, error: "Server error" });
  }
});

app.get("/verify-consent/:walletAddress", async (req, res) => {
  try {
    const { walletAddress } = req.params;
    const consent = await Consent.findOne({ walletAddress });

    if (consent) {
      // Decrypt consent message to extract patient name
      let patientName = "Unknown";
      try {
        const decrypted = decrypt(consent.encryptedConsent);
        const nameMatch = decrypted.match(/^Patient Name:\s*(.+)/m);
        if (nameMatch) patientName = nameMatch[1].trim();
      } catch (e) {
        console.error("Failed to decrypt consent for name extraction:", e);
      }

      res.json({ success: true, consent: true, walletAddress, patientName });
    } else {
      res.json({ success: true, consent: false, message: "No consent found for this wallet" });
    }
  } catch (err) {
    console.error(err);
    res.status(500).json({ success: false, error: "Server error" });
  }
});



app.listen(5000, () => {
  console.log("Backend running on http://localhost:5000");
});




console.log(
  decrypt("ec1ec427f15bf858b543c3f6154bceab:62aad399ca3de323b500a0879fcba113c86e56b39718a503a7eb8faf4109cf84ad18736f58234395486ef6d24cff989601d2694699964bfd54dcfd2e99030229a81757e653273a7163aa3c8d0fb76110d91753550029f7a06e51356b94541d4f")
);