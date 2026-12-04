"""
MongoDB connection settings shared by all Section B programs.

The connection string can be overridden with the MONGO_URI environment
variable, so no personal credentials are stored in the source files.
"""
import os
import sys

from pymongo import MongoClient
from pymongo.errors import ConfigurationError, ConnectionFailure, OperationFailure, ServerSelectionTimeoutError

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
DATABASE_NAME = "college_management_nosql"
COLLECTIONS = ["departments", "students", "results", "payments"]


def get_client(timeout_ms=5000):
    """Connect to MongoDB Server and verify the connection with a ping.

    Exits the program with a clear message if the server cannot be reached.
    """
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=timeout_ms)
        client.admin.command("ping")  # MongoClient is lazy: ping forces a real connection
        return client
    except ServerSelectionTimeoutError:
        print(f"[ERROR] MongoDB server not reachable at {MONGO_URI}.")
        print("        Make sure the MongoDB service is running (services.msc -> MongoDB Server).")
    except ConnectionFailure as exc:
        print(f"[ERROR] Connection to MongoDB failed: {exc}")
    except OperationFailure as exc:
        print(f"[ERROR] MongoDB refused the operation (authentication?): {exc}")
    except ConfigurationError as exc:
        print(f"[ERROR] Invalid MongoDB connection string: {exc}")
    sys.exit(1)


def get_database():
    """Return (client, database) for college_management_nosql."""
    client = get_client()
    return client, client[DATABASE_NAME]
