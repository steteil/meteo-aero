
from decoder_metar import decoder_metar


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
