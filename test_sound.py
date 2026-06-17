# test_sound.py - Testet alle Sounds

import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from modules.sound import SoundManager
import config


def main():
    print("=" * 50)
    print("  SOUND TEST")
    print("=" * 50)
    print()

    sound = SoundManager(sound_path=config.SOUND_PATH, volume=0.8)

    if not sound.enabled:
        print("FEHLER: Sound-System nicht verfuegbar.")
        print("Installiere pygame: sudo pip3 install pygame")
        return

    if not sound.sounds:
        print()
        print("WARNUNG: Keine WAV-Dateien gefunden in '{}'.".format(config.SOUND_PATH))
        print("Leg folgende Dateien in den sounds/ Ordner:")
        print("  - spin.wav")
        print("  - win.wav")
        print("  - jackpot.wav")
        print("  - lose.wav")
        print("  - coin.wav (optional)")
        print()
        return

    print()
    print("Die folgenden Sounds werden nacheinander abgespielt:")
    print()

    for key in ['card', 'newcard', 'coin', 'spin', 'win', 'jackpot', 'lose', 'gameover']:
        if key in sound.sounds:
            print("  -> {}.wav".format(key))
            sound.play(key)
            # pausieren bis sound fertig oder 3 Sekunden
            time.sleep(3)
            sound.stop(key)
        else:
            print("  (fehlt) {}.wav".format(key))

    sound.close()
    print()
    print("=== Sound-Test abgeschlossen ===")


if __name__ == "__main__":
    main()
