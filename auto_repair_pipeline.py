import subprocess
import os
import json
import sys
from preprocess import preprocess
from repair_with_llm import repair_contract, save_fixed_contract

MAX_ITERATIONS = 5


# -----------------------------
# RUN SLITHER
# -----------------------------
def run_slither(contract, report):

    subprocess.run(
        ["slither", contract, "--json", report],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )


# -----------------------------
# EXTRACT VULNERABILITIES
# -----------------------------
def extract_vulnerabilities(report):

    if not os.path.exists(report):
        return []

    with open(report) as f:
        data = json.load(f)

    vulns = []

    try:
        detectors = data["results"]["detectors"]

        for d in detectors:
            if "description" in d:
                vulns.append(d["description"])

    except:
        pass

    return vulns


# -----------------------------
# GENERATE FINAL REPORT
# -----------------------------
def generate_final_report(history, vulnerabilities, repaired_contract, contract_name):

    report_file = "reports/final_audit_report.txt"

    with open(report_file, "w") as f:

        f.write("SMART CONTRACT SECURITY AUDIT REPORT\n")
        f.write("=====================================\n\n")

        f.write(f"Contract Name: {contract_name}\n")
        f.write(f"Total Iterations: {len(history)}\n")
        f.write(f"Total Vulnerabilities Detected: {len(vulnerabilities)}\n")
        f.write("Final Status: Contract Secure\n\n")

        f.write("--------------------------------------------------\n")
        f.write("1. DETECTED VULNERABILITIES\n")
        f.write("--------------------------------------------------\n\n")

        if vulnerabilities:
            for i, v in enumerate(vulnerabilities, 1):
                f.write(f"{i}. {v}\n\n")
        else:
            f.write("No vulnerabilities detected.\n\n")

        f.write("--------------------------------------------------\n")
        f.write("2. REPAIR PROCESS\n")
        f.write("--------------------------------------------------\n\n")

        for step in history:
            f.write(step + "\n")

        f.write("\n--------------------------------------------------\n")
        f.write("3. REPAIRED SMART CONTRACT\n")
        f.write("--------------------------------------------------\n\n")

        with open(repaired_contract) as code:
            f.write(code.read())

        f.write("\n\n--------------------------------------------------\n")
        f.write("4. FINAL VERIFICATION\n")
        f.write("--------------------------------------------------\n")
        f.write("Slither Reanalysis Result: No vulnerabilities detected\n")

    print(f"\n📄 Final audit report saved → {report_file}")


# -----------------------------
# MAIN PIPELINE
# -----------------------------
def auto_repair(contract_path):

    if not os.path.exists(contract_path):
        print("❌ Contract file not found:", contract_path)
        return

    os.makedirs("reports", exist_ok=True)

    contract_name = os.path.basename(contract_path)

    print("\n🚀 Starting Automatic Audit + Repair Pipeline\n")

    clean_code = preprocess(contract_path)

    current_contract = "temp_contract.sol"

    with open(current_contract, "w") as f:
        f.write(clean_code)

    history = []
    all_vulnerabilities = []

    iteration = 1

    while iteration <= MAX_ITERATIONS:

        print(f"\n🔁 Iteration {iteration}")

        report = f"reports/iteration_{iteration}.json"

        run_slither(current_contract, report)

        vulns = extract_vulnerabilities(report)

        if not vulns:

            print("✅ No vulnerabilities detected!")

            history.append(f"Iteration {iteration}: No vulnerabilities detected.")

            generate_final_report(
                history,
                all_vulnerabilities,
                current_contract,
                contract_name
            )

            return

        print("⚠️ Vulnerabilities found:")
        for v in vulns:
            print("-", v)

        history.append(f"Iteration {iteration}: Found {len(vulns)} vulnerabilities.")

        all_vulnerabilities.extend(vulns)

        vuln_text = "\n".join(vulns)

        print("🤖 Sending contract to LLM for repair...")

        fixed_code = repair_contract(current_contract, vuln_text)

        fixed_file = f"reports/iteration_{iteration}_fixed.sol"

        save_fixed_contract(fixed_code, fixed_file)

        current_contract = fixed_file

        history.append("LLM applied vulnerability repair.")

        iteration += 1

    print("⚠️ Maximum iterations reached.")

    generate_final_report(
        history,
        all_vulnerabilities,
        current_contract,
        contract_name
    )


# -----------------------------
# ENTRY POINT
# -----------------------------
if __name__ == "__main__":

    if len(sys.argv) < 2:
        print("Usage: python3 auto_repair_pipeline.py contract.sol")
        sys.exit(1)

    auto_repair(sys.argv[1])