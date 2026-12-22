function formaterChangements(avant, apres) {
    const afficherNuages = nuages =>
        nuages.map(n => `${n.code} ${n.altitude}`).join(" / ") || "Aucun";

    const afficherTemps = temps =>
        temps.join(" / ") || "Aucun";

    const parametres = [
        {
            nom: "Vent",
            avant: avant.vent,
            apres: apres.vent
        },
        {
            nom: "Visibilité",
            avant: avant.visibilite,
            apres: apres.visibilite
        },
        {
            nom: "Nuages",
            avant: afficherNuages(avant.nuages),
            apres: afficherNuages(apres.nuages)
        },
        {
            nom: "Temps",
            avant: afficherTemps(avant.temps_present),
            apres: afficherTemps(apres.temps_present)
        }
    ];

    const changements = parametres.filter(
        p => p.avant !== p.apres
    );

    if (changements.length === 0) {
        return ["Aucun changement de paramètre décodé."];
    }

    return changements.flatMap(p => [
        `${p.nom} avant : ${p.avant}`,
        `${p.nom} après : ${p.apres}`
    ]);
}

Chart.register(ChartDataLabels);
function afficherChronologieTAF(taf) {
    const conteneur = document.getElementById("taf-timeline");
	
	const titre = document.getElementById("titre-timeline");

	if (taf.validite && taf.date_emission) {
		const jourEmission = parseInt(
			taf.date_emission.substring(0, 2), 10
		);

		const jourValidite = parseInt(
			taf.validite.substring(0, 2), 10
		);

		const maintenant = new Date();

		// Retrouver le mois et l'année de l'émission
		let annee = maintenant.getUTCFullYear();
		let mois = maintenant.getUTCMonth();

		let dateEmission = new Date(
			Date.UTC(annee, mois, jourEmission)
		);

		const ecart = dateEmission - maintenant;

		if (ecart > 15 * 24 * 60 * 60 * 1000) {
			dateEmission.setUTCMonth(dateEmission.getUTCMonth() - 1);
		} else if (ecart < -15 * 24 * 60 * 60 * 1000) {
			dateEmission.setUTCMonth(dateEmission.getUTCMonth() + 1);
		}

		// Déterminer la date de début de validité
		let dateValidite = new Date(Date.UTC(
			dateEmission.getUTCFullYear(),
			dateEmission.getUTCMonth(),
			jourValidite
		));

		if (dateValidite < dateEmission) {
			dateValidite.setUTCMonth(dateValidite.getUTCMonth() + 1);
		}

		const dateFormatee = dateValidite.toLocaleDateString("fr-FR", {
			day: "numeric",
			month: "long",
			year: "numeric",
			timeZone: "UTC"
		});

		titre.textContent =
			`Évolution des conditions prévues — ${dateFormatee}`;
	}
	
	conteneur.innerHTML = `
        <canvas id="taf-chart"></canvas>
    `;

	const periodes = taf.periodes;

	if (!periodes || periodes.length === 0) {
		conteneur.innerHTML = "<p>Aucune prévision disponible.</p>";
		return;
	}

	const debut = periodes[0].debut_h;
	const fin = debut + 24;
	
	const changements = periodes
    .filter(p =>
        ["FM", "BECMG"].includes(p.type) &&
        p.conditions_effectives_h !== null &&
        p.conditions_effectives_h !== undefined
    )
    .sort((a, b) =>
        a.conditions_effectives_h - b.conditions_effectives_h
    );

	const segments = [];

	let heureActuelle = debut;
	let conditionsActuelles = periodes[0].conditions_apres || periodes[0];

	for (const changement of changements) {
		const heureChangement = changement.conditions_effectives_h;

		if (heureChangement > heureActuelle) {
			segments.push({
				debut: heureActuelle,
				fin: Math.min(heureChangement, fin),
				conditions: conditionsActuelles
			});
		}

		heureActuelle = heureChangement;
		conditionsActuelles = changement.conditions_apres;
	}

	if (heureActuelle < fin) {
		segments.push({
			debut: heureActuelle,
			fin: fin,
			conditions: conditionsActuelles
		});
	}

	const temporaires = periodes
		.filter(p =>
			["TEMPO", "PROB", "PROB_TEMPO"].includes(p.type) &&
			p.debut_h !== null &&
			p.fin_h !== null
		)
		.map(p => ({
			x: [p.debut_h, p.fin_h],
			y: "Temporaires",
			type: p.type,
			probabilite: p.probabilite,
			conditions: p
		}));
		
	const transitions = periodes
		.filter(p =>
			p.type === "BECMG" &&
			p.debut_h !== null &&
			p.fin_h !== null
		)
		.map(p => ({
			x: [p.debut_h, p.fin_h],
			y: "Transitions BECMG",
			type: "BECMG",
			conditions_avant: p.conditions_avant,
			conditions_apres: p.conditions_apres
		}));
	
	const donneesGraphique = {
		datasets: [
			{
				label: "Conditions dominantes",
				data: segments.map(s => ({
					x: [s.debut, s.fin],
					y: "Dominantes",
					conditions: s.conditions
				})),
				backgroundColor: "#4b9cd3",
				borderRadius: 4,
				barThickness: 32,
				borderWidth: 2,
				borderColor: "#172235",
				grouped: false,
				datalabels: {
					display: true,
					color: "#ffffff",
					font: {
						size: 10
					},
					formatter: (valeur, contexte) => {
						const c = valeur.conditions;

						return [
							c.vent,
							c.visibilite
						];
					}
				}
			},
			{
				label: "Conditions temporaires",
				data: temporaires,
				backgroundColor: "#e5a84b",
				borderRadius: 4,
				barThickness: 24,
				grouped: false,
				datalabels: {
					display: true,
					color: "#172235",
					font: {
						size: 10,
						weight: "bold"
					},
					formatter: valeur => {
						if (valeur.type === "PROB_TEMPO") {
							return `PROB ${valeur.probabilite}%`;
						}

						if (valeur.type === "PROB") {
							return `PROB ${valeur.probabilite}%`;
						}

						return "TEMPO";
					}
				}
			},
			{
				label: "Transitions BECMG",
				data: transitions,
				backgroundColor: "#a78bca",
				borderRadius: 4,
				barThickness: 24,
				grouped: false,
				datalabels: {
					display: true,
					color: "#ffffff",
					font: {
						size: 10,
						weight: "bold"
					},
					formatter: () => "BECMG"
				}
			}
		]
	};

	new Chart(document.getElementById("taf-chart"), {
		type: "bar",
		data: donneesGraphique,
		options: {
			indexAxis: "y",
			responsive: true,
			maintainAspectRatio: false,
			scales: {
				x: {
					type: "linear",
					min: debut,
					max: fin,
					title: {
						display: true,
						text: "Heures UTC"
					},
					ticks: {
						stepSize: 2,
						callback: valeur => {
						const jour = Math.floor(valeur / 24);
						const heure = ((valeur % 24) + 24) % 24;

						const heureFormatee = String(heure).padStart(2, "0") + " h";

						return jour > 0
							? `${heureFormatee} (J+${jour})`
							: heureFormatee;
						}
					},
					grid: {
						display: true,
						color: "rgba(157, 174, 194, 0.15)",
						lineWidth: 1
					},
				},
				y: {
					type: "category",
					labels: [
						"Dominantes",
						"Transitions BECMG",
						"Temporaires"
					],
					offset: true
				}
			},
			plugins: {
				legend: {
					position: "bottom"
				},
				tooltip: {
					callbacks: {
						label: contexte => {
							const p = contexte.raw;

							if (p.type === "BECMG") {
								return [
									"Transition BECMG",
									"Conditions avant :",
									...formaterChangements( p.conditions_avant, p.conditions_apres)
									]; 
								}

							const c = p.conditions;

							const titre = p.type === "PROB_TEMPO"
								? `PROB ${p.probabilite}% TEMPO`
								: p.type === "PROB"
									? `PROB ${p.probabilite}%`
									: p.type === "TEMPO"
										? "TEMPO"
										: "Conditions dominantes";

							return [
								titre,
								`Vent : ${c.vent}`,
								`Visibilité : ${c.visibilite}`,
								`Nuages : ${c.nuages.map(n => n.code + " " + n.altitude).join(" / ") || "Non renseignés"}`,
								`Temps : ${c.temps_present.join(" / ") || "Aucun phénomène"}`
							];
						}
					}
				}
			}
		}
	});
}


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
		
		const t = donnees.parametres_taf;
		
		afficherChronologieTAF(t);
		
		const tafDecode = document.querySelector("#taf-decode");

		tafDecode.innerHTML = t.periodes.map(periode => {
			const titre = periode.type === "BASE"
				? "Prévision initiale"
				: periode.type === "PROB_TEMPO"
					? `Probabilité ${periode.probabilite}% - TEMPO`
					: periode.type === "PROB"
						? `Probabilité ${periode.probabilite}%`
						: periode.type;

			return `
				<div class="taf-period ${["PROB", "PROB_TEMPO"].includes(periode.type) ? "taf-prob" : ""}">
					<h3>${titre}</h3>
					<p><strong>Période :</strong> ${periode.periode || "Début de validité"}</p>
					<p><strong>Vent :</strong> ${periode.conditions_apres?.vent || periode.vent}</p>
					<p><strong>Visibilité :</strong> ${periode.conditions_apres?.visibilite || periode.visibilite}</p>
					<p><strong>Nuages :</strong> ${(periode.conditions_apres?.nuages || periode.nuages).length ? (periode.conditions_apres?.nuages || periode.nuages).map(n => `${n.code} ${n.altitude}`).join(" / ")
						: "Non renseignés"}</p>
					<p><strong>Temps :</strong> ${(periode.conditions_apres?.temps_present || periode.temps_present).length? (periode.conditions_apres?.temps_present || periode.temps_present).join(" / ")
						: "Aucun phénomène signalé"}</p>
				</div>
			`;
		}).join("");
		
		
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
				<small>QNH</small>
				<strong>${p.qnh}</strong>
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
				<small>Plafond nuageux</small>
				<strong>${p.plafond}</strong>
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
