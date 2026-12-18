"""Adaptateur HTTP de l’assistant des fiches support."""

import hashlib
import json
from threading import Lock
from typing import Literal
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from assistant import client, conversation, outils
from assistant.configuration import RACINE, charger_configuration, charger_limites

INTERFACE = RACINE / "web"
MODULES_NPM = RACINE / "node_modules"
ERREUR_SERVICE = "Le service d’IA n’a pas pu répondre."
QUESTION_NON_ENREGISTREE = "La question n’a pas été ajoutée à la conversation : tu peux la renvoyer."


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    fiche: str | None = Field(default=None, max_length=255)

    @field_validator("question", mode="before")
    @classmethod
    def retirer_espaces(cls, valeur):
        return valeur.strip() if isinstance(valeur, str) else valeur


class Decision(BaseModel):
    # Seules ces deux valeurs sont acceptées ; toute autre donne un 422 automatique.
    decision: Literal["ecraser", "garder"]


class ConversationWeb:
    """État d’une conversation web : ses messages, son verrou et ses propositions (BAT-2)."""

    def __init__(self, messages):
        self.messages = messages
        self.verrou = Lock()
        # Propositions en attente, par identifiant. Une proposition est un dictionnaire :
        # {"id", "nom", "contenu", "empreinte", "appliquee"}. L’empreinte (SHA-256 du contenu
        # de la fiche au moment de la proposition) servira à refuser une décision si la fiche
        # a changé sur disque depuis.
        self.propositions = {}


def empreinte_fiche(nom, limites):
    """Renvoie l’empreinte SHA-256 du contenu actuel de la fiche."""
    return hashlib.sha256(outils.chemin_autorise(nom, limites).read_bytes()).hexdigest()


def ignorer_signal(texte):
    pass


def format_sse(evenement):
    """Écrit un événement au format SSE : son type, ses données en JSON, puis une ligne vide."""
    return f"event: {evenement['type']}\ndata: {json.dumps(evenement, ensure_ascii=False)}\n\n"


def creer_application(*, configuration=None, limites=None):
    configuration = charger_configuration() if configuration is None else configuration
    limites = charger_limites() if limites is None else limites
    service = client.creer_client(configuration, limites)
    conversations = {}
    app = FastAPI(title="Assistant des fiches support Batifact")
    app.mount("/static", StaticFiles(directory=INTERFACE), name="static")
    # Paquets installés par npm install. La table d’import de index.html y pointe.
    app.mount("/modules", StaticFiles(directory=MODULES_NPM, check_dir=False), name="modules")

    @app.get("/", include_in_schema=False)
    def accueil():
        return FileResponse(INTERFACE / "index.html")

    @app.get("/api/fiches")
    def lister_fiches() -> list[str]:
        return outils.lister_fiches(limites)

    @app.post("/api/conversations", status_code=201)
    def ouvrir_conversation() -> dict[str, UUID]:
        identifiant = uuid4()
        conversations[identifiant] = ConversationWeb(conversation.nouvelle_conversation(limites))
        return {"id": identifiant}

    # BAT-2 (étape 1) : enregistre la proposition dans la conversation sans modifier la fiche.
    # Le texte renvoyé devient le résultat transmis au modèle : la décision appartient à la personne.
    def suivre_tour(session, question):
        """Transmet chaque événement du tour dès que la boucle le produit."""
        en_attente = []

        def proposer_ecrasement(nom, contenu):
            proposition = {
                "id": uuid4(),
                "nom": nom,
                "contenu": contenu,
                "empreinte": empreinte_fiche(nom, limites),
                "appliquee": False,
            }
            session.propositions[proposition["id"]] = proposition
            en_attente.append(proposition)
            return (
                f"Proposition enregistrée : la fiche {nom} existe déjà et reste inchangée. "
                "La décision d’écraser ou de garder la fiche appartient à la personne."
            )

        with session.verrou:
            messages = session.messages.copy()
            try:
                for evenement in conversation.poser(
                    question, messages, service, configuration["modele"], limites,
                    proposer_ecrasement, ignorer_signal,
                ):
                    yield format_sse(evenement)
                    # BAT-2 : la confirmation suit le résultat de l’appel, avant la réponse.
                    if evenement["type"] == "resultat":
                        while en_attente:
                            proposition = en_attente.pop(0)
                            yield format_sse(
                                {"type": "confirmation", "id": str(proposition["id"]), "nom": proposition["nom"]}
                            )
            except client.ServiceIndisponible:
                yield format_sse({"type": "erreur", "message": f"{ERREUR_SERVICE} {QUESTION_NON_ENREGISTREE}"})
                return
            except conversation.LimiteAtteinte as erreur:
                yield format_sse({"type": "erreur", "message": f"{erreur} {QUESTION_NON_ENREGISTREE}"})
                return
            session.messages = messages

    @app.post(
        "/api/conversations/{identifiant}/questions",
        response_class=StreamingResponse,
        responses={200: {"content": {"text/event-stream": {}}, "description": "Événements du tour, au format SSE."}},
    )
    def poser_question(identifiant: UUID, demande: Question):
        session = conversations.get(identifiant)
        if session is None:
            raise HTTPException(404, "Conversation introuvable. Ouvre une nouvelle conversation.")
        question = demande.question
        if demande.fiche:
            try:
                question = conversation.joindre_fiche(demande.fiche, question, limites)
            except outils.AccesRefuse as erreur:
                raise HTTPException(400, str(erreur)) from erreur
        # Les erreurs détectées avant le flux gardent leur statut HTTP. Après, elles deviennent des événements.
        return StreamingResponse(suivre_tour(session, question), media_type="text/event-stream")

    # BAT-2 (étape 2) : la décision arrive par une seconde requête, sans rappeler le modèle.
    @app.post("/api/conversations/{identifiant}/propositions/{proposition}")
    def decider(identifiant: UUID, proposition: UUID, demande: Decision):
        session = conversations.get(identifiant)
        if session is None:
            raise HTTPException(404, "Conversation introuvable. Ouvre une nouvelle conversation.")
        with session.verrou:
            enregistree = session.propositions.get(proposition)
            if enregistree is None:
                raise HTTPException(404, "Proposition introuvable dans cette conversation.")
            if enregistree["appliquee"]:
                raise HTTPException(409, "Cette proposition a déjà reçu une décision.")
            nom = enregistree["nom"]
            try:
                empreinte_actuelle = empreinte_fiche(nom, limites)
            except (outils.AccesRefuse, OSError):
                empreinte_actuelle = None
            if empreinte_actuelle != enregistree["empreinte"]:
                raise HTTPException(409, f"La fiche {nom} a changé depuis la proposition : décision refusée.")
            if demande.decision == "ecraser":
                outils.chemin_autorise(nom, limites).write_text(enregistree["contenu"], encoding="utf-8")
                resultat = f"Fiche {nom} remplacée."
                decision_texte = "fiche remplacée"
            else:
                resultat = f"Fiche {nom} gardée, inchangée."
                decision_texte = "fiche gardée, inchangée"
            # Appliquée une seule fois, et mentionnée dans l’historique transmis au modèle ensuite.
            enregistree["appliquee"] = True
            session.messages.append(
                {"role": "user", "content": f"Décision de la personne sur la proposition pour {nom} : {decision_texte}."}
            )
            return {"id": str(proposition), "nom": nom, "decision": demande.decision, "resultat": resultat}

    return app
