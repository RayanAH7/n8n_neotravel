# Backlog NeoTravel — Option A (n8n + Airtable)
**Semaine du 22 juin — Sprint unique**
Équipe : 3-4 personnes | Stack : n8n · Airtable · Next.js · Resend

---

## 🔴 P1 — MVP obligatoire (J1 → J6)

### Setup & socle (J1)
- [ ] Créer le repo Git + README + `.env.example` + premier commit
- [ ] Créer les comptes : n8n Cloud, Airtable, Resend (ou Brevo), Vercel
- [ ] Vérifier les quotas et crédits LLM (clé fournie)
- [ ] Créer la base Airtable avec les 4 tables minimales :
  - `Demandes` (prospect, trajet, dates, passagers, statut, urgence, score_complétude)
  - `Matrices` (tarif véhicule, saisonnalité, urgence, capacité, options, TVA)
  - `Devis` (montants HT/TTC, lignes calcul, statut, PDF, date envoi, prochaine relance, nb relances)
  - `Relances` (demande_id, type, date_prévue, statut, email_envoyé)
- [ ] Remplir la table `Matrices` avec les coefficients du projet :
  - Saisonnalité : Basse -7%, Moyenne 0%, Haute +10%, Très haute +15%
  - Urgence : DD_PRIORITAIRE +10%, DD_URGENT +5%, DD_NORMAL -5%, DD_3MOISETPLUS -10%
  - Capacité : ≤19 -5% | 20-53 0% | 54-63 +15% | 64-67 +20% | 68-85 +40%
  - Options : Guide +80€/j, Nuit chauffeur +120€/nuit, Marge +15%, TVA 10%
- [ ] Définir les rôles dans l'équipe + journal de décisions initialisé

### Compréhension métier (J2)
- [ ] Cartographier le processus As-Is (8 étapes du cycle NeoTravel)
- [ ] Identifier les 3 frictions prioritaires (leads non traités, campagnes bridées, manque visibilité)
- [ ] Rédiger la matrice problèmes / solutions (impact CA + urgence + faisabilité)
- [ ] Définir les statuts du pipeline : `nouveau_lead → incomplet → qualifié → devis_envoyé → relance_1 → relance_2 → accepté → refusé → complexe → clôturé`
- [ ] Écrire les scénarios de conversation agent (questions → branches → devis → escalade)

### Moteur de devis (J4 — critique)
- [ ] Coder `calculer_devis(params)` en JS isolé (aucun appel LLM)
  - Entrée : `{ nb_passagers, date_depart, date_demande, distance_km, type_vehicule, options[] }`
  - Sortie : `{ prix_ht, tva, prix_ttc, lignes[], coefficients[], devise: "EUR" }`
- [ ] Tester les cas obligatoires :
  - Cas simple (50 passagers, 200 km, haute saison)
  - Demande urgente (J+1)
  - 0 passager → erreur propre
  - 95 passagers → coefficient +40%
  - Dates incohérentes (départ avant demande) → erreur
  - Option nuit chauffeur incluse
  - Trajet hors zone → message explicite

### Agent IA (J5)
- [ ] Créer le workflow n8n avec nœud AI Agent
- [ ] Connecter les outils : lookup Matrices, `calculer_devis()`, écriture CRM Airtable
- [ ] Générer un devis PDF (nœud HTML→PDF ou service templating)
- [ ] Écrire et documenter le prompt système de l'agent
- [ ] Premier flux bout en bout fonctionnel (lead → devis envoyé)

### Relances & suivi (J6)
- [ ] Configurer le workflow de relances n8n :
  - Urgence : relance à J+2
  - Standard : relances à J+3 puis J+7
  - Max 2 relances → statut `clôturé`
- [ ] Configurer l'envoi email via Resend/Brevo (adresses de test uniquement)
- [ ] Créer la vue Airtable Interface (dashboard direction) avec :
  - Volume leads reçus / devis envoyés / acceptés / refusés
  - Taux de conversion
  - Relances en attente
  - Demandes urgentes
- [ ] Landing page ou interface prospect (formulaire ou chatbot intégré)

---

## 🟡 P2 — Bonus si le P1 est solide

- [ ] Table `Clients` (coordonnées, historique, consentement)
- [ ] Table `Logs` (actions agent, appels outils, coût tokens, erreurs)
- [ ] Dashboard custom React si Airtable Interface insuffisant
- [ ] Déploiement stack complète en production (n8n Cloud + Vercel) → bonus notation
- [ ] Observabilité : traces coût/devis (Langfuse ou logs simples)
- [ ] Idempotence des webhooks (dédoublonnage relances)
- [ ] Wireframes UI landing annotés (1-2 écrans)

---

## 🔵 P3 — Hors périmètre semaine

- Intégration WhatsApp (API Meta payante + vérification)
- CRM analytique complet
- Interface de backoffice commercial avancée
- Gestion multi-devises
- Connecteur partenaires autocaristes

---

## Définition de Prêt (avant de coder)

✅ Les données qui entrent sont connues (schéma Airtable validé)
✅ Les statuts du pipeline sont définis
✅ `calculer_devis()` est testé en isolation
✅ Le prompt système est rédigé
✅ Les scénarios de démo sont listés

---

## Checklist J1 — fin de journée

- [ ] Repo Git créé avec premier commit
- [ ] 4 comptes créés et crédits vérifiés
- [ ] Base Airtable structurée avec les 4 tables
- [ ] Matrices tarifaires saisies
- [ ] Rôles définis + journal de décisions ouvert
- [ ] Backlog sur board (Notion, Linear, ou Trello)
