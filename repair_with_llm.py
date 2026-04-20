import subprocess
import re
import os

# -----------------------------
# BASIC RULE-BASED FIXES
# -----------------------------
def apply_basic_fixes(code):
    # Fix deprecated throw
    code = code.replace("throw", "revert()")

    # Fix now → block.timestamp
    code = code.replace("now", "block.timestamp")

    # Fix low-level call (basic pattern)
    code = re.sub(
        r"msg\.sender\.call\.value\((.*?)\)\(\)",
        r"msg.sender.transfer(\1)",
        code
    )

    return code


# -----------------------------
# FILTER IMPORTANT VULNERABILITIES
# -----------------------------
def filter_vulnerabilities(vulnerabilities):
    priority_keywords = [
        "reentrancy",
        "overflow",
        "underflow",
        "call.value",
        "send",
        "timestamp"
    ]

    filtered = [
        v for v in vulnerabilities
        if any(k in v.lower() for k in priority_keywords)
    ]

    if not filtered:
        filtered = vulnerabilities[:1]

    return filtered[:2]


# -----------------------------
# MAIN REPAIR FUNCTION
# -----------------------------
def repair_contract(contract_path, vulnerabilities, iteration):

    with open(contract_path, "r") as f:
        code = f.read()

    # -----------------------------
    # APPLY RULE-BASED FIX FIRST
    # -----------------------------
    code = apply_basic_fixes(code)

    # -----------------------------
    # LIMIT INPUT SIZE
    # -----------------------------
    MAX_CODE_LENGTH = 2000
    code = code[:MAX_CODE_LENGTH]

    # -----------------------------
    # FILTER VULNERABILITIES
    # -----------------------------
    filtered_vulns = filter_vulnerabilities(vulnerabilities)
    vuln_text = "\n".join(filtered_vulns) if filtered_vulns else "No vulnerabilities listed"

    # -----------------------------
    # PROMPT
    # -----------------------------
    prompt = f"""
You are a Solidity security expert.

STRICT RULES:
- Output ONLY Solidity code
- NO explanations
- NO markdown
- MUST compile
- KEEP SAME Solidity version
- DO NOT change structure unnecessarily

CRITICAL:
- Fix vulnerabilities ONLY
- DO NOT add new libraries like SafeMath unless already present
- DO NOT invent syntax

Errors:
{vuln_text}

Code:
{code}
"""

    # -----------------------------
    # RUN LLM
    # -----------------------------
    try:
        result = subprocess.run(
            ["ollama", "run", "phi3"],
            input=prompt,
            text=True,
            capture_output=True,
            timeout=180   # ✅ FIXED
        )
    except subprocess.TimeoutExpired:
        print("❌ LLM repair timed out")
        return None

    fixed_code = result.stdout.strip()

    # -----------------------------
    # CLEAN OUTPUT
    # -----------------------------
    fixed_code = fixed_code.replace("```solidity", "").replace("```", "").strip()

    fixed_code = ''.join(c for c in fixed_code if c.isprintable())

    match = re.search(r"(pragma solidity[\s\S]+)", fixed_code)
    if match:
        fixed_code = match.group(1)
    else:
        print("⚠️ Invalid Solidity output (no pragma found)")
        return None

    if "}" in fixed_code:
        fixed_code = fixed_code[:fixed_code.rfind("}") + 1]

    # -----------------------------
    # PRAGMA VERSION LOCK
    # -----------------------------
    match = re.search(r"pragma solidity\s+\^?([0-9]+\.[0-9]+\.[0-9]+)", code)
    if match:
        original_version = match.group(1)
        fixed_code = re.sub(
            r"pragma solidity\s+[^;]+;",
            f"pragma solidity ^{original_version};",
            fixed_code
        )

    # -----------------------------
    # STRUCTURE VALIDATION
    # -----------------------------
    if not any(x in fixed_code for x in ["contract", "library", "interface"]):
        print("⚠️ Invalid Solidity structure detected")
        return None

    # -----------------------------
    # SAVE DEBUG OUTPUT
    # -----------------------------
    os.makedirs("reports", exist_ok=True)
    debug_file = f"reports/debug_llm_output_iter{iteration}.sol"

    with open(debug_file, "w") as f:
        f.write(fixed_code)

    print(f"💾 LLM output saved → {debug_file}")

    return fixed_code


# -----------------------------
# SAVE FIXED CONTRACT
# -----------------------------
def save_fixed_contract(fixed_code, path):
    with open(path, "w") as f:
        f.write(fixed_code)


# -----------------------------
# VALIDATION FUNCTION
# -----------------------------
def is_valid_solidity(file_path):
    result = subprocess.run(
        ["solc", "--bin", file_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    return result.returncode == 0