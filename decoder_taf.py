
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

def extraire_horaires_periode(periode):
    if not periode:
        return None, None

    resultat = re.fullmatch(r"(\d{4})/(\d{4})", periode)

    if not resultat:
        return None, None

    debut, fin = resultat.groups()

    return debut, fin

def heure_continue(horaire, jour_reference):
    if not horaire:
        return None

    jour = int(horaire[:2])
    heure = int(horaire[2:4])

    return (jour - jour_reference) * 24 + heure
    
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
            horaire = groupe[2:]

            nouveau = {
                "type": "FM",
                "periode": horaire,
                "debut": horaire,
                "fin": None,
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

            debut, fin = extraire_horaires_periode(periode)

            nouveau = {
                "type": groupe,
                "periode": periode,
                "debut": debut,
                "fin": fin,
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

            debut, fin = extraire_horaires_periode(periode)

            nouveau = {
                "type": type_groupe,
                "periode": periode,
                "debut": debut,
                "fin": fin,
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
                "debut": None,
                "fin": None,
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

    jour_reference = None

    for periode in periodes:
        if periode.get("debut"):
            jour_reference = int(periode["debut"][:2])
            break

    def copier_conditions():
        return {
            "vent": conditions_dominantes["vent"],
            "visibilite": conditions_dominantes["visibilite"],
            "nuages": list(conditions_dominantes["nuages"]),
            "temps_present": list(conditions_dominantes["temps_present"])
        }

    def appliquer_parametres(parametres):
        for cle in ("vent", "visibilite"):
            if parametres[cle] != "Non disponible":
                conditions_dominantes[cle] = parametres[cle]

        for cle in ("nuages", "temps_present"):
            if parametres[cle]:
                conditions_dominantes[cle] = parametres[cle]

    for periode in periodes:

        periode["debut_h"] = (
            heure_continue(periode.get("debut"), jour_reference)
            if jour_reference is not None else None
        )

        periode["fin_h"] = (
            heure_continue(periode.get("fin"), jour_reference)
            if jour_reference is not None else None
        )

        parametres = decoder_groupes_taf(periode["groupes"])
        periode.update(parametres)

        type_periode = periode["type"]

        if type_periode in ("TEMPO", "PROB", "PROB_TEMPO"):
            continue

        if type_periode == "BASE":
            appliquer_parametres(parametres)

        elif type_periode in ("FM", "BECMG"):

            periode["conditions_avant"] = copier_conditions()

            appliquer_parametres(parametres)

            periode["conditions_apres"] = copier_conditions()

            if type_periode == "FM":
                periode["conditions_effectives_h"] = periode["debut_h"]

            elif type_periode == "BECMG":
                periode["conditions_effectives_h"] = periode["fin_h"]

    return periodes



def conditions_a_heure(periodes, heure_h):
    """
    Retourne les conditions dominantes et temporaires
    applicables à une heure donnée.
    """

    conditions = {
        "vent": "Non disponible",
        "visibilite": "Non disponible",
        "nuages": [],
        "temps_present": []
    }

    # Conditions initiales
    for periode in periodes:
        if periode["type"] == "BASE":
            for cle in conditions:
                if cle in periode:
                    conditions[cle] = periode[cle]
            break

    # Changements dominants
    changements = [
        periode
        for periode in periodes
        if periode["type"] in ("FM", "BECMG")
        and periode.get("conditions_effectives_h") is not None
        and periode["conditions_effectives_h"] <= heure_h
    ]

    changements.sort(
        key=lambda periode: periode["conditions_effectives_h"]
    )

    for periode in changements:
        conditions = {
            cle: list(valeur) if isinstance(valeur, list) else valeur
            for cle, valeur in periode["conditions_apres"].items()
        }

    # Conditions temporaires actives
    temporaires = []

    for periode in periodes:
        if periode["type"] not in ("TEMPO", "PROB", "PROB_TEMPO"):
            continue

        debut = periode.get("debut_h")
        fin = periode.get("fin_h")

        if debut is None or fin is None:
            continue

        if debut <= heure_h < fin:
            temporaires.append({
                "type": periode["type"],
                "probabilite": periode.get("probabilite"),
                "vent": periode["vent"],
                "visibilite": periode["visibilite"],
                "nuages": periode["nuages"],
                "temps_present": periode["temps_present"]
            })

    return {
        "dominantes": conditions,
        "temporaires": temporaires
    }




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
    
    for groupe in groupes:
        if re.fullmatch(r"\d{4}/\d{4}", groupe):
            debut_validite = groupe.split("/")[0]
            break
    else:
        debut_validite = None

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
            if resultat["validite"] is None:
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
    
    periodes = decoder_periode_taf(groupes)

    if periodes and debut_validite and periodes[0]["type"] == "BASE":
        periodes[0]["debut"] = debut_validite

    resultat["periodes"] = decoder_parametres_periodes(periodes)

    return resultat
