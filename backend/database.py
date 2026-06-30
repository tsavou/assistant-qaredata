"""
MongoDB connection singleton for the QareData database.
"""
from __future__ import annotations

import os
from typing import Optional

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI")
MONGO_DB_NAME = os.getenv("MONGODB_DB_NAME", "QareData")


class Database:
    """Singleton wrapper around PyMongo to avoid reconnecting on every request."""

    _client: MongoClient | None = None

    @classmethod
    def get_client(cls) -> MongoClient:
        if cls._client is None:
            cls._client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        return cls._client

    @classmethod
    def get_db(cls):
        return cls.get_client()[MONGO_DB_NAME]

    @classmethod
    def close(cls):
        if cls._client:
            cls._client.close()
            cls._client = None
