import subprocess
import re

def load_contract(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()

def remove_comments(code):
    code = re.sub(r'/\*.*?\*/', '', code, flags=re.S)
    code = re.sub(r'//.*', '', code)
    return code

def normalize_whitespace(code):
    lines = [ln.rstrip() for ln in code.splitlines() if ln.strip() != ""]
    return "\n".join(lines)

def validate_with_solc(path):
    result = subprocess.run(
        ["solc", "--bin", path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    return result.returncode == 0

def preprocess(path):
    try:
        code = load_contract(path)
        code = remove_comments(code)
        code = normalize_whitespace(code)

        # ✅ Only validation (NO JSON parsing)
        if not validate_with_solc(path):
            print("⚠️ Warning: Solidity compilation issue detected")

        return code

    except Exception as e:
        print(f"⚠️ Preprocessing error: {e}")
        return load_contract(path)