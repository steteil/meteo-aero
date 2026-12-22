
from decoder_taf import decoder_taf, decoder_periode_taf,decoder_parametres_periodes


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
    
    