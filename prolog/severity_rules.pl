% ==========================================
% MediExpert - Severity Rules
% File: severity_rules.pl
% Purpose: Assess symptom severity
% ==========================================

% Severe warning symptoms

severe_symptom(breathing_difficulty).
severe_symptom(chest_pain).
severe_symptom(unconsciousness).
severe_symptom(severe_dehydration).


% Moderate warning symptoms

moderate_symptom(high_fever).
moderate_symptom(persistent_vomiting).
moderate_symptom(severe_pain).


% Check whether any severe symptom is present.

has_severe_symptom(Symptoms) :-
    member(Symptom, Symptoms),
    severe_symptom(Symptom).


% Check whether any moderate symptom is present.

has_moderate_symptom(Symptoms) :-
    member(Symptom, Symptoms),
    moderate_symptom(Symptom).


% Assess overall severity.

assess_severity(Symptoms, severe) :-
    has_severe_symptom(Symptoms), !.

assess_severity(Symptoms, moderate) :-
    has_moderate_symptom(Symptoms), !.

assess_severity(_, mild).


% ==========================================
% Age-based risk note
% Young children and older adults are higher-risk groups.
% If the age is not in a risk group, this rule simply fails (no note).
% ==========================================

age_risk_note(Age, 'Higher-risk age group (young child): please consult a doctor sooner rather than later.') :-
    Age < 5, !.

age_risk_note(Age, 'Higher-risk age group (65 or older): please consult a doctor sooner rather than later.') :-
    Age >= 65, !.