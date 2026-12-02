# flake8: noqa
# fmt: off


def get_audiologo_student_form() -> dict:
    """Returns the student-information form definition used by migration 0019."""
    return {
        "description": {
            "nl": "Vul hier je gegevens in.",
            "en": "Fill in your details here.",
        },
        "fieldsets": [
            {
                "fields": [
                    {
                        "type": "text",
                        "code": "rijksregisternummer",
                        "label": {"nl": "Rijksregisternummer", "en": "National register number"},
                        "mask": "##.##.##-###.##",
                    },
                    {
                        "type": "text",
                        "code": "gsm_nummer",
                        "label": {"nl": "GSM-nummer", "en": "Mobile phone number"},
                        "mask": "#### ## ## ##",
                    },
                    {
                        "type": "text",
                        "code": "adres",
                        "label": {"nl": "Adres", "en": "Address"},
                    },
                    {
                        "type": "text",
                        "code": "stad",
                        "label": {"nl": "Stad", "en": "City"},
                    },
                    {
                        "type": "text",
                        "code": "adres2",
                        "label": {
                            "nl": "Logeeradres elders in Belgie dat kan fungeren als uitvalsbasis tijdens stage",
                            "en": "Address elsewhere in Belgium that can serve as a base during internship",
                        },
                    },
                    {
                        "type": "text",
                        "code": "stad2",
                        "label": {"nl": "Stad 2", "en": "City 2"},
                    },
                    {
                        "type": "option_group",
                        "code": "kot_gent",
                        "label": {"nl": "Kot in Gent", "en": "Dorm in Gent"},
                        "options": [
                            {"value": "ja", "label": {"nl": "Ja", "en": "Yes"}},
                            {"value": "nee", "label": {"nl": "Nee", "en": "No"}},
                        ],
                    },
                    {
                        "type": "option_group",
                        "code": "stage",
                        "label": {"nl": "Bereikbaarheid", "en": "Accessibility"},
                        "multiple": True,
                        "options": [
                            {"value": "nl_wallonie", "label": {"nl": "Interesse in stage NL/Wallonie", "en": "Interest in internship NL/Wallonie"}},
                            {"value": "auto", "label": {"nl": "Beschikbaarheid auto", "en": "Availability car"}},
                            {"value": "frans", "label": {"nl": "Tweetalig en/of voldoende kennis Frans", "en": "Bilingual and/or sufficient knowledge of French"}},
                        ],
                        "other_option": "frans",
                    },
                    {
                        "type": "option_group",
                        "code": "statuut",
                        "label": {"nl": "Statuut", "en": "Status"},
                        "multiple": True,
                        "options": [
                            {"value": "bijzonder_statuut", "label": {"nl": "Bijzonder statuut", "en": "Special status"}},
                            {"value": "werkstudent", "label": {"nl": "Werkstudent", "en": "Working student"}},
                            {"value": "beursstudent", "label": {"nl": "Beursstudent", "en": "Scholarship student"}},
                        ],
                    },
                    {
                        "type": "textarea",
                        "code": "opmerkingen",
                        "label": {"nl": "Opmerkingen", "en": "Remarks"},
                    }
                ]
            }
        ],
    }


description = {
    "nl": "Gelieve aan te duiden hoe de student voor de opgesomde deelaspecten scoort. Indien bepaalde aspecten (nog) niet aan bod kwamen gedurende de stage, dan worden deze aspecten niet gescoord. Gelieve bepaalde onderdelen met A en/of P te scoren om aan te geven of de student het onderdeel zelfstandig (Actief) kan uitvoeren, of de onderdelen nog observeert (Pasief). Met behulp van de deelscores en rekening houdend met de beoordelingscriteria komt u zo tot een algemene beoordeling, die uw globale indruk over de stage weergeeft. De student dient geslaagd te zijn op elk van de verschillende deelscores om voor de volledige stageperiode geslaagd te zijn.",
    "en": "Please indicate how the student scores for the listed sub-aspects. If certain aspects (still) did not come up during the internship, these aspects are not scored. Please score certain parts with A and / or P to indicate whether the student can perform the part independently (Active), or still observes the parts (Passive). Using the partial scores and taking into account the assessment criteria, you will arrive at an overall assessment, which reflects your overall impression of the internship. The student must have passed each of the different partial scores in order to pass the entire internship period.",
}


def get_audio_internship_evaluation_form_klinisch() -> dict:
    """Returns the clinical audiology evaluation form used by migration 0037."""
    return {
        "description": description,
        "intermediate_evaluations": 1,
        "scores":[
            {"value": None, "label": {"nl": "n.v.t.", "en": "N/A"}, "points": None},
            {"value": "onv", "label": {"nl": "Onvoldoende", "en": "Insufficient"}, "points": 1},
            {"value": "onv/nv", "label": {"nl": "Onvoldoende / Net voldoende", "en": "Insufficient / Just sufficient"}, "points": 2, "only_for_global_score": True},
            {"value": "nv", "label": {"nl": "Net voldoende", "en": "Just sufficient"}, "points": 3},
            {"value": "nv/vol", "label": {"nl": "Net voldoende / Voldoende", "en": "Just sufficient / Sufficient"}, "points": 4, "only_for_global_score": True},
            {"value": "vol", "label": {"nl": "Voldoende", "en": "Sufficient"}, "points": 5},
            {"value": "vol/g", "label": {"nl": "Voldoende / Goed", "en": "Sufficient / Good"}, "points": 5.5, "only_for_global_score": True},
            {"value": "g", "label": {"nl": "Goed", "en": "Good"}, "points": 6},
            {"value": "g/zg", "label": {"nl": "Goed / Zeer goed", "en": "Good / Very good"}, "points": 7, "only_for_global_score": True},
            {"value": "zg", "label": {"nl": "Zeer goed", "en": "Very good"}, "points": 8},
            {"value": "zg/u", "label": {"nl": "Zeer goed / Uitmuntend", "en": "Very good / Excellent"}, "points": 8.5, "only_for_global_score": True},
            {"value": "u", "label": {"nl": "Uitmuntend", "en": "Excellent"}, "points": 9},
        ],
        "sections": [
            {
                "code": "onderzoeken",
                "title": {"nl": "Onderzoeken", "en": "Research"},
                "items": [
                    {"value": "stemvorkproeven", "label": {"nl": "Stemvorkproeven", "en": "Tuning fork tests"}},
                    {"value": "tonale_audiometrie", "label": {"nl": "Tonale audiometrie", "en": "Tonal audiometry"}},
                    {"value": "maskeren", "label": {"nl": "Maskeren", "en": "Masking"}},
                    {"value": "admittantiemetrie", "label": {"nl": "Admittantiemetrie", "en": "Admittance meter"}},
                    {"value": "spraakaudiometrie", "label": {"nl": "Spraakaudiometrie", "en": "Speech audiometry"}},
                    {"value": "kinderaudiometrie", "label": {"nl": "Kinderaudiometrie", "en": "Child audiometry"}},
                    {"value": "oto_akoestische_emissies", "label": {"nl": "Oto-akoestische emissies", "en": "Otoacoustic emissions"}},
                    {"value": "bera_assr_ecochg", "label": {"nl": "BERA/ASSR/EcochG", "en": "BERA/ASSR/EcochG"}},
                    {"value": "eng_vng", "label": {"nl": "ENG/VNG (calorische, rotatie, VEMP)", "en": "ENG/VNG (caloric, rotation, VEMP)"}},
                    {"value": "vng", "label": {"nl": "VNG (bedside testing + maneuvers)", "en": "VNG (bedside testing + maneuvers)"}},
                ],
                "cross_items": [
                    {"value": "actief", "label": {"nl": "Actief", "en": "Active"}},
                    {"value": "passief", "label": {"nl": "Pasief", "en": "Passive"}},
                ],
                "with_remarks": True,
            },
            {
                "code": "dossierstudies",
                "title": {"nl": "Dossierstudies", "en": "Case studies"},
                "items": [
                    {"value": "inhoudelijk", "label": {"nl": "Inhoudelijk", "en": "Content"}},
                    {"value": "structuur", "label": {"nl": "Structuur", "en": "Structure"}},
                    {"value": "integratie", "label": {"nl": "Integratie wetenschappelijke component", "en": "Integration scientific component"}},
                    {"value": "tijdstip_indienen", "label": {"nl": "Tijdstip indienen", "en": "Time of submission"}},
                    {"value": "adviezen", "label": {"nl": "Adviezen en tips", "en": "Advice and tips"}},
                ],
                "cross_items": [
                    {"value": "actief", "label": {"nl": "Actief", "en": "Active"}},
                    {"value": "passief", "label": {"nl": "Pasief", "en": "Passive"}},
                ],
                "with_remarks": True,
            },
            {
                "code": "verslaggeving",
                "title": {"nl": "Verslaggeving", "en": "Reporting"},
                "items": [
                    {"value": "doelstelling", "label": {"nl": "Inzicht in de doelstelling", "en": "Insight into the objective"}},
                    {"value": "methode", "label": {"nl": "Inzicht in de methode", "en": "Insight into the method"}},
                    {"value": "verloop", "label": {"nl": "Inzicht in het verloop", "en": "Insight into the course"}},
                    {"value": "resultaat", "label": {"nl": "Inzicht in het resultaat", "en": "Insight into the result"}},
                    {"value": "conclusie", "label": {"nl": "Conclusie / adviezen / tips", "en": "Conclusion / advice / tips"}},
                ],
                "cross_items": [
                    {"value": "actief", "label": {"nl": "Actief", "en": "Active"}},
                    {"value": "passief", "label": {"nl": "Pasief", "en": "Passive"}},
                ],
                "with_remarks": True,
            },
            {
                "code": "algemene_vaardigheden",
                "title": {"nl": "Algemene vaardigheden", "en": "General skills"},
                "items": [
                    {"value": "medische_fiche", "label": {"nl": "Medische fiche interpreteren", "en": "Interpreting medical records"}},
                    {"value": "implementeren_theorie", "label": {"nl": "Implementeren theorie in praktijk", "en": "Implementing theory in practice"}},
                    {"value": "accuratesse", "label": {"nl": "Accuratesse / stiptheid", "en": "Accuracy / punctuality"}},
                    {"value": "eigen_handelen", "label": {"nl": "Evaluatie - eigen handelen", "en": "Evaluation - own actions"}},
                    {"value": "eigen_stem", "label": {"nl": "Eigen stem, spraak en taal", "en": "Own voice, speech and language"}},
                    {"value": "aangepast_taalgebruik", "label": {"nl": "Aangepast mondeling taalgebruik (op maat van gesprekspartner)", "en": "Adapted oral language use (tailored to interlocutor)"}},
                    {"value": "correctheid_schrijven", "label": {"nl": "Correctheid van het schrijven", "en": "Correctness of writing"}},
                ],
                "with_remarks": True,
            },
            {
                "code": "sociale_vaardigheden",
                "title": {"nl": "Attitudes en sociale vaardigheden", "en": "Attitudes and social skills"},
                "items": [
                    {"value": "communicatieve_ingesteldheid", "label": {"nl": "Algemeen communicatieve ingesteldheid", "en": "General communicative attitude"}},
                    {"value": "relatie_teamleden", "label": {"nl": "Relatie / omgang met teamleden", "en": "Relationship / interaction with team members"}},
                    {"value": "relatie_patienten", "label": {"nl": "Relatie / omgang met patiënten", "en": "Relationship / interaction with patients"}},
                    {"value": "plaats_kenen", "label": {"nl": "Kent zijn / haar plaats binnen de setting", "en": "Knows his / her place within the setting"}},
                    {"value": "enthousiasme", "label": {"nl": "Enthousiasme en interesse", "en": "Enthusiasm and interest"}},
                    {"value": "vraagt_feedback", "label": {"nl": "Vraagt om verduidelijking en feedback", "en": "Asks for clarification and feedback"}},
                    {"value": "volgt_adviezen", "label": {"nl": "Gaat aan de slag met tips en adviezen", "en": "Gets started with tips and advice"}},
                    {"value": "leergierigheid", "label": {"nl": "Leergierigheid", "en": "Eagerness to learn"}},
                    {"value": "kritische_ingesteldheid", "label": {"nl": "Kritische ingesteldheid, durft zichzelf in vraag stellen", "en": "Critical attitude, dares to question himself"}},
                    {"value": "zelfstandigheid", "label": {"nl": "Zelfstandigheid", "en": "Independence"}},
                    {"value": "teamgerichtheid", "label": {"nl": "Teamgerichtheid (samenwerken)", "en": "Team orientation (collaboration)"}},
                    {"value": "flexibiliteit", "label": {"nl": "Flexibiliteit", "en": "Flexibility"}},
                    {"value": "deontologie", "label": {"nl": "Deontologie", "en": "Deontology"}},
                ],
                "with_remarks": True,
            }
        ],
    }
