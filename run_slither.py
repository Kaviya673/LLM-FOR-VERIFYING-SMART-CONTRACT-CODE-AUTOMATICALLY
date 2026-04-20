import os

def run_slither(contract_path):

    command = f"slither {contract_path} --json reports/slither_output.json"
    os.system(command)