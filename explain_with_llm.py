import json
import sys
import subprocess

USE_OLLAMA = True  # set False if using HuggingFace


# ---------- OLLAMA VERSION ----------
def ask_ollama(prompt):
    cmd = ["ollama", "run", "mistral"]
    result = subprocess.run(cmd, input=prompt, text=True, stdout=subprocess.PIPE)
    return result.stdout


# ---------- HUGGINGFACE VERSION ----------
def ask_hf(prompt):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    model_name = "microsoft/phi-2"
    tok = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(model_name)

    inputs = tok(prompt, return_tensors="pt")
    outputs = model.generate(**inputs, max_new_tokens=4000)
    return tok.decode(outputs[0], skip_special_tokens=True)


# ----------- MAIN LOGIC --------------
def explain_findings(clean_json_path, out_path):

    with open(clean_json_path, "r") as f:
        findings = json.load(f)

    # ✅ Instead of 20–30 separate LLM calls → ONE SINGLE CALL
    big_prompt = f"""
You are a senior smart contract auditor.

Convert all Slither issues into a structured human-readable audit report.

For EACH issue give:
- Clear explanation
- Why it is dangerous
- Severity classification
- Recommended fix

Here are all the issues:

{json.dumps(findings, indent=2)}
"""

    response = ask_ollama(big_prompt) if USE_OLLAMA else ask_hf(big_prompt)

    # Save plain text report
    with open(out_path, "w") as f:
        f.write(response)

    print("Generated:", out_path)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 explain_with_llm.py <input_clean_json> <output_final_report>")
        sys.exit(1)

    explain_findings(sys.argv[1], sys.argv[2])
