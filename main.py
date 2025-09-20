import requests
import json
from datetime import datetime
import sqlite3
import hashlib
import os

def initDB():
    conn = sqlite3.connect('contracts.db')
    c = conn.cursor()
    
    # Main contracts table
    c.execute('''
        CREATE TABLE IF NOT EXISTS contracts (
            id INTEGER PRIMARY KEY,
            updated_at TEXT,
            resource_url TEXT,
            unique_hash TEXT UNIQUE
        )
    ''')
    
    # Contract details table
    c.execute('''
        CREATE TABLE IF NOT EXISTS contract_details (
            id INTEGER PRIMARY KEY,
            contract_id INTEGER,
            contract_identifier TEXT,
            contracting_authority_name TEXT,
            contracting_authority_formatted_address TEXT,
            contracting_authority_cin_raw TEXT,
            supplier_name TEXT,
            supplier_formatted_address TEXT,
            supplier_cin_raw TEXT,
            subject TEXT,
            subject_description TEXT,
            signed_on TEXT,
            effective_from TEXT,
            effective_to TEXT,
            effective_note TEXT,
            contract_price_amount TEXT,
            contract_price_total_amount TEXT,
            note TEXT,
            published_at TEXT,
            changed_at TEXT,
            change_note TEXT,
            status_id INTEGER,
            type_id INTEGER,
            kind_id INTEGER,
            internal_id INTEGER,
            internal_note TEXT,
            confirmation_status_id INTEGER,
            confirmation_file_name TEXT,
            confirmed_on TEXT,
            source_id INTEGER,
            description TEXT,
            reference TEXT,
            created_at TEXT,
            updated_at TEXT,
            contracting_authority_cin INTEGER,
            supplier_cin INTEGER,
            procurement_url TEXT,
            department_id INTEGER,
            department_name TEXT,
            department_created_at TEXT,
            department_updated_at TEXT,
            FOREIGN KEY (contract_id) REFERENCES contracts (id)
        )
    ''')
    
    # Attachments table
    c.execute('''
        CREATE TABLE IF NOT EXISTS attachments (
            id INTEGER PRIMARY KEY,
            contract_id INTEGER,
            title TEXT,
            file_name TEXT,
            file_size INTEGER,
            changed_at TEXT,
            created_at TEXT,
            updated_at TEXT,
            scan_file_name TEXT,
            scan_file_size INTEGER,
            FOREIGN KEY (contract_id) REFERENCES contract_details (id)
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
        # get contract details
        contract_details = requests.get(contract['resource_url']).json()
        print(contract_details)
        # download file
        for attachment in contract_details['attachments']:
            url = 'https://www.crz.gov.sk/data/att/' + attachment['file_name']

if __name__ == "__main__":
    initDB()  # Initialize database first
    since_date = "2020-01-01T00:00:00Z"
    get_contracts(since_date)