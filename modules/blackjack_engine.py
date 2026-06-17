# modules/blackjack_engine.py - Blackjack Spiellogik

import random


# Kartenwerte
CARD_VALUES = {
    '2': 2, '3': 3, '4': 4, '5': 5, '6': 6,
    '7': 7, '8': 8, '9': 9, '10': 10,
    'J': 10, 'Q': 10, 'K': 10, 'A': 11,
}

CARD_RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
CARD_SUITS = ['H', 'D', 'C', 'S']   # Hearts, Diamonds, Clubs, Spades

# Ergebnis-Codes
RESULT_WIN         = 'win'
RESULT_LOSE        = 'lose'
RESULT_PUSH        = 'push'       # Unentschieden
RESULT_BLACKJACK   = 'blackjack'  # Spieler hat Blackjack (1.5x Payout)
RESULT_BUST_PLAYER = 'bust_player'
RESULT_BUST_DEALER = 'bust_dealer'

# Spielzustand
STATE_BETTING      = 'betting'    # Einsatz waehlen
STATE_PLAYER_TURN  = 'player'     # Spieler zieht Karten
STATE_DEALER_TURN  = 'dealer'     # Dealer zieht
STATE_RESULT       = 'result'     # Runde beendet
STATE_DOUBLE       = 'double'     # Verdoppeln (nur 1 weitere Karte)


def make_deck():
    """Erstellt ein gemischtes 52-Karten-Deck."""
    deck = [(rank, suit) for rank in CARD_RANKS for suit in CARD_SUITS]
    random.shuffle(deck)
    return deck


def hand_value(hand):
    """
    Berechnet den Wert einer Hand. Asse werden als 11 oder 1 gewertet.
    Gibt (total, is_soft) zurueck.
    is_soft = True wenn ein Ass als 11 zaehlt.
    """
    total = 0
    aces = 0
    for rank, suit in hand:
        val = CARD_VALUES[rank]
        total += val
        if rank == 'A':
            aces += 1
    # Asse von 11 auf 1 reduzieren wenn noetig
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    is_soft = aces > 0 and total <= 21
    return total, is_soft


def is_blackjack(hand):
    """True wenn Hand genau 2 Karten hat und Wert 21 ist."""
    return len(hand) == 2 and hand_value(hand)[0] == 21


def card_str(card):
    """Gibt die Karte als String aus, z.B. 'AH', 'KS', '10D'."""
    return card[0] + card[1]


class BlackjackEngine:
    """
    Komplette Blackjack-Spiellogik.
    
    Button-Mapping:
      SPIN     = Karte ziehen (Hit)
      BET_UP   = Halten (Stand) / Runde bestaetigen
      BET_DOWN = Verdoppeln (Double Down)
      AUTOSPIN = zurueck zum Spielwahl-Menue
    """

    def __init__(self):
        self.deck = []
        self.player_hand = []
        self.dealer_hand = []
        self.state = STATE_BETTING
        self.result = None
        self.result_code = None
        self.payout = 0.0
        self.current_bet = 0
        self.doubled = False

    def new_round(self, bet):
        """Startet eine neue Runde mit dem angegebenen Einsatz."""
        if len(self.deck) < 15:
            self.deck = make_deck()

        self.current_bet = bet
        self.doubled = False
        self.result = None
        self.result_code = None
        self.payout = 0.0

        # 2 Karten fuer Spieler, 2 fuer Dealer (1 verdeckt)
        self.player_hand = [self.deck.pop(), self.deck.pop()]
        self.dealer_hand = [self.deck.pop(), self.deck.pop()]

        # Direkt Blackjack pruefen
        if is_blackjack(self.player_hand):
            self.state = STATE_RESULT
            self._finish_round()
        else:
            self.state = STATE_PLAYER_TURN

    def hit(self):
        """Spieler zieht eine Karte."""
        if self.state != STATE_PLAYER_TURN:
            return
        self.player_hand.append(self.deck.pop())
        total, _ = hand_value(self.player_hand)
        if total > 21:
            # Bust
            self.state = STATE_RESULT
            self._finish_round()
        elif total == 21:
            # Automatisch stehen bei 21
            self.stand()

    def stand(self):
        """Spieler haelt - Dealer zieht."""
        if self.state not in (STATE_PLAYER_TURN, STATE_DOUBLE):
            return
        self.state = STATE_DEALER_TURN
        self._dealer_draw()
        self.state = STATE_RESULT
        self._finish_round()

    def double_down(self, balance):
        """
        Verdoppelt den Einsatz und zieht genau 1 weitere Karte.
        Gibt False zurueck wenn nicht genug Guthaben.
        """
        if self.state != STATE_PLAYER_TURN:
            return False
        if balance < self.current_bet:
            return False
        self.current_bet *= 2
        self.doubled = True
        self.player_hand.append(self.deck.pop())
        total, _ = hand_value(self.player_hand)
        if total > 21:
            self.state = STATE_RESULT
            self._finish_round()
        else:
            # Nach Double immer stehen
            self.stand()
        return True

    def _dealer_draw(self):
        """Dealer zieht Karten bis >= 17."""
        while True:
            total, is_soft = hand_value(self.dealer_hand)
            # Soft 17: Dealer muss nochmal ziehen
            if total < 17 or (total == 17 and is_soft):
                self.dealer_hand.append(self.deck.pop())
            else:
                break

    def _finish_round(self):
        """Berechnet Ergebnis und Auszahlung."""
        p_total, _ = hand_value(self.player_hand)
        d_total, _ = hand_value(self.dealer_hand)
        p_bj = is_blackjack(self.player_hand)
        d_bj = is_blackjack(self.dealer_hand)
        bet = self.current_bet

        if p_total > 21:
            # Spieler bust
            self.result_code = RESULT_BUST_PLAYER
            self.payout = 0.0
        elif p_bj and d_bj:
            # Beide Blackjack = Push
            self.result_code = RESULT_PUSH
            self.payout = bet
        elif p_bj:
            # Spieler Blackjack = 1.5x Gewinn
            self.result_code = RESULT_BLACKJACK
            self.payout = bet + bet * 1.5
        elif d_total > 21:
            # Dealer bust
            self.result_code = RESULT_BUST_DEALER
            self.payout = bet * 2
        elif p_total > d_total:
            self.result_code = RESULT_WIN
            self.payout = bet * 2
        elif p_total < d_total:
            self.result_code = RESULT_LOSE
            self.payout = 0.0
        else:
            # Gleicher Wert = Push
            self.result_code = RESULT_PUSH
            self.payout = bet

        self.payout = round(self.payout, 2)

    @property
    def player_total(self):
        return hand_value(self.player_hand)[0]

    @property
    def dealer_total(self):
        return hand_value(self.dealer_hand)[0]

    @property
    def dealer_visible_total(self):
        """Sichtbarer Dealer-Wert (nur erste Karte)."""
        if not self.dealer_hand:
            return 0
        val = CARD_VALUES[self.dealer_hand[0][0]]
        return val

    @property
    def is_player_bust(self):
        return self.player_total > 21

    @property
    def can_double(self):
        """Double Down nur mit 2 Karten moeglich."""
        return len(self.player_hand) == 2 and self.state == STATE_PLAYER_TURN
