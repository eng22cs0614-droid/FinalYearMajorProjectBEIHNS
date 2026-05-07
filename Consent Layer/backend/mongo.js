const mongoose = require("mongoose");

mongoose.connect("mongodb://127.0.0.1:27017/consent_db");

const consentSchema = new mongoose.Schema({
  walletAddress: String,
  encryptedConsent: String,
  signature: String,
  timestamp: String,
  createdAt: {
    type: Date,
    default: Date.now,
  },
});

const Consent = mongoose.model("Consent", consentSchema);

module.exports = {
  mongoose,
  Consent,
};