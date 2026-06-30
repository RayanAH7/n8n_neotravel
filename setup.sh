#!/bin/bash
# NeoTravel — Setup complet (Node 20 + n8n + service devis)
# Usage : bash setup.sh

set -e  # stoppe si une commande échoue

echo ""
echo "══════════════════════════════════════════"
echo "  NeoTravel — Setup automatique"
echo "══════════════════════════════════════════"
echo ""

# ── 1. nvm ────────────────────────────────────────────────────────────────
echo "▶ Étape 1/5 — Installation de nvm..."
if [ ! -d "$HOME/.nvm" ]; then
  curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash
else
  echo "  nvm déjà installé, on continue."
fi

# Charger nvm dans ce shell
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"

# ── 2. Node 20 ────────────────────────────────────────────────────────────
echo ""
echo "▶ Étape 2/5 — Installation de Node 20 LTS..."
nvm install 20
nvm use 20
nvm alias default 20
echo "  Node version : $(node --version)"

# ── 3. n8n ────────────────────────────────────────────────────────────────
echo ""
echo "▶ Étape 3/5 — Installation de n8n..."
npm install -g n8n
echo "  n8n installé : $(n8n --version)"

# ── 4. Dépendances Python (service devis) ─────────────────────────────────
echo ""
echo "▶ Étape 4/5 — Installation des dépendances Python..."
pip install fastapi "uvicorn[standard]" pydantic pytest --break-system-packages --quiet
echo "  Dépendances Python OK"

# ── 5. Tests calculer_devis ───────────────────────────────────────────────
echo ""
echo "▶ Étape 5/5 — Lancement des tests..."
cd "$(dirname "$0")"
pytest -v test_calculer_devis.py

echo ""
echo "══════════════════════════════════════════"
echo "  ✅  Setup terminé !"
echo ""
echo "  Pour lancer le projet :"
echo "    bash start.sh"
echo "══════════════════════════════════════════"
echo ""
