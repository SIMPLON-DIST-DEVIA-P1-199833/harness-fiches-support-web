export function afficherAppel(evenement) {
  const appel = document.createElement("p");
  appel.className = "appel";
  appel.id = evenement.id;
  appel.textContent = `${evenement.outil} — En cours`;
  return appel;
}

export function afficherResultat(evenement) {
  const appel = document.getElementById(evenement.id);

  if (evenement.statut === "execute") {
    appel.textContent = `${evenement.outil} — Exécuté`;
  } else if (evenement.statut === "refuse") {
    appel.textContent = `${evenement.outil} — Refusé`;
  }

  return afficherResultat;
}
