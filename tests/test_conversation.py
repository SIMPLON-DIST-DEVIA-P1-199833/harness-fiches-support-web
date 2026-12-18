import pytest

from assistant import client, conversation
# Entre parenthèses, un import peut s’écrire sur plusieurs lignes.
from assistant.service_simule import (
    ServiceSimule,
    appel_mal_forme,
    appel_outil,
    cle_refusee,
    delai_depasse,
    panne,
    texte,
)


# lambda nom, contenu: False : petite fonction sans nom, qui refuse toujours l’écrasement.
def evenements(question, service, limites, messages=None, confirmer=lambda nom, contenu: False):
    """Pose la question et renvoie la liste de tous les événements produits."""
    # a if condition else b : la liste fournie, sinon une nouvelle conversation.
    messages = messages if messages is not None else conversation.nouvelle_conversation(limites)
    # list() parcourt le générateur jusqu’au bout, comme le ferait une boucle for.
    return list(conversation.poser(question, messages, service, "simule", limites, confirmer, signaler=lambda texte: None))


def poser(question, service, limites, messages=None, confirmer=lambda nom, contenu: False):
    """Pose la question et renvoie le texte de la réponse, dernier événement du tour."""
    return evenements(question, service, limites, messages, confirmer)[-1]["texte"]


def test_la_reponse_est_le_dernier_evenement(limites):
    service = ServiceSimule([texte("Bonjour.")])
    assert evenements("Bonjour", service, limites) == [{"type": "reponse", "texte": "Bonjour."}]


def test_garde_l_historique(limites):
    service = ServiceSimule([texte("Bonjour."), texte("Toujours là.")])
    messages = conversation.nouvelle_conversation(limites)
    poser("Bonjour", service, limites, messages)
    poser("Tu te souviens ?", service, limites, messages)
    contenus = [m["content"] for m in service.requetes[1]["messages"]]
    assert "Bonjour" in contenus and "Bonjour." in contenus


@pytest.mark.parametrize("erreur", [panne(), delai_depasse(), cle_refusee()])
def test_une_panne_du_service_produit_un_message(limites, erreur):
    with pytest.raises(client.ServiceIndisponible):
        poser("Bonjour", ServiceSimule([erreur]), limites)


def test_la_question_s_arrete_apres_le_nombre_maximal_d_appels(limites):
    limites["appels_outil_max"] = 3
    service = ServiceSimule([appel_outil("lire_fiche", nom="modifier-taux-tva.md")] * 4)
    messages = conversation.nouvelle_conversation(limites)
    with pytest.raises(conversation.LimiteAtteinte):
        poser("Boucle", service, limites, messages)
    assert len(service.requetes) == 4
    assert messages[-1]["role"] == "tool"


# BAT-1 : chaque appel d’outil produit un événement « appel » avant son exécution,
# puis un événement « resultat » portant le même identifiant et le statut execute/refuse.


def test_lecture_emet_appel_puis_resultat_execute(limites):
    service = ServiceSimule([
        appel_outil("lire_fiche", nom="modifier-taux-tva.md"),
        texte("Voici la procédure."),
    ])
    evenements_tour = evenements("lis modifier-taux-tva.md", service, limites)
    assert [e["type"] for e in evenements_tour] == ["appel", "resultat", "reponse"]
    appel, resultat, _reponse = evenements_tour
    assert appel["outil"] == "lire_fiche"
    assert appel["arguments"] == {"nom": "modifier-taux-tva.md"}
    assert resultat["id"] == appel["id"]
    assert resultat["outil"] == "lire_fiche"
    assert resultat["statut"] == "execute"
    assert "Modifier le taux de TVA" in resultat["resultat"]


def test_ecriture_emet_resultat_execute_et_cree_la_fiche(limites):
    service = ServiceSimule([
        appel_outil("ecrire_fiche", nom="essai-brouillon.md", contenu="# Brouillon\n"),
        texte("C’est enregistré."),
    ])
    evenements_tour = evenements("écris essai-brouillon.md", service, limites)
    assert [e["type"] for e in evenements_tour] == ["appel", "resultat", "reponse"]
    assert evenements_tour[1]["statut"] == "execute"
    assert evenements_tour[1]["resultat"] == "Fiche essai-brouillon.md enregistrée."
    assert (limites["dossier_fiches"] / "essai-brouillon.md").read_text(encoding="utf-8") == "# Brouillon\n"


def test_ecriture_sur_fiche_existante_emet_un_refus_avec_le_motif(limites):
    service = ServiceSimule([
        appel_outil("ecrire_fiche", nom="modifier-taux-tva.md", contenu="# Remplacée\n"),
        texte("Je n’ai pas pu enregistrer."),
    ])
    evenements_tour = evenements("écris modifier-taux-tva.md", service, limites)
    assert [e["type"] for e in evenements_tour] == ["appel", "resultat", "reponse"]
    assert evenements_tour[1]["statut"] == "refuse"
    assert "non confirmé" in evenements_tour[1]["resultat"]
    assert (limites["dossier_fiches"] / "modifier-taux-tva.md").read_text(encoding="utf-8") == "# Modifier le taux de TVA\n"


def test_lecture_d_une_fiche_absente_emet_un_refus(limites):
    service = ServiceSimule([
        appel_outil("lire_fiche", nom="fiche-absente.md"),
        texte("Cette fiche n’existe pas."),
    ])
    evenements_tour = evenements("lis fiche-absente.md", service, limites)
    assert [e["type"] for e in evenements_tour] == ["appel", "resultat", "reponse"]
    assert evenements_tour[1]["statut"] == "refuse"
    assert "n’existe pas" in evenements_tour[1]["resultat"]


def test_arguments_mal_formes_sont_transmis_bruts_et_refuses(limites):
    service = ServiceSimule([
        appel_mal_forme("lire_fiche", '{"nom": '),
        texte("Je n’ai pas compris l’appel."),
    ])
    evenements_tour = evenements("invalide", service, limites)
    assert [e["type"] for e in evenements_tour] == ["appel", "resultat", "reponse"]
    assert evenements_tour[0]["arguments"] == '{"nom": '
    assert evenements_tour[1]["statut"] == "refuse"
    assert "arguments mal formés" in evenements_tour[1]["resultat"]


def test_boucle_emet_les_appels_un_a_un_puis_refuse_le_depasseur(limites):
    limites["appels_outil_max"] = 3
    service = ServiceSimule([appel_outil("lire_fiche", nom="modifier-taux-tva.md")] * 4)
    messages = conversation.nouvelle_conversation(limites)
    recus = []
    with pytest.raises(conversation.LimiteAtteinte):
        for evenement in conversation.poser(
            "boucle", messages, service, "simule", limites, lambda nom, contenu: False, lambda texte: None
        ):
            recus.append(evenement)
    assert [e["type"] for e in recus] == ["appel", "resultat"] * 4
    for i in range(0, len(recus), 2):
        assert recus[i + 1]["id"] == recus[i]["id"]
    assert recus[-1]["statut"] == "refuse"
    assert "Non exécuté" in recus[-1]["resultat"]
