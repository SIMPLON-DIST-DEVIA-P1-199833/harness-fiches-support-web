// Noms de paquets npm, traduits en adresses par la table d’import de index.html.
import { marked } from "marked";
import DOMPurify from "dompurify";

export function tourConversation(question) {
  const tour = document.querySelector("#tour").content.cloneNode(true).firstElementChild;
  tour.querySelector(".question").textContent = question;
  return tour;
}

export function addCall(turn, event) {
  // One line per tool call, can be opened
  const line = document.createElement("details");
  line.className = "call-line";
  // keep call id for when result arrives
  line.dataset.id = event.id;

  // Visibile part, even with tab - tool call, file name, status
  // Shows the model data as text
  const summary = document.createElement("summary");
  let text = event.outil;
  // check we have name of the request fiche
  if (event.arguments.nom) {
    text = text + " " + event.arguments.nom;
  }
  summary.textContent = text + " : En cours"

  // Hidden until line is opened, args from model
  const args = document.createElement("pre");
  args.textContent = "Arguments: " + JSON.stringify(event.arguments);

  line.append(summary, args);
  // Each new line goes just before the answer
  turn.querySelector(".reponse").before(line);
}

export function updateCall(turn, event) {
    // For this turn, search for the id
    const line = turn.querySelector(`[data-id="${event.id}"]`);
    const summary = line.querySelector("summary");

    // State written directly as text
    if (event.statut === "execute") {
        summary.textContent = summary.textContent.replace("En cours", "Execute");
    } else {
        summary.textContent = summary.textContent.replace("En cours", "Refuse");
    }

    // Hidden until line is opened
    const result = document.createElement("pre");
    result.textContent = "Résultat : " + event.resultat;
    line.append(result);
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
