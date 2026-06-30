# Modèle de données — NeoTravel
**Livrable 1 · Dossier de cadrage**
**Stack** : Airtable (Option A) · 5 tables · relations via Linked records

---

## Vue d'ensemble des relations

```
CLIENTS ──────────────────────────────────────┐
                                               │ 0..1
DEMANDES ──(1)──────────────(N)── DEVIS        │
    │                               │          │
    │(1)                           (1)         │
    └──────(N)── RELANCES ◄──────(N)┘          │
                                               │
MATRICES ──(lookup)────────────── DEVIS ◄──────┘
```

**Règle fondamentale** : `calculer_devis()` lit la table `Matrices` par lookup direct — il ne raisonne jamais. Le prix sort toujours du code, jamais du LLM.

---

## Table 1 — Demandes
**Statut** : MVP obligatoire | Table centrale du système — une ligne = un lead entrant

| Champ | Type Airtable | Contraintes | Notes |
|-------|--------------|-------------|-------|
| `id` (PK) | Autonumber | Auto-généré | Identifiant unique |
| `nom_prospect` | Single line text | Requis | Nom ou raison sociale |
| `email` | Email | Requis · format email | Adresses test uniquement en dev |
| `telephone` | Phone number | Optionnel | |
| `ville_depart` | Single line text | Requis | Manquant → agent redemande |
| `ville_destination` | Single line text | Requis | |
| `distance_km` | Number | Entier positif | Calculé ou saisi · base du pricing |
| `date_depart` | Date | Requis · > date_demande | Garde-fou : erreur si incohérent |
| `date_retour` | Date | Optionnel · > date_depart | Trajets aller-retour |
| `date_demande` | Date | Auto = now() | Détermine le coefficient urgence |
| `nb_passagers` | Number | 1 à 85 · requis | Hors plage → erreur dans calculer_devis() |
| `type_vehicule` | Single select | minibus · autocar · grand_car | Influe sur le tarif de base |
| `type_trajet` | Single select | aller_simple · aller_retour · circuit | |
| `options` | Multiple select | guide · nuit_chauffeur · peages · autre | Lignes additionnelles dans le devis |
| `urgence` | Single select | DD_PRIORITAIRE · DD_URGENT · DD_NORMAL · DD_3MOISETPLUS | Calculé depuis date_depart − date_demande |
| `statut` | Single select | nouveau_lead · incomplet · qualifié · devis_envoyé · relance_1 · relance_2 · accepté · refusé · complexe · clôturé | Mis à jour par l'agent |
| `score_completude` | Number | 0 à 100 | % de champs obligatoires remplis |
| `commentaire` | Long text | Optionnel | ⚠️ Séparer du prompt système (risque injection) |
| `client_id` (FK) | Link to Clients | Optionnel · P2 | Lien si client connu |

**Calcul du coefficient urgence** (alimenté automatiquement) :
```
date_depart − date_demande :
  ≤ 2 jours  → DD_PRIORITAIRE (+10%)
  ≤ 7 jours  → DD_URGENT (+5%)
  ≤ 90 jours → DD_NORMAL (-5%)
  > 90 jours → DD_3MOISETPLUS (-10%)
```

---

## Table 2 — Matrices
**Statut** : MVP obligatoire | À remplir manuellement dès J1 — base de `calculer_devis()`

| Champ | Type Airtable | Contraintes | Exemple |
|-------|--------------|-------------|---------|
| `id` (PK) | Autonumber | Auto | |
| `type` | Single select | saisonnalite · urgence · capacite · option · marge · tva | saisonnalite |
| `cle` | Single line text | Identifiant unique | HAUTE_SAISON |
| `libelle` | Single line text | Description lisible | Haute saison (mars, avril, juillet) |
| `coefficient` | Number | Décimal · ex: 1.10 pour +10% | 1.10 |
| `valeur_min` | Number | Optionnel · borne basse capacité | 20 |
| `valeur_max` | Number | Optionnel · borne haute capacité | 53 |
| `montant_fixe` | Number | Optionnel · options en € fixes | 120 |
| `description` | Long text | Documentation de la règle | Appliqué en mars, avril, juillet |
| `actif` | Checkbox | true / false | true |

**Lignes à saisir dès J1** :

*Saisonnalité :*
| cle | libelle | mois | coefficient |
|-----|---------|------|-------------|
| BASSE_SAISON | Basse saison | nov, jan, fév, août | 0.93 |
| MOYENNE_SAISON | Moyenne saison | déc, oct, sep | 1.00 |
| HAUTE_SAISON | Haute saison | mar, avr, juil | 1.10 |
| TRES_HAUTE_SAISON | Très haute saison | mai, juin | 1.15 |

*Urgence :*
| cle | coefficient |
|-----|-------------|
| DD_PRIORITAIRE | 1.10 |
| DD_URGENT | 1.05 |
| DD_NORMAL | 0.95 |
| DD_3MOISETPLUS | 0.90 |

*Capacité :*
| cle | valeur_min | valeur_max | coefficient |
|-----|-----------|-----------|-------------|
| CAP_MINI | 1 | 19 | 0.95 |
| CAP_STANDARD | 20 | 53 | 1.00 |
| CAP_LARGE | 54 | 63 | 1.15 |
| CAP_XLARGE | 64 | 67 | 1.20 |
| CAP_XXLARGE | 68 | 85 | 1.40 |

*Options et fixes :*
| cle | libelle | montant_fixe |
|-----|---------|--------------|
| GUIDE | Guide / accompagnateur | 80 €/jour |
| NUIT_CHAUFFEUR | Nuit chauffeur | 120 €/nuit |
| MARGE | Marge commerciale | coefficient 1.15 |
| TVA | TVA transport | coefficient 1.10 |

---

## Table 3 — Devis
**Statut** : MVP obligatoire | Une ligne = un devis généré par `calculer_devis()`

| Champ | Type Airtable | Contraintes | Notes |
|-------|--------------|-------------|-------|
| `id` (PK) | Autonumber | Auto | |
| `demande_id` (FK) | Link to Demandes | Requis · 1 demande → N devis | En cas de re-calcul |
| `prix_ht` | Currency (EUR) | 2 décimales | ⚠️ Jamais calculé par le LLM |
| `tva` | Currency (EUR) | Taux 10% | |
| `prix_ttc` | Currency (EUR) | = prix_ht × marge × TVA | Valeur engageante envoyée au client |
| `lignes_calcul` | Long text | JSON : `[{libelle, montant}]` | Détail auditable ligne à ligne |
| `coefficients` | Long text | JSON : `[{cle, valeur}]` | Explique chaque coefficient appliqué |
| `statut` | Single select | brouillon · envoyé · accepté · refusé · expiré | |
| `pdf_url` | URL | Lien vers le PDF généré | Stocké sur Vercel ou service tiers |
| `date_envoi` | Date | Auto au moment de l'envoi | |
| `prochaine_relance` | Date | = date_envoi + délai selon urgence | Lu par le scheduler n8n |
| `nb_relances` | Number | 0 · 1 · 2 (max) | Clôture automatique si > 2 |

**Sortie attendue de `calculer_devis()`** :
```js
{
  prix_ht: 1250.00,
  tva: 125.00,
  prix_ttc: 1581.25,  // prix_ht × marge 1.15 × TVA 1.10
  lignes: [
    { libelle: "Base distance (250km × 3.20€)", montant: 800.00 },
    { libelle: "Coefficient saisonnalité HAUTE_SAISON (+10%)", montant: 80.00 },
    { libelle: "Coefficient urgence DD_URGENT (+5%)", montant: 44.00 },
    { libelle: "Coefficient capacité CAP_STANDARD (0%)", montant: 0.00 },
    { libelle: "Nuit chauffeur", montant: 120.00 },
    { libelle: "Marge commerciale (15%)", montant: 156.60 },
    { libelle: "TVA 10%", montant: 125.00 }
  ],
  coefficients: [
    { cle: "HAUTE_SAISON", valeur: 1.10 },
    { cle: "DD_URGENT", valeur: 1.05 },
    { cle: "CAP_STANDARD", valeur: 1.00 }
  ],
  devise: "EUR"
}
```

---

## Table 4 — Relances
**Statut** : MVP obligatoire | Une ligne = une relance planifiée ou envoyée

| Champ | Type Airtable | Valeurs | Notes |
|-------|--------------|---------|-------|
| `id` (PK) | Autonumber | Auto | |
| `demande_id` (FK) | Link to Demandes | Requis | |
| `devis_id` (FK) | Link to Devis | Requis | |
| `type` | Single select | relance_1 · relance_2 · cloture | |
| `date_prevue` | Date | Calculé à la création du devis | Schedulé dans n8n |
| `date_envoi` | Date | Rempli à l'envoi effectif | Null si pas encore envoyée |
| `statut` | Single select | planifiée · envoyée · annulée | Annulée si devis accepté/refusé avant |
| `email_contenu` | Long text | Corps de l'email personnalisé | Généré par l'agent · loggé pour audit |

**Calendrier des relances** :
```
Urgence DD_PRIORITAIRE / DD_URGENT :
  relance_1 → date_envoi + 2 jours
  relance_2 → non applicable (max 1 relance)
  cloture   → date_envoi + 4 jours si pas de réponse

Urgence DD_NORMAL / DD_3MOISETPLUS :
  relance_1 → date_envoi + 3 jours
  relance_2 → date_envoi + 7 jours
  cloture   → date_envoi + 10 jours si pas de réponse
```

---

## Table 5 — Clients
**Statut** : P2 bonus | Données fictives uniquement en développement

| Champ | Type Airtable | Valeurs | Note RGPD |
|-------|--------------|---------|-----------|
| `id` (PK) | Autonumber | Auto | |
| `nom` | Single line text | Requis | Minimisation : nom seul suffit |
| `email` | Email | Requis | Ne pas logger dans les traces agent |
| `telephone` | Phone number | Optionnel | |
| `type_client` | Single select | particulier · association · collectivite · entreprise | |
| `historique` | Long text | Résumé prestations passées | Pas de données sensibles |
| `consentement` | Checkbox | true = recueilli | Obligatoire avant tout emailing |

---

## Points d'attention RGPD

- Toutes les données personnelles en développement → **fictives uniquement**
- Les logs de conversation de l'agent ne doivent **pas contenir d'email ou de nom** en clair
- Champ `commentaire` de Demandes → **baliser comme contenu non fiable** dans le prompt système (risque injection de prompt)
- Table Clients → `consentement = true` obligatoire avant envoi d'email
- Durée de conservation à définir dans la documentation de passation

---

## Checklist de création Airtable (J1)

- [ ] Créer la base "NeoTravel"
- [ ] Créer les 4 tables MVP : Demandes, Matrices, Devis, Relances
- [ ] Configurer les types de champs (Single select, Date, Currency, Link…)
- [ ] Remplir toutes les lignes de la table Matrices (saisonnalité, urgence, capacité, options)
- [ ] Créer les vues Airtable utiles :
  - Vue "Nouveaux leads" (filtre statut = nouveau_lead · incomplet)
  - Vue "Relances à envoyer" (filtre statut = planifiée, date_prevue ≤ aujourd'hui)
  - Vue "Pipeline direction" (tous statuts · groupé par statut)
- [ ] Récupérer la clé API Airtable et l'ID de la base → stocker dans `.env`
- [ ] Créer la table Clients (P2) si le temps le permet
