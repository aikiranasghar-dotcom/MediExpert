# MediExpert – Medical Diagnosis Expert System

**Built with:** Python 3 | SWI-Prolog | Tkinter

MediExpert is a rule-based expert system that takes a patient's symptoms and shows possible medical conditions, matching symptoms, severity and general advice. The reasoning is done in **SWI-Prolog**, and the interface is built with **Python and Tkinter**.

> **Disclaimer:** This project is an educational prototype for learning knowledge representation and reasoning. It is **not** a medically validated tool and must not be used for real medical decisions. Match percentages show symptom overlap only, not medical probability. Always consult a qualified healthcare professional.

---

## Features

- Prolog knowledge base with **8 conditions**
- Symptom matching with a **40% threshold**
- Severity assessment: mild, moderate, severe
- Urgent warning for dangerous symptoms
- Age-based risk note (under 5 years or 65 and above)
- Modern Tkinter GUI:
  - categorized symptom chips with a selected counter
  - animated match rings
  - loading spinner (Prolog runs in a background thread, so the window never freezes)
  - severity meter, warning and age-note boxes
  - **Save Report** to export the result as a `.txt` file
- Automated test suite (20 tests)

## Conditions Covered

| # | Condition |
|---|-----------|
| 1 | Common Cold |
| 2 | Influenza |
| 3 | Allergic Rhinitis |
| 4 | Pharyngitis |
| 5 | Migraine |
| 6 | Gastroenteritis |
| 7 | Urinary Tract Infection (UTI) |
| 8 | Sinusitis |

## Tech Stack

| Part | Technology |
|------|------------|
| Reasoning engine | SWI-Prolog |
| Language | Python 3 |
| GUI | Tkinter |
| Python–Prolog link | `subprocess` + JSON |
| Testing | `unittest` |

## Project Structure

```text
MediExpert/
├── prolog/
│   ├── knowledge_base.pl      # diseases and their symptoms
│   ├── diagnosis_rules.pl     # matching and percentage rules
│   ├── severity_rules.pl      # severity levels and age risk note
│   ├── explanation.pl         # matching-symptom explanation
│   └── recommendations.pl     # advice and urgent warning
├── python/
│   ├── main.py                # entry point (starts the app)
│   ├── prolog_connector.py    # runs Prolog and returns JSON
│   └── gui.py                 # Tkinter interface
├── tests/
│   └── test_diagnosis.py      # automated tests
├── data/
└── README.md
```

## How It Works

1. The user selects symptoms in the GUI (name, age and gender are optional).
2. `gui.py` calls `run_diagnosis()` from `prolog_connector.py`.
3. The connector starts SWI-Prolog, loads the five `.pl` files and runs one query.
4. Prolog returns possible conditions, severity, warning and age note as JSON.
5. The GUI displays the results.

### Matching rule

For every disease:

```text
match % = (patient symptoms found in the disease) / (all symptoms of the disease) × 100
```

A disease is shown only if its match is **40% or higher**.

### Severity rules

Checked in this order:

| Level | Symptoms |
|-------|----------|
| Severe | `breathing_difficulty`, `chest_pain`, `unconsciousness`, `severe_dehydration` |
| Moderate | `high_fever`, `persistent_vomiting`, `severe_pain` |
| Mild | everything else |

Severe symptoms also trigger an urgent medical attention warning.

## Flow Diagram

```mermaid
flowchart TD
    A[User selects symptoms in the GUI] --> B[gui.py calls run_diagnosis]
    B --> C[prolog_connector.py starts SWI-Prolog]
    C --> D[Prolog loads the 5 rule files and runs one query]
    D --> E[Match percentage for each disease, 40% threshold]
    D --> F[Severity level and urgent warning]
    D --> G[Age risk note]
    E --> H[Results returned as JSON]
    F --> H
    G --> H
    H --> I[GUI shows conditions, severity and advice]
```

## Getting Started

### Requirements

- [Python 3.10+](https://www.python.org/downloads/) with Tkinter (included in the standard Windows installer)
- [SWI-Prolog](https://www.swi-prolog.org/Download.html) installed and added to your `PATH`

Check that Prolog works:

```bash
swipl --version
```

### Run

```bash
git clone <your-repository-url>
cd MediExpert
python python/main.py
```

To test only the Python–Prolog connection:

```bash
python python/prolog_connector.py
```

## Testing

```bash
python tests/test_diagnosis.py
```

The 20 tests cover:

- all 8 conditions (each reaches 100% with its own symptoms)
- the 40% threshold
- mild, moderate and severe severity
- the urgent warning
- the age note (child, older adult, normal age, no age)
- rejection of invalid symptom names and invalid age

## Sample Cases

| Symptoms | Result |
|----------|--------|
| Sneezing, Runny Nose, Cough | Common Cold 60%, Allergic Rhinitis 50%, Mild |
| Fever, Breathing Difficulty | No condition above 40%, **Severe** with urgent warning |
| High Fever, Cough (age 70) | **Moderate** with age note |

## Limitations

- Only 8 conditions and a small symptom list
- Percentages are symptom overlap, not probabilities
- All symptoms count equally (no weights)

## Future Improvements

- More conditions and symptoms
- Symptom weights
- Detailed explanation of why a condition was suggested
- PDF report export

## License

This project is for educational use. You can add a license file (for example MIT) if you want others to reuse the code.
