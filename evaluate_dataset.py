import os
import subprocess
import json
import csv

DATASET = "/mnt/c/KAVIYA/minor project/SmartContractAuditor/dataset"
RESULT_FILE = "../reports/evaluation.csv"

def run_pipeline(contract):

    cmd = ["python3", "app.py", contract]

    env = os.environ.copy()
    env["SKIP_EXPLANATION"] = "1"

    subprocess.run(cmd, env=env)


def run_slither(contract):

    result = subprocess.run(
        ["slither", contract],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    return result.stdout


def vulnerability_exists(slither_output):

    keywords = [
        "Reentrancy",
        "overflow",
        "unchecked",
        "access control",
        "low level call"
    ]

    for k in keywords:
        if k.lower() in slither_output.lower():
            return True

    return False


results = []

for root, dirs, files in os.walk(DATASET):

    for file in files:

        if file.endswith(".sol"):

            path = os.path.join(root, file)

            print("\nProcessing:", file)

            run_pipeline(path)

            fixed_contract = f"reports/{file.replace('.sol','')}_fixed.sol"

            if not os.path.exists(fixed_contract):

                results.append([file, "No Fix Generated", "Failed"])
                continue

            slither_out = run_slither(fixed_contract)

            if vulnerability_exists(slither_out):

                results.append([file, "Fix Attempted", "Failed"])

            else:

                results.append([file, "Fix Attempted", "Success"])


with open(RESULT_FILE, "w", newline="") as f:

    writer = csv.writer(f)

    writer.writerow(["Contract", "Repair Attempt", "Status"])

    writer.writerows(results)

print("\n✅ Evaluation completed")
print("Results saved to:", RESULT_FILE)