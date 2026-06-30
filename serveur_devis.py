"""
NeoTravel — Micro-service HTTP du moteur de tarification.
=========================================================
Expose calculer_devis() en HTTP pour que l'agent n8n l'appelle comme TOOL.
Le calcul reste 100 % déterministe (aucun LLM). Ce service ne fait QUE valider
l'entrée, appeler calculer_devis(), et renvoyer le résultat ou une erreur propre.

Endpoints
---------
GET  /health           -> {"status": "ok"}
POST /calculer_devis    -> { prix_ht, tva, prix_ttc, lignes[], coefficients[], ... }
                          (erreur métier -> HTTP 422 { error_code, message })

Lancement local
---------------
    pip install fastapi "uvicorn[standard]" pydantic
    uvicorn serveur_devis:app --reload --port 8000
    # Doc interactive : http://localhost:8000/docs

Sécurité (optionnelle)
----------------------
Si la variable d'environnement DEVIS_API_KEY est définie, chaque requête doit
porter l'en-tête  Authorization: Bearer <DEVIS_API_KEY>.

Déploiement (gratuit) : Render / Railway / Fly.io. Démarrage :
    uvicorn serveur_devis:app --host 0.0.0.0 --port $PORT
"""

from __future__ import annotations

import os
from datetime import date
from typing import Optional, Union

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from calculer_devis import calculer_devis, DevisError, VEHICULES_VALIDES, TYPES_TRAJET_VALIDES

app = FastAPI(title="NeoTravel — Moteur de devis", version="1.0.0")


# --- Schéma d'entrée (sortie structurée que l'agent doit produire) -----------
class DevisInput(BaseModel):
    nb_passagers: int = Field(..., ge=1, le=85, description="Nombre de passagers (1 à 85)")
    distance_km: float = Field(..., gt=0, description="Distance facturable en km (A/R déjà compté)")
    type_vehicule: str = Field(..., description="minibus | autocar | grand_car")
    date_depart: str = Field(..., description="AAAA-MM-JJ")
    date_demande: Optional[str] = Field(None, description="AAAA-MM-JJ (défaut: aujourd'hui)")
    date_retour: Optional[str] = Field(None, description="AAAA-MM-JJ (trajets A/R)")
    # options : liste de chaînes OU de dicts {type, quantite|montant}
    options: list[Union[str, dict]] = Field(default_factory=list)
    montant_peages: Optional[float] = Field(None, description="Forfait péages en EUR")
    type_trajet: str = Field("aller_simple", description="aller_simple | aller_retour | circuit")

    model_config = {
        "json_schema_extra": {
            "example": {
                "nb_passagers": 45, "distance_km": 930, "type_vehicule": "autocar",
                "date_depart": "2026-07-15", "date_demande": "2026-05-20",
                "date_retour": "2026-07-17", "type_trajet": "aller_retour",
                "options": [{"type": "peages", "montant": 120}],
            }
        }
    }


def _check_auth(authorization: Optional[str]) -> None:
    attendue = os.environ.get("DEVIS_API_KEY")
    if not attendue:
        return  # pas de clé configurée -> service ouvert (dev)
    if authorization != f"Bearer {attendue}":
        raise HTTPException(status_code=401, detail="Clé d'API invalide ou manquante.")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "vehicules": sorted(VEHICULES_VALIDES),
            "types_trajet": sorted(TYPES_TRAJET_VALIDES)}


@app.post("/calculer_devis")
def endpoint_calculer_devis(payload: DevisInput,
                            authorization: Optional[str] = Header(None)) -> JSONResponse:
    _check_auth(authorization)
    try:
        resultat = calculer_devis(
            nb_passagers=payload.nb_passagers,
            date_depart=payload.date_depart,
            date_demande=payload.date_demande or date.today().isoformat(),
            distance_km=payload.distance_km,
            type_vehicule=payload.type_vehicule,
            options=payload.options,
            date_retour=payload.date_retour,
            montant_peages=payload.montant_peages,
            type_trajet=payload.type_trajet,
        )
        return JSONResponse(content=resultat, status_code=200)
    except DevisError as exc:
        # Erreur métier "propre" : l'agent la reformule pour le prospect.
        return JSONResponse(status_code=422, content={"error_code": exc.code, "message": exc.message})


@app.get("/")
def racine() -> dict:
    return {
        "service": "NeoTravel — calculer_devis()",
        "deterministe": True,
        "endpoints": ["GET /health", "POST /calculer_devis", "GET /docs"],
    }
