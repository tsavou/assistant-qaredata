import os
from pymongo import MongoClient

MONGO_URI = "mongodb://QareData2026:454bff12429cb756658de74303e31adbd0ba8394189f75de@51.83.76.188:27018/"

def explore_db():
    print("Connecting to MongoDB...")
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        
        # List all databases
        dbs = client.list_database_names()
        print("\nAvailable Databases:")
        for db in dbs:
            print(f"- {db}")
            
        # Target the likely database
        target_db_name = "QareData" if "QareData" in dbs else dbs[0] if dbs else None
        
        if not target_db_name:
            print("No databases found.")
            return

        print(f"\n--- Exploring Database: {target_db_name} ---")
        db = client[target_db_name]
        
        collections = db.list_collection_names()
        print(f"\nCollections ({len(collections)}):")
        for coll_name in collections:
            count = db[coll_name].count_documents({})
            print(f"- {coll_name} ({count} documents)")
            
            # Print a sample document
            if count > 0:
                sample = db[coll_name].find_one()
                print(f"  Sample from {coll_name}:")
                # Just print top-level keys to avoid massive output
                keys = list(sample.keys())
                print(f"  Keys: {keys}")
                print(f"  ---")
                
    except Exception as e:
        print(f"Error connecting to MongoDB: {e}")

if __name__ == "__main__":
    explore_db()
