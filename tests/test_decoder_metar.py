
from decoder_metar import decoder_metar
from decoder_metar import decoder_temps_present

def test_decoder_metar():
    metar = (
        "METAR LFOH 212030Z AUTO 23009KT "
        "9999 -RA BKN006 09/08 Q0998"
    )

    resultat = decoder_metar(metar)

    assert resultat["vent"] == "230°, 09 kt"
    assert resultat["visibilite"] == "10 km ou plus"
    assert resultat["temperature"] == "9 °C"
    assert resultat["point_rosee"] == "8 °C"
    assert resultat["qnh"] == "998 hPa"

def test_decoder_qnh_absent():
    metar = "METAR LFOH 212030Z AUTO 23009KT 9999 09/08"
    resultat = decoder_metar(metar)

    assert resultat["qnh"] == "Non disponible"

def test_decoder_nuages():
    metar = (
        "METAR LFOH 212030Z AUTO 23009KT "
        "9999 -RA FEW006/// BKN018/// "
        "OVC024/// 09/08 Q0998"
    )

    resultat = decoder_metar(metar)

    assert len(resultat["nuages"]) == 3

    assert resultat["nuages"][0]["code"] == "FEW"
    assert resultat["nuages"][0]["altitude"] == "600 ft"

    assert resultat["nuages"][1]["code"] == "BKN"
    assert resultat["nuages"][1]["altitude"] == "1800 ft"

    assert resultat["nuages"][2]["code"] == "OVC"
    assert resultat["nuages"][2]["altitude"] == "2400 ft"
    
def test_decoder_temps_present():

    assert decoder_temps_present("-RA") == "Pluie (faible)"

    assert decoder_temps_present("+SN") == "Neige (forte)"

    assert decoder_temps_present("FG") == "Brouillard"

    assert decoder_temps_present("SHRA") == "Averses de pluie"

    assert decoder_temps_present("TSRA") == "Orage avec pluie"
    
def test_plafond_nuageux():
    resultat = decoder_metar(
        "METAR LFOH 212030Z 23009KT 9999 FEW006 BKN018 OVC024 09/08 Q0998"
    )
    assert resultat["plafond"] == "1800 ft"
    
def test_sans_plafond_nuageux():
    resultat = decoder_metar(
        "METAR LFOH 212030Z 23009KT 9999 FEW006 SCT018 09/08 Q0998"
    )
    assert resultat["plafond"] == "Non déterminé"
