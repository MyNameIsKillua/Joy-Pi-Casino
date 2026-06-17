# modules/blackjack_display.py - Terminal-Anzeige fuer Blackjack
#
# Nutzt denselben Rahmen-Stil wie cmd_display.py
# Mit echten Unicode-Karten-Symbolen!

import os
from modules.cmd_display import (
    C, FRAME_WIDTH, clear_screen, print_top_frame, print_bottom_frame,
    print_line, print_separator, pad_center, _strip_ansi,
)
from modules.blackjack_engine import (
    hand_value, card_str, is_blackjack,
    RESULT_WIN, RESULT_LOSE, RESULT_PUSH,
    RESULT_BLACKJACK, RESULT_BUST_PLAYER, RESULT_BUST_DEALER,
    STATE_PLAYER_TURN, STATE_DEALER_TURN, STATE_RESULT, STATE_BETTING,
)


# Echte Unicode-Karten-Symbole (funktionieren auf jedem Terminal)
SUIT_SYMBOLS = {
    'H': '\u2665',  # Herz (gefuellt)
    'D': '\u2666',  # Karo (gefuellt)
    'C': '\u2663',  # Kreuz (gefuellt)
    'S': '\u2660',  # Pik (gefuellt)
}

# Rank-Display (schoener formatiert)
RANK_DISPLAY = {
    'A': 'A', '2': '2', '3': '3', '4': '4', '5': '5',
    '6': '6', '7': '7', '8': '8', '9': '9', '10': '10',
    'J': 'J', 'Q': 'Q', 'K': 'K',
}


def _card_color(suit):
    """Herz und Karo = rot, Kreuz und Pik = weiss."""
    if suit in ('H', 'D'):
        return C.RED + C.BOLD
    return C.WHITE + C.BOLD


def _fmt_card(card, hidden=False):
    """Gibt eine Karte als schoene Box mit Symbolen zurueck."""
    if hidden:
        # Verdeckte Karte - mysterioes aussehen
        return C.CYAN + C.BOLD + "[???]" + C.RESET
    
    rank, suit = card
    suit_sym = SUIT_SYMBOLS[suit]
    color = _card_color(suit)
    
    # Karte formatieren: [A ] [10] etc.
    if len(rank) == 2:
        # 10 braucht weniger Platz
        return color + "[" + rank + suit_sym + "]" + C.RESET
    else:
        return color + "[" + rank + " " + suit_sym + "]" + C.RESET


def _fmt_hand(hand, hide_second=False):
    """Gibt alle Karten einer Hand als String zurueck."""
    parts = []
    for i, card in enumerate(hand):
        if hide_second and i == 1:
            parts.append(_fmt_card(card, hidden=True))
        else:
            parts.append(_fmt_card(card))
    return " ".join(parts)


def _hand_value_str(hand, hide_second=False):
    """Gibt den Handwert als farbigen String zurueck."""
    if hide_second:
        # Nur erste Karte sichtbar
        val = hand_value([hand[0]])[0]
        return C.DIM + "({} + ?)".format(val) + C.RESET
    total, is_soft = hand_value(hand)
    if total > 21:
        return C.RED + C.BOLD + "BUST! ({})".format(total) + C.RESET
    if is_blackjack(hand):
        return C.YELLOW + C.BOLD + "BLACKJACK!" + C.RESET
    prefix = "soft " if is_soft else ""
    color = C.GREEN if total >= 17 else C.WHITE
    return color + "{}{}".format(prefix, total) + C.RESET


def _print_header():
    clear_screen()
    print_top_frame()
    title = C.YELLOW + C.BOLD + "*** JOY-PI BLACKJACK ***" + C.RESET
    print_line(pad_center(title, FRAME_WIDTH - 2))
    print_top_frame()


def _print_wallet(balance, bet, last_result_str=""):
    bal_str = C.GREEN + C.BOLD + "{:>6} EUR".format(int(balance)) + C.RESET
    bet_str = C.CYAN + C.BOLD + "{:>4} EUR".format(int(bet)) + C.RESET
    print_line("  Guthaben: " + bal_str + "    Einsatz: " + bet_str)
    if last_result_str:
        print_line("  " + last_result_str)
    else:
        print_line("")


def draw_table(engine, balance, last_result_str="", show_controls=True, next_bet=None):
    """
    Zeichnet den kompletten Blackjack-Tisch.
    engine: BlackjackEngine-Instanz
    next_bet: Optionaler naechster Einsatz (fuer Live-Anzeige beim Aendern)
    """
    _print_header()
    # Zeige next_bet wenn angegeben (nach Runde beim Aendern), sonst current_bet
    display_bet = next_bet if next_bet is not None else engine.current_bet
    _print_wallet(balance, display_bet, last_result_str)
    print_separator()

    # Dealer-Hand
    is_result = engine.state == STATE_RESULT
    hide_dealer = not is_result  # zweite Dealer-Karte verdeckt waehrend Spieler-Zug

    print_line("")
    dealer_label = C.CYAN + C.BOLD + "  DEALER" + C.RESET
    print_line(dealer_label)
    print_line("  " + _fmt_hand(engine.dealer_hand, hide_second=hide_dealer))
    dealer_val = _hand_value_str(engine.dealer_hand, hide_second=hide_dealer)
    print_line("  " + dealer_val)
    print_line("")

    print_separator()

    # Spieler-Hand
    print_line("")
    player_label = C.GREEN + C.BOLD + "  SPIELER" + C.RESET
    print_line(player_label)
    print_line("  " + _fmt_hand(engine.player_hand))
    player_val = _hand_value_str(engine.player_hand)
    print_line("  " + player_val)
    print_line("")

    print_separator()

    # Ergebnis anzeigen
    if is_result and engine.result_code:
        result_line = _build_result_line(engine)
        print_line("")
        print_line(pad_center(result_line, FRAME_WIDTH - 2))
        print_line("")
        print_separator()

    if show_controls:
        _print_controls(engine)

    print_bottom_frame()


def _build_result_line(engine):
    code = engine.result_code
    # payout ist der Gesamtbetrag den man zurueckbekommt
    # Bei Blackjack: bet + 1.5*bet = 2.5*bet total
    # Bei normalem Win: bet * 2 = 2*bet total
    # Nettogewinn = payout (da Einsatz schon abgezogen wurde)

    if code == RESULT_BLACKJACK:
        # Blackjack: Einsatz + 1.5x Einsatz = 2.5x zurueck
        # Nettogewinn = payout (Einsatz war schon weg)
        return (C.YELLOW + C.BOLD +
                "*** BLACKJACK! +{} EUR ***".format(int(engine.payout)) +
                C.RESET)
    elif code in (RESULT_WIN, RESULT_BUST_DEALER):
        label = "DEALER BUST!" if code == RESULT_BUST_DEALER else "GEWONNEN!"
        # Nettogewinn = payout (Einsatz war schon weg)
        return C.GREEN + C.BOLD + ">> {} +{} EUR <<".format(label, int(engine.payout)) + C.RESET
    elif code == RESULT_PUSH:
        return C.YELLOW + "-- Unentschieden. Einsatz zurueck. --" + C.RESET
    else:
        return C.RED + C.BOLD + "-- Verloren. -{} EUR --".format(int(engine.current_bet)) + C.RESET


def _print_controls(engine):
    state = engine.state
    if state == STATE_PLAYER_TURN:
        print(C.DIM + "  [LINKS]=Karte ziehen  [OBEN]=Halten  "
              + ("[UNTEN]=Verdoppeln  " if engine.can_double else "")
              + "[RECHTS]=Menue" + C.RESET)
    elif state == STATE_RESULT:
        print(C.DIM + "  [LINKS]=Neue Runde  [OBEN/UNTEN]=Einsatz +/-  [RECHTS]=Menue" + C.RESET)
    elif state == STATE_BETTING:
        print(C.DIM + "  [OBEN/UNTEN]=Einsatz aendern  [LINKS]=Starten  [RECHTS]=Menue" + C.RESET)
    else:
        print(C.DIM + "  Dealer zieht..." + C.RESET)


def show_welcome_blackjack():
    """Kurze Einfuehrung wenn Blackjack gewaehlt wird."""
    clear_screen()
    print_top_frame()
    print_line(pad_center(C.YELLOW + C.BOLD + "*** BLACKJACK ***" + C.RESET, FRAME_WIDTH - 2))
    print_top_frame()
    print_line("")
    print_line(pad_center(C.WHITE + "Ziel: Naeher an 21 als der Dealer" + C.RESET, FRAME_WIDTH - 2))
    print_line(pad_center(C.DIM + "ohne ueber 21 zu gehen" + C.RESET, FRAME_WIDTH - 2))
    print_line("")
    print_separator()
    print_line("  " + C.CYAN + "[LINKS]" + C.RESET + "  = Karte ziehen (Hit)")
    print_line("  " + C.CYAN + "[OBEN]" + C.RESET + "   = Halten (Stand)")
    print_line("  " + C.CYAN + "[UNTEN]" + C.RESET + "  = Verdoppeln (Double)")
    print_line("  " + C.CYAN + "[RECHTS]" + C.RESET + " = Menue / Logout")
    print_line("")
    print_line("  " + C.YELLOW + "Blackjack zahlt 2.5x deinen Einsatz!" + C.RESET)
    print_line("")
    print_bottom_frame()
    print(C.DIM + "  Startet in 3 Sekunden..." + C.RESET)


def show_game_over_blackjack():
    """Game Over Anzeige fuer Blackjack."""
    print()
    print(C.RED + C.BOLD + "=" * FRAME_WIDTH + C.RESET)
    print(C.RED + C.BOLD +
          pad_center(">>> G A M E   O V E R <<<", FRAME_WIDTH) + C.RESET)
    print(C.RED + pad_center("Dein Guthaben ist aufgebraucht.", FRAME_WIDTH) + C.RESET)
    print(C.RED + C.BOLD + "=" * FRAME_WIDTH + C.RESET)
    print()
