import requests
import time

API_URL = "http://localhost:8000/api/chat"

USE_CASES = [
    {
        "id": 1,
        "name": "Vérifier si une intervention obligatoire a été réalisée.",
        "query": "Le contrôle sécurité incendie annuel a-t-il bien été réalisé sur la copropriété Blanchemaille ?"
    },
    {
        "id": 2,
        "name": "Lister les interventions en retard sur une copropriété.",
        "query": "Quelles sont les interventions en retard sur la copropriété Blanchemaille ?"
    },
    {
        "id": 3,
        "name": "Lister les interventions en retard sur l'ensemble du portefeuille.",
        "query": "Donne-moi toutes les interventions en retard sur mon portefeuille."
    },
    {
        "id": 4,
        "name": "Identifier les équipements sans intervention depuis X.",
        "query": "Quels sont les équipements qui n'ont pas été entretenus depuis plus de 6 semaines ?"
    },
    {
        "id": 5,
        "name": "Lister les prochaines interventions attendues.",
        "query": "Quelles sont les interventions prévues cette semaine ?"
    }
]

def test_all():
    print("=== Démarrage des tests des 5 cas d'usage ===\n")
    for case in USE_CASES:
        print(f"🔹 Cas {case['id']} : {case['name']}")
        print(f"Question : \"{case['query']}\"")
        try:
            resp = requests.post(API_URL, json={"message": case['query']}, timeout=60)
            if resp.status_code == 200:
                data = resp.json()
                print("\n✅ Réponse de l'IA :")
                print("-" * 40)
                print(data['response'])
                print("-" * 40)
                tools = [s['tool'] for s in data.get('sources', [])]
                print(f"Outils utilisés : {tools}\n")
            else:
                print(f"❌ Erreur API : {resp.status_code} - {resp.text}\n")
        except Exception as e:
            print(f"❌ Erreur de requête : {e}\n")
        
        # Pause to avoid rate limits on free tiers (Gemini / OpenRouter)
        time.sleep(20)

if __name__ == "__main__":
    test_all()
