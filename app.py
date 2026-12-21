from decoder_metar import decoder_metar
from decoder_taf import decoder_taf
from flask import Flask, render_template, jsonify
import requests

app = Flask(__name__)

BASE_URL = "https://aviationweather.gov/api/data"

AERODROMES = {
    "LFOH": "Le Havre-Octeville",
    "LFPG": "Paris Charles-de-Gaulle",
    "LFPO": "Paris-Orly",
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
            "aerodrome": AERODROMES[icao],
            "icao": icao,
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
