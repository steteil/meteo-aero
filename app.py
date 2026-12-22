from decoder_metar import decoder_metar
from decoder_taf import decoder_taf
from flask import Flask, render_template, jsonify
import requests

app = Flask(__name__)

BASE_URL = "https://aviationweather.gov/api/data"

AERODROMES = {
    "LFPG": {
        "nom": "Paris Charles-de-Gaulle",
        "pistes": []
    },
    "LFPO": {
        "nom": "Paris-Orly",
        "pistes": []
    },
    "LFRG": {
            "nom": "Deauville-Normandie",
            "pistes": [
                {
                    "qfu_1": "12",
                    "orientation_1": 116,
                    "qfu_2": "30",
                    "orientation_2": 296,
                    "surface": "Revêtue"
                }
            ]
        },
        "LFOY": {
            "nom": "Le Havre-Saint-Romain",
            "pistes": [
                {
                    "qfu_1": "01",
                    "orientation_1": 11,
                    "qfu_2": "19",
                    "orientation_2": 191,
                    "surface": "Non revêtue (basés)"
                },
                {
                    "qfu_1": "05",
                    "orientation_1": 53,
                    "qfu_2": "23",
                    "orientation_2": 233,
                    "surface": "Non revêtue"
                }
            ]
        },
        "LFYV": {
            "nom": "Yvetot-Baons-le-Comte",
            "pistes": [
                {
                    "qfu_1": "08",
                    "orientation_1": 80,
                    "qfu_2": "26",
                    "orientation_2": 260,
                    "surface": "Non revêtue (avec bande revêtue)"
                }
            ]
        },
        "LFOS": {
            "nom": "Saint-Valery-Vittefleur",
            "pistes": [
                {
                    "qfu_1": "06",
                    "orientation_1": 64,
                    "qfu_2": "24",
                    "orientation_2": 244,
                    "surface": "Non revêtue (piste revêtue inutilisable)"
                }
            ]
        },
        "LFRK": {
            "nom": "Caen-Carpiquet",
            "pistes": [
                {
                    "qfu_1": "12",
                    "orientation_1": 124,
                    "qfu_2": "30",
                    "orientation_2": 304,
                    "surface": "Revêtue"
                },
                {
                    "qfu_1": "12L",
                    "orientation_1": 124,
                    "qfu_2": "30R",
                    "orientation_2": 304,
                    "surface": "Non revêtue"
                }
            ]
        },
        "LFPD": {
            "nom": "Bernay-Saint-Martin",
            "pistes": [
                {
                    "qfu_1": "10",
                    "orientation_1": 98,
                    "qfu_2": "28",
                    "orientation_2": 278,
                    "surface": "Non revêtue (QFU à confirmer)"
                }
            ]
        },
        "LFAS": {
            "nom": "Falaise-Mont d'Eraines",
            "pistes": [
                {
                    "qfu_1": "06",
                    "orientation_1": 61,
                    "qfu_2": "24",
                    "orientation_2": 241,
                    "surface": "Non revêtue"
                }
            ]
        },
        "LFOP": {
            "nom": "Rouen-Vallée de Seine",
            "pistes": [
                {
                    "qfu_1": "04",
                    "orientation_1": 40,
                    "qfu_2": "22",
                    "orientation_2": 220,
                    "surface": "Revêtue"
                },
                {
                    "qfu_1": "05",
                    "orientation_1": 42,
                    "qfu_2": "23",
                    "orientation_2": 222,
                    "surface": "Non revêtue (basés)"
                }
            ]
        },
        "LFAB": {
            "nom": "Dieppe-Saint-Aubin",
            "pistes": [
                {
                    "qfu_1": "13",
                    "orientation_1": 126,
                    "qfu_2": "31",
                    "orientation_2": 306,
                    "surface": "Revêtue"
                },
                {
                    "qfu_1": "13L",
                    "orientation_1": 126,
                    "qfu_2": "31R",
                    "orientation_2": 306,
                    "surface": "Non revêtue (basés)"
                }
            ]
        },
        "LFAJ": {
            "nom": "Argentan",
            "pistes": [
                {
                    "qfu_1": "04",
                    "orientation_1": 41,
                    "qfu_2": "22",
                    "orientation_2": 221,
                    "surface": "Non revêtue"
                }
            ]
        },
        "LFOL": {
            "nom": "L'Aigle-Saint-Michel",
            "pistes": [
                {
                    "qfu_1": "07",
                    "orientation_1": 65,
                    "qfu_2": "25",
                    "orientation_2": 245,
                    "surface": "Revêtue"
                }
            ]
        },
        "LFOE": {
            "nom": "Évreux-Fauville",
            "pistes": [
                {
                    "qfu_1": "04",
                    "orientation_1": 38.40,
                    "qfu_2": "22",
                    "orientation_2": 218.42,
                    "surface": "Revêtue (militaire, PPR)"
                }
            ]
        },
        "LFOH": {
            "nom": "Le Havre-Octeville",
            "pistes": [
                {
                    "qfu_1": "04",
                    "orientation_1": 42,
                    "qfu_2": "22",
                    "orientation_2": 222,
                    "surface": "Revêtue"
                }
            ]
        }
    }


def recuperer_meteo(produit, icao):
    """Récupère un METAR ou un TAF auprès de l'API."""

    reponse = requests.get(
        f"{BASE_URL}/{produit}",
        params={
            "ids": icao,
            "format": "raw"
        },
        headers={
            "User-Agent": "MeteoAero/1.0"
        },
        timeout=15
    )

    reponse.raise_for_status()

    return reponse.text.strip()


@app.route("/")
def accueil():
    return render_template("index.html")


@app.route("/api/meteo/<icao>")
def meteo(icao):
    icao = icao.upper()

    if icao not in AERODROMES:
        return jsonify({"erreur": "Aérodrome inconnu"}), 404

    try:
        metar = recuperer_meteo("metar", icao)
        parametres = decoder_metar(metar)
        taf = recuperer_meteo("taf", icao)
        parametres_taf = decoder_taf(taf)

        return jsonify({
            "aerodrome": AERODROMES[icao]["nom"],
            "icao": icao,
            "pistes": AERODROMES[icao]["pistes"],
            "metar": metar or "Aucun METAR disponible.",
            "taf": taf or "Aucun TAF disponible.",
            "parametres": parametres,
            "parametres_taf": parametres_taf,
        })

    except requests.RequestException:
        return jsonify({
            "erreur": "Impossible de récupérer les données météo."
        }), 502


if __name__ == "__main__":
    app.run(debug=True)
