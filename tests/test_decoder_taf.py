
from decoder_taf import decoder_taf, decoder_periode_taf,decoder_parametres_periodes,extraire_horaires_periode,heure_continue,conditions_a_heure


def test_decoder_taf():
    taf = "TAF LFOH 211800Z 2118/2224 23010KT 9999 BKN020"

    resultat = decoder_taf(taf)

    assert resultat["aerodrome"] == "LFOH"
    assert resultat["date_emission"] == "211800Z"
    assert resultat["validite"] == "2118/2224"


def test_decoder_taf_vide():
    resultat = decoder_taf("")

    assert resultat["aerodrome"] is None
    assert resultat["date_emission"] is None
    assert resultat["validite"] is None

def test_decoder_vent_taf():
    taf = "TAF LFOH 211800Z 2118/2224 23010G20KT 9999 BKN020"

    resultat = decoder_taf(taf)

    assert resultat["vent"] == "230° à 10 kt, rafales à 20 kt"
    assert resultat["visibilite"] == "10 km ou plus"


def test_vent_variable_taf():
    taf = "TAF LFOH 211800Z 2118/2224 VRB05KT 5000 SCT020"

    resultat = decoder_taf(taf)

    assert resultat["vent"] == "Variable à 05 kt"
    assert resultat["visibilite"] == "5000 m"
    

def test_decoder_nuages_taf():
    taf = "TAF LFOH 211800Z 2118/2224 23010KT 9999 FEW006 BKN020 OVC040"

    resultat = decoder_taf(taf)

    assert len(resultat["nuages"]) == 3
    assert resultat["nuages"][0]["altitude"] == "600 ft"
    assert resultat["nuages"][1]["couverture"] == "Nuages fragmentés"
    assert resultat["nuages"][2]["altitude"] == "4000 ft"


def test_decoder_temps_taf():
    taf = "TAF LFOH 211800Z 2118/2224 23010KT 5000 -RA BKN020"

    resultat = decoder_taf(taf)

    assert "Pluie (faible)" in resultat["temps_present"]


def test_periodes_taf():
    groupes = [
        "TAF", "LFOH", "211800Z", "2118/2224",
        "23010KT", "9999", "BKN020",
        "TEMPO", "2120/2124", "4000", "-RA",
        "BECMG", "2200/2202", "26015KT"
    ]

    periodes = decoder_periode_taf(groupes)

    assert len(periodes) == 3
    assert periodes[0]["type"] == "BASE"
    assert periodes[1]["type"] == "TEMPO"
    assert periodes[1]["periode"] == "2120/2124"
    assert periodes[2]["type"] == "BECMG"
    assert periodes[2]["periode"] == "2200/2202"


def test_probabilite_taf():
    groupes = [
        "TAF", "LFOH", "211800Z", "2118/2224",
        "23010KT", "9999",
        "PROB30", "TEMPO", "2120/2124", "4000"
    ]

    periodes = decoder_periode_taf(groupes)

    assert periodes[-1]["type"] == "PROB_TEMPO"
    assert periodes[-1]["probabilite"] == 30
    

def test_groupes_repartis_dans_les_periodes():
    groupes = [
        "TAF", "LFOH", "211800Z", "2118/2224",
        "23010KT", "9999", "BKN020",
        "TEMPO", "2120/2124", "4000", "-RA",
        "BECMG", "2200/2202", "26015KT"
    ]

    periodes = decoder_periode_taf(groupes)

    assert periodes[0]["groupes"] == [
        "23010KT", "9999", "BKN020"
    ]

    assert periodes[1]["groupes"] == [
        "4000", "-RA"
    ]

    assert periodes[2]["groupes"] == [
        "26015KT"
    ]


def test_decoder_parametres_periodes():
    groupes = [
        "TAF", "LFOH", "211800Z", "2118/2224",
        "23010KT", "9999", "BKN020",
        "TEMPO", "2120/2124", "4000", "-RA", "SCT010"
    ]

    periodes = decoder_periode_taf(groupes)
    periodes = decoder_parametres_periodes(periodes)

    assert periodes[0]["vent"] == "230° à 10 kt"
    assert periodes[0]["visibilite"] == "10 km ou plus"
    assert periodes[0]["nuages"][0]["altitude"] == "2000 ft"

    assert periodes[1]["visibilite"] == "4000 m"
    assert "Pluie (faible)" in periodes[1]["temps_present"]
    assert periodes[1]["nuages"][0]["altitude"] == "1000 ft"


def test_decoder_taf_avec_periodes():
    taf = (
        "TAF LFOH 211800Z 2118/2224 "
        "23010KT 9999 BKN020 "
        "TEMPO 2120/2124 4000 -RA SCT010"
    )

    resultat = decoder_taf(taf)

    assert len(resultat["periodes"]) == 2

    assert resultat["periodes"][0]["type"] == "BASE"
    assert resultat["periodes"][0]["vent"] == "230° à 10 kt"

    assert resultat["periodes"][1]["type"] == "TEMPO"
    assert resultat["periodes"][1]["visibilite"] == "4000 m"
    assert "Pluie (faible)" in resultat["periodes"][1]["temps_present"]
    

def test_periode_fm():
    taf = (
        "TAF LFOH 211800Z 2118/2224 "
        "23010KT 9999 BKN020 "
        "FM220000 26015KT 8000 SCT030"
    )

    resultat = decoder_taf(taf)
    periodes = resultat["periodes"]

    assert len(periodes) == 2

    # Prévision initiale
    assert periodes[0]["type"] == "BASE"
    assert periodes[0]["vent"] == "230° à 10 kt"

    # Nouvelle prévision à partir du 22 à 00 UTC
    assert periodes[1]["type"] == "FM"
    assert periodes[1]["periode"] == "220000"
    assert periodes[1]["vent"] == "260° à 15 kt"
    assert periodes[1]["visibilite"] == "8000 m"
    
def test_becmg_taf():
    taf = (
        "TAF LFOH 211800Z 2118/2224 "
        "23010KT 9999 BKN020 "
        "BECMG 2200/2202 26015KT 8000 SCT030"
    )

    resultat = decoder_taf(taf)
    periodes = resultat["periodes"]

    assert len(periodes) == 2

    # Prévision initiale
    assert periodes[0]["type"] == "BASE"
    assert periodes[0]["vent"] == "230° à 10 kt"

    # Conditions prévues après évolution
    assert periodes[1]["type"] == "BECMG"
    assert periodes[1]["periode"] == "2200/2202"
    assert periodes[1]["vent"] == "260° à 15 kt"
    assert periodes[1]["visibilite"] == "8000 m" 

def test_conditions_apres_becmg():
    taf = (
        "TAF LFOH 211800Z 2118/2224 "
        "23010KT 9999 BKN020 "
        "BECMG 2200/2202 26015KT 8000 SCT030"
    )

    resultat = decoder_taf(taf)

    becmg = resultat["periodes"][1]

    assert becmg["conditions_apres"]["vent"] == "260° à 15 kt"
    assert becmg["conditions_apres"]["visibilite"] == "8000 m"
    assert becmg["conditions_apres"]["nuages"][0]["altitude"] == "3000 ft"   

def test_becmg_conserve_parametres_non_modifies():
    taf = (
        "TAF LFOH 211800Z 2118/2224 "
        "23010KT 9999 BKN020 "
        "BECMG 2200/2202 26015KT"
    )

    resultat = decoder_taf(taf)
    becmg = resultat["periodes"][1]

    assert becmg["conditions_apres"]["vent"] == "260° à 15 kt"
    assert becmg["conditions_apres"]["visibilite"] == "10 km ou plus"
    assert becmg["conditions_apres"]["nuages"][0]["altitude"] == "2000 ft"

def test_tempo_ne_modifie_pas_conditions_dominantes():
    taf = (
        "TAF LFOH 211800Z 2118/2224 "
        "23010KT 9999 BKN020 "
        "TEMPO 2120/2124 3000 -RA "
        "BECMG 2200/2202 26015KT"
    )

    resultat = decoder_taf(taf)
    periodes = resultat["periodes"]

    becmg = next(p for p in periodes if p["type"] == "BECMG")

    assert becmg["conditions_apres"]["visibilite"] == "10 km ou plus"
    assert becmg["conditions_apres"]["temps_present"] == []    
    
def test_fm_conserve_parametres_non_modifies():
    taf = (
        "TAF LFOH 211800Z 2118/2224 "
        "23010KT 9999 BKN020 "
        "FM220000 26015KT"
    )

    resultat = decoder_taf(taf)
    fm = resultat["periodes"][1]

    assert fm["type"] == "FM"
    assert fm["vent"] == "260° à 15 kt"

    assert fm["conditions_apres"]["visibilite"] == "10 km ou plus"
    assert fm["conditions_apres"]["nuages"][0]["altitude"] == "2000 ft"
    
def test_probabilite_ne_modifie_pas_conditions_dominantes():
    periodes = [
        {
            "type": "BASE",
            "periode": None,
            "probabilite": None,
            "groupes": ["23010KT", "9999", "BKN020"]
        },
        {
            "type": "PROB",
            "periode": "2206/2210",
            "probabilite": 30,
            "groupes": ["3000", "-RA"]
        }
    ]

    resultat = decoder_parametres_periodes(periodes)

    assert resultat[1]["type"] == "PROB"
    assert resultat[1]["probabilite"] == 30
    assert resultat[0]["vent"] == "230° à 10 kt"
    assert resultat[0]["visibilite"] == "10 km ou plus"
    assert resultat[1]["visibilite"] == "3000 m"
    assert resultat[1]["temps_present"] == ["Pluie (faible)"]
    
def test_prob_tempo_ne_modifie_pas_conditions_dominantes():
    periodes = [
        {
            "type": "BASE",
            "periode": None,
            "probabilite": None,
            "groupes": ["23010KT", "9999", "BKN020"]
        },
        {
            "type": "PROB_TEMPO",
            "periode": "2206/2210",
            "probabilite": 30,
            "groupes": ["3000", "-RA"]
        }
    ]

    resultat = decoder_parametres_periodes(periodes)

    assert resultat[1]["type"] == "PROB_TEMPO"
    assert resultat[1]["probabilite"] == 30
    assert resultat[1]["visibilite"] == "3000 m"
    assert resultat[1]["temps_present"] == ["Pluie (faible)"]

    assert resultat[0]["visibilite"] == "10 km ou plus"
    
def test_becmg_conserve_visibilite_et_nuages():
    taf = (
        "TAF LFOH 220500Z 2206/2306 "
        "33015G28KT 9999 BKN028 "
        "BECMG 2212/2216 33010KT "
        "BECMG 2223/2303 25012KT"
    )

    resultat = decoder_taf(taf)
    periodes = resultat["periodes"]

    assert periodes[1]["conditions_apres"]["visibilite"] == "10 km ou plus"
    assert periodes[1]["conditions_apres"]["nuages"][0]["altitude"] == "2800 ft"

    assert periodes[2]["conditions_apres"]["visibilite"] == "10 km ou plus"
    assert periodes[2]["conditions_apres"]["nuages"][0]["altitude"] == "2800 ft"
    
def test_tempo_apres_becmg_ne_modifie_pas_conditions_dominantes():
    taf = (
        "TAF LFPO 220500Z 2206/2312 "
        "33004KT 9999 BKN011 "
        "PROB40 TEMPO 2206/2207 4000 -RA BKN008 "
        "BECMG 2208/2210 SCT025 "
        "TEMPO 2207/2213 32010G25KT"
    )

    resultat = decoder_taf(taf)
    periodes = resultat["periodes"]

    assert periodes[2]["type"] == "BECMG"
    assert periodes[2]["conditions_apres"]["nuages"][0]["code"] == "SCT"

    assert periodes[3]["type"] == "TEMPO"
    assert periodes[3]["vent"] == "320° à 10 kt, rafales à 25 kt"
    
    # Le TEMPO ne doit pas modifier les conditions dominantes
    assert "conditions_apres" not in periodes[3]

    assert periodes[2]["conditions_apres"]["vent"] == "330° à 04 kt"
    assert periodes[2]["conditions_apres"]["visibilite"] == "10 km ou plus"
    
def test_extraire_horaires_periode():
    assert extraire_horaires_periode("2208/2210") == ("2208", "2210")
    assert extraire_horaires_periode("2223/2303") == ("2223", "2303")
    assert extraire_horaires_periode(None) == (None, None)
    
def test_structure_horaires_periodes():
    taf = (
        "TAF LFOH 220500Z 2206/2306 "
        "33015KT 9999 BKN020 "
        "BECMG 2212/2216 33010KT "
        "FM222000 25012KT"
    )

    periodes = decoder_taf(taf)["periodes"]

    assert periodes[0]["debut"] == "2206"
    assert periodes[0]["fin"] is None

    assert periodes[1]["debut"] == "2212"
    assert periodes[1]["fin"] == "2216"

    assert periodes[2]["debut"] == "222000"
    assert periodes[2]["fin"] is None
    
def test_heure_continue():
    assert heure_continue("2206", 22) == 6
    assert heure_continue("2212", 22) == 12
    assert heure_continue("2223", 22) == 23
    assert heure_continue("2303", 22) == 27
    
def test_heures_continues_dans_periodes():
    taf = (
        "TAF LFOH 220500Z 2206/2306 "
        "33015KT 9999 BKN020 "
        "BECMG 2212/2216 33010KT "
        "BECMG 2223/2303 25012KT"
    )

    periodes = decoder_taf(taf)["periodes"]

    assert periodes[0]["debut"] == "2206"
    assert periodes[0]["fin"] is None

    assert periodes[1]["debut_h"] == 12
    assert periodes[1]["fin_h"] == 16

    assert periodes[2]["debut_h"] == 23
    assert periodes[2]["fin_h"] == 27
    
    assert periodes[0]["debut_h"] == 6
    assert periodes[0]["fin_h"] is None
    
def test_becmg_conditions_effectives_a_la_fin():
    taf = (
        "TAF LFOH 220500Z 2206/2306 "
        "33015KT 9999 BKN020 "
        "BECMG 2212/2216 33010KT"
    )

    periodes = decoder_taf(taf)["periodes"]

    base = periodes[0]
    becmg = periodes[1]

    assert base["vent"] == "330° à 15 kt"

    assert becmg["conditions_avant"]["vent"] == "330° à 15 kt"
    assert becmg["conditions_apres"]["vent"] == "330° à 10 kt"

    assert becmg["conditions_effectives_h"] == 16
    
def test_fm_conserve_parametres_non_modifies():
    taf = (
        "TAF LFOH 220500Z 2206/2306 "
        "33015KT 9999 BKN020 "
        "FM221200 25012KT"
    )

    periodes = decoder_taf(taf)["periodes"]

    base = periodes[0]
    fm = periodes[1]

    assert fm["conditions_avant"]["vent"] == "330° à 15 kt"
    assert fm["conditions_apres"]["vent"] == "250° à 12 kt"

    assert fm["conditions_apres"]["visibilite"] == base["visibilite"]
    assert fm["conditions_apres"]["nuages"] == base["nuages"]

    assert fm["conditions_effectives_h"] == 12
    

def test_conditions_a_heure():
    taf = (
        "TAF LFOH 220500Z 2206/2306 "
        "33015KT 9999 BKN020 "
        "BECMG 2212/2216 33010KT "
        "FM222000 25012KT"
    )

    periodes = decoder_taf(taf)["periodes"]

    assert conditions_a_heure(periodes, 6)["dominantes"]["vent"] == "330° à 15 kt"

    assert conditions_a_heure(periodes, 12)["dominantes"]["vent"] == "330° à 15 kt"

    assert conditions_a_heure(periodes, 16)["dominantes"]["vent"] == "330° à 10 kt"

    assert conditions_a_heure(periodes, 20)["dominantes"]["vent"] == "250° à 12 kt"

def test_conditions_temporaires_a_heure():
    taf = (
        "TAF LFPO 220500Z 2206/2312 "
        "33004KT 9999 BKN011 "
        "PROB40 TEMPO 2206/2207 4000 -RA BKN008 "
        "BECMG 2208/2210 SCT025 "
        "TEMPO 2207/2213 32010G25KT"
    )

    periodes = decoder_taf(taf)["periodes"]

    tempo = periodes[3]

    assert tempo["type"] == "TEMPO"
    assert tempo["debut_h"] == 7
    assert tempo["fin_h"] == 13

    assert tempo["vent"] == "320° à 10 kt, rafales à 25 kt"


def test_conditions_a_heure_avec_tempo():
    taf = (
        "TAF LFPO 220500Z 2206/2312 "
        "33004KT 9999 BKN011 "
        "PROB40 TEMPO 2206/2207 4000 -RA BKN008 "
        "BECMG 2208/2210 SCT025 "
        "TEMPO 2207/2213 32010G25KT"
    )

    periodes = decoder_taf(taf)["periodes"]

    resultat = conditions_a_heure(periodes, 10)

    assert resultat["dominantes"]["vent"] == "330° à 04 kt"
    assert resultat["dominantes"]["visibilite"] == "10 km ou plus"
    assert resultat["dominantes"]["nuages"][0]["code"] == "SCT"

    assert len(resultat["temporaires"]) == 1

    assert resultat["temporaires"][0]["vent"] == (
        "320° à 10 kt, rafales à 25 kt"
    )


def test_chevauchement_prob_tempo_et_tempo():
    taf = (
        "TAF LFPO 220500Z 2206/2312 "
        "33004KT 9999 BKN011 "
        "PROB40 TEMPO 2206/2207 4000 -RA BKN008 "
        "BECMG 2208/2210 SCT025 "
        "TEMPO 2207/2213 32010G25KT"
    )

    periodes = decoder_taf(taf)["periodes"]

    # À 06 h 30 : seul le PROB40 TEMPO est actif
    resultat_0630 = conditions_a_heure(periodes, 6.5)

    assert len(resultat_0630["temporaires"]) == 1
    assert resultat_0630["temporaires"][0]["type"] == "PROB_TEMPO"
    assert resultat_0630["temporaires"][0]["probabilite"] == 40

    # À 08 h : seul le second TEMPO est actif
    resultat_08 = conditions_a_heure(periodes, 8)

    assert len(resultat_08["temporaires"]) == 1
    assert resultat_08["temporaires"][0]["type"] == "TEMPO"

    # Le BECMG est toujours en transition
    assert resultat_08["dominantes"]["nuages"][0]["code"] == "BKN"
