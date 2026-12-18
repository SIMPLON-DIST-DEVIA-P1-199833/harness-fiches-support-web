async function verifier(reponse) {
  if (!reponse.ok) {
    const erreur = await reponse.json().catch(() => null);
    throw new Error(typeof erreur?.detail === "string" ? erreur.detail : "La demande a échoué.");
  }
  return reponse;
}

async function appeler(chemin, options) {
  return (await verifier(await fetch(chemin, options))).json();
}

export function ouvrirConversation() {
  return appeler("/api/conversations", { method: "POST" });
}

export function listerFiches() {
  return appeler("/api/fiches");
}

// Générateur asynchrone : chaque yield livre un événement SSE dès que le serveur l’a envoyé.
async function* lireEvenements(reponse) {
  const lecteur = reponse.body.pipeThrough(new TextDecoderStream()).getReader();
  let tampon = "";
  while (true) {
    const { value, done } = await lecteur.read();
    if (done) return;
    tampon += value;
    // Un événement se termine par une ligne vide. Le dernier morceau peut être incomplet : il attend la suite.
    const blocs = tampon.split("\n\n");
    tampon = blocs.pop();
    for (const bloc of blocs) {
      const donnees = bloc.split("\n").find((ligne) => ligne.startsWith("data: "));
      if (donnees) yield JSON.parse(donnees.slice("data: ".length));
    }
  }
}

// BAT-2 : envoie la décision (ecraser/garder) pour une proposition, sans rappeler le modèle.
export function deciderProposition(conversation, proposition, decision) {
  return appeler(`/api/conversations/${encodeURIComponent(conversation)}/propositions/${encodeURIComponent(proposition)}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ decision }),
  });
}

export async function* poserQuestion(conversation, question, fiche) {
  const reponse = await verifier(await fetch(`/api/conversations/${encodeURIComponent(conversation)}/questions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, fiche: fiche || null }),
  }));
  yield* lireEvenements(reponse);
}
