# Cartographie As-Is / To-Be — NeoTravel
**Livrable 1 · Dossier de cadrage**
**Stack cible** : Option A — n8n + Airtable + Next.js + Resend

---

## 1. Processus As-Is — état actuel

### Cycle commercial (7 étapes)

```
[Demande web] → [Qualification manuelle] → [Tarification manuelle] → [Devis manuel]
                                                                            ↓
[Pilotage opaque] ← [Réservation partenaire] ← [Relances selon dispo commercial]
```

| Étape | Acteur | Mode | Problème |
|-------|--------|------|----------|
| Demande web | Prospect | Formulaire site | Données peu structurées |
| Qualification | Commercial | Manuel | Priorisation subjective, leads abandonnés |
| Tarification | Commercial | Grille interne | Lente, erreurs possibles, non auditable |
| Création devis | Commercial | Manuel (email) | Temps élevé, délai prospect |
| Réponse prospect | Commercial | Attente | Relances dépendent de la disponibilité |
| Relances | Commercial | Manuel | Irrégulières, leads payants oubliés |
| Pilotage direction | Direction | Aucun outil dédié | Pas de visibilité pipeline ni KPIs |

### Les 3 frictions prioritaires

**Friction 1 — Leads non traités (impact CA direct)**
- ~60 leads/jour entrants, capacité de traitement limitée
- Commerciaux commissionnés → priorisation naturelle vers les leads à fort potentiel apparent
- Conséquence : leads acquis via campagnes Google Ads peu ou pas recontactés
- Manque à gagner réel + investissements publicitaires partiellement gaspillés

**Friction 2 — Campagnes Ads bridées (impact croissance)**
- NeoTravel limite volontairement ses campagnes d'acquisition
- Non par manque de demande, mais parce que le traitement manuel sature les équipes
- Sans automatisation : plus de leads = plus de pression opérationnelle, pas plus de CA

**Friction 3 — Manque de visibilité direction (impact pilotage)**
- Pas de vue consolidée du pipeline commercial
- La direction ne peut pas piloter les performances, détecter les anomalies ni prendre des décisions data-driven

---

## 2. Processus To-Be — cible automatisée (Option A)

### Cycle commercial automatisé

```
[Landing + chatbot] → [Agent IA n8n] → [calculer_devis()] → [Envoi auto email + CRM]
                                                                        ↓
[Cas complexes → humain] ← [Dashboard Airtable] ← [Pipeline statuts] ← [Relances auto n8n]
```

| Étape | Acteur | Mode | Gain |
|-------|--------|------|------|
| Captation lead | Chatbot / formulaire | Automatique | Données structurées d'emblée |
| Qualification | Agent IA (n8n) | Automatique | Détection champs manquants, scoring |
| Tarification | `calculer_devis()` | Code déterministe | Fiable, auditable, reproductible |
| Génération devis | Workflow n8n | Automatique PDF | Immédiat, aucune intervention |
| Envoi devis | Resend/Brevo | Automatique | Délai prospect réduit |
| Relances | Scheduler n8n | Automatique | J+2 (urgent) · J+3 + J+7 (standard) · max 2 |
| Pipeline | Airtable | Temps réel | Statuts mis à jour automatiquement |
| Pilotage | Airtable Interface | Dashboard live | Volume, taux conversion, délais, alertes |
| Cas complexes | Commercial humain | HITL avec contexte | Expertise préservée sur les cas sensibles |

### Statuts du pipeline (séquence complète)

```
nouveau_lead
    ↓
incomplet (champs manquants détectés → agent redemande)
    ↓
qualifié (toutes les infos présentes)
    ↓
devis_envoyé
    ↓
relance_1 (J+3 standard · J+2 urgent)
    ↓
relance_2 (J+7 standard)
    ↓
[accepté] → transmission équipe réservation
[refusé]  → email de courtoisie · traçabilité conservée
[clôturé] → après 2 relances sans réponse
[complexe] → handoff humain avec contexte enrichi
```

---

## 3. Comparaison As-Is / To-Be

| Dimension | As-Is | To-Be |
|-----------|-------|-------|
| Délai de réponse au prospect | Heures / jours | Minutes (automatique) |
| Leads traités / jour | Variable selon charge | 100% du flux entrant |
| Relances | Manuelles, irrégulières | Planifiées, systématiques |
| Prix | Calculé manuellement | `calculer_devis()` déterministe |
| Visibilité direction | Nulle | Dashboard Airtable temps réel |
| Cas complexes | Tous traités pareil | Escalade humaine ciblée |
| Scalabilité | Bridée par capacité humaine | Découplée du volume |

---

## 4. Ce qui est préservé — digitaliser sans déshumaniser

| Valeur NeoTravel | Préservée comment |
|-----------------|-------------------|
| Conseil humain | HITL obligatoire pour cas complexes, atypiques, gros montants |
| Fiabilité | `calculer_devis()` auditable · aucune hallucination de prix |
| Réactivité | Réponse immédiate au prospect même hors heures ouvrables |
| Transparence | Chaque devis est explicable ligne à ligne · logs disponibles |
| Relation client | Commerciaux libérés pour les négociations et la relation à forte valeur |

---

## 5. KPIs cibles

| Indicateur | Objectif |
|-----------|---------|
| Taux de traitement des leads | 100% (vs variable actuellement) |
| Délai moyen devis → envoi | < 5 min (vs heures) |
| Taux de relances envoyées / prévues | 100% |
| Coût mensuel outils | < 1 000 €/mois |
| Leads payants sans réponse | 0 (objectif) |

---

## 6. Risques et limites du périmètre

**Hors périmètre semaine :**
- Déploiement production complet (bonus si réalisé)
- Données personnelles réelles (tout en fictif pour les tests)
- Gestion partenaires autocaristes
- Intégration WhatsApp

**Risques techniques :**
- Crédit LLM à surveiller (budget 10-15€/groupe)
- n8n Cloud : préférer au local pour la démo (stabilité)
- Airtable Interface : moins flexible qu'un dashboard custom si besoin d'indicateurs avancés
