import json
import sys

def load_report(path):
    with open(path, "r") as f:
        return json.load(f)

def extract_findings(report):
    findings = []
1
    for item in report.get("results", {}).get("detectors", []):
        title = item.get("check", "")
        impact = item.get("impact", "")
        description = item.get("description", "")
        findings.append({
            "title": title,
            "impact": impact,
            "description": description
        })
    
    return findings

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python parse_slither_json.py path/to/report.json")
        sys.exit(1)

    report = load_report(sys.argv[1])
    findings = extract_findings(report)
    
    print(json.dumps(findings, indent=2))
