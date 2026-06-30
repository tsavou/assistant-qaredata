# QareData AI Assistant 🤖🏢

Un assistant IA intelligent conçu pour répondre aux questions complexes sur la maintenance et la gestion de portefeuille immobilier pour QareData.

Cet assistant est propulsé par une architecture **Agent ReAct** (avec LangGraph) qui peut raisonner et interroger de manière autonome une base de données MongoDB pour extraire les bonnes informations.

## 🌟 Architecture & Technologies

- **Backend** : FastAPI (Python) - *API robuste et asynchrone*
- **Intelligence Artificielle** : LangGraph & LangChain avec Google Gemini (`gemini-2.5-flash-lite`)
- **Modèle de Données** : Base de données MongoDB (Staging) - *Interrogée en temps réel via des pipelines d'agrégation Mongoose optimisés*
- **Frontend** : Next.js (React) - *Interface de chat moderne et fluide*
- **Déploiement** : Docker / Docker Compose

---

## 🛠️ Outils de l'Agent (Tools)

L'Agent LangGraph est équipé de **8 outils spécialisés** lui permettant d'accomplir les 5 cas d'usages obligatoires du projet avec précision :

1. `check_overdue_maintenance` : Trouve les interventions en retard, filtrable par copropriété.
2. `get_equipment_for_building` : Récupère la liste et le statut de tous les équipements d'une copropriété donnée.
3. `get_building_info` : Recherche une copropriété par son nom avec recherche floue (RegEx).
4. `get_all_buildings` : Liste l'ensemble des copropriétés gérées (Portefeuille).
5. `find_equipment_without_recent_intervention` : Identifie les équipements sans maintenance depuis X jours.
6. `get_upcoming_interventions` : Anticipe les interventions prévues (sur une période donnée).
7. `get_maintenance_history` : Retrace l'historique complet des interventions pour un équipement spécifique.
8. `search_maintenance_by_type` : Filtre les interventions par type (ex: incendie, nettoyage, ascenseur).

---

## ✨ Fonctionnalités Bonus Implémentées

Conformément aux consignes, tous les bonus ont été intégrés au projet :

✅ **Frontend Conversationnel** : Une application Next.js permettant de discuter avec l'agent de façon naturelle (Interface Chatbot type ChatGPT).  
✅ **Historique des Conversations (Stateful)** : Utilisation de `MemorySaver` de LangGraph et des sessions. L'agent se souvient du contexte de la conversation en cours !  
✅ **Logging Avancé** : Traçabilité complète des actions de l'agent (réflexion, sélection d'outil, appels API, temps de réponse) via `logger` intégré au backend.  
✅ **Visualisations Riches** : Le backend formate les données MongoDB sous forme de Markdown et de tableaux, offrant une lecture facile des rapports sur le frontend (ex: liste d'interventions en retard affichée proprement).  

---

## 🚀 Démarrage Rapide

### Pré-requis
- Node.js 18+
- Python 3.9+
- Une clé API Google (Gemini API)

### 1. Backend (FastAPI)

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Créer le fichier .env
echo "GOOGLE_API_KEY=votre_cle_api" > .env
echo "MONGODB_URI=mongodb://QareData2026:.....@XX.XX.XX.XX:XXXX/" >> .env

# Lancer le serveur
uvicorn main:app --reload --port 8000
```
*(Le backend tournera sur http://localhost:8000)*

### 2. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```
*(Le frontend tournera sur http://localhost:3000)*

---

## 🧪 Tests d'Évaluation (Use Cases)

Un script automatisé est disponible dans le backend pour valider le comportement de l'IA sur les cas concrets de QareData.

```bash
cd backend
python test_use_cases.py
```

Les 5 scénarios testés sont :
1. **Contrôle de maintenance** : "Le contrôle sécurité incendie annuel a-t-il bien été réalisé sur la copropriété Blanchemaille ?"
2. **Retards spécifiques** : "Quelles sont les interventions en retard sur la copropriété Blanchemaille ?"
3. **Retards globaux** : "Donne-moi toutes les interventions en retard sur mon portefeuille."
4. **Vieillissement** : "Quels sont les équipements qui n'ont pas été entretenus depuis plus de 6 semaines ?"
5. **Prévisions** : "Quelles sont les interventions prévues cette semaine ?"

---
*Projet réalisé pour le Master MDS M1.*
