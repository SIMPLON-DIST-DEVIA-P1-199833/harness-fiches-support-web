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

function miseEnForme(titre, texte) {
  const element = document.createElement("div");
  const entete = document.createElement("strong");
  entete.textContent = titre;
  const contenu = document.createElement("pre");
  contenu.textContent = texte;
  element.append(entete, contenu);
  return element;
}

export function ajouterAppel(tour, evenement) {
  const appel = document.createElement("details");
  appel.className = "appel";
  appel.dataset.id = evenement.id;
  const fiche = evenement.arguments?.nom;
  const libelle = fiche ? `${evenement.outil} (${fiche})` : evenement.outil;
  appel.dataset.libelle = libelle;
  const resume = document.createElement("summary");
  resume.textContent = `${libelle} : En cours`;
  const arguments_ = typeof evenement.arguments === "string"
    ? evenement.arguments
    : JSON.stringify(evenement.arguments, null, 2);
  appel.append(resume, miseEnForme("Arguments", arguments_));
  tour.querySelector(".message-assistant").before(appel);
}

export function completerAppel(tour, evenement) {
  const appel = tour.querySelector(`.appel[data-id="${evenement.id}"]`);
  if (!appel) return;
  const etat = evenement.statut === "execute" ? "Exécuté" : "Refusé";
  appel.querySelector("summary").textContent = `${appel.dataset.libelle} : ${etat}`;
  appel.append(miseEnForme("Résultat", evenement.resultat));
}