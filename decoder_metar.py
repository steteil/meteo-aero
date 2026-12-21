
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
        "point_rosee": "Non disponible"
    }

    groupes = metar.split()

    for groupe in groupes:

        # Vent : direction, vitesse et éventuelle rafale
        vent = re.match(
            r"^(VRB|\d{3})(\d{2,3})(?:G(\d{2,3}))?KT$",
            groupe
        )

        if vent:
            direction, vitesse, rafale = vent.groups()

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
                    resultat["visibilite"] = (
                        f"{metres / 1000:g} km"
                    )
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

    return resultat
