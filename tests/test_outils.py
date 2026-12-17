import pytest

from assistant.outils import AccesRefuse, ecrire_fiche, lire_fiche


def test_refuse_une_fiche_hors_du_dossier(limites, tmp_path):
    (tmp_path / ".env.md").write_text("LITELLM_API_KEY=secret", encoding="utf-8")
    with pytest.raises(AccesRefuse):
        lire_fiche("../.env.md", limites)


def test_lit_une_fiche_du_dossier(limites):
    assert lire_fiche("modifier-taux-tva.md", limites).startswith(
        "# Modifier le taux de TVA"
    )


def test_refuse_un_lien_symbolique_vers_l_exterieur(limites, tmp_path):
    secret = tmp_path / "secret.md"
    secret.write_text("secret", encoding="utf-8")
    (limites["dossier_fiches"] / "lien.md").symlink_to(secret)
    with pytest.raises(AccesRefuse):
        lire_fiche("lien.md", limites)


def test_refuse_un_chemin_absolu(limites, tmp_path):
    secret = tmp_path / "secret.md"
    secret.write_text("secret", encoding="utf-8")
    with pytest.raises(AccesRefuse):
        lire_fiche(str(secret), limites)


def test_refuse_une_autre_extension(limites):
    with pytest.raises(AccesRefuse):
        lire_fiche("notes.txt", limites)


def test_refuse_une_fiche_trop_grande(limites):
    (limites["dossier_fiches"] / "grande.md").write_text(
        "x" * (limites["taille_max_ko"] * 1024 + 1), encoding="utf-8"
    )
    with pytest.raises(AccesRefuse):
        lire_fiche("grande.md", limites)


def test_cree_une_nouvelle_fiche_sans_confirmation(limites):
    ecrire_fiche(
        "nouvelle.md",
        "# Nouvelle\n",
        limites,
        confirmer=lambda nom: pytest.fail("confirmation demandée"),
    )
    assert (limites["dossier_fiches"] / "nouvelle.md").read_text(
        encoding="utf-8"
    ) == "# Nouvelle\n"


def test_ecrase_une_fiche_apres_confirmation(limites):
    ecrire_fiche(
        "modifier-taux-tva.md", "# Remplacée\n", limites, confirmer=lambda nom: True
    )
    assert (limites["dossier_fiches"] / "modifier-taux-tva.md").read_text(
        encoding="utf-8"
    ) == "# Remplacée\n"


def test_un_refus_laisse_la_fiche_intacte(limites):
    with pytest.raises(AccesRefuse):
        ecrire_fiche(
            "modifier-taux-tva.md",
            "# Remplacée\n",
            limites,
            confirmer=lambda nom: False,
        )
    assert (limites["dossier_fiches"] / "modifier-taux-tva.md").read_text(
        encoding="utf-8"
    ) == "# Modifier le taux de TVA\n"
