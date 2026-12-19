
% ==========================================
% MediExpert - Medical Diagnosis Expert System
% File: knowledge_base.pl
% Purpose: Store medical conditions and symptoms
% ==========================================

% Medical Conditions

disease(common_cold).
disease(influenza).
disease(allergic_rhinitis).
disease(pharyngitis).
disease(migraine).
disease(gastroenteritis).
disease(uti).
disease(sinusitis).


% Symptoms associated with Common Cold

has_symptom(common_cold, sneezing).
has_symptom(common_cold, runny_nose).
has_symptom(common_cold, sore_throat).
has_symptom(common_cold, cough).
has_symptom(common_cold, mild_fever).


% Symptoms associated with Influenza (Flu)

has_symptom(influenza, fever).
has_symptom(influenza, cough).
has_symptom(influenza, body_aches).
has_symptom(influenza, fatigue).
has_symptom(influenza, headache).
has_symptom(influenza, chills).


% Symptoms associated with Allergic Rhinitis

has_symptom(allergic_rhinitis, sneezing).
has_symptom(allergic_rhinitis, runny_nose).
has_symptom(allergic_rhinitis, itchy_eyes).
has_symptom(allergic_rhinitis, nasal_congestion).


% Symptoms associated with Pharyngitis

has_symptom(pharyngitis, sore_throat).
has_symptom(pharyngitis, difficulty_swallowing).
has_symptom(pharyngitis, fever).
has_symptom(pharyngitis, swollen_lymph_nodes).


% Symptoms associated with Migraine

has_symptom(migraine, severe_headache).
has_symptom(migraine, nausea).
has_symptom(migraine, light_sensitivity).
has_symptom(migraine, sound_sensitivity).


% Symptoms associated with Gastroenteritis

has_symptom(gastroenteritis, diarrhea).
has_symptom(gastroenteritis, vomiting).
has_symptom(gastroenteritis, nausea).
has_symptom(gastroenteritis, stomach_pain).
has_symptom(gastroenteritis, fever).


% Symptoms associated with Urinary Tract Infection (UTI)

has_symptom(uti, frequent_urination).
has_symptom(uti, painful_urination).
has_symptom(uti, cloudy_urine).
has_symptom(uti, lower_abdominal_pain).


% Symptoms associated with Sinusitis

has_symptom(sinusitis, nasal_congestion).
has_symptom(sinusitis, facial_pain).
has_symptom(sinusitis, headache).
has_symptom(sinusitis, thick_nasal_discharge).
has_symptom(sinusitis, reduced_smell).
