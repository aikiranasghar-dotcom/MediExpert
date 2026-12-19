import subprocess
import json
import re
from pathlib import Path


# Project directories
PROJECT_DIR = Path(__file__).resolve().parent.parent
PROLOG_DIR = PROJECT_DIR / "prolog"


# Prolog files
PROLOG_FILES = [
    "knowledge_base.pl",
    "diagnosis_rules.pl",
    "severity_rules.pl",
    "explanation.pl",
    "recommendations.pl"
]


def run_diagnosis(patient_symptoms, age=None):

    # Validate symptom names
    for symptom in patient_symptoms:
        if not re.fullmatch(r"[a-z_]+", symptom):
            raise ValueError("Invalid symptom name.")

    symptoms = "[" + ",".join(patient_symptoms) + "]"

    # Optional age (used for the age-risk note)
    if age is None:
        age_goal = 'AgeNote = ""'
    else:
        age = int(age)
        if not 0 <= age <= 120:
            raise ValueError("Invalid age.")
        age_goal = f'(age_risk_note({age}, AgeNote) -> true ; AgeNote = "")'

    # Prolog query
    query = f"""
    use_module(library(http/json)),
    (assess_severity({symptoms}, Severity) -> true ; Severity = unknown),
    (get_urgent_warning({symptoms}, Warning) -> true ; Warning = ""),
    {age_goal},
    findall(
        _{{disease: D, percentage: P, symptoms: Matches, advice: Advice}},
        (
            possible_diagnosis({symptoms}, D, P),
            matching_symptoms(D, {symptoms}, Matches),
            get_recommendation(D, Advice)
        ),
        Results
    ),
    json_write_dict(
        current_output,
        _{{results: Results, severity: Severity, warning: Warning, age_note: AgeNote}}
    ),
    nl
    """

    # Prepare SWI-Prolog command
    command = ["swipl", "-q"]

    for file in PROLOG_FILES:
        command.extend(["-s", str(PROLOG_DIR / file)])

    command.extend(["-g", query, "-t", "halt"])

    # Execute Prolog
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=15
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr)

    return json.loads(result.stdout.strip())


# Test the connector
if __name__ == "__main__":

    symptoms = ["sneezing", "runny_nose", "cough"]

    output = run_diagnosis(symptoms)

    print("\nMediExpert Diagnosis Results:")
    print(json.dumps(output, indent=4))