import requests
import json
from datetime import datetime
import sqlite3
import hashlib

def initDB():
    conn = sqlite3.connect('contracts.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS contracts (
            id INTEGER PRIMARY KEY,
            updated_at TEXT,
            resource_url TEXT,
            unique_hash TEXT UNIQUE
        )
    ''')
    conn.commit()
    conn.close()

def save_contract(contract_id, updated_at, resource_url):
    conn = sqlite3.connect('contracts.db')
    c = conn.cursor()
    unique_hash = hashlib.md5(f"{contract_id}{updated_at}{resource_url}".encode()).hexdigest()
    c.execute('''
        INSERT OR REPLACE INTO contracts (id, updated_at, resource_url, unique_hash)
        VALUES (?, ?, ?, ?)
    ''', (contract_id, updated_at, resource_url, unique_hash))
    conn.commit()
    conn.close()

def get_contracts(since_date):
    url = "https://datahub.ekosystem.slovensko.digital/api/data/crz/contracts/sync"
    params = {
        "since": since_date,
        "only_ids": "false",
    }
    response = requests.get(url, params=params).json()
    for contract in response:
        save_contract(contract['id'], contract['updated_at'], contract['resource_url'])

if __name__ == "__main__":
    initDB()  # Initialize database first
    since_date = "2020-01-01T00:00:00Z"
    get_contracts(since_date)