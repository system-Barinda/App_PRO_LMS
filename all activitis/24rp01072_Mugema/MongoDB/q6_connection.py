"""
Question 6: MongoDB Environment Preparation
  a) Install MongoDB Community Server and PyMongo   ->  pip install pymongo
  b) Establish and verify a connection to MongoDB Server
  c) Exception handling for connection errors
"""
import pymongo
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

from db_config import MONGO_URI


def main():
    print(f"PyMongo version: {pymongo.version}")   # proves the driver is installed (Q6a)
    client = None
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        client.admin.command("ping")                 # verify the connection (Q6b)
        info = client.server_info()
        print(f"Connected successfully to MongoDB Server {info['version']} at {MONGO_URI}")
        print("Existing databases:", ", ".join(client.list_database_names()))
    except ServerSelectionTimeoutError:              # Q6c
        print("[ERROR] Could not reach the MongoDB server within 5 seconds.")
        print("        Start the 'MongoDB Server' Windows service and try again.")
    except ConnectionFailure as exc:
        print(f"[ERROR] Connection failed: {exc}")
    except Exception as exc:
        print(f"[ERROR] Unexpected error: {exc}")
    finally:
        if client is not None:
            client.close()
            print("Connection closed.")


if __name__ == "__main__":
    main()
