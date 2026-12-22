
import re


def decoder_temperature(valeur):
    """Convertit une température METAR en nombre signé."""

    if valeur.startswith("M"):
        return -int(valeur[1:])

    return int(valeur)


def decoder_metar(metar):
    """Extrait quelques paramètres d'un METAR brut."""

    resultat = {
        "vent": "Non disponible",
        "visibilite": "Non disponible",
        "temperature": "Non disponible",
        "point_rosee": "Non disponible",
        "nuages": [],
        "temps_present": [],
        "qnh": "Non disponible",
        "plafond": "Non déterminé",
        "direction_vent": None,
        "vitesse_vent": None,
        "rafale_vent": None,
    }

    groupes = metar.split()

    couvertures = {
        "FEW": "Quelques nuages",
        "SCT": "Nuages épars",
        "BKN": "Nuages fragmentés",
        "OVC": "Ciel couvert"
    }

    for groupe in groupes:

        # Vent
        vent = re.match(
            r"^(VRB|\d{3})(\d{2,3})(?:G(\d{2,3}))?KT$",
            groupe
        )

        if vent:
            direction, vitesse, rafale = vent.groups()
            resultat["direction_vent"] = (
                int(direction) if direction != "VRB" else None
            )
            resultat["vitesse_vent"] = int(vitesse)
            resultat["rafale_vent"] = int(rafale) if rafale else None

            if direction == "VRB":
                texte = f"Variable, {vitesse} kt"
            else:
                texte = f"{direction}°, {vitesse} kt"

            if rafale:
                texte += f", rafales {rafale} kt"

            resultat["vent"] = texte

        # Visibilité
        if re.fullmatch(r"\d{4}", groupe):

            if groupe == "9999":
                resultat["visibilite"] = "10 km ou plus"
            else:
                metres = int(groupe)

                if metres >= 1000:
                    resultat["visibilite"] = f"{metres / 1000:g} km"
                else:
                    resultat["visibilite"] = f"{metres} m"

        # Température et point de rosée
        temperature = re.match(
            r"^(M?\d{2})/(M?\d{2})$",
            groupe
        )

        if temperature:
            temp, rosee = temperature.groups()

            resultat["temperature"] = (
                f"{decoder_temperature(temp)} °C"
            )

            resultat["point_rosee"] = (
                f"{decoder_temperature(rosee)} °C"
            )

        # Nuages
        nuage = re.fullmatch(
            r"(FEW|SCT|BKN|OVC)(\d{3}|///)(CB|TCU|///)?",
            groupe
        )

        if nuage:
            code, hauteur, type_nuage = nuage.groups()

            if hauteur == "///":
                altitude = "Hauteur inconnue"
            else:
                altitude = f"{int(hauteur) * 100} ft"

            resultat["nuages"].append({
                "code": code,
                "couverture": couvertures[code],
                "altitude": altitude,
                "type": type_nuage if type_nuage in ("CB", "TCU") else None,
                "temps_present": []
            })
            
        # Phénomènes météorologiques
        temps = decoder_temps_present(groupe)

        if temps:
            resultat["temps_present"].append(temps)
            
        # Pression atmosphérique (QNH)
        qnh = re.fullmatch(r"Q(\d{4})", groupe)

        if qnh:
            resultat["qnh"] = f"{int(qnh.group(1))} hPa"
            
        # Calcul du plafond nuageux
        plafonds = [
            nuage["altitude"]
            for nuage in resultat["nuages"]
            if nuage["code"] in ("BKN", "OVC")
            and nuage["altitude"] != "Hauteur inconnue"
        ]

        if plafonds:
            altitude = min(
                int(plafond.split()[0])
                for plafond in plafonds
            )
            resultat["plafond"] = f"{altitude} ft"

    return resultat


def decoder_temps_present(groupe):
    """Traduit un groupe de phénomène météorologique."""

    intensites = {
        "-": "faible",
        "+": "forte",
        "": "modérée"
    }

    descripteurs = {
        "MI": "bancs de",
        "PR": "partiel",
        "BC": "bancs de",
        "DR": "chasse basse de",
        "BL": "chasse élevée de",
        "SH": "averses de",
        "TS": "orage avec",
        "FZ": "verglaçant"
    }

    phenomenes = {
        "DZ": "bruine",
        "RA": "pluie",
        "SN": "neige",
        "SG": "neige en grains",
        "IC": "cristaux de glace",
        "PL": "granules de glace",
        "GR": "grêle",
        "GS": "grésil",
        "UP": "précipitations inconnues",
        "BR": "brume",
        "FG": "brouillard",
        "FU": "fumée",
        "VA": "cendres volcaniques",
        "DU": "poussière",
        "SA": "sable",
        "HZ": "brume sèche",
        "PO": "tourbillons de poussière",
        "SQ": "grains",
        "FC": "trombe ou nuage en entonnoir",
        "SS": "tempête de sable",
        "DS": "tempête de poussière"
    }

    correspondance = re.fullmatch(
        r"([+-]?)(MI|PR|BC|DR|BL|SH|TS|FZ)?"
        r"(DZ|RA|SN|SG|IC|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS)+",
        groupe
    )

    if not correspondance:
        return None

    intensite, descripteur, codes = correspondance.groups()

    elements = re.findall(
        r"DZ|RA|SN|SG|IC|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS",
        codes
    )

    description = " et ".join(
        phenomenes[code] for code in elements
    )

    if descripteur:
        prefixe = descripteurs[descripteur]

        if descripteur == "TS":
            description = f"{prefixe} {description}"
        else:
            description = f"{prefixe} {description}"

    if intensite:
        niveau = intensites[intensite]
        description += f" ({niveau})"

    return description.capitalize()
