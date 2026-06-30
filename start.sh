#!/bin/bash
# NeoTravel — Lance les deux services en parallèle
# Usage : bash start.sh

export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"
nvm use 20 --silent

PROJET="$(dirname "$0")"

echo ""
echo "══════════════════════════════════════════"
echo "  NeoTravel — Démarrage des services"
echo "══════════════════════════════════════════"
echo ""
echo "  Service devis  → http://localhost:8000"
echo "  Service devis docs → http://localhost:8000/docs"
echo "  n8n            → http://localhost:5678"
echo ""
echo "  Ctrl+C pour tout arrêter"
echo "══════════════════════════════════════════"
echo ""

# Lance le service devis en arrière-plan
cd "$PROJET"
uvicorn serveur_devis:app --reload --port 8000 &
DEVIS_PID=$!

# Petite pause pour que le service devis démarre
sleep 2

# Lance n8n en avant-plan (logs visibles)
n8n start

# Si n8n s'arrête, on coupe aussi le service devis
kill $DEVIS_PID 2>/dev/null
