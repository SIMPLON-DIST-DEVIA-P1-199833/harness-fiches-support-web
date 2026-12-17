import json

import pytest
from fastapi.testclient import TestClient

from assistant import client, conversation
from assistant.service_simule import ServiceSimule, texte
from assistant.web import creer_application


@pytest.fixture
def navigateur(limites):
    return TestClient(
        creer_application(
            configuration={"service": "simule", "modele": "simule"}, limites=limites
        )
    )


def nouvelle_conversation(navigateur):
    reponse = navigateur.post("/api/conversations")
    assert reponse.status_code == 201
    return f"/api/conversations/{reponse.json()['id']}/questions"


def lire_evenements(reponse):
    """Découpe un flux SSE en événements : un bloc par événement, séparé par une ligne vide."""
    assert reponse.status_code == 200
    assert reponse.headers["content-type"].startswith("text/event-stream")
    evenements = []
    for bloc in reponse.text.split("\n\n"):
        lignes = dict(ligne.split(": ", 1) for ligne in bloc.splitlines())
        if lignes:
            evenement = json.loads(lignes["data"])
            assert lignes["event"] == evenement["type"]
            evenements.append(evenement)
    return evenements


def demander(navigateur, route, question, fiche=None):
    """Pose une question et renvoie ses événements."""
    return lire_evenements(
        navigateur.post(route, json={"question": question, "fiche": fiche})
    )


def test_sert_la_page_et_ses_modules(navigateur):
    page = navigateur.get("/")
    assert page.status_code == 200
    assert 'src="/static/app.js"' in page.text
    for fichier in (
        "app.js",
        "api.js",
        "composants/formulaire/formulaire.js",
        "composants/tour/tour.js",
    ):
        reponse = navigateur.get(f"/static/{fichier}")
        assert reponse.status_code == 200
        assert "javascript" in reponse.headers["content-type"]
    for module in ("marked/lib/marked.esm.js", "dompurify/dist/purify.es.mjs"):
        url = f"/modules/{module}"
        assert f'"{url}"' in page.text, "table d’import de index.html"
        reponse = navigateur.get(url)
        assert reponse.status_code == 200, "lance npm install"
        assert "javascript" in reponse.headers["content-type"]
    for feuille in (
        "global.css",
        "composants/entete/entete.css",
        "composants/formulaire/formulaire.css",
        "composants/conversation/conversation.css",
        "composants/tour/tour.css",
    ):
        url = f"/static/{feuille}"
        assert f'href="{url}"' in page.text
        reponse = navigateur.get(url)
        assert reponse.status_code == 200
        assert reponse.headers["content-type"].startswith("text/css")


def test_lecture_et_reponse_en_flux(navigateur):
    route = nouvelle_conversation(navigateur)
    evenements = demander(navigateur, route, "lis modifier-taux-tva.md")
    assert evenements[-1]["type"] == "reponse"
    assert "Modifier le taux de TVA" in evenements[-1]["texte"]


def test_joindre_une_fiche(navigateur, monkeypatch):
    preparer = conversation.poser
    questions = []

    def observer(question, *arguments):
        questions.append(question)
        return preparer(question, *arguments)

    monkeypatch.setattr(conversation, "poser", observer)
    route = nouvelle_conversation(navigateur)
    assert navigateur.get("/api/fiches").json() == ["modifier-taux-tva.md"]
    assert (
        demander(navigateur, route, "Résumé ?", "modifier-taux-tva.md")[-1]["type"]
        == "reponse"
    )
    assert "Fiche jointe modifier-taux-tva.md" in questions[0]
    assert "# Modifier le taux de TVA" in questions[0]


def test_creation_autorisee_et_ecrasement_refuse(navigateur, limites):
    route = nouvelle_conversation(navigateur)
    fiche = limites["dossier_fiches"] / "brouillon.md"
    assert demander(navigateur, route, "écris brouillon.md")[-1]["type"] == "reponse"
    assert fiche.is_file()
    fiche.write_text("Une révision du support", encoding="utf-8")
    assert (
        "non confirmé" in demander(navigateur, route, "écris brouillon.md")[-1]["texte"]
    )
    assert fiche.read_text(encoding="utf-8") == "Une révision du support"


def test_erreurs_http_avant_le_flux(navigateur):
    route = nouvelle_conversation(navigateur)
    assert navigateur.post(route, json={"question": "    "}).status_code == 422
    assert (
        navigateur.post(
            route, json={"question": "Résumé ?", "fiche": "absente.md"}
        ).status_code
        == 400
    )
    inconnue = "/api/conversations/00000000-0000-0000-0000-000000000000/questions"
    assert navigateur.post(inconnue, json={"question": "Bonjour"}).status_code == 404


@pytest.mark.parametrize("question", ["panne", "boucle"])
def test_erreur_pendant_le_flux_puis_reprise(navigateur, question):
    route = nouvelle_conversation(navigateur)
    erreur = demander(navigateur, route, question)[-1]
    assert erreur["type"] == "erreur"
    assert "renvoyer" in erreur["message"]
    assert demander(navigateur, route, "Bonjour !")[-1]["type"] == "reponse"


def test_historiques_separes(limites, monkeypatch):
    service = ServiceSimule([texte("Un"), texte("Deux"), texte("Suite")])
    monkeypatch.setattr(client, "creer_client", lambda *_: service)
    navigateur = TestClient(
        creer_application(
            configuration={"service": "simule", "modele": "simule"}, limites=limites
        )
    )
    premier = nouvelle_conversation(navigateur)
    second = nouvelle_conversation(navigateur)
    demander(navigateur, premier, "Dossier A")
    demander(navigateur, second, "Dossier B")
    demander(navigateur, premier, "On continue")
    assert [m["content"] for m in service.requetes[1]["messages"][1:]] == ["Dossier B"]
    assert [m["content"] for m in service.requetes[2]["messages"][1:]] == [
        "Dossier A",
        "Un",
        "On continue",
    ]


def test_tool_call_events_in_stream(navigateur):
    # use helper functions already written at the top of the file
    route = nouvelle_conversation(navigateur)
    events = demander(navigateur, route, "lis modifier-taux-tva.md")
    # Same order as poser(), stream keeps it
    assert [event["type"] for event in events] == ["appel", "resultat", "reponse"]
    call, result = events[0], events[1]
    assert result["id"] == call["id"]
    assert result["statut"] == "execute"
    # Check only these fields are present, no api key or service config
    assert set(call.keys()) == {"type", "id", "outil", "arguments"}
    assert set(result.keys()) == {"type", "id", "outil", "statut", "resultat"}


def test_refused_overwrite_gives_refused_result(navigateur, limites):
    route = nouvelle_conversation(navigateur)
    fiche = limites["dossier_fiches"] / "brouillon.md"
    # File already exists, next write is an overwrite
    fiche.write_text("This is a test", encoding="utf-8")
    # Need the accent for simulated service
    events = demander(navigateur, route, "écris brouillon.md")
    assert [event["type"] for event in events] == ["appel", "resultat", "reponse"]
    assert events[1]["outil"] == "ecrire_fiche"
    assert events[1]["statut"] == "refuse"
    # Refused: the file is unchanged
    assert fiche.read_text(encoding="utf-8") == "This is a test"
