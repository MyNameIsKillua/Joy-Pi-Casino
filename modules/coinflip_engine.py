# modules/coinflip_engine.py - Coinflip Spiellogik
#
# Einfaches Muenzwurf-Spiel: Kopf oder Zahl wetten

import random

# Zustände
STATE_BETTING = 'betting'
STATE_RESULT = 'result'

# Ergebnisse
RESULT_WIN = 'win'
RESULT_LOSE = 'lose'

# Seiten
SIDE_HEADS = 'heads'  # Kopf
SIDE_TAILS = 'tails'  # Zahl


class CoinflipEngine:
    """
    Einfaches Coinflip-Spiel.
    Spieler wählt Kopf oder Zahl, Muenze wird geworfen.
    Gewinn = 2x Einsatz (1:1 Quote)
    """

    def __init__(self):
        self.state = STATE_BETTING
        self.current_bet = 0
        self.player_choice = None  # 'heads' oder 'tails'
        self.coin_result = None    # 'heads' oder 'tails'
        self.result_code = None
        self.payout = 0
        self.streak = 0  # Gewinnstreak fuer Bonus

    def place_bet(self, bet, choice):
        """
        Setzt den Einsatz und die Wahl (heads/tails).
        """
        self.current_bet = bet
        self.player_choice = choice
        self.result_code = None
        self.payout = 0

    def flip(self):
        """
        Wirft die Muenze und wertet aus.
        """
        self.coin_result = random.choice([SIDE_HEADS, SIDE_TAILS])
        
        if self.coin_result == self.player_choice:
            self.result_code = RESULT_WIN
            # Streak-Bonus: ab 3er Streak gibt es extra
            self.streak += 1
            streak_bonus = 1.0
            if self.streak >= 5:
                streak_bonus = 1.5
            elif self.streak >= 3:
                streak_bonus = 1.2
            self.payout = round(self.current_bet * 2 * streak_bonus, 2)
        else:
            self.result_code = RESULT_LOSE
            self.streak = 0
            self.payout = 0
        
        self.state = STATE_RESULT

    def new_round(self):
        """Startet eine neue Runde."""
        self.state = STATE_BETTING
        self.player_choice = None
        self.coin_result = None
        self.result_code = None
        self.payout = 0
