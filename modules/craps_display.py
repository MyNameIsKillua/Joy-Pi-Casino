# modules/craps_display.py - Terminal-Anzeige fuer Wuerfelspiel

import os
from modules.cmd_display import (
    C, FRAME_WIDTH, clear_screen, print_top_frame, print_bottom_frame,
    print_line, print_separator, pad_center,
)
from modules.craps_engine import (
    STATE_BETTING, STATE_RESULT, RESULT_WIN, RESULT_LOSE,
    BET_ORDER, BET_LABELS, BET_PAYOUTS,
)


# ASCII-Art fuer Wuerfel-Seiten
DICE_ART = {
    1: [
        "+-----+",
        "|     |",
        "|  o  |",
        "|     |",
        "+-----+",
    ],
    2: [
        "+-----+",
        "| o   |",
        "|     |",
        "|   o |",
        "+-----+",
    ],
    3: [
        "+-----+",
        "| o   |",
        "|  o  |",
        "|   o |",
        "+-----+",
    ],
    4: [
        "+-----+",
        "| o o |",
        "|     |",
        "| o o |",
        "+-----+",
    ],
    5: [
        "+-----+",
        "| o o |",
        "|  o  |",
        "| o o |",
        "+-----+",
    ],
    6: [
        "+-----+",
        "| o o |",
        "| o o |",
        "| o o |",
        "+-----+",
    ],
}


def _print_header():
    clear_screen()
    print_top_frame()
    print_line(pad_center(C.YELLOW + C.BOLD + "*** WUERFELSPIEL ***" + C.RESET, FRAME_WIDTH - 2))
    print_top_frame()


def _print_wallet(balance, bet):
    print_line("  Guthaben:    " + C.GREEN + C.BOLD + "{} EUR".format(int(balance)) + C.RESET +
               "     Einsatz:  " + C.YELLOW + "{} EUR".format(int(bet)) + C.RESET)
    print_separator()


def _print_dice(d1, d2):
    """Zeigt zwei Wuerfel nebeneinander."""
    print_line("")
    if d1 == 0 or d2 == 0:
        # Wuerfel noch nicht geworfen
        for i in range(5):
            line1 = C.DIM + "+-----+" + C.RESET
            line2 = C.DIM + "|  ?  |" if i == 2 else C.DIM + "|     |" if i in (1, 3) else C.DIM + "+-----+"
            line2 += C.RESET
            print_line(pad_center(line1 + "   " + line2, FRAME_WIDTH - 2))
    else:
        # Wuerfel zeigen
        art1 = DICE_ART[d1]
        art2 = DICE_ART[d2]
        for i in range(5):
            print_line(pad_center(C.CYAN + C.BOLD + art1[i] + C.RESET + "   " +
                                  C.CYAN + C.BOLD + art2[i] + C.RESET, FRAME_WIDTH - 2))
    print_line("")


def _print_bet_selection(engine):
    """Zeigt die Wett-Auswahl."""
    print_separator()
    print_line("")
    print_line("  Waehle deine Wette:")
    print_line("")
    
    for i, bet_type in enumerate(BET_ORDER):
        label = BET_LABELS[bet_type]
        payout = BET_PAYOUTS[bet_type]
        quote = "{}:1".format(int(payout - 1))
        
        if bet_type == engine.bet_type:
            print_line("  " + C.CYAN + C.BOLD + "> {} ({})".format(label, quote) + C.RESET)
        else:
            print_line("    {} ({})".format(label, quote))
    
    print_line("")


def _print_result(engine):
    """Zeigt das Ergebnis."""
    print_separator()
    print_line("")
    print_line("  Summe: " + C.WHITE + C.BOLD + "{}".format(engine.dice_sum) + C.RESET +
               "   Wette: " + C.WHITE + BET_LABELS[engine.bet_type] + C.RESET)
    print_line("")
    
    if engine.result_code == RESULT_WIN:
        print_line(pad_center(C.GREEN + C.BOLD + ">> GEWONNEN! +{} EUR <<".format(
            int(engine.payout)) + C.RESET, FRAME_WIDTH - 2))
    else:
        print_line(pad_center(C.RED + C.BOLD + "-- Verloren. -{} EUR --".format(
            int(engine.current_bet)) + C.RESET, FRAME_WIDTH - 2))
    print_line("")


def _print_controls(state):
    if state == STATE_BETTING:
        print(C.DIM + "  [OBEN/UNTEN]=Wette waehlen  [LINKS]=Wuerfeln  [RECHTS]=Menue" + C.RESET)
    else:
        print(C.DIM + "  [LINKS]=Nochmal  [OBEN/UNTEN]=Einsatz +/-  [RECHTS]=Menue" + C.RESET)


def draw_table(engine, balance, bet):
    """Zeichnet den kompletten Wuerfel-Screen."""
    _print_header()
    _print_wallet(balance, bet)
    _print_dice(engine.dice[0], engine.dice[1])
    
    if engine.state == STATE_BETTING:
        _print_bet_selection(engine)
    else:
        _print_result(engine)
    
    print_bottom_frame()
    _print_controls(engine.state)


def show_welcome_craps():
    """Kurze Einfuehrung."""
    clear_screen()
    print_top_frame()
    print_line(pad_center(C.YELLOW + C.BOLD + "*** WUERFELSPIEL ***" + C.RESET, FRAME_WIDTH - 2))
    print_top_frame()
    print_line("")
    print_line(pad_center(C.WHITE + "Zwei Wuerfel, viele Moeglichkeiten!" + C.RESET, FRAME_WIDTH - 2))
    print_line(pad_center(C.DIM + "Waehle deine Wette und wuerfle!" + C.RESET, FRAME_WIDTH - 2))
    print_line("")
    print_separator()
    print_line("  " + C.CYAN + "Wetten:" + C.RESET)
    print_line("    Hoch (8+) / Niedrig (6-)  - 1:1")
    print_line("    Gerade / Ungerade         - 1:1")
    print_line("    Genau 7                   - 4:1")
    print_line("    Pasch (Doppelte)          - 5:1")
    print_line("")
    print_separator()
    print_line("  " + C.CYAN + "[OBEN/UNTEN]" + C.RESET + " = Wette waehlen")
    print_line("  " + C.CYAN + "[LINKS]" + C.RESET + "      = Wuerfeln")
    print_line("  " + C.CYAN + "[RECHTS]" + C.RESET + "     = Menue / Logout")
    print_line("")
    print_bottom_frame()
    print(C.DIM + "  Startet in 3 Sekunden..." + C.RESET)
