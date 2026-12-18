// Noms de paquets npm, traduits en adresses par la table d’import de index.html.
import { marked } from "marked";
import DOMPurify from "dompurify";

export function tourConversation(question) {
  const tour = document.querySelector("#tour").content.cloneNode(true).firstElementChild;
  tour.querySelector(".question").textContent = question;
  return tour;
}

function nomFiche(valeur) {
  if (valeur && typeof valeur === "object" && !Array.isArray(valeur) && valeur.nom) {
    return String(valeur.nom);
  }
  return null;
}

export function ajouterAppel(tour, appel) {
  const liste = tour.querySelector(".appels");
  if (!liste) return;

  // La structure de la ligne vient du gabarit #appel (index.html) ; on ne fait que la remplir.
  const ligne = document.querySelector("#appel").content.cloneNode(true).firstElementChild;
  ligne.dataset.id = appel.id;

  const nom = nomFiche(appel.arguments);
  ligne.querySelector(".appel-outil").textContent = `Outil ${appel.outil}` + (nom ? ` · ${nom}` : "");

  // Texte brut quand les arguments ne sont pas du JSON valide (événement « invalide »).
  ligne.querySelector(".arguments").textContent = typeof appel.arguments === "string"
    ? appel.arguments
    : JSON.stringify(appel.arguments, null, 2);

  liste.append(ligne);
}

export function mettreAJourAppel(tour, evenement) {
  const ligne = [...tour.querySelectorAll(".appel")].find((element) => element.dataset.id === evenement.id);
  if (!ligne) return;

  // Le motif renvoyé au modèle commence souvent par « Refusé : » : ne pas le répéter.
  const motif = evenement.resultat.replace(/^Refusé\s*:\s*/, "");
  ligne.querySelector(".appel-etat").textContent = evenement.statut === "execute"
    ? "Exécuté"
    : `Refusé : ${motif}`;

  const resultat = ligne.querySelector(".resultat");
  resultat.textContent = evenement.resultat;
  resultat.hidden = false;
}

// BAT-2 : demande de confirmation pour un écrasement proposé par le modèle.
// envoyerDecision(decision) renvoie le JSON du serveur ({nom, resultat, …}) ou lève une erreur.
export function afficherConfirmation(tour, evenement, envoyerDecision) {
  const zone = tour.querySelector(".decisions");
  if (!zone) return;

  const bloc = document.createElement("div");
  bloc.className = "confirmation";
  bloc.dataset.id = evenement.id;

  const texte = document.createElement("p");
  texte.textContent = `La fiche ${evenement.nom} existe déjà. La remplacer par la proposition de l’assistant ?`;

  const choix = document.createElement("div");
  choix.className = "confirmation-choix";

  const erreur = document.createElement("p");
  erreur.className = "erreur";
  erreur.setAttribute("role", "alert");

  function bouton(libelle, decision) {
    const boutonChoix = document.createElement("button");
    boutonChoix.type = "button";
    boutonChoix.textContent = libelle;
    boutonChoix.addEventListener("click", async () => {
      choix.querySelectorAll("button").forEach((b) => { b.disabled = true; });
      erreur.textContent = "";
      try {
        const resultat = await envoyerDecision(decision);
        // Décision acceptée : les boutons disparaissent, la ligne de décision reste sous la réponse.
        bloc.remove();
        const ligne = document.createElement("p");
        ligne.className = "decision";
        ligne.textContent = resultat.resultat;
        zone.append(ligne);
        document.querySelector("#question")?.focus({ preventScroll: true });
      } catch (echec) {
        erreur.textContent = echec.message;
        choix.querySelectorAll("button").forEach((b) => { b.disabled = false; });
      }
    });
    return boutonChoix;
  }

  choix.append(bouton("Écraser", "ecraser"), bouton("Garder", "garder"));
  bloc.append(texte, choix, erreur);
  zone.append(bloc);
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
