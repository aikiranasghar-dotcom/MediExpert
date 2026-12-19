
% ==========================================
% MediExpert - Explanation Module
% File: explanation.pl
% Purpose: Explain matching symptoms
% ==========================================

% Find symptoms that match a disease.

matching_symptoms(Disease, PatientSymptoms, Matches) :-
    findall(
        Symptom,
        (
            has_symptom(Disease, Symptom),
            member(Symptom, PatientSymptoms)
        ),
        Matches
    ).


% Generate an explanation for a possible condition.

explain_diagnosis(Disease, PatientSymptoms, Explanation) :-
    matching_symptoms(Disease, PatientSymptoms, Matches),
    Matches \= [],
    atomic_list_concat(Matches, ', ', SymptomText),
    atomic_list_concat(
        ['This condition may match because of these symptoms: ', SymptomText],
        Explanation
    ).
