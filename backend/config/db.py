from pymongo import MongoClient
from dotenv import load_dotenv
import os

load_dotenv()

client = None
db = None

def init_db(app=None):
    global client, db
    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    client = MongoClient(mongo_uri)
    db = client[os.getenv("DB_NAME", "wealthtracker")]
    print(f"[DB] Connected to MongoDB — database: {db.name}")
    return db

def get_db():
    global db
    if db is None:
        init_db()
    return db