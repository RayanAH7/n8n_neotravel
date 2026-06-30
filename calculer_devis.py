"""
NeoTravel — Moteur de tarification déterministe : calculer_devis()
==================================================================

Brique CRITIQUE du projet (Livrable 2, bloc « Fiabilité & garde-fous »).

Règle d'or du brief : le prix ne transite JAMAIS par le LLM.
Ce module est du code pur, sans aucun appel à un modèle. Mêmes entrées => même
sortie (déterministe, reproductible, auditable). Il est testé en isolation
(voir test_calculer_devis.py) AVANT d'être exposé à l'agent.

Contrat :
    calculer_devis(nb_passagers, date_depart, date_demande, distance_km,
                   type_vehicule, options=None, date_retour=None,
                   montant_peages=None, type_trajet="aller_simple")
    -> { prix_ht, tva, prix_ttc, lignes[], coefficients[], devise: "EUR", ... }

Ordre d'application des matrices (source : REGLES DE CALCUL COTATION DEVIS NEOTRAVEL.pdf) :
    1. Prix de base    : grille forfaitaire NeoTravel (≤180km) ou formule >180km
    2. Aller/retour    : prix_base × 2 si type_trajet = aller_retour
    3. Saisonnalité    : coefficient selon le MOIS de date_depart
    4. Urgence         : coefficient selon (date_depart − date_demande)
    5. Capacité        : coefficient selon nb_passagers
    6. Options         : montants fixes (guide 80€/jour, nuit chauffeur 120€/nuit, péages)
    7. Marge           : +15%
    8. TVA             : 10%

--------------------------------------------------------------------------
GRILLE TARIFAIRE OFFICIELLE (source PDF NeoTravel)
--------------------------------------------------------------------------
≤ 180km : forfait par palier de 10km (arrondi au palier supérieur)
> 180km : (distance_km × 2) × 2.5€ / km parcouru
Aller/retour : prix_aller × 2

Convention comptable française :
    prix_ht  = (base_pondérée + options) × marge
    tva      = prix_ht × 10%
    prix_ttc = prix_ht + tva
"""

from __future__ import annotations

import math
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
DEVISE = "EUR"
PASSAGERS_MIN = 1
PASSAGERS_MAX = 85

# ---------------------------------------------------------------------------
# GRILLE FORFAITAIRE OFFICIELLE NeoTravel — ≤ 180km (source PDF)
# ---------------------------------------------------------------------------
FORFAIT_ALLER = {
    10:  Decimal("250"),
    20:  Decimal("250"),
    30:  Decimal("250"),
    40:  Decimal("320"),
    50:  Decimal("350"),
    60:  Decimal("390"),
    70:  Decimal("430"),
    80:  Decimal("500"),
    90:  Decimal("540"),
    100: Decimal("580"),
    110: Decimal("620"),
    120: Decimal("660"),
    130: Decimal("700"),
    140: Decimal("740"),
    150: Decimal("780"),
    160: Decimal("820"),
    170: Decimal("860"),
    180: Decimal("900"),
}
# Au-delà de 180km : (KM × 2) × 2.5€ / km parcouru
TARIF_KM_LONGUE_DISTANCE = Decimal("2.5")


def _d(x) -> Decimal:
    return x if isinstance(x, Decimal) else Decimal(str(x))


def _round2(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def _fmt(x) -> str:
    return format(_d(x).normalize(), "f")


# ---------------------------------------------------------------------------
# MATRICES COEFFICIENTS — miroir de la table Airtable « Matrices »
# ---------------------------------------------------------------------------
MATRICES = {
    "saisonnalite": {
        "BASSE_SAISON":      {"coefficient": _d("0.93"), "mois": [11, 1, 2, 8],  "libelle": "Basse saison"},
        "MOYENNE_SAISON":    {"coefficient": _d("1.00"), "mois": [12, 10, 9],    "libelle": "Moyenne saison"},
        "HAUTE_SAISON":      {"coefficient": _d("1.10"), "mois": [3, 4, 7],      "libelle": "Haute saison"},
        "TRES_HAUTE_SAISON": {"coefficient": _d("1.15"), "mois": [5, 6],         "libelle": "Très haute saison"},
    },
    "urgence": {
        "DD_PRIORITAIRE": {"coefficient": _d("1.10"), "libelle": "Demande prioritaire (≤ 2 j)"},
        "DD_URGENT":      {"coefficient": _d("1.05"), "libelle": "Demande urgente (≤ 7 j)"},
        "DD_NORMAL":      {"coefficient": _d("0.95"), "libelle": "Anticipation normale (≤ 90 j)"},
        "DD_3MOISETPLUS": {"coefficient": _d("0.90"), "libelle": "Forte anticipation (> 90 j)"},
    },
    "capacite": {
        "CAP_MINI":     {"coefficient": _d("0.95"), "min": 1,  "max": 19, "libelle": "1 à 19 passagers"},
        "CAP_STANDARD": {"coefficient": _d("1.00"), "min": 20, "max": 53, "libelle": "20 à 53 passagers"},
        "CAP_LARGE":    {"coefficient": _d("1.15"), "min": 54, "max": 63, "libelle": "54 à 63 passagers"},
        "CAP_XLARGE":   {"coefficient": _d("1.20"), "min": 64, "max": 67, "libelle": "64 à 67 passagers"},
        "CAP_XXLARGE":  {"coefficient": _d("1.40"), "min": 68, "max": 85, "libelle": "68 à 85 passagers"},
    },
    "option": {
        "GUIDE":          {"montant_fixe": _d("80"),  "unite": "jour",    "libelle": "Guide / accompagnateur"},
        "NUIT_CHAUFFEUR": {"montant_fixe": _d("120"), "unite": "nuit",    "libelle": "Nuit chauffeur"},
        "PEAGES":         {"montant_fixe": _d("0"),   "unite": "forfait", "libelle": "Péages inclus"},
        "AUTRE":          {"montant_fixe": _d("0"),   "unite": "forfait", "libelle": "Option spécifique"},
    },
    "marge": {"MARGE": {"coefficient": _d("1.15"), "libelle": "Marge commerciale"}},
    "tva":   {"TVA":   {"coefficient": _d("1.10"), "taux": _d("0.10"),   "libelle": "TVA transport 10%"}},
}

VEHICULES_VALIDES = {"minibus", "autocar", "grand_car"}
TYPES_TRAJET_VALIDES = {"aller_simple", "aller_retour", "circuit"}

_OPTION_ALIAS = {
    "guide": "GUIDE",
    "nuit_chauffeur": "NUIT_CHAUFFEUR", "nuit chauffeur": "NUIT_CHAUFFEUR", "nuit-chauffeur": "NUIT_CHAUFFEUR",
    "peages": "PEAGES", "péages": "PEAGES",
    "autre": "AUTRE",
}


class DevisError(ValueError):
    """Erreur métier propre : code machine + message lisible pour l'agent/prospect."""
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _parse_date(value, champ: str) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip()[:10])
        except ValueError as exc:
            raise DevisError("DATE_INVALIDE",
                             f"{champ} n'est pas une date valide (format AAAA-MM-JJ) : {value!r}.") from exc
    raise DevisError("DATE_INVALIDE", f"{champ} doit être une date (reçu : {type(value).__name__}).")


def _cle_saison(mois: int) -> str:
    for cle, info in MATRICES["saisonnalite"].items():
        if mois in info["mois"]:
            return cle
    raise DevisError("SAISON_INCONNUE", f"Mois {mois} non couvert par la matrice de saisonnalité.")


def _cle_urgence(delta_jours: int) -> str:
    if delta_jours <= 2:  return "DD_PRIORITAIRE"
    if delta_jours <= 7:  return "DD_URGENT"
    if delta_jours <= 90: return "DD_NORMAL"
    return "DD_3MOISETPLUS"


def _cle_capacite(nb: int) -> str:
    for cle, info in MATRICES["capacite"].items():
        if info["min"] <= nb <= info["max"]:
            return cle
    raise DevisError("CAPACITE_TRANCHE_INTROUVABLE", f"Aucune tranche de capacité pour {nb} passagers.")


def _duree(d_dep: date, d_ret) -> tuple[int, int]:
    if d_ret is None:
        return 1, 0
    d_ret = _parse_date(d_ret, "date_retour")
    if d_ret < d_dep:
        raise DevisError("DATE_RETOUR_INVALIDE", "date_retour est antérieure à date_depart.")
    nuits = (d_ret - d_dep).days
    return nuits + 1, nuits


def _normalise_options(options) -> list[dict]:
    norm: list[dict] = []
    for opt in options or []:
        if isinstance(opt, str):
            cle = _OPTION_ALIAS.get(opt.strip().lower())
            if cle is None:
                raise DevisError("OPTION_INCONNUE",
                                 f"Option inconnue : {opt!r}. Gérées : guide, nuit_chauffeur, peages, autre.")
            norm.append({"cle": cle, "quantite": None, "montant": None})
        elif isinstance(opt, dict):
            raw = str(opt.get("type") or opt.get("cle") or "").strip().lower()
            cle = _OPTION_ALIAS.get(raw) or (raw.upper() if raw.upper() in MATRICES["option"] else None)
            if cle is None:
                raise DevisError("OPTION_INCONNUE", f"Option inconnue : {opt!r}.")
            q = opt.get("quantite")
            m = opt.get("montant")
            norm.append({"cle": cle, "quantite": q, "montant": _d(m) if m is not None else None})
        else:
            raise DevisError("OPTION_INVALIDE", f"Option mal formée : {opt!r}.")
    return norm


def _as_int_passagers(nb_passagers) -> int:
    try:
        n = int(nb_passagers)
        if isinstance(nb_passagers, float) and not float(nb_passagers).is_integer():
            raise ValueError
    except (TypeError, ValueError) as exc:
        raise DevisError("NB_PASSAGERS_INVALIDE",
                         f"Le nombre de passagers doit être un entier (reçu : {nb_passagers!r}).") from exc
    return n


def _prix_base_aller(distance_km: Decimal) -> tuple[Decimal, str]:
    """
    Calcule le prix de base pour un aller simple.
    Source : REGLES DE CALCUL COTATION DEVIS NEOTRAVEL.pdf

    ≤180km  : grille forfaitaire par palier de 10km (arrondi au palier supérieur)
    >180km  : (distance_km × 2) × 2.5€ / km parcouru
    """
    if distance_km <= 180:
        palier = int(math.ceil(float(distance_km) / 10)) * 10
        palier = max(10, min(palier, 180))
        prix = FORFAIT_ALLER[palier]
        detail = f"Forfait aller {palier}km (grille NeoTravel)"
    else:
        prix = distance_km * 2 * TARIF_KM_LONGUE_DISTANCE
        detail = f"Longue distance : {_fmt(distance_km)}km × 2 × {_fmt(TARIF_KM_LONGUE_DISTANCE)}€/km"
    return prix, detail


# ---------------------------------------------------------------------------
# Fonction principale
# ---------------------------------------------------------------------------
def calculer_devis(nb_passagers, date_depart, date_demande, distance_km,
                   type_vehicule, options=None, date_retour=None,
                   montant_peages=None, type_trajet="aller_simple") -> dict:
    """
    Calcule un devis déterministe selon la grille tarifaire officielle NeoTravel.
    Source règles : REGLES DE CALCUL COTATION DEVIS NEOTRAVEL.pdf
    """
    hypotheses: list[str] = []

    # --- 1. Validations d'entrée -----------------------------------------------
    nb = _as_int_passagers(nb_passagers)
    if nb < PASSAGERS_MIN:
        raise DevisError("NB_PASSAGERS_INVALIDE",
                         f"Le nombre de passagers doit être ≥ {PASSAGERS_MIN} (reçu : {nb}).")
    if nb > PASSAGERS_MAX:
        raise DevisError("CAPACITE_DEPASSEE",
                         f"Le nombre de passagers ({nb}) dépasse la capacité maximale ({PASSAGERS_MAX}). "
                         f"Ce cas relève d'une prise en charge humaine (HITL).")

    if not isinstance(type_vehicule, str) or type_vehicule not in VEHICULES_VALIDES:
        raise DevisError("VEHICULE_INCONNU",
                         f"Type de véhicule inconnu : {type_vehicule!r}. "
                         f"Valeurs gérées : {', '.join(VEHICULES_VALIDES)}.")

    if type_trajet not in TYPES_TRAJET_VALIDES:
        raise DevisError("TYPE_TRAJET_INCONNU",
                         f"Type de trajet inconnu : {type_trajet!r}. "
                         f"Valeurs gérées : {', '.join(TYPES_TRAJET_VALIDES)}.")

    try:
        dist = _d(distance_km)
    except Exception as exc:
        raise DevisError("DISTANCE_INVALIDE", f"distance_km invalide : {distance_km!r}.") from exc
    if dist <= 0:
        raise DevisError("DISTANCE_INVALIDE",
                         f"La distance doit être strictement positive (reçu : {distance_km!r}).")

    d_dep = _parse_date(date_depart, "date_depart")
    d_dem = _parse_date(date_demande, "date_demande")
    if d_dep < d_dem:
        raise DevisError("DATE_INCOHERENTE",
                         f"date_depart ({d_dep.isoformat()}) est antérieure à "
                         f"date_demande ({d_dem.isoformat()}).")

    jours, nuits = _duree(d_dep, date_retour)
    opts = _normalise_options(options)

    # --- 2. Clés de matrices ---------------------------------------------------
    cle_saison  = _cle_saison(d_dep.month)
    delta_jours = (d_dep - d_dem).days
    cle_urgence = _cle_urgence(delta_jours)
    cle_cap     = _cle_capacite(nb)

    lignes:       list[dict] = []
    coefficients: list[dict] = []

    # --- 3. Prix de base (grille officielle NeoTravel) -------------------------
    prix_aller, detail_aller = _prix_base_aller(dist)
    lignes.append({
        "libelle": detail_aller,
        "montant": float(_round2(prix_aller)),
    })

    # Aller/retour = aller × 2
    if type_trajet == "aller_retour":
        lignes.append({
            "libelle": "Aller/retour (× 2)",
            "montant": float(_round2(prix_aller)),  # on ajoute l'équivalent aller une 2e fois
        })
        running = prix_aller * 2
    else:
        running = prix_aller

    # --- 4. Coefficients saisonnalité / urgence / capacité --------------------
    for type_, cle in (("saisonnalite", cle_saison), ("urgence", cle_urgence), ("capacite", cle_cap)):
        coeff = MATRICES[type_][cle]["coefficient"]
        pct   = (coeff - 1) * 100
        signe = "+" if pct >= 0 else "−"
        delta = running * (coeff - 1)
        lignes.append({
            "libelle": f"{MATRICES[type_][cle]['libelle']} ({signe}{_fmt(abs(pct))}%)",
            "montant": float(_round2(delta)),
        })
        running *= coeff
        coefficients.append({
            "type": type_, "cle": cle, "coefficient": float(coeff),
            "effet_pct": float(pct), "libelle": MATRICES[type_][cle]["libelle"],
        })

    montant_pondere = running

    # --- 5. Options (montants fixes) ------------------------------------------
    total_options = Decimal("0")
    for o in opts:
        info = MATRICES["option"][o["cle"]]
        if o["montant"] is not None:
            montant = o["montant"]
            detail  = "forfait"
        elif o["cle"] == "GUIDE":
            q       = max(1, int(o["quantite"])) if o["quantite"] is not None else jours
            montant = info["montant_fixe"] * q
            detail  = f"{q} jour(s) × {info['montant_fixe']}€"
        elif o["cle"] == "NUIT_CHAUFFEUR":
            q       = max(1, int(o["quantite"])) if o["quantite"] is not None else max(1, nuits)
            montant = info["montant_fixe"] * q
            detail  = f"{q} nuit(s) × {info['montant_fixe']}€"
        elif o["cle"] == "PEAGES":
            montant = _d(montant_peages) if montant_peages is not None else info["montant_fixe"]
            detail  = "forfait selon trajet"
            if montant == 0:
                hypotheses.append("Péages demandés mais montant non renseigné (0€) — à compléter.")
        else:
            montant = info["montant_fixe"]
            detail  = "forfait"
        lignes.append({"libelle": f"Option — {info['libelle']} ({detail})", "montant": float(_round2(montant))})
        total_options += montant

    sous_total = montant_pondere + total_options

    # --- 6. Marge commerciale -------------------------------------------------
    marge       = MATRICES["marge"]["MARGE"]["coefficient"]
    marge_delta = sous_total * (marge - 1)
    lignes.append({"libelle": f"Marge commerciale (+{(marge - 1) * 100:.0f}%)", "montant": float(_round2(marge_delta))})
    coefficients.append({"type": "marge", "cle": "MARGE", "coefficient": float(marge),
                         "effet_pct": float((marge - 1) * 100), "libelle": "Marge commerciale"})
    prix_ht = _round2(sous_total * marge)

    # Réconciliation des lignes HT
    somme_lignes_ht = sum((_d(li["montant"]) for li in lignes), Decimal("0"))
    ecart = prix_ht - somme_lignes_ht
    if abs(ecart) >= CENT:
        lignes.append({"libelle": "Ajustement d'arrondi", "montant": float(ecart)})

    # --- 7. TVA ---------------------------------------------------------------
    taux_tva = MATRICES["tva"]["TVA"]["taux"]
    tva      = _round2(prix_ht * taux_tva)
    prix_ttc = prix_ht + tva
    lignes.append({"libelle": f"TVA ({(taux_tva * 100):.0f}%)", "montant": float(tva)})
    coefficients.append({"type": "tva", "cle": "TVA", "coefficient": float(MATRICES["tva"]["TVA"]["coefficient"]),
                         "effet_pct": float(taux_tva * 100), "libelle": "TVA transport"})

    return {
        "prix_ht":      float(prix_ht),
        "tva":          float(tva),
        "prix_ttc":     float(prix_ttc),
        "devise":       DEVISE,
        "lignes":       lignes,
        "coefficients": coefficients,
        "details": {
            "type_vehicule":   type_vehicule,
            "type_trajet":     type_trajet,
            "distance_km":     float(dist),
            "saison":          cle_saison,
            "urgence":         cle_urgence,
            "capacite":        cle_cap,
            "delta_jours":     delta_jours,
            "nb_jours":        jours,
            "nb_nuits":        nuits,
        },
        "hypotheses": hypotheses,
    }


def _demo():
    import json
    print("=== Démo : autocar 45 pax, 930km (A/R Paris↔Lyon), 15→17 juillet, péages 120€ ===")
    res = calculer_devis(
        nb_passagers=45, distance_km=930, type_vehicule="autocar",
        date_demande="2026-05-20", date_depart="2026-07-15", date_retour="2026-07-17",
        options=[{"type": "peages", "montant": 120}], type_trajet="aller_retour",
    )
    for li in res["lignes"]:
        print(f"  {li['libelle']:<55} {li['montant']:>10.2f} €")
    print(f"  {'-' * 67}")
    print(f"  {'PRIX HT':<55} {res['prix_ht']:>10.2f} €")
    print(f"  {'PRIX TTC':<55} {res['prix_ttc']:>10.2f} €")
    print("\n  coefficients:", json.dumps(res["coefficients"], ensure_ascii=False))


if __name__ == "__main__":
    _demo()
