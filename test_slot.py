# test_slot.py - Spielbare Slot-Maschine im Terminal (ohne Hardware)
#
# Steuerung:
#   ENTER         -> 1 Spin
#   +             -> Einsatz hoch
#   -             -> Einsatz runter
#   a             -> Autospin AN/AUS (Toggle)
#   r             -> Reset Guthaben
#   q             -> Beenden
#
# Waehrend Autospin: jede Taste + ENTER bricht ab.

import os
import sys
import time
import select

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from modules.slot_engine import SlotEngine
from modules.sound import SoundManager
from modules import cmd_display as cmd
import config


def key_pressed_nonblocking():
    """Prueft ob eine Taste im stdin-Puffer liegt (non-blocking)."""
    # Wichtig: Terminal sollte nicht im raw mode sein -
    # wir nutzen input() Zeilenmodus, d.h. User muss ENTER druecken.
    return select.select([sys.stdin], [], [], 0.0)[0] != []


def drain_stdin():
    """Liest alles was im stdin-Puffer ist und verwirft es."""
    try:
        while select.select([sys.stdin], [], [], 0.0)[0]:
            sys.stdin.readline()
    except Exception:
        pass


def play_one_spin(engine, sound, balance, bet, last_win, autospin):
    """Ein kompletter Spin mit Animation + Sound. Gibt (balance, last_win) zurueck."""
    # Einsatz abziehen
    balance -= bet

    # Zufalls-Ergebnis
    reels = engine.spin()

    # Spin-Sound starten
    sound.play_spin()

    # Spin-Animation
    cmd.animate_spin(engine, reels, bet, balance, last_win, autospin,
                     duration=1.4, fps=14)

    # Spin-Sound stoppen
    sound.stop('spin')

    # Ergebnis bewerten
    result = engine.evaluate(reels, bet)
    win = result['payout']
    balance += win

    # End-Frame mit Highlight
    msg = cmd.build_result_message(result)
    cmd.draw_state(
        symbols=reels,
        balance=balance,
        bet=bet,
        last_win=win,
        autospin=autospin,
        winning_indices=result['winning_indices'],
        message=msg,
    )

    # Gewinn/Verlust Sound
    if result.get('is_jackpot'):
        sound.play_jackpot()
    elif result.get('is_win'):
        sound.play_win()
    else:
        sound.play_lose()

    return balance, win


def change_bet(bet_idx, direction):
    new_idx = bet_idx + direction
    new_idx = max(0, min(new_idx, len(config.BET_LEVELS) - 1))
    return new_idx


def main():
    engine = SlotEngine(
        symbols_weights=config.SYMBOLS,
        payouts=config.PAYOUTS,
        num_reels=config.NUM_REELS,
    )
    sound = SoundManager(sound_path=config.SOUND_PATH, volume=0.8)

    balance = config.START_BALANCE
    if config.DEFAULT_BET in config.BET_LEVELS:
        bet_idx = config.BET_LEVELS.index(config.DEFAULT_BET)
    else:
        bet_idx = 0
    last_win = 0
    autospin = False

    # Start-Walzen (Platzhalter)
    start_reels = ['BELL', 'STAR', 'SEVEN', 'CHERRY', 'BELL']
    current_reels = start_reels

    while True:
        bet = config.BET_LEVELS[bet_idx]

        # Game Over Check
        if balance < min(config.BET_LEVELS):
            cmd.draw_state(current_reels, balance, bet, last_win, autospin=False)
            cmd.show_game_over()
            sound.play_gameover()
            choice = input("Neustart mit {} EUR? (j/n): ".format(
                config.START_BALANCE)).strip().lower()
            if choice == 'j':
                balance = config.START_BALANCE
                last_win = 0
                autospin = False
                continue
            else:
                print("Tschuess!")
                break

        # ---------- AUTOSPIN MODUS ----------
        if autospin:
            # Zustand zeigen
            cmd.draw_state(current_reels, balance, bet, last_win, autospin=True)
            time.sleep(0.3)

            # Auf Abbruch checken
            if key_pressed_nonblocking():
                drain_stdin()
                autospin = False
                continue

            # Genug Guthaben?
            if balance < bet:
                autospin = False
                continue

            # Spin durchfuehren
            balance, last_win = play_one_spin(engine, sound, balance, bet, last_win, autospin=True)
            # Kurze Pause damit man das Ergebnis lesen kann
            # waehrenddessen checken ob User abbrechen will
            abort = False
            for _ in range(12):  # ca 1.2 Sekunden
                if key_pressed_nonblocking():
                    drain_stdin()
                    abort = True
                    break
                time.sleep(0.1)
            if abort:
                autospin = False
            continue

        # ---------- NORMAL MODUS ----------
        cmd.draw_state(current_reels, balance, bet, last_win, autospin=False)

        try:
            cmd_in = input("> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nTschuess!")
            break

        if cmd_in == 'q':
            print("Tschuess!")
            break

        elif cmd_in == '+':
            bet_idx = change_bet(bet_idx, +1)
            sound.play_coin()

        elif cmd_in == '-':
            bet_idx = change_bet(bet_idx, -1)
            sound.play_coin()

        elif cmd_in == 'r':
            balance = config.START_BALANCE
            last_win = 0

        elif cmd_in == 'a':
            if balance < bet:
                print("Nicht genug Guthaben!")
                time.sleep(1.2)
                continue
            autospin = True

        else:
            # ENTER oder anderes -> 1 Spin
            if balance < bet:
                print("Nicht genug Guthaben!")
                time.sleep(1.2)
                continue
            balance, last_win = play_one_spin(engine, sound, balance, bet, last_win, autospin=False)
            time.sleep(1.2)

    sound.close()


if __name__ == "__main__":
    main()
