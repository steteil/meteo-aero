
import re


def decoder_vent_taf(groupe):
    motif = r"^(VRB|\d{3})(\d{2,3})(?:G(\d{2,3}))?KT$"
    resultat = re.fullmatch(motif, groupe)

    if not resultat:
        return None

    direction, vitesse, rafales = resultat.groups()

    if direction == "VRB":
        direction = "Variable"
    else:
        direction = f"{direction}°"

    vent = f"{direction} à {vitesse} kt"

    if rafales:
        vent += f", rafales à {rafales} kt"

    return vent


def decoder_visibilite_taf(groupe):
    if re.fullmatch(r"\d{4}", groupe):
        if groupe == "9999":
            return "10 km ou plus"
        return f"{int(groupe)} m"

    return None


def decoder_temps_taf(groupe):
    from decoder_metar import decoder_temps_present

    return decoder_temps_present(groupe)
    


def decoder_nuages_taf(groupe):
    motif = r"^(FEW|SCT|BKN|OVC)(\d{3}|///)(CB|TCU|///)?$"
    resultat = re.fullmatch(motif, groupe)

    if not resultat:
        return None

    code, hauteur, type_nuage = resultat.groups()

    couvertures = {
        "FEW": "Quelques nuages",
        "SCT": "Nuages épars",
        "BKN": "Nuages fragmentés",
        "OVC": "Ciel couvert"
    }

    altitude = (
        "Hauteur inconnue"
        if hauteur == "///"
        else f"{int(hauteur) * 100} ft"
    )

    return {
        "code": code,
        "couverture": couvertures[code],
        "altitude": altitude,
        "type": type_nuage if type_nuage in ("CB", "TCU") else None
    }



def decoder_periode_taf(groupes):
    periodes = []
    periode_actuelle = None

    i = 0

    while i < len(groupes):
        groupe = groupes[i]

        # Ignorer l'en-tête du TAF
        if groupe in ("TAF", "AMD", "COR", "CNL"):
            i += 1
            continue

        # Ignorer l'aérodrome
        if re.fullmatch(r"[A-Z]{4}", groupe):
            i += 1
            continue

        # Ignorer la date d'émission
        if re.fullmatch(r"\d{6}Z", groupe):
            i += 1
            continue

        # Ignorer la période générale de validité
        if re.fullmatch(r"\d{4}/\d{4}", groupe):
            i += 1
            continue

        nouveau = None

        # Nouvelle prévision FM
        if re.fullmatch(r"FM\d{6}", groupe):
            nouveau = {
                "type": "FM",
                "periode": groupe[2:],
                "probabilite": None,
                "groupes": []
            }

        # Évolution BECMG ou TEMPO
        elif groupe in ("BECMG", "TEMPO"):
            periode = None

            if i + 1 < len(groupes) and re.fullmatch(
                r"\d{4}/\d{4}", groupes[i + 1]
            ):
                periode = groupes[i + 1]
                i += 1

            nouveau = {
                "type": groupe,
                "periode": periode,
                "probabilite": None,
                "groupes": []
            }

        # Probabilités
        elif groupe in ("PROB30", "PROB40"):
            probabilite = int(groupe[4:])
            type_groupe = "PROB"

            if i + 1 < len(groupes) and groupes[i + 1] == "TEMPO":
                type_groupe = "PROB_TEMPO"
                i += 1

            periode = None

            if i + 1 < len(groupes) and re.fullmatch(
                r"\d{4}/\d{4}", groupes[i + 1]
            ):
                periode = groupes[i + 1]
                i += 1

            nouveau = {
                "type": type_groupe,
                "periode": periode,
                "probabilite": probabilite,
                "groupes": []
            }

        if nouveau:
            if periode_actuelle:
                periodes.append(periode_actuelle)

            periode_actuelle = nouveau

        elif periode_actuelle is not None:
            periode_actuelle["groupes"].append(groupe)

        else:
            # Prévision initiale
            periode_actuelle = {
                "type": "BASE",
                "periode": None,
                "probabilite": None,
                "groupes": [groupe]
            }

        i += 1

    if periode_actuelle:
        periodes.append(periode_actuelle)

    return periodes

def decoder_groupes_taf(groupes):
    resultat = {
        "vent": "Non disponible",
        "visibilite": "Non disponible",
        "nuages": [],
        "temps_present": []
    }

    for groupe in groupes:
        vent = decoder_vent_taf(groupe)
        if vent:
            resultat["vent"] = vent

        visibilite = decoder_visibilite_taf(groupe)
        if visibilite:
            resultat["visibilite"] = visibilite

        nuage = decoder_nuages_taf(groupe)
        if nuage:
            resultat["nuages"].append(nuage)

        temps = decoder_temps_taf(groupe)
        if temps:
            resultat["temps_present"].append(temps)

    return resultat


def decoder_parametres_periodes(periodes):
    conditions_dominantes = {
        "vent": "Non disponible",
        "visibilite": "Non disponible",
        "nuages": [],
        "temps_present": []
    }

    for periode in periodes:
        parametres = decoder_groupes_taf(periode["groupes"])

        # Les groupes temporaires et probabilistes
        # ne modifient pas les conditions dominantes.
        if periode["type"] not in ("TEMPO", "PROB", "PROB_TEMPO"):

            for cle in ("vent", "visibilite"):
                if parametres[cle] != "Non disponible":
                    conditions_dominantes[cle] = parametres[cle]

            for cle in ("nuages", "temps_present"):
                if parametres[cle]:
                    conditions_dominantes[cle] = parametres[cle]

        periode.update(parametres)

        # État des conditions dominantes après FM ou BECMG
        if periode["type"] in ("FM", "BECMG"):
            periode["conditions_apres"] = {
                "vent": conditions_dominantes["vent"],
                "visibilite": conditions_dominantes["visibilite"],
                "nuages": list(conditions_dominantes["nuages"]),
                "temps_present": list(conditions_dominantes["temps_present"])
            }

    return periodes


def decoder_taf(taf):
    resultat = {
        "aerodrome": None,
        "date_emission": None,
        "validite": None,
        "groupes": [],
        "vent": "Non disponible",
        "visibilite": "Non disponible",
        "nuages": [],
        "temps_present": [],
        "periodes": [],
    }

    if not taf:
        return resultat

    groupes = taf.split()

    for i, groupe in enumerate(groupes):
        # Aérodrome
        if re.fullmatch(r"[A-Z]{4}", groupe) and resultat["aerodrome"] is None:
            resultat["aerodrome"] = groupe

        # Date d'émission : 211800Z
        if re.fullmatch(r"\d{6}Z", groupe):
            if resultat["date_emission"] is None:
                resultat["date_emission"] = groupe

        # Période de validité : 2118/2224
        if re.fullmatch(r"\d{4}/\d{4}", groupe):
            resultat["validite"] = groupe
            
        # Vent
        vent = decoder_vent_taf(groupe)
        if vent:
            resultat["vent"] = vent

        # Visibilité
        visibilite = decoder_visibilite_taf(groupe)
        if visibilite:
            resultat["visibilite"] = visibilite
            
        # Nuages
        nuages = decoder_nuages_taf(groupe)
        if nuages:
            resultat["nuages"].append(nuages)

        # Temps présent
        temps = decoder_temps_taf(groupe)
        if temps:
            resultat["temps_present"].append(temps)
    
    resultat["periodes"] = decoder_parametres_periodes(
        decoder_periode_taf(groupes)
)    
    return resultat
