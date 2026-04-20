import subprocess
import json
import sys
import os
import re

from preprocess import preprocess
from repair_with_llm import repair_contract, save_fixed_contract

# -----------------------------
# UTILITIES
# -----------------------------
def fail(msg):
    print(f"❌ {msg}")
    sys.exit(0)

def warn(msg):
    print(f"⚠️ {msg}")

def info(msg):
    print(f"ℹ️ {msg}")

# -----------------------------
# SOLC VERSION HANDLING
# -----------------------------
def detect_solidity_version(code):
    match = re.search(r"pragma solidity\s+\^?([0-9]+\.[0-9]+\.[0-9]+)", code)
    return match.group(1) if match else None

def normalize_version(version):
    if version.startswith("0.4"):
        return "0.4.26"
    elif version.startswith("0.5"):
        return "0.5.17"
    elif version.startswith("0.6"):
        return "0.6.12"
    elif version.startswith("0.7"):
        return "0.7.6"
    else:
        return "0.8.0"

def switch_solc(version):
    try:
        subprocess.run(
            ["solc-select", "use", version],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True
        )
        info(f"Using solc {version}")
    except:
        warn(f"Could not switch to solc {version}")

# -----------------------------
# SLITHER ANALYSIS
# -----------------------------
def run_slither(in_file, out_json):
    cmd = ["slither", in_file, "--json", out_json]

    result = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    if os.path.exists(out_json) and os.path.getsize(out_json) > 0:
        print("✅ Slither analysis completed")
        return True, ""

    print("❌ Slither failed")
    return False, result.stderr

# -----------------------------
# EXTRACT VULNERABILITIES
# -----------------------------
def extract_vulnerabilities(slither_json):
    with open(slither_json, "r") as f:
        data = json.load(f)

    vulnerabilities = []

    IGNORE_KEYWORDS = [
        "solc version",
        "version constraint",
        "naming convention",
        "mixedcase",
        "low level call"
    ]

    try:
        detectors = data["results"]["detectors"]

        for d in detectors:
            desc = d.get("description", "").lower()
            severity = d.get("impact", "").lower()

            # ✅ Only keep REAL vulnerabilities
            if severity in ["high", "medium"] and not any(k in desc for k in IGNORE_KEYWORDS):
                vulnerabilities.append(d["description"])

    except:
        pass

    return vulnerabilities

# -----------------------------
# VALIDATE SOLIDITY
# -----------------------------
def is_valid_solidity(path):
    result = subprocess.run(
        ["solc", "--bin", path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    return result.returncode == 0

# -----------------------------
# FINAL REPORT
# -----------------------------
def generate_final_report(history, final_contract, status, base,
                          initial_vuln_count, final_vuln_count, success_rate):

    report_file = f"reports/{base}_final_audit.txt"

    with open(report_file, "w") as f:
        f.write("SMART CONTRACT FINAL AUDIT REPORT\n")
        f.write("====================================\n\n")

        # -----------------------------
        # SUMMARY
        # -----------------------------
        f.write("SUMMARY\n")
        f.write("------------------------------------\n")
        f.write(f"Total Iterations: {len(history)}\n")
        f.write(f"Final Status: {status}\n\n")

        # -----------------------------
        # METRICS
        # -----------------------------
        f.write("METRICS\n")
        f.write("------------------------------------\n")
        f.write(f"Initial Vulnerabilities: {initial_vuln_count}\n")
        f.write(f"Final Vulnerabilities: {final_vuln_count}\n")
        f.write(f"Repair Success Rate: {success_rate:.2f}%\n\n")

        # -----------------------------
        # DETAILS
        # -----------------------------
        f.write("DETAILED ANALYSIS\n")
        f.write("------------------------------------\n")

        for h in history:
            f.write(f"\nIteration {h['iteration']}:\n")
            if h["vulnerabilities"]:
                for v in h["vulnerabilities"]:
                    f.write(f"- {v}\n")
            else:
                f.write("No vulnerabilities\n")

        # -----------------------------
        # FINAL CONTRACT
        # -----------------------------
        f.write("\nFINAL REPAIRED CONTRACT\n")
        f.write("------------------------------------\n\n")

        with open(final_contract) as code:
            f.write(code.read())

    print(f"📄 Final report generated → {report_file}")

# -----------------------------
# MAIN PIPELINE
# -----------------------------
def main(sol_path):

    if not os.path.exists(sol_path):
        fail(f"Solidity file not found: {sol_path}")

    os.makedirs("reports", exist_ok=True)

    base = os.path.splitext(os.path.basename(sol_path))[0]

    print("\n=== PHASE A: PREPROCESSING ===")

    clean_code = preprocess(sol_path)

    temp_file = "temp_cleaned.sol"
    with open(temp_file, "w") as f:
        f.write(clean_code)

    current_contract = temp_file

    # Compiler setup
    pragma = detect_solidity_version(clean_code)
    if pragma:
        switch_solc(normalize_version(pragma))
    else:
        warn("No pragma found — using default solc")

    # -----------------------------
    # ITERATIVE LOOP
    # -----------------------------
    MAX_ITERATIONS = 3
    iteration = 1
    history = []

    # ✅ METRICS VARIABLES
    initial_vuln_count = 0

    while iteration <= MAX_ITERATIONS:
        print(f"\n🔁 Iteration {iteration}")

        slither_json = f"reports/{base}_iter_{iteration}.json"
        success, error_msg = run_slither(current_contract, slither_json)

        # ❌ SLITHER FAILED
        if not success:
            print(f"❌ Slither failed. Error:\n{error_msg}")

            warn("Sending compilation error to LLM...")
            fixed_code = repair_contract(current_contract, [error_msg], iteration)

            if not fixed_code:
                warn("⚠️ LLM failed — skipping iteration")
                iteration += 1
                continue

            fixed_path = f"reports/{base}_fixed_{iteration}.sol"
            save_fixed_contract(fixed_code, fixed_path)

            if not is_valid_solidity(fixed_path):
                warn(f"⚠️ Invalid Solidity after LLM (iteration {iteration})")
                iteration += 1
                continue

            current_contract = fixed_path
            iteration += 1
            continue

        # ✅ VULNERABILITY EXTRACTION
        vulnerabilities = extract_vulnerabilities(slither_json)

        # ✅ STORE INITIAL COUNT
        if iteration == 1:
            initial_vuln_count = len(vulnerabilities)

        print("\n🔍 Vulnerabilities Found:")
        if vulnerabilities:
            for i, v in enumerate(vulnerabilities, 1):
                print(f"{i}. {v[:150]}...")
        else:
            print("None")

        history.append({
            "iteration": iteration,
            "vulnerabilities": vulnerabilities
        })

        # ✅ SECURE CASE
        if not vulnerabilities:
            print("\n🎉 SUCCESS: Contract is SECURE!")
            break

        # 🔧 LLM REPAIR
        warn("Repairing vulnerabilities with LLM...")
        fixed_code = repair_contract(current_contract, vulnerabilities, iteration)

        if not fixed_code:
            warn("⚠️ LLM failed — continuing...")
            iteration += 1
            continue

        fixed_path = f"reports/{base}_fixed_{iteration}.sol"
        save_fixed_contract(fixed_code, fixed_path)

        # 🔥 VALIDATION STEP
        if not is_valid_solidity(fixed_path):
            warn(f"⚠️ Invalid Solidity after LLM (iteration {iteration})")
            iteration += 1
            continue

        current_contract = fixed_path
        iteration += 1

    # -----------------------------
    # FINAL STATUS + METRICS
    # -----------------------------
    final_vuln_count = len(history[-1]["vulnerabilities"]) if history else 0

    if initial_vuln_count > 0:
        success_rate = ((initial_vuln_count - final_vuln_count) / initial_vuln_count) * 100
    else:
        success_rate = 100

    final_status = "SECURE" if final_vuln_count == 0 else "NOT SECURE"

    # -----------------------------
    # PRINT METRICS
    # -----------------------------
    print("\n📊 METRICS")
    print("------------------------------------")
    print(f"Initial Vulnerabilities : {initial_vuln_count}")
    print(f"Final Vulnerabilities   : {final_vuln_count}")
    print(f"Repair Success Rate     : {success_rate:.2f}%")

    # -----------------------------
    # FINAL REPORT
    # -----------------------------
    print("\n=== PHASE FINAL: REPORT GENERATION ===")

    generate_final_report(
        history,
        current_contract,
        final_status,
        base,
        initial_vuln_count,
        final_vuln_count,
        success_rate
    )

    print(f"\n✅ FINAL STATUS: {final_status}")
    print("✅ FULL AUTO-REPAIR PIPELINE COMPLETE")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 src/app.py <contract.sol>")
        sys.exit(1)

    main(sys.argv[1])