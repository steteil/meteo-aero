
async function chargerMeteo(icao) {
    const metar = document.getElementById("metar");
    const taf = document.getElementById("taf");
    const statut = document.getElementById("statut");

    statut.textContent = "Récupération des données...";
    metar.textContent = "Chargement...";
    taf.textContent = "Chargement...";

    try {
        const reponse = await fetch(`/api/meteo/${icao}`);

        const donnees = await reponse.json();

        if (!reponse.ok) {
            throw new Error(donnees.erreur || "Erreur serveur");
        }

		metar.textContent = donnees.metar;

		const p = donnees.parametres;

		document.querySelector(".parameters").innerHTML = `
			<div class="parameter">
				<small>Vent</small>
				<strong>${p.vent}</strong>
			</div>

			<div class="parameter">
				<small>Visibilité</small>
				<strong>${p.visibilite}</strong>
			</div>

			<div class="parameter">
				<small>Température</small>
				<strong>${p.temperature}</strong>
			</div>

			<div class="parameter">
				<small>Point de rosée</small>
				<strong>${p.point_rosee}</strong>
			</div>
			
			<div class="parameter">
				<small>Nuages</small>
				<strong>
					${p.nuages.length === 0
						? "Non renseignés"
						: p.nuages.map(n =>
							`${n.code} ${n.altitude}`
						).join(" / ")
					}
				</strong>
			</div>
			
			<div class="parameter">
				<small>Temps présent</small>
				<strong>
					${p.temps_present.length === 0
						? "Aucun phénomène signalé"
						: p.temps_present.join(" / ")
					}
				</strong>
			</div>
			
		`;
		
        taf.textContent = donnees.taf;

        statut.textContent = "● Données récupérées";

    } catch (erreur) {
        metar.textContent = "METAR indisponible.";
        taf.textContent = "TAF indisponible.";

        statut.textContent = "● Erreur de connexion";

        console.error(erreur);
    }
}


// Chargement initial
chargerMeteo("LFOH");


// Changement d'aérodrome
document.getElementById("aerodrome").addEventListener(
    "change",
    function () {
        chargerMeteo(this.value);
    }
);
