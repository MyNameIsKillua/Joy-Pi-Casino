# test_database.py - Testet die Wallet-Datenbank

import os
import sys
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from modules.database import WalletDB
import config

db = WalletDB(config.DB_PATH)
TEST_UID = "TEST-1234-5678"

if not db.wallet_exists(TEST_UID):
    db.create_wallet(TEST_UID, config.START_BALANCE)
else:
    print("[TEST] Wallet existiert bereits")

balance = db.get_balance(TEST_UID)
print("[TEST] Aktuelles Guthaben: {} Euro".format(balance))

db.update_balance(TEST_UID, balance - 10)
print("[TEST] Nach Einsatz: {} Euro".format(db.get_balance(TEST_UID)))

balance = db.get_balance(TEST_UID)
db.update_balance(TEST_UID, balance + 25)
print("[TEST] Nach Gewinn: {} Euro".format(db.get_balance(TEST_UID)))

db.reset_wallet(TEST_UID, config.START_BALANCE)
print("[TEST] Nach Reset: {} Euro".format(db.get_balance(TEST_UID)))

db.delete_wallet(TEST_UID)
print("[TEST] Test-Wallet geloescht")
print("")
print("=== Datenbank funktioniert! ===")
