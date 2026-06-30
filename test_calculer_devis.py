"""
Golden set — calculer_devis()
==============================
Couvre les 7 cas OBLIGATOIRES du dossier de cadrage (§7, J4) + cas limites.
Grille tarifaire mise à jour avec les vraies règles NeoTravel
(source : REGLES DE CALCUL COTATION DEVIS NEOTRAVEL.pdf)

Lancement :
    pytest -v test_calculer_devis.py
"""

import pytest
from calculer_devis import calculer_devis, DevisError


def _coeff(res, cle):
    for c in res["coefficients"]:
        if c["cle"] == cle:
            return c["coefficient"]
    return None


def _ligne_montant(res, fragment):
    return sum(li["montant"] for li in res["lignes"] if fragment.lower() in li["libelle"].lower())


# =====================================================================
# 7 CAS OBLIGATOIRES (dossier de cadrage §7 / J4)
# =====================================================================

def test_cas1_haute_saison_capacite_standard():
    """50 passagers, 200km, haute saison → saison 1.10, capacité 1.00."""
    res = calculer_devis(
        nb_passagers=50, distance_km=200, type_vehicule="autocar",
        date_demande="2026-03-01", date_depart="2026-07-15",
    )
    assert _coeff(res, "HAUTE_SAISON") == 1.10
    assert _coeff(res, "CAP_STANDARD") == 1.00
    assert res["details"]["saison"] == "HAUTE_SAISON"
    assert res["details"]["capacite"] == "CAP_STANDARD"
    assert res["devise"] == "EUR"


def test_cas2_demande_urgente_prioritaire():
    """Demande urgente (départ J+1) → DD_PRIORITAIRE 1.10."""
    res = calculer_devis(
        nb_passagers=40, distance_km=120, type_vehicule="autocar",
        date_demande="2026-07-01", date_depart="2026-07-02",
    )
    assert res["details"]["urgence"] == "DD_PRIORITAIRE"
    assert _coeff(res, "DD_PRIORITAIRE") == 1.10


def test_cas3_zero_passager_erreur():
    """0 passager → erreur propre."""
    with pytest.raises(DevisError) as exc:
        calculer_devis(0, "2026-07-15", "2026-03-01", 200, "autocar")
    assert exc.value.code == "NB_PASSAGERS_INVALIDE"


def test_cas4_95_passagers_hors_plage():
    """95 passagers → erreur : hors plage (max 85)."""
    with pytest.raises(DevisError) as exc:
        calculer_devis(95, "2026-07-15", "2026-03-01", 200, "autocar")
    assert exc.value.code == "CAPACITE_DEPASSEE"
    assert "85" in exc.value.message


def test_cas5_dates_incoherentes():
    """Date de départ antérieure à la date de demande → erreur."""
    with pytest.raises(DevisError) as exc:
        calculer_devis(40, "2026-06-01", "2026-06-10", 200, "autocar")
    assert exc.value.code == "DATE_INCOHERENTE"


def test_cas6_option_nuit_chauffeur():
    """Option nuit chauffeur → +120€ loggé dans les lignes (min. 1 nuit)."""
    res = calculer_devis(
        nb_passagers=40, distance_km=200, type_vehicule="autocar",
        date_demande="2026-03-01", date_depart="2026-07-15",
        options=["nuit_chauffeur"],
    )
    assert _ligne_montant(res, "Nuit chauffeur") == 120.0


def test_cas7_vehicule_inconnu():
    """type_vehicule inconnu → message d'erreur explicite."""
    with pytest.raises(DevisError) as exc:
        calculer_devis(40, "2026-07-15", "2026-03-01", 200, "fusee")
    assert exc.value.code == "VEHICULE_INCONNU"
    assert "minibus" in exc.value.message


# =====================================================================
# TESTS GRILLE TARIFAIRE OFFICIELLE (nouvelle logique forfaitaire)
# =====================================================================

def test_forfait_exacte_100km():
    """100km aller simple → base forfait = 580€."""
    res = calculer_devis(
        nb_passagers=30, distance_km=100, type_vehicule="autocar",
        date_demande="2026-09-01", date_depart="2026-12-10",  # moyenne saison, >90j
    )
    # base = 580, ×MOYENNE(1.00) ×DD_3MOISETPLUS(0.90) ×CAP_STANDARD(1.00) = 522.00
    # ×marge 1.15 = 600.30 prix_ht
    assert res["details"]["urgence"] == "DD_3MOISETPLUS"
    assert res["details"]["saison"] == "MOYENNE_SAISON"
    assert res["prix_ht"] == 600.30
    assert res["prix_ttc"] == round(600.30 * 1.10, 2)


def test_forfait_palier_arrondi_superieur():
    """45km → palier 50km → base forfait = 350€."""
    res = calculer_devis(
        nb_passagers=30, distance_km=45, type_vehicule="autocar",
        date_demande="2026-09-01", date_depart="2026-12-10",
    )
    # base 350 ×0.90 ×1.00 ×1.00 ×1.15 = 362.25
    assert res["prix_ht"] == 362.25


def test_forfait_minimum_10km():
    """5km → palier minimum = 10km → base = 250€."""
    res = calculer_devis(
        nb_passagers=10, distance_km=5, type_vehicule="minibus",
        date_demande="2026-09-01", date_depart="2026-12-10",
    )
    # base 250 ×1.00 ×0.90 ×0.95(CAP_MINI) ×1.15 = 245.81
    assert res["details"]["capacite"] == "CAP_MINI"
    assert round(res["prix_ht"], 2) == 245.81


def test_longue_distance_au_dela_180km():
    """200km > 180km → base = (200×2)×2.5 = 1000€."""
    res = calculer_devis(
        nb_passagers=30, distance_km=200, type_vehicule="autocar",
        date_demande="2026-09-01", date_depart="2026-12-10",
    )
    # base 1000 ×0.90 ×1.00 ×1.00 ×1.15 = 1035.00
    assert res["prix_ht"] == 1035.00


def test_aller_retour_double_base():
    """Aller/retour = aller × 2."""
    res_aller = calculer_devis(
        nb_passagers=30, distance_km=100, type_vehicule="autocar",
        date_demande="2026-09-01", date_depart="2026-12-10",
        type_trajet="aller_simple",
    )
    res_ar = calculer_devis(
        nb_passagers=30, distance_km=100, type_vehicule="autocar",
        date_demande="2026-09-01", date_depart="2026-12-10",
        type_trajet="aller_retour",
    )
    # A/R doit être exactement 2× l'aller (avant options)
    assert round(res_ar["prix_ttc"], 2) == round(res_aller["prix_ttc"] * 2, 2)


def test_valeur_exacte_connue():
    """
    Cas entièrement calculable à la main :
    autocar, 100km aller simple, 30 pax (CAP_STANDARD 1.00),
    décembre (MOYENNE 1.00), forte anticipation (DD_3MOISETPLUS 0.90).
        base forfait 100km    = 580.00
        × MOYENNE_SAISON 1.00 = 580.00
        × DD_3MOISETPLUS 0.90 = 522.00
        × CAP_STANDARD 1.00   = 522.00
        × marge 1.15          = 600.30  (= prix_ht)
        TVA 10%               =  60.03
        TTC                   = 660.33
    """
    res = calculer_devis(
        nb_passagers=30, distance_km=100, type_vehicule="autocar",
        date_demande="2026-09-01", date_depart="2026-12-10",
    )
    assert res["details"]["urgence"] == "DD_3MOISETPLUS"
    assert res["details"]["saison"]  == "MOYENNE_SAISON"
    assert res["prix_ht"]  == 600.30
    assert res["tva"]      == 60.03
    assert res["prix_ttc"] == 660.33


# =====================================================================
# PROPRIÉTÉS GÉNÉRALES
# =====================================================================

def test_deterministe():
    """Mêmes entrées → sortie strictement identique."""
    kwargs = dict(nb_passagers=33, distance_km=120, type_vehicule="autocar",
                  date_demande="2026-01-10", date_depart="2026-05-20",
                  options=["guide"], date_retour="2026-05-22")
    assert calculer_devis(**kwargs) == calculer_devis(**kwargs)


def test_distance_nulle_erreur():
    with pytest.raises(DevisError) as exc:
        calculer_devis(40, "2026-07-15", "2026-03-01", 0, "autocar")
    assert exc.value.code == "DISTANCE_INVALIDE"


def test_guide_duree_via_date_retour():
    """Guide facturé selon la durée (15→17 = 3 jours) = 240€."""
    res = calculer_devis(
        nb_passagers=30, distance_km=120, type_vehicule="autocar",
        date_demande="2026-01-01", date_depart="2026-07-15", date_retour="2026-07-17",
        options=["guide"],
    )
    assert res["details"]["nb_jours"] == 3
    assert _ligne_montant(res, "Guide") == 240.0


def test_lignes_somment_au_ttc():
    """La somme des lignes = prix_ttc (audit ligne à ligne)."""
    res = calculer_devis(
        nb_passagers=60, distance_km=150, type_vehicule="grand_car",
        date_demande="2026-02-01", date_depart="2026-06-10",
        options=[{"type": "peages", "montant": 95}, "guide"], date_retour="2026-06-12",
        type_trajet="aller_retour",
    )
    somme = round(sum(li["montant"] for li in res["lignes"]), 2)
    assert somme == round(res["prix_ttc"], 2)


def test_ht_tva_ttc_coherents():
    """prix_ttc = prix_ht + tva, et tva = 10% du prix_ht."""
    res = calculer_devis(40, "2026-07-15", "2026-03-01", 120, "autocar")
    assert round(res["prix_ht"] + res["tva"], 2) == round(res["prix_ttc"], 2)
    assert round(res["tva"], 2) == round(res["prix_ht"] * 0.10, 2)


def test_capacite_xxlarge():
    """68-85 passagers → CAP_XXLARGE 1.40."""
    res = calculer_devis(80, "2026-05-20", "2026-01-01", 100, "grand_car")
    assert _coeff(res, "CAP_XXLARGE") == 1.40


def test_basse_saison_reduction():
    """Août = basse saison → coefficient 0.93 (effet négatif sur le montant)."""
    res = calculer_devis(40, "2026-08-10", "2026-01-01", 100, "autocar")
    assert _coeff(res, "BASSE_SAISON") == 0.93
    assert _ligne_montant(res, "Basse saison") < 0


def test_date_retour_avant_depart_erreur():
    with pytest.raises(DevisError) as exc:
        calculer_devis(40, "2026-07-15", "2026-03-01", 120, "autocar",
                       options=["guide"], date_retour="2026-07-10")
    assert exc.value.code == "DATE_RETOUR_INVALIDE"


def test_option_inconnue_erreur():
    with pytest.raises(DevisError) as exc:
        calculer_devis(40, "2026-07-15", "2026-03-01", 120, "autocar", options=["wifi"])
    assert exc.value.code == "OPTION_INCONNUE"


def test_accepte_objets_date_et_str():
    """date / str ISO doivent donner le même résultat."""
    from datetime import date as _date
    r1 = calculer_devis(40, "2026-07-15", "2026-03-01", 120, "autocar")
    r2 = calculer_devis(40, _date(2026, 7, 15), _date(2026, 3, 1), 120, "autocar")
    assert r1["prix_ttc"] == r2["prix_ttc"]


def test_type_trajet_inconnu_erreur():
    with pytest.raises(DevisError) as exc:
        calculer_devis(40, "2026-07-15", "2026-03-01", 120, "autocar", type_trajet="circuit_asie")
    assert exc.value.code == "TYPE_TRAJET_INCONNU"


if __name__ == "__main__":
    import sys
    sys.exit(pytest.main([__file__, "-v"]))
