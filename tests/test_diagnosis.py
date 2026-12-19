"""
MediExpert - Automated Tests
Run from the project folder:
    python tests/test_diagnosis.py
"""

import sys
import unittest
from pathlib import Path

# Make the python/ folder importable
PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "python"))

from prolog_connector import run_diagnosis  # type: ignore  # noqa: E402


def conditions(output):
    """Turn the results list into {disease: percentage}."""
    return {r["disease"]: float(r["percentage"]) for r in output["results"]}


class TestConditions(unittest.TestCase):
    """Each condition should come out at 100% for its own symptoms."""

    def test_common_cold(self):
        out = run_diagnosis(
            ["sneezing", "runny_nose", "sore_throat", "cough", "mild_fever"])
        found = conditions(out)
        self.assertAlmostEqual(found["common_cold"], 100)
        self.assertAlmostEqual(found["allergic_rhinitis"], 50)
        self.assertEqual(len(found), 2)
        self.assertEqual(out["severity"], "mild")

    def test_influenza(self):
        out = run_diagnosis(
            ["fever", "cough", "body_aches", "fatigue", "headache", "chills"])
        found = conditions(out)
        self.assertEqual(list(found), ["influenza"])
        self.assertAlmostEqual(found["influenza"], 100)

    def test_allergic_rhinitis(self):
        out = run_diagnosis(
            ["sneezing", "runny_nose", "itchy_eyes", "nasal_congestion"])
        found = conditions(out)
        self.assertAlmostEqual(found["allergic_rhinitis"], 100)
        self.assertAlmostEqual(found["common_cold"], 40)
        self.assertEqual(len(found), 2)

    def test_pharyngitis(self):
        out = run_diagnosis(
            ["sore_throat", "difficulty_swallowing", "fever",
             "swollen_lymph_nodes"])
        found = conditions(out)
        self.assertEqual(list(found), ["pharyngitis"])
        self.assertAlmostEqual(found["pharyngitis"], 100)

    def test_migraine(self):
        out = run_diagnosis(
            ["severe_headache", "nausea", "light_sensitivity",
             "sound_sensitivity"])
        found = conditions(out)
        self.assertEqual(list(found), ["migraine"])
        self.assertAlmostEqual(found["migraine"], 100)

    def test_gastroenteritis(self):
        out = run_diagnosis(
            ["diarrhea", "vomiting", "nausea", "stomach_pain", "fever"])
        found = conditions(out)
        self.assertEqual(list(found), ["gastroenteritis"])
        self.assertAlmostEqual(found["gastroenteritis"], 100)

    def test_uti(self):
        out = run_diagnosis(
            ["frequent_urination", "painful_urination", "cloudy_urine",
             "lower_abdominal_pain"])
        found = conditions(out)
        self.assertEqual(list(found), ["uti"])
        self.assertAlmostEqual(found["uti"], 100)

    def test_sinusitis(self):
        out = run_diagnosis(
            ["nasal_congestion", "facial_pain", "headache",
             "thick_nasal_discharge", "reduced_smell"])
        found = conditions(out)
        self.assertEqual(list(found), ["sinusitis"])
        self.assertAlmostEqual(found["sinusitis"], 100)


class TestThreshold(unittest.TestCase):
    def test_below_threshold_gives_no_results(self):
        # fever alone is only 17-25% for every disease (below 40%)
        out = run_diagnosis(["fever"])
        self.assertEqual(out["results"], [])


class TestSeverity(unittest.TestCase):
    def test_mild(self):
        out = run_diagnosis(["sneezing", "cough"])
        self.assertEqual(out["severity"], "mild")
        self.assertEqual(out["warning"], "")

    def test_moderate(self):
        out = run_diagnosis(["high_fever", "cough"])
        self.assertEqual(out["severity"], "moderate")
        self.assertEqual(out["warning"], "")

    def test_severe_and_urgent_warning(self):
        out = run_diagnosis(["fever", "breathing_difficulty"])
        self.assertEqual(out["severity"], "severe")
        self.assertIn("urgent medical attention", out["warning"])

    def test_each_severe_symptom(self):
        for symptom in ["breathing_difficulty", "chest_pain",
                        "unconsciousness", "severe_dehydration"]:
            with self.subTest(symptom=symptom):
                out = run_diagnosis([symptom])
                self.assertEqual(out["severity"], "severe")
                self.assertNotEqual(out["warning"], "")

    def test_each_moderate_symptom(self):
        for symptom in ["high_fever", "persistent_vomiting", "severe_pain"]:
            with self.subTest(symptom=symptom):
                out = run_diagnosis([symptom])
                self.assertEqual(out["severity"], "moderate")


class TestAgeNote(unittest.TestCase):
    def test_older_adult(self):
        out = run_diagnosis(["cough"], age=70)
        self.assertIn("65 or older", out["age_note"])

    def test_young_child(self):
        out = run_diagnosis(["cough"], age=3)
        self.assertIn("young child", out["age_note"])

    def test_normal_age_has_no_note(self):
        out = run_diagnosis(["cough"], age=30)
        self.assertEqual(out["age_note"], "")

    def test_no_age_has_no_note(self):
        out = run_diagnosis(["cough"])
        self.assertEqual(out["age_note"], "")


class TestSafety(unittest.TestCase):
    """Bad input must be rejected before it reaches Prolog."""

    def test_invalid_symptom_name(self):
        with self.assertRaises(ValueError):
            run_diagnosis(["fever; halt"])

    def test_invalid_age(self):
        with self.assertRaises(ValueError):
            run_diagnosis(["cough"], age=150)


if __name__ == "__main__":
    unittest.main(verbosity=2)