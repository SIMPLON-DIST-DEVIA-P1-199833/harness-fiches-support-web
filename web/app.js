import { listerFiches, ouvrirConversation, poserQuestion } from "./api.js";
import {
	envoyerAvecEntree,
	remplirFiches,
} from "./composants/formulaire/formulaire.js";
import {
	afficherErreur,
	afficherReponse,
	tourConversation,
} from "./composants/tour/tour.js";

const formulaire = document.querySelector("#formulaire");
const question = document.querySelector("#question");
const fiche = document.querySelector("#fiche");
const fil = document.querySelector("#fil");
const conversation = document.querySelector("#conversation");
const nouvelle = document.querySelector("#nouvelle");
const etat = document.querySelector("#etat");
const erreur = document.querySelector("#erreur");
let identifiant;

async function pendant(message, action) {
	const controles = [...formulaire.elements, nouvelle];
	controles.forEach((controle) => {
		controle.disabled = true;
	});
	etat.textContent = message;
	erreur.textContent = "";
	try {
		etat.textContent = await action();
	} catch (echec) {
		etat.textContent = "";
		erreur.textContent = echec.message;
	} finally {
		controles.forEach((controle) => {
			controle.disabled = false;
		});
	}
}

// BAT-1 : ajoute une ligne à 'appel', puis retrouve-la par son identifiant à 'resultat'.
// BAT-2 : à 'confirmation', affiche les choix puis attends la réponse du serveur pour ajouter le résultat au fil.
function suivreEvenement(tour, evenement) {
	switch (evenement.type) {
		case "reponse":
			afficherReponse(tour, evenement.texte);
			break;
		case "erreur":
			afficherErreur(tour, evenement.message);
			break;
		case "appel": {
			const messageAssistant = tour.querySelector(".message-assistant");
			const reponseElement = tour.querySelector(".reponse");
			const outilElement = document.createElement("details");
			outilElement.className = "outil";
			outilElement.setAttribute("data-id", evenement.id);

			const summary = document.createElement("summary");
			summary.textContent = `${evenement.outil} : En cours`;
			outilElement.appendChild(summary);

			const detailsContent = document.createElement("div");
			detailsContent.className = "details-content";
			detailsContent.textContent = `Arguments : ${JSON.stringify(evenement.arguments)}`;
			outilElement.appendChild(detailsContent);

			if (reponseElement) {
				messageAssistant.insertBefore(outilElement, reponseElement);
			} else {
				messageAssistant.appendChild(outilElement);
			}
			break;
		}
		case "resultat": {
			const outilExistante = tour.querySelector(`[data-id="${evenement.id}"]`);
			if (outilExistante) {
				const summary = outilExistante.querySelector("summary");
				if (summary) {
					if (evenement.statut === "execute") {
						summary.textContent = `${evenement.outil} : Exécuté`;
					} else {
						summary.textContent = `${evenement.outil} : Refusé (${evenement.resultat})`;
					}
				}

				const detailsContent = outilExistante.querySelector(".details-content");
				if (detailsContent) {
					detailsContent.textContent = `Résultat : ${evenement.resultat}`;
				}
			}
			break;
		}
	}
}

async function actualiserFiches() {
	remplirFiches(fiche, await listerFiches());
}

envoyerAvecEntree(formulaire, question);

nouvelle.addEventListener("click", async () => {
	await pendant("Ouverture…", async () => {
		({ id: identifiant } = await ouvrirConversation());
		conversation.replaceChildren();
		formulaire.reset();
		await actualiserFiches();
		return "Nouvelle conversation ouverte.";
	});
	question.focus({ preventScroll: true });
});

formulaire.addEventListener("submit", async (evenement) => {
	evenement.preventDefault();
	if (nouvelle.disabled) return;
	const saisie = question.value.trim();
	if (!saisie) {
		erreur.textContent = "Saisis une question.";
		question.focus();
		return;
	}
	const tour = tourConversation(saisie);
	conversation.append(tour);
	fil.scrollTop = fil.scrollHeight;
	await pendant("L’assistant prépare sa réponse…", async () => {
		let recu = false;
		let fin;
		try {
			if (!identifiant) ({ id: identifiant } = await ouvrirConversation());
			// for await attend chaque événement du flux, dans l’ordre d’envoi par le serveur.
			for await (const evenement of poserQuestion(
				identifiant,
				saisie,
				fiche.value,
			)) {
				recu = true;
				suivreEvenement(tour, evenement);
				if (evenement.type === "reponse" || evenement.type === "erreur")
					fin = evenement;
				fil.scrollTop = fil.scrollHeight;
			}
		} catch (echec) {
			// Refus avant le flux : le tour disparaît, la question reste dans la zone de saisie.
			if (!recu) {
				tour.remove();
				throw echec;
			}
		}
		if (!fin)
			afficherErreur(
				tour,
				"La connexion a été interrompue avant la fin du tour.",
			);
		if (fin?.type === "reponse") formulaire.reset();
		fil.scrollTop = fil.scrollHeight;
		try {
			await actualiserFiches();
		} catch {
			return "La liste des fiches n’a pas pu être actualisée.";
		}
		return "";
	});
	question.focus({ preventScroll: true });
});

await pendant("Chargement des fiches…", async () => {
	await actualiserFiches();
	return "";
});
