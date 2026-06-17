# modules/higherlower_engine.py - Higher/Lower Spiellogik
#
# Zufaellige Zahl 1-10, rate ob die naechste hoeher oder niedriger ist.
# Streak-System: Je laenger die Serie, desto mehr Gewinn!

import random

# Zustaende
STATE_GUESS = 'guess'       # Spieler ratet
STATE_RESULT = 'result'     # Ergebnis zeigen
STATE_CONTINUE = 'continue' # Weiterspielen oder auszahlen?

# Ergebnisse
RESULT_WIN = 'win'
RESULT_LOSE = 'lose'

# Wahl
CHOICE_HIGHER = 'higher'
CHOICE_LOWER = 'lower'


class HigherLowerEngine:
    """
    Higher/Lower Spiel mit Streak-System.
    
    Regeln:
    - Zahl zwischen 1 und 10
    - Rate ob die naechste Zahl hoeher oder niedriger ist
    - Bei gleicher Zahl: Spieler gewinnt
    - Je laenger die Streak, desto hoeher der Multiplikator
    """

    # Multiplikatoren pro Streak-Level
    MULTIPLIERS = {
        1: 1.5,
        2: 2.0,
        3: 3.0,
        4: 4.0,
        5: 6.0,
        6: 8.0,
        7: 10.0,
    }

    def __init__(self):
        self.state = STATE_GUESS
        self.current_bet = 0
        self.current_number = 0
        self.next_number = 0
        self.player_choice = None
        self.result_code = None
        self.streak = 0
        self.payout = 0

    def start_round(self, bet):
        """Startet eine neue Runde mit Einsatz."""
        self.current_bet = bet
        self.current_number = random.randint(1, 10)
        self.next_number = 0
        self.player_choice = None
        self.result_code = None
        self.streak = 0
        self.payout = 0
        self.state = STATE_GUESS

    def guess(self, choice):
        """
        Spieler ratet hoeher oder niedriger.
        choice: CHOICE_HIGHER oder CHOICE_LOWER
        """
        self.player_choice = choice
        self.next_number = random.randint(1, 10)
        
        # Auswertung
        if choice == CHOICE_HIGHER:
            won = self.next_number >= self.current_number
        else:
            won = self.next_number <= self.current_number
        
        if won:
            self.streak += 1
            self.result_code = RESULT_WIN
            # Berechne aktuellen Payout basierend auf Streak
            multiplier = self.MULTIPLIERS.get(self.streak, 10.0)
            self.payout = round(self.current_bet * multiplier, 2)
            self.state = STATE_CONTINUE
        else:
            self.result_code = RESULT_LOSE
            self.streak = 0
            self.payout = 0
            self.state = STATE_RESULT

    def continue_playing(self):
        """Spieler will weitermachen - aktuelle Zahl wird die naechste."""
        self.current_number = self.next_number
        self.next_number = 0
        self.player_choice = None
        self.result_code = None
        self.state = STATE_GUESS

    def cash_out(self):
        """Spieler nimmt den Gewinn und beendet die Runde."""
        self.state = STATE_RESULT

    def get_next_multiplier(self):
        """Gibt den naechsten Multiplikator zurueck."""
        next_streak = self.streak + 1
        return self.MULTIPLIERS.get(next_streak, 10.0)

    def get_current_multiplier(self):
        """Gibt den aktuellen Multiplikator zurueck."""
        return self.MULTIPLIERS.get(self.streak, 10.0)
