"""MongoDB connection and collection access."""

import mongomock
from pymongo import MongoClient
from pymongo.collection import Collection

from app.config import settings


using_mongomock = settings.mongodb_uri.startswith("mongomock://")

if using_mongomock:
    mongo_client = mongomock.MongoClient()
else:
    mongo_client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=5000)
    try:
        mongo_client.admin.command("ping")
    except Exception:
        using_mongomock = True
        mongo_client = mongomock.MongoClient()

database = mongo_client[settings.db_name]


def users() -> Collection:
    """Return the users collection."""

    return database["users"]


def components() -> Collection:
    """Return the components collection."""

    return database["components"]


def bugs() -> Collection:
    """Return the bugs collection."""

    return database["bugs"]


def chat_sessions() -> Collection:
    """Return the chat sessions collection."""

    return database["chat_sessions"]


def activity() -> Collection:
    """Return the activity collection."""

    return database["activity"]


def notifications() -> Collection:
    """Return the notifications collection."""

    return database["notifications"]


def create_indexes() -> None:
    """Create the indexes required for login and bug queries."""

    users().create_index("email", unique=True)
    bugs().create_index("status")
    bugs().create_index("severity")
    activity().create_index("bug_id")
