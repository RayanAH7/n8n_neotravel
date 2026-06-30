# Journal de décisions — NeoTravel
**Projet** : Automatisation des processus commerciaux
**Stack** : Option A — n8n + Airtable + Next.js + Resend
**Équipe** : _[noms]_
**Période** : 22 juin → 1er juillet

---

## Comment utiliser ce journal

Pour chaque décision importante, noter :
- **Contexte** : pourquoi on a dû choisir
- **Options envisagées** : ce qu'on a considéré
- **Décision** : ce qu'on a retenu
- **Raison** : pourquoi cette option plutôt qu'une autre
- **Conséquences** : ce que ça implique pour la suite

> Ce journal sert aussi à la soutenance : il prouve que les choix sont argumentés, pas subis.

---

## ✅ D-001 — Choix de stack : Option A (n8n + Airtable)
**Date** : 22/06
**Contexte** : Deux options proposées par le brief. Choix à justifier avant de coder.
**Options envisagées** :
- Option A : n8n comme orchestrateur IA + Airtable + Next.js
- Option B : Vercel AI SDK dans Next.js + Supabase + n8n en back-office
**Décision** : Option A — n8n + Airtable
**Raison** :
- Orchestration visuelle de l'agent dans n8n → plus accessible pour l'équipe, moins de code à écrire
- Airtable Interface couvre le dashboard sans développement custom
- Courbe d'apprentissage plus douce sur une semaine
- Résultat démontrable plus rapidement
**Conséquences** :
- L'agent IA vit dans n8n (nœud AI Agent) — le front Next.js est une UI de chat sur webhook
- Dashboard via Airtable Interface (limité aux données Airtable)
- Part de code/dev plus réduite → compenser par la qualité du `calculer_devis()` et des tests
**Risques identifiés** :
- UI chatbot sur-mesure plus lourde à intégrer avec n8n (streaming limité)
- Airtable Interface moins flexible qu'un dashboard custom
- Crédits n8n Cloud à surveiller

---

## ✅ D-002 — Le prix ne passe jamais par le LLM
**Date** : 22/06
**Contexte** : Règle imposée par le brief, non négociable.
**Décision** : `calculer_devis()` est une fonction JS déterministe, codée en isolation, testée avant tout branchement à l'IA.
**Raison** :
- Un LLM peut halluciner un prix → engagement commercial non auditable
- Deux demandes identiques doivent produire le même résultat
- Critère de notation : 10 pts sur la fiabilité & garde-fous
**Conséquences** :
- L'agent lit les règles en base (lookup Airtable) mais **ne calcule pas**
- Il appelle `calculer_devis()` avec les paramètres extraits de la conversation
- La fonction retourne `{ prix_ht, tva, prix_ttc, lignes[], coefficients[] }`
- Formulation correcte : "l'agent collecte les informations et appelle le tool `calculer_devis()` qui calcule de manière déterministe"

---

## ✅ D-003 — Modèle de données minimal (4 tables Airtable)
**Date** : 22/06
**Contexte** : Définir le socle avant de coder quoi que ce soit.
**Décision** : 4 tables obligatoires — `Demandes`, `Matrices`, `Devis`, `Relances`
**Raison** : Minimum viable pour couvrir les 10 fonctions du périmètre
**Tables additionnelles** :
- `Clients` : P2 (si le temps le permet)
- `Logs` : P2 bonus (observabilité coût tokens)
**Conséquences** : Tout le reste du système lit et écrit dans ces tables → schéma à figer avant J3

---

## ✅ D-004 — Périmètre MVP de la semaine
**Date** : 22/06
**Dans le périmètre** :
- Captation lead (formulaire ou chatbot)
- Qualification automatique + détection champs manquants
- `calculer_devis()` déterministe avec toutes les matrices
- Génération devis PDF
- Envoi email de test (adresses fictives uniquement)
- Relances automatiques (J+2 urgent, J+3 + J+7 standard, max 2)
- Mise à jour statuts pipeline
- Dashboard Airtable Interface (vue direction)
- Cas complexe → handoff humain avec contexte
**Hors périmètre semaine** :
- Déploiement production complet (bonus si réalisé)
- WhatsApp
- CRM analytique avancé
- Gestion partenaires autocaristes
- Données personnelles réelles (tout en fictif)

---

## 🔲 D-005 — Choix du modèle LLM — À décider avant J3
**Date** : _à compléter_
**Contexte** : Le brief exige de justifier le modèle choisi dans le dossier de cadrage.
**Critères à évaluer** :
1. Coût estimé (budget 10-15€/groupe)
2. Qualité des sorties structurées (extraction paramètres devis)
3. Latence (expérience chatbot)
4. Limites observées pendant les tests
5. Compatibilité avec n8n AI Agent
**Options à tester** :
- `claude-haiku` ou `claude-sonnet` (via API Anthropic)
- `gpt-4o-mini` (OpenAI)
- `mistral-small` ou `mistral-large`
**Décision** : _à compléter après tests J2_
**Raison** : _à compléter_

---

## 🔲 D-006 — Interface prospect : formulaire vs chatbot — À décider avant J5
**Date** : _à compléter_
**Contexte** : Le brief encourage une interface conversationnelle centrale (inspiration Mindtrip.ai), mais un formulaire structuré est aussi accepté si justifié.
**Options** :
- Chatbot conversationnel (landing centrée sur la conversation)
- Formulaire structuré (collecte directe, plus fiable)
- Hybride (formulaire pour les champs obligatoires + agent pour clarifier)
**Décision** : _à compléter_
**Raison** : _à compléter_

---

## 🔲 D-007 — Génération PDF du devis — À décider avant J5
**Date** : _à compléter_
**Contexte** : Le devis doit être généré automatiquement et transmis par email.
**Options** :
- Nœud n8n HTML→PDF (natif, simple)
- Service externe (PDFShift, Puppeteer hébergé)
- Bibliothèque Node dans Next.js (react-pdf, pdfkit)
**Décision** : _à compléter_
**Raison** : _à compléter_

---

## 🔲 D-008 — Prompt système de l'agent — À rédiger avant J4
**Date** : _à compléter_
**Contexte** : Le prompt système cadre le rôle, le ton, les règles et les garde-fous de l'agent.
**Points à couvrir** :
- Rôle : assistant commercial NeoTravel, collecte de demandes de transport
- Règles : ne jamais inventer un prix, ne jamais confirmer une disponibilité
- Garde-fous : escalader si demande complexe ou ambiguë
- Format de sortie structuré (JSON Schema) pour alimenter `calculer_devis()`
- Règle "no sources, no answer" : sans donnée fiable, l'agent demande un complément
**Décision** : _à rédiger_

---

## Risques identifiés

| # | Risque | Probabilité | Impact | Mitigation |
|---|--------|-------------|--------|------------|
| R1 | Crédit LLM épuisé en démo | Moyenne | Élevé | Tester avec températures basses, limiter les appels en dev |
| R2 | n8n local instable en soutenance | Moyenne | Élevé | Déployer sur n8n Cloud avant J7, prévoir tunnel Cloudflare |
| R3 | `calculer_devis()` pas testé sur cas limites | Faible | Élevé | Tests obligatoires J4, golden set documenté |
| R4 | Airtable Interface trop limitée pour le dashboard | Faible | Moyen | Prévoir vue React simple en P2 |
| R5 | Prompt injection via champ commentaire | Faible | Moyen | Séparer contenu utilisateur des instructions système |

---

## Répartition des rôles — À compléter J1

| Membre | Rôle principal | Responsabilité |
|--------|---------------|----------------|
| _[Nom 1]_ | Tech lead / Agent IA | Workflow n8n, prompt système |
| _[Nom 2]_ | Moteur de devis | `calculer_devis()`, tests, Matrices |
| _[Nom 3]_ | Data & CRM | Airtable, relances, dashboard |
| _[Nom 4]_ | Front & intégration | Next.js, interface prospect, PDF |

---

## Décisions à prendre d'ici J3 (mercredi minuit)

- [ ] D-005 : Modèle LLM choisi et justifié
- [ ] D-006 : Interface prospect (formulaire ou chatbot)
- [ ] D-007 : Génération PDF
- [ ] D-008 : Prompt système rédigé (première version)
- [ ] Schéma Airtable figé et partagé avec l'équipe
- [ ] Scénarios de conversation agent écrits (happy path + 3 branches)
