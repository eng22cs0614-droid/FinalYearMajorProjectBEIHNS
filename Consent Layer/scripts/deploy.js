const { ethers } = require("hardhat");

async function main() {
  const ConsentRegistry = await ethers.getContractFactory("ConsentRegistry");

  const contract = await ConsentRegistry.deploy();

 
  await contract.waitForDeployment();

  console.log(
    "ConsentRegistry deployed to:",
    await contract.getAddress()
  );
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});