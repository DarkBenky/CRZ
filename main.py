import requests
import json
from datetime import datetime
import sqlite3
import hashlib
import os
import time
from pdf2image import convert_from_path
import easyocr
import numpy as np

def initDB():
    conn = sqlite3.connect('contracts.db')
    c = conn.cursor()
    
    # Main contracts table
    c.execute('''
        CREATE TABLE IF NOT EXISTS contracts (
            id INTEGER PRIMARY KEY,
            updated_at TEXT,
            resource_url TEXT,
            unique_hash TEXT UNIQUE,
            contract_data_json TEXT,
            contract_details_json TEXT,
            price REAL,
            total_price REAL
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
            document_content TEXT,
            FOREIGN KEY (contract_id) REFERENCES contracts (id)
        )
    ''')

    
    conn.commit()
    conn.close()

def save_contract(contract_id, updated_at, resource_url, contract_data, contract_details):
    conn = sqlite3.connect('contracts.db')
    c = conn.cursor()
    unique_hash = hashlib.md5(f"{contract_id}{updated_at}{resource_url}".encode()).hexdigest()
    contract_json_str = json.dumps(contract_data)
    contract_details_json_str = json.dumps(contract_details)
    c.execute('''
        INSERT OR REPLACE INTO contracts (id, updated_at, resource_url, unique_hash, contract_data_json, contract_details_json, price, total_price)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (contract_id, updated_at, resource_url, unique_hash, contract_json_str, contract_details_json_str, contract_details['contract_price_amount'], contract_details['contract_price_total_amount']))
    conn.commit()
    conn.close()

def save_attachment(contract_id, attachment_data, ocr_text=""):
    conn = sqlite3.connect('contracts.db')
    c = conn.cursor()
    c.execute('''
        INSERT OR REPLACE INTO attachments (
            id, contract_id, title, file_name, file_size, 
            changed_at, created_at, updated_at, scan_file_name, 
            scan_file_size, document_content
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        attachment_data.get('id'),
        contract_id,
        attachment_data.get('title'),
        attachment_data.get('file_name'),
        attachment_data.get('file_size'),
        attachment_data.get('changed_at'),
        attachment_data.get('created_at'),
        attachment_data.get('updated_at'),
        attachment_data.get('scan_file_name'),
        attachment_data.get('scan_file_size'),
        ocr_text
    ))
    conn.commit()
    conn.close()

def get_contracts(since_date):
    # Set CUDA device to use RTX 3090 (assuming it's device 0)
    os.environ['CUDA_VISIBLE_DEVICES'] = '0'
    
    db = sqlite3.connect('contracts.db')
    c = db.cursor()

    url = "https://datahub.ekosystem.slovensko.digital/api/data/crz/contracts/sync"
    params = {
        "since": since_date,
        "only_ids": "false",
    }
    response = requests.get(url, params=params).json()
    
    # Initialize EasyOCR once
    reader = easyocr.Reader(['sk'], gpu=True)
    
    for contract in response:
        time.sleep(1)
        
        # get contract details
        contract_details = requests.get(contract['resource_url']).json()

        save_contract(contract['id'], contract['updated_at'], contract['resource_url'], contract, contract_details)

        print(f"Processing contract {contract_details.get('id', 'unknown')}")
        
        # download file and extract text
        if contract_details.get('attachments'):
            for attachment in contract_details['attachments']:
                if attachment.get('file_name'):
                    attachment_url = 'https://www.crz.gov.sk/data/att/' + attachment['file_name']
                    try:
                        # download file and save to /contracts
                        file_response = requests.get(attachment_url)
                        if file_response.status_code == 200:
                            os.makedirs('contracts', exist_ok=True)
                            file_path = os.path.join('contracts', attachment['file_name'])
                            with open(file_path, 'wb') as f:
                                f.write(file_response.content)
                            
                            # Extract text from PDF
                            ocr_text = ""
                            try:
                                images = convert_from_path(file_path, dpi=300)
                                for img in images:
                                    # Convert PIL image to numpy array for EasyOCR
                                    img_array = np.array(img)
                                    result = reader.readtext(img_array)
                                    for res in result:
                                        ocr_text += res[1] + " "
                                print(f"Extracted text from {attachment['file_name']}")
                            except Exception as e:
                                print(f"Error extracting text from {attachment['file_name']}: {e}")
                            
                            # Save attachment with OCR text to database
                            save_attachment(contract['id'], attachment, ocr_text)
                            print(f"Saved attachment {attachment['file_name']} to database")
                            
                    except Exception as e:
                        print(f"Error processing attachment {attachment['file_name']}: {e}")
                        

if __name__ == "__main__":
    initDB()  # Initialize database first
    since_date = "2020-01-01T00:00:00Z"
    get_contracts(since_date)