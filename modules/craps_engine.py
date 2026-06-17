# modules/craps_engine.py - Wuerfelspiel Logik
#
# Vereinfachtes Craps: Zwei Wuerfel, verschiedene Wetten moeglich

import random

# Zustaende
STATE_BETTING = 'betting'
STATE_ROLLING = 'rolling'
STATE_RESULT = 'result'

# Ergebnisse
RESULT_WIN = 'win'
RESULT_LOSE = 'lose'

# Wett-Typen mit Auszahlungen
BET_TYPE_7 = 'seven'           # Genau 7 (Quote 4:1)
BET_TYPE_DOUBLES = 'doubles'   # Pasch/Doppelte (Quote 5:1)
BET_TYPE_HIGH = 'high'         # Summe >= 8 (Quote 1:1)
BET_TYPE_LOW = 'low'           # Summe <= 6 (Quote 1:1)
BET_TYPE_EVEN = 'even'         # Gerade Summe (Quote 1:1)
BET_TYPE_ODD = 'odd'           # Ungerade Summe (Quote 1:1)

BET_PAYOUTS = {
    BET_TYPE_7: 5.0,        # 4:1 + Einsatz
    BET_TYPE_DOUBLES: 6.0,  # 5:1 + Einsatz
    BET_TYPE_HIGH: 2.0,     # 1:1 + Einsatz
    BET_TYPE_LOW: 2.0,      # 1:1 + Einsatz
    BET_TYPE_EVEN: 2.0,     # 1:1 + Einsatz
    BET_TYPE_ODD: 2.0,      # 1:1 + Einsatz
}

BET_LABELS = {
    BET_TYPE_7: 'Genau 7',
    BET_TYPE_DOUBLES: 'Pasch',
    BET_TYPE_HIGH: 'Hoch (8+)',
    BET_TYPE_LOW: 'Niedrig (6-)',
    BET_TYPE_EVEN: 'Gerade',
    BET_TYPE_ODD: 'Ungerade',
}

# Wett-Reihenfolge fuer Navigation
BET_ORDER = [BET_TYPE_HIGH, BET_TYPE_LOW, BET_TYPE_EVEN, BET_TYPE_ODD, BET_TYPE_7, BET_TYPE_DOUBLES]


class CrapsEngine:
    """
    Vereinfachtes Wuerfelspiel mit zwei Wuerfeln.
    
    Spieler waehlt eine Wette, wuerfelt, und gewinnt je nach Ergebnis.
    """

    def __init__(self):
        self.state = STATE_BETTING
        self.current_bet = 0
        self.bet_type = BET_TYPE_HIGH
        self.bet_type_idx = 0
        self.dice = (0, 0)
        self.dice_sum = 0
        self.result_code = None
        self.payout = 0

    def set_bet_type(self, bet_type):
        """Setzt den Wett-Typ."""
        self.bet_type = bet_type
        self.bet_type_idx = BET_ORDER.index(bet_type)

    def next_bet_type(self):
        """Wechselt zum naechsten Wett-Typ."""
        self.bet_type_idx = (self.bet_type_idx + 1) % len(BET_ORDER)
        self.bet_type = BET_ORDER[self.bet_type_idx]

    def prev_bet_type(self):
        """Wechselt zum vorherigen Wett-Typ."""
        self.bet_type_idx = (self.bet_type_idx - 1) % len(BET_ORDER)
        self.bet_type = BET_ORDER[self.bet_type_idx]

    def place_bet(self, amount):
        """Setzt den Einsatz."""
        self.current_bet = amount
        self.result_code = None
        self.payout = 0

    def roll(self):
        """Wuerfelt und wertet aus."""
        self.dice = (random.randint(1, 6), random.randint(1, 6))
        self.dice_sum = self.dice[0] + self.dice[1]
        
        # Gewinn pruefen
        won = False
        if self.bet_type == BET_TYPE_7:
            won = self.dice_sum == 7
        elif self.bet_type == BET_TYPE_DOUBLES:
            won = self.dice[0] == self.dice[1]
        elif self.bet_type == BET_TYPE_HIGH:
            won = self.dice_sum >= 8
        elif self.bet_type == BET_TYPE_LOW:
            won = self.dice_sum <= 6
        elif self.bet_type == BET_TYPE_EVEN:
            won = self.dice_sum % 2 == 0
        elif self.bet_type == BET_TYPE_ODD:
            won = self.dice_sum % 2 == 1
        
        if won:
            self.result_code = RESULT_WIN
            self.payout = round(self.current_bet * BET_PAYOUTS[self.bet_type], 2)
        else:
            self.result_code = RESULT_LOSE
            self.payout = 0
        
        self.state = STATE_RESULT

    def new_round(self):
        """Startet eine neue Runde."""
        self.state = STATE_BETTING
        self.dice = (0, 0)
        self.dice_sum = 0
        self.result_code = None
        self.payout = 0

    def get_bet_label(self):
        """Gibt das Label des aktuellen Wett-Typs zurueck."""
        return BET_LABELS[self.bet_type]

    def get_bet_payout(self):
        """Gibt die Quote des aktuellen Wett-Typs zurueck."""
        return BET_PAYOUTS[self.bet_type]
