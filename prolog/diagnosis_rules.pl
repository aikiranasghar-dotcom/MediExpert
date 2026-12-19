
% ==========================================
% MediExpert - Diagnosis Rules
% File: diagnosis_rules.pl
% Purpose: Match patient symptoms with diseases
% ==========================================

% Count how many symptoms match a disease.

count_matching_symptoms(Disease, PatientSymptoms, Count) :-
    findall(
        Symptom,
        (
            has_symptom(Disease, Symptom),
            member(Symptom, PatientSymptoms)
        ),
        Matches
    ),
    length(Matches, Count).


% Calculate percentage of matching symptoms.

calculate_match_percentage(Disease, PatientSymptoms, Percentage) :-
    count_matching_symptoms(Disease, PatientSymptoms, Matched),
    findall(S, has_symptom(Disease, S), AllSymptoms),
    length(AllSymptoms, Total),
    Total > 0,
    Percentage is (Matched / Total) * 100.


% Find possible diseases based on selected symptoms.

diagnose(PatientSymptoms, Disease, Percentage) :-
    disease(Disease),
    calculate_match_percentage(Disease, PatientSymptoms, Percentage),
    Percentage > 0.


% Show diseases with at least 40% matching symptoms.

possible_diagnosis(PatientSymptoms, Disease, Percentage) :-
    diagnose(PatientSymptoms, Disease, Percentage),
    Percentage >= 40.
