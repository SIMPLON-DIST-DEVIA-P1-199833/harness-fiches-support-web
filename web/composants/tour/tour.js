// Noms de paquets npm, traduits en adresses par la table d’import de index.html.
import { marked } from "marked";
import DOMPurify from "dompurify";

export function tourConversation(question) {
  const tour = document.querySelector("#tour").content.cloneNode(true).firstElementChild;
  tour.querySelector(".question").textContent = question;
  return tour;
}

export function afficherReponse(tour, reponse) {
  // marked convertit le Markdown en HTML, DOMPurify retire ce qui pourrait exécuter du code.
  // Sans <img>, une réponse ne peut pas faire charger une adresse externe sans clic.
  const html = DOMPurify.sanitize(marked.parse(reponse), { FORBID_TAGS: ["img"] });
  tour.querySelector(".reponse").innerHTML = html;
  tour.querySelector(".message-assistant").removeAttribute("aria-busy");
}

export function afficherErreur(tour, message) {
  const erreur = document.createElement("p");
  erreur.className = "erreur";
  erreur.textContent = message;
  tour.querySelector(".reponse").append(erreur);
  tour.querySelector(".message-assistant").removeAttribute("aria-busy");
}

export function afficherAppel(tour, evenement) {
  const ligne = document.createElement("li");
  const details = document.createElement("details");
  const summary = document.createElement("summary");
  ligne.dataset.id = evenement.id;
  summary.textContent = `${evenement.outil} : en cours`;
  const arguments_ = document.createElement("pre");
  const titreArguments = document.createElement("p");
  titreArguments.className = "libelle";
  titreArguments.textContent = "Arguments";
  arguments_.textContent = typeof evenement.arguments === "string" ? evenement.arguments : JSON.stringify(evenement.arguments, null, 2);
  details.append(summary, titreArguments, arguments_);
  ligne.append(details);
  tour.querySelector(".appels").append(ligne);
}

export function afficherResultat(tour, evenement){
  const ligne = tour.querySelector(`[data-id="${evenement.id}"]`);
  ligne.querySelector("summary").textContent = evenement.statut === "execute" ? `${evenement.outil} : exécuté` : `${evenement.outil} : refusé`;
  const titreSortie = document.createElement("p");
  titreSortie.className = "libelle";
  titreSortie.textContent = "Résultat";
  const sortie = document.createElement("pre");
  sortie.textContent = evenement.resultat;
  ligne.querySelector("details").append(titreSortie, sortie);
}