# Matrices de priorisation — NeoTravel
**Livrable 1 · Dossier de cadrage**
Méthode : Score = (Impact × 2) + (Urgence × 2) − Complexité

---

## Matrice 1 — Priorisation des problèmes

| Problème | Impact CA | Urgence | Complexité | Score | Priorité | Action cible |
|----------|-----------|---------|------------|-------|----------|--------------|
| Leads payants non recontactés | 5/5 | 5/5 | 2/5 | 16 | P1 | Qualification + pipeline auto |
| Aucune relance systématique | 5/5 | 5/5 | 2/5 | 16 | P1 | Séquences n8n automatiques |
| Tarification manuelle (erreurs, délais) | 4/5 | 5/5 | 3/5 | 15 | P1 | `calculer_devis()` déterministe |
| Délai devis trop long | 4/5 | 4/5 | 2/5 | 14 | P1 | Génération PDF + envoi auto |
| Campagnes Ads bridées | 5/5 | 3/5 | 2/5 | 14 | P1 | Automatisation captation |
| Pas de visibilité pipeline direction | 3/5 | 4/5 | 2/5 | 12 | P1 | Dashboard Airtable Interface |
| Données leads non structurées | 3/5 | 4/5 | 2/5 | 12 | P1 | Formulaire / chatbot structuré |
| Cas complexes non tracés | 3/5 | 3/5 | 2/5 | 10 | P2 | HITL + contexte enrichi |
| Pas d'historique client | 2/5 | 2/5 | 3/5 | 5 | P2 | Table Clients Airtable |
| Pas d'observabilité coût tokens | 1/5 | 2/5 | 2/5 | 4 | P2 | Logs + traces (bonus) |
| Interface prospect peu conversationnelle | 2/5 | 2/5 | 4/5 | 4 | P2 | Chatbot conversationnel |
| Pas de gestion partenaires autocaristes | 2/5 | 1/5 | 5/5 | 1 | P3 | Hors périmètre semaine |
| Pas d'intégration WhatsApp | 1/5 | 1/5 | 5/5 | -1 | P3 | Hors périmètre semaine |

**Lecture :** Impact et Urgence = valeur business (5 = critique). Complexité = effort de mise en œuvre (5 = très complexe, pénalise le score).

---

## Matrice 2 — Priorisation des solutions

ROI = Valeur métier / Délai de mise en œuvre

| Solution | Valeur métier | Faisabilité | Délai | ROI | Périmètre | Phase | Jalon |
|----------|--------------|-------------|-------|-----|-----------|-------|-------|
| `calculer_devis()` déterministe + tests | 5/5 | 4/5 | Faible | 5.0 | MVP | J4 | Avant tout branchement IA |
| Qualification auto + détection champs manquants | 5/5 | 4/5 | Faible | 5.0 | MVP | J5 | Agent n8n opérationnel |
| Envoi email auto (Resend/Brevo) | 4/5 | 5/5 | Faible | 4.0 | MVP | J5 | Flux bout en bout |
| Génération devis PDF auto | 4/5 | 4/5 | Faible | 4.0 | MVP | J5 | Flux bout en bout |
| Pipeline statuts Airtable | 4/5 | 5/5 | Faible | 4.0 | MVP | J3 | Modèle de données |
| Séquences relances n8n (J+2/J+3/J+7) | 5/5 | 4/5 | Moyen | 2.5 | MVP | J6 | Relances & automatisation |
| Dashboard Airtable Interface | 4/5 | 4/5 | Moyen | 2.0 | MVP | J6 | Relances & automatisation |
| HITL — handoff cas complexes | 3/5 | 4/5 | Faible | 3.0 | MVP | J5 | Garde-fous agent |
| Formulaire / chatbot captation | 3/5 | 3/5 | Moyen | 1.5 | MVP | J6 | Interface prospect |
| Table Logs + observabilité tokens | 2/5 | 3/5 | Moyen | 1.0 | Bonus | J6+ | Si temps disponible |
| Table Clients + historique | 2/5 | 3/5 | Moyen | 1.0 | Bonus | J6+ | Si temps disponible |
| Déploiement production n8n Cloud | 3/5 | 3/5 | Moyen | 1.5 | Bonus | J6+ | Bonus notation |
| Interface chatbot conversationnelle (Mindtrip-like) | 3/5 | 2/5 | Élevé | 1.0 | Bonus | J6+ | Ambition UX |
| Intégration partenaires autocaristes | 3/5 | 1/5 | Élevé | 0.6 | Plus tard | Phase 3 | Hors semaine |
| Intégration WhatsApp | 2/5 | 1/5 | Élevé | 0.4 | Plus tard | Phase 3 | API Meta + vérification |

---

## Synthèse — Ordre de construction MVP

L'ordre de construction découle directement du ROI et des dépendances techniques :

```
J3  → Modèle de données Airtable (4 tables + matrices tarifaires)
        ↳ Prérequis de tout le reste

J4  → calculer_devis() codé et testé en isolation
        ↳ Coeur fiable avant tout branchement IA

J5  → Agent IA n8n connecté aux outils
        ↳ Lookup règles · calcul · PDF · CRM · HITL

J6  → Relances + dashboard + interface prospect
        ↳ Couche automatisation + pilotage
```

**Principe directeur :** construire de l'intérieur vers l'extérieur — le moteur de calcul d'abord, l'agent ensuite, l'interface en dernier. Un outil fiable au cœur vaut mieux qu'une belle interface sur des fondations fragiles.

---

## Roadmap 3 phases

| Phase | Contenu | Quand |
|-------|---------|-------|
| Phase 1 — Structurer | Modèle de données, pipeline statuts, `calculer_devis()` | Semaine (J3-J4) |
| Phase 2 — Automatiser | Agent IA, relances, dashboard, interface prospect | Semaine (J5-J6) |
| Phase 3 — IA avancée | Scoring prédictif, personnalisation, intégrations tierces | Post-semaine |
