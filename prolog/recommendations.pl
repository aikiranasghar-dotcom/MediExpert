
% ==========================================
% MediExpert - Recommendations
% File: recommendations.pl
% Purpose: Provide general health guidance
% ==========================================

recommendation(common_cold,
    'Rest, drink plenty of fluids, and monitor your symptoms.').

recommendation(influenza,
    'Rest, stay hydrated, and consult a healthcare professional.').

recommendation(allergic_rhinitis,
    'Avoid known allergens and consult a healthcare professional if symptoms persist.').

recommendation(pharyngitis,
    'Drink warm fluids, rest your throat, and seek medical advice if symptoms worsen.').

recommendation(migraine,
    'Rest in a quiet, dark room and consult a healthcare professional for recurring headaches.').

recommendation(gastroenteritis,
    'Drink fluids to prevent dehydration and seek medical advice if symptoms are severe.').

recommendation(uti,
    'Consult a healthcare professional for proper evaluation and treatment.').

recommendation(sinusitis,
    'Stay hydrated and seek medical advice if symptoms persist or worsen.').


% Provide recommendation for a condition.

get_recommendation(Disease, Advice) :-
    recommendation(Disease, Advice).


% Urgent medical attention warning.

get_urgent_warning(Symptoms, Warning) :-
    has_severe_symptom(Symptoms),
    Warning = 'Warning: Seek urgent medical attention immediately.'.
