import json
import os
from repair_with_llm import repair_contract, save_fixed_contract

print("\n🚀 Starting Smart Contract Repair Test\n")

# Paths
slither_report = "../reports/integer_overflow_1_slither.json"
contract_path = "temp_cleaned.sol"
output_path = "fixed_contract.sol"

# -------------------------------------------------
# Step 1: Check required files
# -------------------------------------------------
if not os.path.exists(slither_report):
    print(f"❌ Slither report not found: {slither_report}")
    exit()

if not os.path.exists(contract_path):
    print(f"❌ Contract file not found: {contract_path}")
    exit()

print("📂 Files verified")
print(f"   Slither report : {slither_report}")
print(f"   Contract file  : {contract_path}\n")

# -------------------------------------------------
# Step 2: Load Slither report
# -------------------------------------------------
print("📊 Loading Slither report...")

try:
    with open(slither_report, "r", encoding="utf-8") as f:
        data = json.load(f)
except Exception as e:
    print("❌ Failed to read Slither JSON:", e)
    exit()

print("✅ Slither report loaded successfully\n")

# -------------------------------------------------
# Step 3: Extract vulnerabilities
# -------------------------------------------------
print("🔎 Extracting vulnerabilities...\n")

vulnerabilities = []

try:
    detectors = data.get("results", {}).get("detectors", [])

    for detector in detectors:
        desc = detector.get("description")
        if desc:
            vulnerabilities.append(desc)

except Exception as e:
    print("❌ Error parsing Slither JSON:", e)
    exit()

if not vulnerabilities:
    print("⚠️ No vulnerabilities found in report")
    exit()

print(f"✅ Found {len(vulnerabilities)} vulnerability(s):\n")

for i, vuln in enumerate(vulnerabilities, 1):
    print(f"{i}. {vuln}\n")

# Combine vulnerabilities for LLM input
vulnerability_text = "\n".join(vulnerabilities)

# -------------------------------------------------
# Step 4: Send to LLM for repair
# -------------------------------------------------
print("🤖 Sending contract to LLM for automatic repair...\n")

fixed_code = repair_contract(contract_path, vulnerability_text)

if not fixed_code:
    print("❌ LLM did not return repaired code")
    exit()

# -------------------------------------------------
# Step 5: Save repaired contract
# -------------------------------------------------
save_fixed_contract(fixed_code, output_path)

# -------------------------------------------------
# Step 6: Show preview
# -------------------------------------------------
print("\n📄 Repaired Contract Preview:\n")
print("-" * 60)
print(fixed_code[:500])   # preview first 500 characters
print("-" * 60)

print("\n✅ Repair completed successfully!\n")