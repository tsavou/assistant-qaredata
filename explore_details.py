import pprint
from pymongo import MongoClient

MONGO_URI = "mongodb://QareData2026:454bff12429cb756658de74303e31adbd0ba8394189f75de@51.83.76.188:27018/"

def explore_details():
    client = MongoClient(MONGO_URI)
    db = client['QareData']
    
    collections = ['entities', 'assets', 'interventions', 'types']
    
    for coll_name in collections:
        print(f"\n{'='*50}")
        print(f"Sample Document from '{coll_name}'")
        print(f"{'='*50}")
        sample = db[coll_name].find_one()
        if sample:
            pprint.pprint(sample)
        else:
            print("No documents found.")

if __name__ == "__main__":
    explore_details()
