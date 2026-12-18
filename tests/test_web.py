import json

import pytest
from fastapi.testclient import TestClient

from assistant import client, conversation
from assistant.service_simule import ServiceSimule, texte
from assistant.web import creer_application


@pytest.fixture
def navigateur(limites):
    return TestClient(creer_application(configuration={"service": "simule", "modele": "simule"}, limites=limites))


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
    return lire_evenements(navigateur.post(route, json={"question": question, "fiche": fiche}))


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


# BAT-1 : le flux SSE transmet « appel » puis « resultat » (même identifiant), avant la réponse.


def test_flux_appel_resultat_reponse_pour_une_lecture(navigateur):
    route = nouvelle_conversation(navigateur)
    evenements_tour = demander(navigateur, route, "lis modifier-taux-tva.md")
    assert [e["type"] for e in evenements_tour] == ["appel", "resultat", "reponse"]
    appel, resultat, _reponse = evenements_tour
    assert appel["outil"] == "lire_fiche"
    assert appel["arguments"] == {"nom": "modifier-taux-tva.md"}
    assert resultat["id"] == appel["id"]
    assert resultat["statut"] == "execute"
    assert "Modifier le taux de TVA" in resultat["resultat"]


def test_flux_arguments_mal_formes_bruts_puis_refus(navigateur):
    route = nouvelle_conversation(navigateur)
    evenements_tour = demander(navigateur, route, "invalide")
    assert [e["type"] for e in evenements_tour] == ["appel", "resultat", "reponse"]
    assert evenements_tour[0]["arguments"] == '{"nom": '
    assert evenements_tour[1]["statut"] == "refuse"
    assert "arguments mal formés" in evenements_tour[1]["resultat"]


def test_flux_lecture_absente_refusee(navigateur):
    route = nouvelle_conversation(navigateur)
    evenements_tour = demander(navigateur, route, "lis fiche-absente.md")
    assert [e["type"] for e in evenements_tour] == ["appel", "resultat", "reponse"]
    assert evenements_tour[1]["statut"] == "refuse"
    assert "n’existe pas" in evenements_tour[1]["resultat"]


def test_flux_boucle_appels_un_a_un_puis_erreur_de_limite(navigateur, limites):
    route = nouvelle_conversation(navigateur)
    evenements_tour = demander(navigateur, route, "boucle")
    maximum = limites["appels_outil_max"]
    assert [e["type"] for e in evenements_tour] == ["appel", "resultat"] * (maximum + 1) + ["erreur"]
    for i in range(0, len(evenements_tour) - 1, 2):
        assert evenements_tour[i + 1]["id"] == evenements_tour[i]["id"]
    assert evenements_tour[-2]["statut"] == "refuse"
    assert "Non exécuté" in evenements_tour[-2]["resultat"]


def test_flux_question_sans_appel_et_fiche_jointe_sans_appel(navigateur):
    route = nouvelle_conversation(navigateur)
    assert [e["type"] for e in demander(navigateur, route, "Bonjour")] == ["reponse"]
    # Une fiche jointe depuis le formulaire n’est pas un appel d’outil (BAT-1).
    assert [e["type"] for e in demander(navigateur, route, "Résumé ?", "modifier-taux-tva.md")] == ["reponse"]


def test_joindre_une_fiche(navigateur, monkeypatch):
    preparer = conversation.poser
    questions = []

    def observer(question, *arguments):
        questions.append(question)
        return preparer(question, *arguments)

    monkeypatch.setattr(conversation, "poser", observer)
    route = nouvelle_conversation(navigateur)
    assert navigateur.get("/api/fiches").json() == ["modifier-taux-tva.md"]
    assert demander(navigateur, route, "Résumé ?", "modifier-taux-tva.md")[-1]["type"] == "reponse"
    assert "Fiche jointe modifier-taux-tva.md" in questions[0]
    assert "# Modifier le taux de TVA" in questions[0]


def test_creation_autorisee_et_ecrasement_refuse(navigateur, limites):
    route = nouvelle_conversation(navigateur)
    fiche = limites["dossier_fiches"] / "brouillon.md"
    # Une création ne déclenche aucune proposition (BAT-2).
    assert [e["type"] for e in demander(navigateur, route, "écris brouillon.md")] == ["appel", "resultat", "reponse"]
    assert fiche.is_file()
    fiche.write_text("Une révision du support", encoding="utf-8")
    evenements_tour = demander(navigateur, route, "écris brouillon.md")
    assert "appartient à la personne" in evenements_tour[-1]["texte"]
    # BAT-1 + BAT-2 : le refus différé est visible dans le flux, avec son motif,
    # suivi de la demande de confirmation, avant la réponse. Le fichier est inchangé.
    assert [e["type"] for e in evenements_tour] == ["appel", "resultat", "confirmation", "reponse"]
    assert evenements_tour[1]["statut"] == "refuse"
    assert "appartient à la personne" in evenements_tour[1]["resultat"]
    assert evenements_tour[2]["nom"] == "brouillon.md"
    assert evenements_tour[2]["id"]
    assert fiche.read_text(encoding="utf-8") == "Une révision du support"


# BAT-2 (étape 2) : la décision arrive par POST …/propositions/{id}, sans rappeler le modèle.


def creer_proposition(navigateur, limites):
    """Crée une proposition d’écrasement de brouillon.md et renvoie (conversation, confirmation, fiche)."""
    fiche = limites["dossier_fiches"] / "brouillon.md"
    fiche.write_text("Version actuelle\n", encoding="utf-8")
    reponse = navigateur.post("/api/conversations")
    identifiant = reponse.json()["id"]
    evenements_tour = demander(navigateur, f"/api/conversations/{identifiant}/questions", "écris brouillon.md")
    confirmation = next(e for e in evenements_tour if e["type"] == "confirmation")
    assert fiche.read_text(encoding="utf-8") == "Version actuelle\n"
    return identifiant, confirmation, fiche


def decider(navigateur, identifiant, confirmation, decision):
    return navigateur.post(
        f"/api/conversations/{identifiant}/propositions/{confirmation['id']}",
        json={"decision": decision},
    )


def test_decision_ecraser_remplace_la_fiche(navigateur, limites):
    identifiant, confirmation, fiche = creer_proposition(navigateur, limites)
    reponse = decider(navigateur, identifiant, confirmation, "ecraser")
    assert reponse.status_code == 200
    assert reponse.json() == {
        "id": confirmation["id"],
        "nom": "brouillon.md",
        "decision": "ecraser",
        "resultat": "Fiche brouillon.md remplacée.",
    }
    assert fiche.read_text(encoding="utf-8").startswith("# Brouillon de fiche")
    # La même décision ne peut pas être appliquée deux fois.
    assert decider(navigateur, identifiant, confirmation, "ecraser").status_code == 409


def test_decision_garder_laisse_la_fiche_intacte(navigateur, limites):
    identifiant, confirmation, fiche = creer_proposition(navigateur, limites)
    reponse = decider(navigateur, identifiant, confirmation, "garder")
    assert reponse.status_code == 200
    assert reponse.json()["resultat"] == "Fiche brouillon.md gardée, inchangée."
    assert fiche.read_text(encoding="utf-8") == "Version actuelle\n"
    assert decider(navigateur, identifiant, confirmation, "garder").status_code == 409


def test_decision_refusee_si_la_fiche_a_change_depuis(navigateur, limites):
    identifiant, confirmation, fiche = creer_proposition(navigateur, limites)
    fiche.write_text("Modifiée entre-temps\n", encoding="utf-8")
    reponse = decider(navigateur, identifiant, confirmation, "ecraser")
    assert reponse.status_code == 409
    assert fiche.read_text(encoding="utf-8") == "Modifiée entre-temps\n"


def test_decision_proposition_inconnue_ou_autre_conversation(navigateur, limites):
    identifiant, confirmation, _fiche = creer_proposition(navigateur, limites)
    inconnue = "00000000-0000-0000-0000-000000000000"
    assert decider(navigateur, identifiant, {"id": inconnue}, "ecraser").status_code == 404
    autre = nouvelle_conversation(navigateur).split("/")[3]
    assert decider(navigateur, autre, confirmation, "ecraser").status_code == 404
    assert decider(navigateur, inconnue, confirmation, "ecraser").status_code == 404


def test_decision_invalide_rejete(navigateur, limites):
    identifiant, confirmation, _fiche = creer_proposition(navigateur, limites)
    assert decider(navigateur, identifiant, confirmation, "supprimer").status_code == 422


def test_historique_mentionne_la_decision_pour_la_question_suivante(limites, monkeypatch):
    service = ServiceSimule()
    monkeypatch.setattr(client, "creer_client", lambda *_: service)
    navigateur = TestClient(creer_application(configuration={"service": "simule", "modele": "simule"}, limites=limites))
    identifiant, confirmation, _fiche = creer_proposition(navigateur, limites)
    assert decider(navigateur, identifiant, confirmation, "ecraser").status_code == 200
    assert demander(navigateur, f"/api/conversations/{identifiant}/questions", "Bonjour")[-1]["type"] == "reponse"
    contenus = [m.get("content") or "" for m in service.requetes[-1]["messages"]]
    assert any("Décision de la personne" in contenu and "brouillon.md" in contenu for contenu in contenus)


def test_erreurs_http_avant_le_flux(navigateur):
    route = nouvelle_conversation(navigateur)
    assert navigateur.post(route, json={"question": "    "}).status_code == 422
    assert navigateur.post(route, json={"question": "Résumé ?", "fiche": "absente.md"}).status_code == 400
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
    navigateur = TestClient(creer_application(configuration={"service": "simule", "modele": "simule"}, limites=limites))
    premier = nouvelle_conversation(navigateur)
    second = nouvelle_conversation(navigateur)
    demander(navigateur, premier, "Dossier A")
    demander(navigateur, second, "Dossier B")
    demander(navigateur, premier, "On continue")
    assert [m["content"] for m in service.requetes[1]["messages"][1:]] == ["Dossier B"]
    assert [m["content"] for m in service.requetes[2]["messages"][1:]] == ["Dossier A", "Un", "On continue"]
