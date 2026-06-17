# main.py - Finale Slot-Maschine fuer Joy-Pi
#
# Alles zusammen: RFID-Login, Buttons, Sound, Wallet-Persistenz, CMD-Anzeige,
# Session-Stats beim Logout.
#
# Ablauf:
#   1. Welcome-Screen: "Chip auflegen"
#   2. Chip erkannt -> Wallet laden oder neu erstellen -> Card-Sound
#   3. Spielen mit den 4 Buttons:
#        SPIN      = 1 Spin
#        AUTOSPIN  = Toggle (jeder Button stoppt ihn auch)
#        BET+/-    = Einsatz hoch/runter
#   4. Chip entfernen -> Logout-Sound, Session-Stats, Guthaben gespeichert
#   5. Game Over: SPIN = Reset (Reset-Counter hoch), Chip weg = Logout
#
# Beenden: STRG+C

import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from modules.slot_engine import SlotEngine
from modules.sound import SoundManager
from modules.database import WalletDB
from modules.rfid_reader import RFIDReader
from modules.matrix_display import MatrixDisplay
from modules.buttons import (
    ButtonManager,
    EVENT_SPIN, EVENT_AUTOSPIN, EVENT_BET_UP, EVENT_BET_DOWN,
)
from modules.blackjack_engine import BlackjackEngine, STATE_PLAYER_TURN, STATE_RESULT
from modules import blackjack_display as bj_display
from modules.coinflip_engine import CoinflipEngine, STATE_BETTING as CF_STATE_BETTING, STATE_RESULT as CF_STATE_RESULT, SIDE_HEADS, SIDE_TAILS
from modules import coinflip_display as cf_display
from modules.higherlower_engine import HigherLowerEngine, STATE_GUESS, STATE_CONTINUE, STATE_RESULT as HL_STATE_RESULT, CHOICE_HIGHER, CHOICE_LOWER
from modules import higherlower_display as hl_display
from modules.craps_engine import CrapsEngine, STATE_BETTING as CRAPS_STATE_BETTING, STATE_RESULT as CRAPS_STATE_RESULT
from modules import craps_display as craps_display
from modules import cmd_display as cmd
import config

# Spiel-Auswahl Konstanten
GAME_SLOTS      = 'slots'
GAME_BLACKJACK  = 'blackjack'
GAME_COINFLIP   = 'coinflip'
GAME_HIGHERLOWER = 'higherlower'
GAME_CRAPS      = 'craps'
GAMES = [GAME_SLOTS, GAME_BLACKJACK, GAME_COINFLIP, GAME_HIGHERLOWER, GAME_CRAPS]
GAME_LABELS = {
    GAME_SLOTS:      'Slot Machine',
    GAME_BLACKJACK:  'Blackjack',
    GAME_COINFLIP:   'Coinflip',
    GAME_HIGHERLOWER: 'Higher/Lower',
    GAME_CRAPS:      'Wuerfelspiel',
}
GAME_DESCRIPTIONS = {
    GAME_SLOTS:      'Walzen drehen, Symbole sammeln',
    GAME_BLACKJACK:  'Naeher an 21 als der Dealer',
    GAME_COINFLIP:   'Kopf oder Zahl - Streak-Bonus!',
    GAME_HIGHERLOWER: 'Hoeher oder niedriger raten',
    GAME_CRAPS:      'Zwei Wuerfel, viele Wetten',
}


CARD_REMOVAL_THRESHOLD = 5     # Anzahl "Karte weg"-Reads bis Logout ausgeloest wird
RFID_POLL_INTERVAL = 0.2       # Sekunden zwischen RFID-Abfragen
AUTOSPIN_DELAY = 0.5           # Pause zwischen Autospins (Sekunden)


# ============================================================
# Session-Statistik
# ============================================================
class SessionStats:
    def __init__(self, starting_balance):
        self.start_time = time.monotonic()
        self.starting_balance = starting_balance
        self.ending_balance = starting_balance
        self.num_spins = 0
        self.num_wins = 0
        self.num_losses = 0
        self.num_jackpots = 0
        self.num_resets = 0
        self.total_wagered = 0
        self.total_won = 0
        self.biggest_win = 0

    def record_spin(self, bet, result):
        self.num_spins += 1
        self.total_wagered += bet
        # Neues 5x3 Format nutzt 'total_payout' statt 'payout'
        payout = result.get('total_payout', result.get('payout', 0))
        if payout > 0:
            self.total_won += payout
            if payout > self.biggest_win:
                self.biggest_win = payout
        if result.get('is_jackpot'):
            self.num_jackpots += 1
        if result.get('is_win'):
            self.num_wins += 1
        else:
            self.num_losses += 1

    def record_reset(self):
        self.num_resets += 1

    def as_dict(self, current_balance):
        self.ending_balance = current_balance
        return {
            'duration_sec':     time.monotonic() - self.start_time,
            'starting_balance': self.starting_balance,
            'ending_balance':   current_balance,
            'num_spins':        self.num_spins,
            'num_wins':         self.num_wins,
            'num_losses':       self.num_losses,
            'num_jackpots':     self.num_jackpots,
            'num_resets':       self.num_resets,
            'total_wagered':    self.total_wagered,
            'total_won':        self.total_won,
            'biggest_win':      self.biggest_win,
        }


# ============================================================
# Game-State
# ============================================================
class GameState:
    def __init__(self, starting_balance):
        self.balance = starting_balance
        self.bet_idx = config.BET_LEVELS.index(config.DEFAULT_BET) \
            if config.DEFAULT_BET in config.BET_LEVELS else 0
        self.last_win = 0
        self.autospin = False
        # 5x3 Grid: [walze][reihe] - Startgrid
        self.last_grid = [
            ['BELL', 'CHERRY', 'STAR'],
            ['STAR', 'SEVEN', 'BELL'],
            ['SEVEN', 'STAR', 'CHERRY'],
            ['CHERRY', 'BELL', 'SEVEN'],
            ['BELL', 'CHERRY', 'STAR'],
        ]
        self.winning_positions = set()  # Set von (reel, row) Tupeln
        self.line_wins = []             # Liste der Linien-Gewinne
        self.message = None
        self.game_over = False
        
        # Bonus-Features
        self.streak_level = 0           # Aktueller Streak-Multiplikator (0-4)
        self.free_spins = 0             # Verbleibende Freispiele
        self.super_multi_active = False # Super-Multiplikator-Runde aktiv?
        self.super_multi_spins = 0      # Verbleibende Spins in Super-Runde
        self.spins_since_super = 0      # Spins seit letzter Super-Runde
        self.total_spins = 0            # Gesamtzahl Spins in Session

    @property
    def bet(self):
        return config.BET_LEVELS[self.bet_idx]
    
    @property
    def streak_multiplier(self):
        """Gibt den aktuellen Streak-Multiplikator zurueck."""
        levels = config.MULTIPLIER_LEVELS
        return levels[min(self.streak_level, len(levels) - 1)]

    def change_bet(self, direction):
        new_idx = self.bet_idx + direction
        self.bet_idx = max(0, min(new_idx, len(config.BET_LEVELS) - 1))

    def clamp_bet_to_balance(self):
        """Setzt den Einsatz auf den hoechsten moeglichen Wert der <= Balance ist."""
        for i in range(len(config.BET_LEVELS) - 1, -1, -1):
            if config.BET_LEVELS[i] <= self.balance:
                self.bet_idx = i
                return
        self.bet_idx = 0


# ============================================================
# Ein kompletter Spin
# ============================================================
def play_spin(engine, sound, matrix, state, stats, btns):
    """Fuehrt einen Spin aus fuer 5x3 Grid, aktualisiert state + stats."""
    # Freispin? Dann kein Einsatz abziehen
    is_free_spin = state.free_spins > 0
    if is_free_spin:
        state.free_spins -= 1
    else:
        state.balance -= state.bet
    
    state.winning_positions = None
    state.line_wins = None
    state.message = None
    state.total_spins += 1
    state.spins_since_super += 1

    # 5x3 Grid spinnen
    grid = engine.spin()
    state.last_grid = grid

    sound.play_spin()
    matrix.animate_spin(duration=1.6)

    # Abort-Check fuer Autospin
    def abort_check():
        events = btns.poll()
        if not events:
            return False
        state.autospin = False
        return True

    cmd.animate_spin(engine, grid, state.bet, state.balance,
                     state.last_win, state.autospin,
                     free_spins=state.free_spins,
                     duration=1.6, fps=12,
                     abort_check=abort_check)
    sound.stop('spin')

    # Evaluate 5x3 Grid mit Paylines
    result = engine.evaluate(
        grid, state.bet,
        streak_level=state.streak_level,
        super_multi_active=state.super_multi_active,
        active_lines=config.NUM_PAYLINES
    )
    
    state.last_win = result['total_payout']
    state.balance += result['total_payout']
    state.winning_positions = result.get('winning_positions', set())
    state.line_wins = result.get('line_wins', [])
    
    # Freispiele gewonnen?
    if result.get('free_spins_won', 0) > 0:
        state.free_spins += result['free_spins_won']
    
    # Streak-Multiplikator aktualisieren
    if result.get('is_win'):
        state.streak_level = min(state.streak_level + 1, 
                                  len(config.MULTIPLIER_LEVELS) - 1)
    else:
        state.streak_level = 0
    
    # Super-Multiplikator-Runde verwalten
    if state.super_multi_active:
        state.super_multi_spins -= 1
        if state.super_multi_spins <= 0:
            state.super_multi_active = False
    else:
        if engine.should_trigger_super_multi(state.spins_since_super):
            state.super_multi_active = True
            state.super_multi_spins = config.SUPER_MULTI_DURATION
            state.spins_since_super = 0
    
    # Nachricht bauen
    state.message = build_bonus_message(result, state, is_free_spin)

    stats.record_spin(state.bet, result)

    cmd.draw_state(
        grid=grid,
        balance=state.balance,
        bet=state.bet,
        last_win=state.last_win,
        autospin=state.autospin,
        winning_positions=state.winning_positions,
        message=state.message,
        free_spins=state.free_spins,
        line_wins=state.line_wins,
    )

    if result.get('is_jackpot'):
        sound.play_jackpot()
        matrix.show_jackpot(duration=3.0)
    elif result.get('is_bonus'):
        sound.play_win()
        matrix.show_win(duration=2.5)
    elif result.get('is_win'):
        sound.play_win()
        matrix.show_win(duration=2.0)
    else:
        sound.play_lose()
        matrix.show_lose(duration=1.2)


def build_bonus_message(result, state, is_free_spin):
    """Baut die Ergebnis-Nachricht mit Bonus-Infos und Farben."""
    from modules.cmd_display import C
    
    parts = []
    
    # Basis-Ergebnis mit Farben
    if result.get('is_jackpot'):
        parts.append(C.YELLOW + C.BOLD + "*** JACKPOT! +{} EUR ***".format(
            int(result['total_payout'])) + C.RESET)
    elif result.get('is_bonus'):
        parts.append(C.GREEN + C.BOLD + "+{} FREISPIELE!".format(
            result['free_spins_won']) + C.RESET)
    elif result.get('is_win'):
        num_lines = len(result.get('line_wins', []))
        parts.append(C.GREEN + C.BOLD + ">> {} Linie(n)! +{} EUR <<".format(
            num_lines, int(result['total_payout'])) + C.RESET)
    else:
        parts.append(C.RED + "-- Kein Gewinn --" + C.RESET)
    
    # Multiplikator-Info
    if result.get('is_win') and not result.get('is_bonus'):
        total_mult = result.get('total_multiplier', 1.0)
        if total_mult > 1.0:
            streak = result.get('streak_multiplier', 1.0)
            super_m = result.get('super_multiplier', 1.0)
            mult_info = []
            if streak > 1.0:
                mult_info.append(C.GREEN + "Streak x{}".format(streak) + C.RESET)
            if super_m > 1.0:
                mult_info.append(C.MAGENTA + C.BOLD + "SUPER x{}".format(super_m) + C.RESET)
            if mult_info:
                parts.append("({})".format(" + ".join(mult_info)))
    
    # Status-Info
    status = []
    if is_free_spin:
        status.append(C.CYAN + C.BOLD + "FREISPIN" + C.RESET)
    if state.free_spins > 0:
        status.append(C.CYAN + "{} Freispiele uebrig".format(
            state.free_spins) + C.RESET)
    if state.super_multi_active:
        status.append(C.MAGENTA + C.BOLD + "SUPER-RUNDE! ({} Spins)".format(
            state.super_multi_spins) + C.RESET)
    elif state.streak_level > 0:
        status.append(C.GREEN + "Streak Lv.{} (x{})".format(
            state.streak_level, state.streak_multiplier) + C.RESET)
    
    if status:
        parts.append(" | ".join(status))
    
    return " ".join(parts)


# ============================================================
# Button-Events verarbeiten
# ============================================================
def handle_event(event, engine, sound, matrix, state, stats, btns):
    """
    Verarbeitet EIN Button-Event. Gibt True zurueck wenn neu gezeichnet werden muss.
    """
    if event == EVENT_BET_UP:
        state.change_bet(+1)
        sound.play_coin()
        matrix.show_bet_change(state.bet)
        return True

    if event == EVENT_BET_DOWN:
        state.change_bet(-1)
        sound.play_coin()
        matrix.show_bet_change(state.bet)
        return True

    if event == EVENT_AUTOSPIN:
        if state.autospin:
            state.autospin = False
            matrix.show_idle()
        else:
            if state.balance < state.bet:
                state.clamp_bet_to_balance()
            state.autospin = True
        return True

    if event == EVENT_SPIN:
        if state.autospin:
            state.autospin = False
            matrix.show_idle()
            return True
        if state.balance < state.bet:
            state.clamp_bet_to_balance()
        play_spin(engine, sound, matrix, state, stats, btns)
        return False

    return False


# ============================================================
# Spielwahl-Menue
# ============================================================
def show_game_menu():
    """Zeichnet das Spielwahl-Menue."""
    from modules.cmd_display import (
        C, FRAME_WIDTH, clear_screen, print_top_frame, print_bottom_frame,
        print_line, print_separator, pad_center,
    )
    clear_screen()
    print_top_frame()
    print_line(pad_center(C.YELLOW + C.BOLD + "*** JOY-PI CASINO ***" + C.RESET, FRAME_WIDTH - 2))
    print_top_frame()
    print_line("")
    print_line(pad_center(C.WHITE + "Welches Spiel moechtest du spielen?" + C.RESET, FRAME_WIDTH - 2))
    print_line("")
    print_separator()
    print_line("")
    print_line("  " + C.CYAN + C.BOLD + "> Slot Machine" + C.RESET)
    print_line("    " + C.DIM + "Walzen drehen, Symbole sammeln" + C.RESET)
    print_line("")
    print_line("    Blackjack")
    print_line("    " + C.DIM + "Naeher an 21 als der Dealer" + C.RESET)
    print_line("")
    print_bottom_frame()
    print(C.DIM + "  [OBEN/UNTEN]=navigieren  [LINKS]=bestaetigen" + C.RESET)


def show_game_menu_selection(selected_idx):
    """Zeichnet das Menue mit dem aktuell ausgewaehlten Spiel."""
    from modules.cmd_display import (
        C, FRAME_WIDTH, clear_screen, print_top_frame, print_bottom_frame,
        print_line, print_separator, pad_center,
    )
    clear_screen()
    print_top_frame()
    print_line(pad_center(C.YELLOW + C.BOLD + "*** JOY-PI CASINO ***" + C.RESET, FRAME_WIDTH - 2))
    print_top_frame()
    print_line("")
    print_line(pad_center(C.WHITE + "Welches Spiel moechtest du spielen?" + C.RESET, FRAME_WIDTH - 2))
    print_line("")
    print_separator()
    for i, game in enumerate(GAMES):
        label = GAME_LABELS[game]
        desc = GAME_DESCRIPTIONS.get(game, "")
        if i == selected_idx:
            print_line("  " + C.CYAN + C.BOLD + "> " + label + C.RESET)
        else:
            print_line("    " + label)
        print_line("    " + C.DIM + desc + C.RESET)
    print_separator()
    print_bottom_frame()
    print(C.DIM + "  [OBEN/UNTEN]=navigieren  [LINKS]=bestaetigen" + C.RESET)


def select_game(btns, matrix):
    """
    Spielwahl-Menue. Gibt den gewaehlten Spiel-Identifier zurueck.
    OBEN/UNTEN (BET_UP/DOWN) = navigieren, LINKS (SPIN) = bestaetigen
    """
    selected = 0
    show_game_menu_selection(selected)
    matrix.show_idle()

    while True:
        events = btns.poll()
        for ev in events:
            if ev == EVENT_BET_UP:
                # OBEN - vorheriger Eintrag
                selected = (selected - 1) % len(GAMES)
                show_game_menu_selection(selected)
            elif ev == EVENT_BET_DOWN:
                # UNTEN - naechster Eintrag
                selected = (selected + 1) % len(GAMES)
                show_game_menu_selection(selected)
            elif ev == EVENT_SPIN:
                # LINKS - bestaetigen
                return GAMES[selected]
        time.sleep(0.05)


# ============================================================
# Game Over Helper (fuer alle Spiele)
# ============================================================
def check_game_over(balance, sound, matrix, btns):
    """
    Prueft ob Spieler unter 1 EUR ist. Wenn ja: Game Over Anzeige,
    dann warten auf SPIN fuer Neustart mit START_BALANCE.
    Returns: neue Balance (START_BALANCE oder unveraendert)
    """
    if balance >= 1.0:
        return balance  # Noch genug Geld (mindestens 1 EUR)
    
    # Game Over!
    cmd.show_game_over()
    sound.play_gameover()
    matrix.show_game_over()
    
    print("[GAME OVER] Druecke LINKS fuer Neustart mit {} EUR".format(config.START_BALANCE))
    
    # Warten auf SPIN Button
    while True:
        events = btns.poll()
        for ev in events:
            if ev == EVENT_SPIN:
                # Neustart
                return config.START_BALANCE
        time.sleep(0.05)


# ============================================================
# Blackjack Session
# ============================================================
def _bj_logout(uid, db, sound, matrix, balance, start_balance):
    """Blackjack Logout: Stats anzeigen, Sound spielen, Matrix."""
    db.update_balance(uid, balance)
    sound.stop_all()
    sound.play_logout()
    matrix.show_logout()
    gewinn = round(balance - start_balance, 2)
    from modules.cmd_display import C, clear_screen, print_top_frame, print_bottom_frame, print_line, print_separator, pad_center, FRAME_WIDTH
    clear_screen()
    print_top_frame()
    print_line(pad_center(C.YELLOW + C.BOLD + "*** SESSION BEENDET ***" + C.RESET, FRAME_WIDTH - 2))
    print_top_frame()
    print_line("")
    print_line("  Startguthaben:  {} EUR".format(int(start_balance)))
    print_line("  Endguthaben:    {} EUR".format(int(balance)))
    if gewinn >= 0:
        print_line("  Ergebnis:       " + C.GREEN + C.BOLD + "+{} EUR".format(int(gewinn)) + C.RESET)
    else:
        print_line("  Ergebnis:       " + C.RED + C.BOLD + "{} EUR".format(int(gewinn)) + C.RESET)
    print_line("")
    print_separator()
    print_line("")
    print_line(pad_center(C.CYAN + "Chip entfernt - Tschuess!" + C.RESET, FRAME_WIDTH - 2))
    print_line("")
    print_bottom_frame()
    time.sleep(5.0)


def run_blackjack_session(uid, db, sound, matrix, btns, rfid, balance):
    """Komplette Blackjack-Session fuer einen eingeloggten Spieler."""
    bj_display.show_welcome_blackjack()
    time.sleep(3.0)

    bj_engine = BlackjackEngine()
    start_balance = balance  # fuer Stats am Ende
    bet_idx = config.BET_LEVELS.index(config.DEFAULT_BET) \
        if config.DEFAULT_BET in config.BET_LEVELS else 0

    last_result_str = ""
    card_missing_count = 0
    last_rfid_poll = 0.0
    RFID_POLL_INTERVAL = 0.2
    CARD_REMOVAL_THRESHOLD = 5
    result_processed = False  # verhindert doppelten Payout/Sound

    # Erste Runde starten
    bet = config.BET_LEVELS[bet_idx]
    if balance >= bet:
        balance -= bet
        bj_engine.new_round(bet)
    bj_display.draw_table(bj_engine, balance, last_result_str)

    while True:
        # ------- Buttons pollen -------
        events = btns.poll()
        redraw = False

        for ev in events:
            if ev == EVENT_AUTOSPIN:
                # RECHTS = Logout
                _bj_logout(uid, db, sound, matrix, balance, start_balance)
                return balance

            state = bj_engine.state

            if state == STATE_RESULT:
                # Nach Runde: Neue Runde starten oder Einsatz aendern
                if ev == EVENT_SPIN:
                    bet = config.BET_LEVELS[bet_idx]
                    if balance < bet:
                        last_result_str = from_cmd_C().RED + "Nicht genug Guthaben!" + from_cmd_C().RESET
                        redraw = True
                        continue
                    balance -= bet
                    bj_engine.new_round(bet)
                    last_result_str = ""
                    result_processed = False  # naechste Runde wieder bereit
                    redraw = True
                elif ev == EVENT_BET_UP:
                    bet_idx = min(bet_idx + 1, len(config.BET_LEVELS) - 1)
                    sound.play_coin()
                    redraw = True
                elif ev == EVENT_BET_DOWN:
                    bet_idx = max(bet_idx - 1, 0)
                    sound.play_coin()
                    redraw = True

            elif state == STATE_PLAYER_TURN:
                if ev == EVENT_SPIN:
                    bj_engine.hit()
                    redraw = True
                elif ev == EVENT_BET_UP:
                    # Stand - Halten
                    bj_engine.stand()
                    redraw = True
                elif ev == EVENT_BET_DOWN:
                    # Double Down
                    if bj_engine.can_double and balance >= bj_engine.current_bet:
                        extra = bj_engine.current_bet
                        balance -= extra
                        bj_engine.double_down(balance + extra)
                        redraw = True

            # Ergebnis verarbeiten - NUR EINMAL pro Runde dank result_processed Flag
            if bj_engine.state == STATE_RESULT and bj_engine.result_code and not result_processed:
                result_processed = True
                payout = bj_engine.payout
                balance = round(balance + payout, 2)
                db.update_balance(uid, balance)

                from modules.blackjack_engine import (
                    RESULT_WIN, RESULT_BLACKJACK, RESULT_BUST_DEALER,
                    RESULT_LOSE, RESULT_BUST_PLAYER, RESULT_PUSH,
                )
                code = bj_engine.result_code
                if code in (RESULT_WIN, RESULT_BUST_DEALER):
                    sound.play_win()
                    matrix.show_win(duration=1.5)
                elif code == RESULT_BLACKJACK:
                    sound.play_jackpot()
                    matrix.show_jackpot(duration=2.0)
                elif code == RESULT_PUSH:
                    pass
                else:
                    sound.play_lose()
                    matrix.show_lose(duration=1.2)

                from modules.blackjack_display import _build_result_line
                last_result_str = _build_result_line(bj_engine)
                redraw = True

        if redraw:
            # Bei Result-State zeige den naechsten Einsatz (live beim Aendern)
            if bj_engine.state == STATE_RESULT:
                next_bet = config.BET_LEVELS[bet_idx]
                bj_display.draw_table(bj_engine, balance, last_result_str, next_bet=next_bet)
            else:
                bj_display.draw_table(bj_engine, balance, last_result_str)

        # ------- Game Over -------
        min_bet = min(config.BET_LEVELS)
        if balance < min_bet and bj_engine.state == STATE_RESULT:
            bj_display.show_game_over_blackjack()
            sound.play_gameover()
            matrix.show_game_over()
            # Warten auf SPIN (Reset) oder Karte wegnehmen
            while True:
                evs = btns.poll()
                for ev in evs:
                    if ev == EVENT_SPIN:
                        balance = config.START_BALANCE
                        db.update_balance(uid, balance)
                        bet_idx = 0
                        last_result_str = ""
                        bet = config.BET_LEVELS[bet_idx]
                        balance -= bet
                        bj_engine.new_round(bet)
                        matrix.show_idle()
                        bj_display.draw_table(bj_engine, balance)
                        break
                    elif ev == EVENT_AUTOSPIN:
                        _bj_logout(uid, db, sound, matrix, balance, start_balance)
                        return balance
                else:
                    # Karte-weg Check
                    now = time.monotonic()
                    if (now - last_rfid_poll) >= RFID_POLL_INTERVAL:
                        last_rfid_poll = now
                        if rfid.read_uid() is None:
                            card_missing_count += 1
                            if card_missing_count >= CARD_REMOVAL_THRESHOLD:
                                _bj_logout(uid, db, sound, matrix, balance, start_balance)
                                return balance
                        else:
                            card_missing_count = 0
                    time.sleep(0.05)
                    continue
                break

        # ------- Karte noch da? -------
        now = time.monotonic()
        if (now - last_rfid_poll) >= RFID_POLL_INTERVAL:
            last_rfid_poll = now
            if rfid.read_uid() is None:
                card_missing_count += 1
            else:
                card_missing_count = 0

        if card_missing_count >= CARD_REMOVAL_THRESHOLD:
            _bj_logout(uid, db, sound, matrix, balance, start_balance)
            return balance

        time.sleep(0.03)


def from_cmd_C():
    """Helper um C-Klasse zu importieren ohne Zirkularimport."""
    from modules.cmd_display import C
    return C


# ============================================================
# Coinflip Session
# ============================================================
def run_coinflip_session(uid, db, sound, matrix, btns, rfid, balance):
    """Coinflip-Session."""
    cf_display.show_welcome_coinflip()
    time.sleep(3.0)

    engine = CoinflipEngine()
    start_balance = balance
    bet_idx = config.BET_LEVELS.index(config.DEFAULT_BET) \
        if config.DEFAULT_BET in config.BET_LEVELS else 0

    card_missing_count = 0
    last_rfid_poll = 0.0

    cf_display.draw_table(engine, balance, config.BET_LEVELS[bet_idx])

    while True:
        events = btns.poll()
        for ev in events:
            if engine.state == CF_STATE_BETTING:
                bet = config.BET_LEVELS[bet_idx]
                if ev == EVENT_SPIN:
                    # LINKS = Kopf
                    if balance >= bet:
                        balance -= bet
                        engine.place_bet(bet, SIDE_HEADS)
                        engine.flip()
                        if engine.result_code == 'win':
                            balance = round(balance + engine.payout, 2)
                            sound.play_win()
                            matrix.show_win(duration=1.0)
                        else:
                            sound.play_lose()
                            matrix.show_lose(duration=1.0)
                        db.update_balance(uid, balance)
                        # Game Over Check
                        balance = check_game_over(balance, sound, matrix, btns)
                        db.update_balance(uid, balance)
                elif ev == EVENT_AUTOSPIN:
                    # RECHTS = Zahl
                    if balance >= bet:
                        balance -= bet
                        engine.place_bet(bet, SIDE_TAILS)
                        engine.flip()
                        if engine.result_code == 'win':
                            balance = round(balance + engine.payout, 2)
                            sound.play_win()
                            matrix.show_win(duration=1.0)
                        else:
                            sound.play_lose()
                            matrix.show_lose(duration=1.0)
                        db.update_balance(uid, balance)
                        # Game Over Check
                        balance = check_game_over(balance, sound, matrix, btns)
                        db.update_balance(uid, balance)
                elif ev == EVENT_BET_UP:
                    bet_idx = min(bet_idx + 1, len(config.BET_LEVELS) - 1)
                    sound.play_coin()
                elif ev == EVENT_BET_DOWN:
                    bet_idx = max(bet_idx - 1, 0)
                    sound.play_coin()
            else:
                # Result state - naechste Runde
                if ev == EVENT_SPIN or ev == EVENT_AUTOSPIN:
                    engine.new_round()
                elif ev == EVENT_BET_UP:
                    bet_idx = min(bet_idx + 1, len(config.BET_LEVELS) - 1)
                    sound.play_coin()
                elif ev == EVENT_BET_DOWN:
                    bet_idx = max(bet_idx - 1, 0)
                    sound.play_coin()

            cf_display.draw_table(engine, balance, config.BET_LEVELS[bet_idx])

        # Karte-Check
        now = time.monotonic()
        if (now - last_rfid_poll) >= RFID_POLL_INTERVAL:
            last_rfid_poll = now
            if rfid.read_uid() is None:
                card_missing_count += 1
            else:
                card_missing_count = 0
        if card_missing_count >= CARD_REMOVAL_THRESHOLD:
            _bj_logout(uid, db, sound, matrix, balance, start_balance)
            return

        time.sleep(0.03)


# ============================================================
# Higher/Lower Session
# ============================================================
def run_higherlower_session(uid, db, sound, matrix, btns, rfid, balance):
    """Higher/Lower Session."""
    hl_display.show_welcome_higherlower()
    time.sleep(3.0)

    engine = HigherLowerEngine()
    start_balance = balance
    bet_idx = config.BET_LEVELS.index(config.DEFAULT_BET) \
        if config.DEFAULT_BET in config.BET_LEVELS else 0
    bet = config.BET_LEVELS[bet_idx]

    card_missing_count = 0
    last_rfid_poll = 0.0

    # Erste Runde starten
    if balance >= bet:
        balance -= bet
        engine.start_round(bet)
    hl_display.draw_table(engine, balance, bet)

    while True:
        events = btns.poll()
        for ev in events:
            if engine.state == STATE_GUESS:
                if ev == EVENT_BET_UP:
                    engine.guess(CHOICE_HIGHER)
                    if engine.result_code == 'win':
                        sound.play_win()
                    else:
                        sound.play_lose()
                        matrix.show_lose(duration=1.0)
                        db.update_balance(uid, balance)
                        balance = check_game_over(balance, sound, matrix, btns)
                        db.update_balance(uid, balance)
                elif ev == EVENT_BET_DOWN:
                    engine.guess(CHOICE_LOWER)
                    if engine.result_code == 'win':
                        sound.play_win()
                    else:
                        sound.play_lose()
                        matrix.show_lose(duration=1.0)
                        db.update_balance(uid, balance)
                        balance = check_game_over(balance, sound, matrix, btns)
                        db.update_balance(uid, balance)

            elif engine.state == STATE_CONTINUE:
                if ev == EVENT_SPIN:
                    # Weiterspielen
                    engine.continue_playing()
                elif ev == EVENT_AUTOSPIN:
                    # Rechts = Auszahlen
                    engine.cash_out()
                    balance = round(balance + engine.payout, 2)
                    sound.play_win()
                    db.update_balance(uid, balance)

            elif engine.state == HL_STATE_RESULT:
                if ev == EVENT_SPIN:
                    # Neue Runde
                    bet = config.BET_LEVELS[bet_idx]
                    if balance >= bet:
                        balance -= bet
                        engine.start_round(bet)
                elif ev == EVENT_BET_UP:
                    bet_idx = min(bet_idx + 1, len(config.BET_LEVELS) - 1)
                    sound.play_coin()
                elif ev == EVENT_BET_DOWN:
                    bet_idx = max(bet_idx - 1, 0)
                    sound.play_coin()
                db.update_balance(uid, balance)

            hl_display.draw_table(engine, balance, config.BET_LEVELS[bet_idx])

        # Karte-Check
        now = time.monotonic()
        if (now - last_rfid_poll) >= RFID_POLL_INTERVAL:
            last_rfid_poll = now
            if rfid.read_uid() is None:
                card_missing_count += 1
            else:
                card_missing_count = 0
        if card_missing_count >= CARD_REMOVAL_THRESHOLD:
            if engine.state == STATE_CONTINUE:
                engine.cash_out()
                balance = round(balance + engine.payout, 2)
                db.update_balance(uid, balance)
            _bj_logout(uid, db, sound, matrix, balance, start_balance)
            return

        time.sleep(0.03)


# ============================================================
# Craps/Wuerfel Session
# ============================================================
def run_craps_session(uid, db, sound, matrix, btns, rfid, balance):
    """Wuerfelspiel Session."""
    craps_display.show_welcome_craps()
    time.sleep(3.0)

    engine = CrapsEngine()
    start_balance = balance
    bet_idx = config.BET_LEVELS.index(config.DEFAULT_BET) \
        if config.DEFAULT_BET in config.BET_LEVELS else 0

    card_missing_count = 0
    last_rfid_poll = 0.0

    craps_display.draw_table(engine, balance, config.BET_LEVELS[bet_idx])

    while True:
        events = btns.poll()
        for ev in events:
            if ev == EVENT_AUTOSPIN:
                _bj_logout(uid, db, sound, matrix, balance, start_balance)
                return

            if engine.state == CRAPS_STATE_BETTING:
                if ev == EVENT_BET_UP:
                    engine.prev_bet_type()
                elif ev == EVENT_BET_DOWN:
                    engine.next_bet_type()
                elif ev == EVENT_SPIN:
                    # Wuerfeln
                    bet = config.BET_LEVELS[bet_idx]
                    if balance >= bet:
                        balance -= bet
                        engine.place_bet(bet)
                        engine.roll()
                        if engine.result_code == 'win':
                            balance = round(balance + engine.payout, 2)
                            sound.play_win()
                            matrix.show_win(duration=1.0)
                        else:
                            sound.play_lose()
                            matrix.show_lose(duration=1.0)
                        db.update_balance(uid, balance)
                        # Game Over Check
                        balance = check_game_over(balance, sound, matrix, btns)
                        db.update_balance(uid, balance)

            elif engine.state == CRAPS_STATE_RESULT:
                if ev == EVENT_SPIN:
                    engine.new_round()
                elif ev == EVENT_BET_UP:
                    bet_idx = min(bet_idx + 1, len(config.BET_LEVELS) - 1)
                    sound.play_coin()
                elif ev == EVENT_BET_DOWN:
                    bet_idx = max(bet_idx - 1, 0)
                    sound.play_coin()

            craps_display.draw_table(engine, balance, config.BET_LEVELS[bet_idx])

        # Karte-Check
        now = time.monotonic()
        if (now - last_rfid_poll) >= RFID_POLL_INTERVAL:
            last_rfid_poll = now
            if rfid.read_uid() is None:
                card_missing_count += 1
            else:
                card_missing_count = 0
        if card_missing_count >= CARD_REMOVAL_THRESHOLD:
            _bj_logout(uid, db, sound, matrix, balance, start_balance)
            return

        time.sleep(0.03)


# ============================================================
# Welcome-Screen
# ============================================================
def wait_for_card(rfid, btns, matrix):
    """Zeigt Welcome-Screen und blockiert bis eine Karte aufgelegt wird."""
    cmd.show_welcome()
    matrix.show_welcome()
    while True:
        uid = rfid.read_uid()
        if uid is not None:
            return uid
        btns.poll()  # Events wegdrainen
        time.sleep(0.15)


# ============================================================
# Haupt-Session fuer EINE Karte
# ============================================================
def run_session(uid, db, engine, sound, matrix, btns, rfid):
    # Wallet laden oder erstellen
    if db.wallet_exists(uid):
        balance = db.get_balance(uid)
        is_new = False
        print("[MAIN] Karte {} -> Guthaben: {} EUR".format(uid, balance))
    else:
        db.create_wallet(uid, config.START_BALANCE)
        balance = config.START_BALANCE
        is_new = True
        print("[MAIN] Neue Karte {} -> Startguthaben: {} EUR".format(
            uid, config.START_BALANCE))

    sound.play_card(is_new=is_new)
    matrix.show_card_accepted()

    btns.poll()  # Events aus Welcome-Phase droppen
    time.sleep(1.0)  # Check-Mark Animation durchlaufen lassen

    # ---- Spielwahl-Menue ----
    chosen_game = select_game(btns, matrix)
    print("[MAIN] Spiel gewaehlt: {}".format(chosen_game))

    # ---- Blackjack ----
    if chosen_game == GAME_BLACKJACK:
        run_blackjack_session(uid, db, sound, matrix, btns, rfid, balance)
        sound.stop_all()
        sound.play_logout()
        matrix.show_logout()
        print("[MAIN] Blackjack-Session beendet.")
        time.sleep(3.0)
        return

    # ---- Coinflip ----
    if chosen_game == GAME_COINFLIP:
        run_coinflip_session(uid, db, sound, matrix, btns, rfid, balance)
        sound.stop_all()
        sound.play_logout()
        matrix.show_logout()
        print("[MAIN] Coinflip-Session beendet.")
        time.sleep(3.0)
        return

    # ---- Higher/Lower ----
    if chosen_game == GAME_HIGHERLOWER:
        run_higherlower_session(uid, db, sound, matrix, btns, rfid, balance)
        sound.stop_all()
        sound.play_logout()
        matrix.show_logout()
        print("[MAIN] Higher/Lower-Session beendet.")
        time.sleep(3.0)
        return

    # ---- Wuerfelspiel ----
    if chosen_game == GAME_CRAPS:
        run_craps_session(uid, db, sound, matrix, btns, rfid, balance)
        sound.stop_all()
        sound.play_logout()
        matrix.show_logout()
        print("[MAIN] Wuerfelspiel-Session beendet.")
        time.sleep(3.0)
        return

    # ---- Slots (bisheriger Code) ----
    state = GameState(balance)
    stats = SessionStats(balance)
    matrix.show_idle()

    card_missing_count = 0
    last_autospin_time = 0
    last_rfid_poll = 0.0
    needs_redraw = True

    while True:
        # ------- 1. Buttons pollen + verarbeiten -------
        events = btns.poll()
        for ev in events:
            if handle_event(ev, engine, sound, matrix, state, stats, btns):
                needs_redraw = True
            db.update_balance(uid, state.balance)

        # ------- 2. Game Over check -------
        min_bet = min(config.BET_LEVELS)
        if state.balance < min_bet and not state.game_over:
            state.game_over = True
            state.autospin = False
            cmd.draw_state(state.last_grid, state.balance, state.bet,
                           state.last_win, autospin=False)
            cmd.show_game_over()
            sound.play_gameover()
            matrix.show_game_over()
            print("Druecke SPIN um auf {} EUR zurueckzusetzen, oder".format(
                config.START_BALANCE))
            print("nimm die Karte weg um auszuloggen.")

        # ------- 3. Game-Over-Modus: SPIN = Reset -------
        if state.game_over:
            for ev in events:
                if ev == EVENT_SPIN:
                    state.balance = config.START_BALANCE
                    state.last_win = 0
                    state.game_over = False
                    # Bonus-Stats zuruecksetzen
                    state.streak_level = 0
                    state.free_spins = 0
                    state.super_multi_active = False
                    state.super_multi_spins = 0
                    stats.record_reset()
                    db.update_balance(uid, state.balance)
                    matrix.show_idle()
                    needs_redraw = True
                    break

        # ------- 4. Autospin Tick (oder Freispin) -------
        # Freispiele werden automatisch abgespielt
        can_spin = (state.autospin or state.free_spins > 0) and not state.game_over
        if can_spin:
            now = time.monotonic()
            if (now - last_autospin_time) >= AUTOSPIN_DELAY:
                # Pruefen ob Spin moeglich
                if state.free_spins > 0:
                    # Freispin: immer moeglich
                    play_spin(engine, sound, matrix, state, stats, btns)
                    db.update_balance(uid, state.balance)
                    last_autospin_time = time.monotonic()
                elif state.balance >= state.bet:
                    # Normaler Autospin
                    play_spin(engine, sound, matrix, state, stats, btns)
                    db.update_balance(uid, state.balance)
                    last_autospin_time = time.monotonic()
                else:
                    # Kein Geld mehr
                    state.autospin = False
                    needs_redraw = True

        # ------- 5. Karte noch da? -------
        now = time.monotonic()
        if (now - last_rfid_poll) >= RFID_POLL_INTERVAL:
            last_rfid_poll = now
            uid_now = rfid.read_uid()
            if uid_now is None:
                card_missing_count += 1
            else:
                card_missing_count = 0

        if card_missing_count >= CARD_REMOVAL_THRESHOLD:
            # Karte entfernt -> Session-Ende (Logout)
            db.update_balance(uid, state.balance)
            sound.stop_all()
            sound.play_logout()
            matrix.show_logout()
            print("[MAIN] Karte entfernt. Guthaben gespeichert: {} EUR".format(
                state.balance))
            cmd.show_session_stats(stats.as_dict(state.balance))
            time.sleep(5.0)
            return

        # ------- 6. Redraw falls noetig -------
        if needs_redraw and not state.game_over:
            cmd.draw_state(
                grid=state.last_grid,
                balance=state.balance,
                bet=state.bet,
                last_win=state.last_win,
                autospin=state.autospin,
                winning_positions=state.winning_positions,
                message=state.message,
                free_spins=state.free_spins,
                line_wins=state.line_wins,
            )
            needs_redraw = False

        time.sleep(0.03)


# ============================================================
# Hauptprogramm
# ============================================================
def main():
    print("=" * 50)
    print("  JOY-PI SLOT MACHINE - START")
    print("=" * 50)

    db = WalletDB(config.DB_PATH)
    engine = SlotEngine(
        symbols_weights=config.SYMBOLS,
        payouts=config.PAYOUTS,
        num_reels=config.NUM_REELS,
        multiplier_levels=config.MULTIPLIER_LEVELS,
        free_spins_table=config.FREE_SPINS_TABLE,
        super_multi_range=(config.SUPER_MULTI_MIN_SPINS, 
                           config.SUPER_MULTI_MAX_SPINS),
        super_multi_duration=config.SUPER_MULTI_DURATION,
        super_multi_factor=config.SUPER_MULTI_FACTOR,
    )
    sound = SoundManager(sound_path=config.SOUND_PATH, volume=0.8)
    btns = ButtonManager(
        spin=config.BTN_SPIN,
        autospin=config.BTN_AUTOSPIN,
        bet_up=config.BTN_BET_UP,
        bet_down=config.BTN_BET_DOWN,
    )
    matrix = MatrixDisplay(
        spi_port=config.MATRIX_SPI_PORT,
        spi_device=config.MATRIX_SPI_DEVICE,
        rotation=config.MATRIX_ROTATION,
        brightness=config.MATRIX_BRIGHTNESS,
    )

    try:
        rfid = RFIDReader()
    except Exception as e:
        print("[MAIN] RFID-Reader nicht verfuegbar: {}".format(e))
        sound.close()
        btns.cleanup()
        matrix.cleanup()
        return

    try:
        while True:
            uid = wait_for_card(rfid, btns, matrix)
            print("[MAIN] Karte erkannt: {}".format(uid))
            run_session(uid, db, engine, sound, matrix, btns, rfid)
            time.sleep(0.5)
    except KeyboardInterrupt:
        print()
        print("[MAIN] Beendet durch STRG+C.")
    finally:
        sound.close()
        matrix.cleanup()
        btns.cleanup()
        try:
            rfid.cleanup()
        except Exception:
            pass
        print("[MAIN] Tschuess!")


if __name__ == "__main__":
    main()
