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
  const appel = document.createElement("p");
  appel.className = "appel";
  const fiche = JSON.parse(evenement.arguments).nom;
  appel.textContent = `Appel de l'outil ${evenement.outil} sur la fiche ${fiche}...`;
  tour.querySelector(".intermediaire").append(appel);
  // Garder l'indicateur de l'assistant de message à "aria-busy": traitement en cours
}


export function afficherResultat(tour, message) {
  const resultat = document.createElement("p");
  message = `<details><summary>Résultat outil</summary>${message}</details>`;
  resultat.className = "resultat";
  const msg = DOMPurify.sanitize(marked.parse(message), { FORBID_TAGS: ["img"]});
  resultat.innerHTML = msg;
  tour.querySelector(".intermediaire").append(resultat);
  tour.querySelector(".message-assistant").removeAttribute("aria-busy");
}