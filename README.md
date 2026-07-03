# QareData AI Assistant 🤖🏢

Un assistant IA intelligent conçu pour répondre aux questions complexes sur la maintenance et la gestion de portefeuille immobilier pour QareData.

Cet assistant est propulsé par une architecture **Agent ReAct** (avec LangGraph) qui peut raisonner et interroger de manière autonome une base de données MongoDB pour extraire les bonnes informations.

## 🌟 Architecture & Technologies

- **Backend** : FastAPI (Python) - *API robuste et asynchrone*
- **Intelligence Artificielle** : LangGraph & LangChain avec OpenRouter (ex: `Llama-3.3-70B`) en modèle principal, et Google Gemini (`gemini-2.5-flash-lite`) en fallback.
- **Modèle de Données** : Base de données MongoDB (Staging) - *Interrogée en temps réel via des pipelines d'agrégation Mongoose optimisés*
- **Frontend** : Next.js (React) - *Interface de chat moderne et fluide*
- **Déploiement** : Docker / Docker Compose

---

## 🛠️ Outils de l'Agent (Tools)

L'Agent LangGraph est équipé de **8 outils spécialisés** lui permettant d'accomplir les cas d'usages du projet avec précision :

1. `list_buildings` : Liste toutes les copropriétés et sites disponibles dans la base de données.
2. `get_equipment_for_building` : Récupère tous les équipements (assets) rattachés à une copropriété.
3. `get_interventions` : Récupère l'historique des interventions (filtrable par bâtiment, équipement ou statut).
4. `check_overdue_maintenance` : Vérifie les maintenances en retard (pour un bâtiment ou tout le portefeuille).
5. `get_service_providers` : Récupère les prestataires de maintenance associés aux équipements.
6. `get_maintenance_summary` : Génère un résumé complet de l'état de maintenance d'un bâtiment (KPIs).
7. `find_equipment_without_recent_intervention` : Identifie les équipements sans maintenance depuis X jours.
8. `get_upcoming_interventions` : Liste les interventions prévues dans les X prochains jours.

---

## ✨ Fonctionnalités


✅ **Authentification utilisateur** : Page de Login/Register sécurisée par JWT. Seuls les utilisateurs connectés accèdent à l'IA.
✅ **Tableau de Bord de Maintenance** : Une page `Dashboard` dédiée avec des statistiques (KPIs) en temps réel.
✅ **Synthèse Automatique des Alertes** : Un widget sur le Dashboard remonte automatiquement les urgences absolues (interventions critiques en retard) sans même avoir à parler à l'IA.
✅ **Visualisation Graphique (Recharts)** : Le Chatbot ET le Dashboard génèrent de vrais graphiques interactifs (camemberts, bar charts) propulsés par la librairie professionnelle `recharts`.
✅ **Citations des Sources Vulgarisées** : Sous chaque réponse, un bouton permet d'afficher les outils appelés par l'IA de manière lisible et claire.
✅ **Rendu Markdown Natif** : Les réponses de l'IA (tableaux, listes, code) sont formatées nativement via `react-markdown` pour une lisibilité parfaite.
✅ **Cascade LLM (Fallback)** : Système de secours automatique. Si le modèle d'IA principal (Llama 3.3) est surchargé, le backend bascule de façon transparente vers des modèles de secours (Nemotron, Gemma, Gemini) sans jamais couper la réponse.
✅ **Suggestions Automatiques** : L'IA suggère d'elle-même des actions (ex: "Contactez le prestataire") via son prompt système.
✅ **Historique (Stateful)** : L'IA se souvient du contexte de la conversation en cours (grâce à `MemorySaver`).
✅ **Logging & Déploiement** : Backend tracé via un logger interne et architecture Dockerisée.

---

## 🚀 Démarrage Rapide

Le projet est entièrement conteneurisé. La façon la plus simple de le lancer est d'utiliser Docker Compose.

### Déploiement avec Docker (Recommandé)

**Pré-requis :**
- Docker et Docker Compose installés sur votre machine.
- Une clé API OpenRouter (et/ou une clé API Google Gemini en fallback)

**Étapes :**
1. Clonez le dépôt et naviguez dans le dossier `qaredata-assistant`.
2. Créez un fichier `.env` dans le dossier `backend` avec vos clés :
```bash
echo "OPENROUTER_API_KEY=votre_cle_openrouter" > backend/.env
echo "GOOGLE_API_KEY=votre_cle_gemini_optionnelle" >> backend/.env
echo "MONGODB_URI=votre_uri_mongodb" >> backend/.env
```
*(Note : en production, utilisez l'URI MongoDB fournie pour le projet)*

3. Lancez les conteneurs avec Docker Compose à la racine du projet :
```bash
docker-compose up --build -d
```

- **Frontend (Next.js)** : Accessible sur [http://localhost:3000](http://localhost:3000)
- **Backend (FastAPI)** : Accessible sur [http://localhost:8000](http://localhost:8000)

Pour arrêter les conteneurs :
```bash
docker-compose down
```

---

### Déploiement Manuel (Développement)

<details>
<summary>Cliquez ici pour voir les instructions d'installation manuelle</summary>

**Pré-requis :**
- Node.js 18+
- Python 3.9+

#### 1. Backend (FastAPI)

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Créer le fichier .env
echo "OPENROUTER_API_KEY=votre_cle_openrouter" > .env
echo "GOOGLE_API_KEY=votre_cle_gemini_optionnelle" >> .env
echo "MONGODB_URI=mongodb://QareData2026:.....@XX.XX.XX.XX:XXXX/" >> .env

# Lancer le serveur
uvicorn main:app --reload --port 8000
```
*(Le backend tournera sur http://localhost:8000)*

#### 2. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```
*(Le frontend tournera sur http://localhost:3000)*

</details>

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
