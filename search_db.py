import re
import pprint
from pymongo import MongoClient

MONGO_URI = "mongodb://QareData2026:454bff12429cb756658de74303e31adbd0ba8394189f75de@51.83.76.188:27018/"

def search_db():
    client = MongoClient(MONGO_URI)
    db = client['QareData']
    
    for coll_name in db.list_collection_names():
        print(f"\nSearching in {coll_name}...")
        docs = db[coll_name].find({})
        found = False
        for doc in docs:
            doc_str = str(doc).lower()
            if 'blanchemaille' in doc_str:
                print(f"Match found in {coll_name}:")
                pprint.pprint(doc)
                found = True
                break
        if not found:
            print("No matches.")

if __name__ == "__main__":
    search_db()
