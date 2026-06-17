# test_rfid.py - Testet den RFID-Reader

import os
import sys
import time
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from modules.rfid_reader import RFIDReader
from modules.database import WalletDB
from modules.sound import SoundManager
import config


def main():
    print("=" * 50)
    print("  RFID READER TEST (mit Sound)")
    print("=" * 50)
    print()
    print("Lege eine Karte / einen Chip auf den Joy-Pi Reader.")
    print("Druecke STRG+C zum Beenden.")
    print()

    reader = RFIDReader()
    db = WalletDB(config.DB_PATH)
    sound = SoundManager(sound_path=config.SOUND_PATH, volume=0.8)

    last_uid = None
    try:
        while True:
            uid = reader.read_uid()

            if uid is not None and uid != last_uid:
                print("[RFID] Karte erkannt! UID: {}".format(uid))
                if db.wallet_exists(uid):
                    balance = db.get_balance(uid)
                    print("[DB]   Bekanntes Wallet! Guthaben: {} Euro".format(balance))
                    sound.play_card(is_new=False)
                else:
                    db.create_wallet(uid, config.START_BALANCE)
                    print("[DB]   Neues Wallet erstellt mit {} Euro Startguthaben".format(
                        config.START_BALANCE))
                    sound.play_card(is_new=True)
                print("-" * 50)
                last_uid = uid
            elif uid is None and last_uid is not None:
                print("[RFID] Karte entfernt. Warte auf naechste...")
                print()
                last_uid = None

            time.sleep(0.2)
    except KeyboardInterrupt:
        print()
        print("Test beendet.")
    finally:
        reader.cleanup()
        sound.close()


if __name__ == "__main__":
    main()
