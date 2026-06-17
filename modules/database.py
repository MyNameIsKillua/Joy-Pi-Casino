# modules/database.py - SQLite Wallet-Verwaltung

import sqlite3
import os
from datetime import datetime


class WalletDB:
    def __init__(self, db_path):
        """Initialisiert die Datenbank und erstellt Tabelle falls nicht vorhanden."""
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        self.db_path = db_path
        self._create_table()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _create_table(self):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS wallets (
                rfid_uid TEXT PRIMARY KEY,
                balance REAL NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                last_played TEXT
            )
        ''')
        conn.commit()
        conn.close()

    def wallet_exists(self, rfid_uid):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('SELECT 1 FROM wallets WHERE rfid_uid = ?', (str(rfid_uid),))
        result = c.fetchone() is not None
        conn.close()
        return result

    def create_wallet(self, rfid_uid, start_balance):
        conn = self._get_connection()
        c = conn.cursor()
        now = datetime.now().isoformat()
        c.execute('''
            INSERT INTO wallets (rfid_uid, balance, created_at, last_played)
            VALUES (?, ?, ?, ?)
        ''', (str(rfid_uid), start_balance, now, now))
        conn.commit()
        conn.close()
        print("[DB] Neues Wallet erstellt: {} mit {} Euro".format(rfid_uid, start_balance))

    def get_balance(self, rfid_uid):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('SELECT balance FROM wallets WHERE rfid_uid = ?', (str(rfid_uid),))
        row = c.fetchone()
        conn.close()
        return row[0] if row else None

    def update_balance(self, rfid_uid, new_balance):
        conn = self._get_connection()
        c = conn.cursor()
        now = datetime.now().isoformat()
        c.execute('''
            UPDATE wallets SET balance = ?, last_played = ?
            WHERE rfid_uid = ?
        ''', (new_balance, now, str(rfid_uid)))
        conn.commit()
        conn.close()

    def reset_wallet(self, rfid_uid, start_balance):
        self.update_balance(rfid_uid, start_balance)
        print("[DB] Wallet {} zurueckgesetzt auf {} Euro".format(rfid_uid, start_balance))

    def delete_wallet(self, rfid_uid):
        conn = self._get_connection()
        c = conn.cursor()
        c.execute('DELETE FROM wallets WHERE rfid_uid = ?', (str(rfid_uid),))
        conn.commit()
        conn.close()
