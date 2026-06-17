# modules/coinflip_display.py - Terminal-Anzeige fuer Coinflip

import os
from modules.cmd_display import (
    C, FRAME_WIDTH, clear_screen, print_top_frame, print_bottom_frame,
    print_line, print_separator, pad_center,
)
from modules.coinflip_engine import (
    STATE_BETTING, STATE_RESULT, RESULT_WIN, RESULT_LOSE,
    SIDE_HEADS, SIDE_TAILS,
)


# Unicode-Symbole fuer Muenze
COIN_HEADS = 'K'  # Kopf
COIN_TAILS = 'Z'  # Zahl


def _print_header():
    clear_screen()
    print_top_frame()
    print_line(pad_center(C.YELLOW + C.BOLD + "*** COINFLIP ***" + C.RESET, FRAME_WIDTH - 2))
    print_top_frame()


def _print_wallet(balance, bet, streak=0):
    print_line("  Guthaben:    " + C.GREEN + C.BOLD + "{} EUR".format(int(balance)) + C.RESET +
               "     Einsatz:  " + C.YELLOW + "{} EUR".format(int(bet)) + C.RESET)
    if streak > 0:
        print_line("  Streak:      " + C.MAGENTA + C.BOLD + "{}x".format(streak) + C.RESET +
                   (" (Bonus!)" if streak >= 3 else ""))
    print_separator()


def _print_coin(coin_result, animating=False):
    """Zeigt die Muenze gross an."""
    print_line("")
    if animating:
        print_line(pad_center(C.CYAN + C.BOLD + "[ ? ]" + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.DIM + "Muenze dreht..." + C.RESET, FRAME_WIDTH - 2))
    elif coin_result == SIDE_HEADS:
        print_line(pad_center(C.YELLOW + C.BOLD + ".-========-." + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.YELLOW + C.BOLD + "|   KOPF   |" + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.YELLOW + C.BOLD + "|    K     |" + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.YELLOW + C.BOLD + "'-========-'" + C.RESET, FRAME_WIDTH - 2))
    elif coin_result == SIDE_TAILS:
        print_line(pad_center(C.CYAN + C.BOLD + ".-========-." + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.CYAN + C.BOLD + "|   ZAHL   |" + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.CYAN + C.BOLD + "|    Z     |" + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.CYAN + C.BOLD + "'-========-'" + C.RESET, FRAME_WIDTH - 2))
    else:
        print_line(pad_center(C.DIM + ".-========-." + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.DIM + "|   ???    |" + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.DIM + "|    ?     |" + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.DIM + "'-========-'" + C.RESET, FRAME_WIDTH - 2))
    print_line("")


def _print_choice_prompt(bet):
    print_separator()
    print_line("")
    print_line("  Einsatz: " + C.YELLOW + C.BOLD + "{} EUR".format(int(bet)) + C.RESET)
    print_line("")
    print_line("    " + C.GREEN + C.BOLD + "[LINKS]" + C.RESET + "  = KOPF")
    print_line("    " + C.CYAN + C.BOLD + "[RECHTS]" + C.RESET + " = ZAHL")
    print_line("    " + C.DIM + "[OBEN/UNTEN] = Einsatz +/-" + C.RESET)
    print_line("")


def _print_result(engine):
    print_separator()
    print_line("")
    choice_str = "KOPF" if engine.player_choice == SIDE_HEADS else "ZAHL"
    result_str = "KOPF" if engine.coin_result == SIDE_HEADS else "ZAHL"
    
    print_line("  Deine Wahl: " + C.WHITE + C.BOLD + choice_str + C.RESET)
    print_line("  Ergebnis:   " + C.WHITE + C.BOLD + result_str + C.RESET)
    print_line("")
    
    if engine.result_code == RESULT_WIN:
        bonus_str = ""
        if engine.streak >= 5:
            bonus_str = " (1.5x Streak-Bonus!)"
        elif engine.streak >= 3:
            bonus_str = " (1.2x Streak-Bonus!)"
        print_line(pad_center(C.GREEN + C.BOLD + ">> GEWONNEN! +{} EUR{} <<".format(
            int(engine.payout), bonus_str) + C.RESET, FRAME_WIDTH - 2))
    else:
        print_line(pad_center(C.RED + C.BOLD + "-- Verloren. -{} EUR --".format(
            int(engine.current_bet)) + C.RESET, FRAME_WIDTH - 2))
    print_line("")


def _print_controls(state):
    if state == STATE_BETTING:
        print(C.DIM + "  [LINKS]=Kopf  [RECHTS]=Zahl  [OBEN/UNTEN]=Einsatz +/-" + C.RESET)
    else:
        print(C.DIM + "  [LINKS/RECHTS]=Nochmal  [OBEN/UNTEN]=Einsatz +/-" + C.RESET)


def draw_table(engine, balance, bet):
    """Zeichnet den kompletten Coinflip-Screen."""
    _print_header()
    _print_wallet(balance, bet, engine.streak)
    _print_coin(engine.coin_result)

    if engine.state == STATE_BETTING:
        _print_choice_prompt(bet)
    else:
        _print_result(engine)

    print_bottom_frame()
    _print_controls(engine.state)


def show_welcome_coinflip():
    """Kurze Einfuehrung."""
    clear_screen()
    print_top_frame()
    print_line(pad_center(C.YELLOW + C.BOLD + "*** COINFLIP ***" + C.RESET, FRAME_WIDTH - 2))
    print_top_frame()
    print_line("")
    print_line(pad_center(C.WHITE + "Kopf oder Zahl?" + C.RESET, FRAME_WIDTH - 2))
    print_line(pad_center(C.DIM + "Einfach und schnell!" + C.RESET, FRAME_WIDTH - 2))
    print_line("")
    print_separator()
    print_line("  " + C.CYAN + "[LINKS]" + C.RESET + "  = Muenze werfen")
    print_line("  " + C.CYAN + "[OBEN]" + C.RESET + "   = Einsatz erhoehen")
    print_line("  " + C.CYAN + "[UNTEN]" + C.RESET + "  = Einsatz verringern")
    print_line("  " + C.CYAN + "[RECHTS]" + C.RESET + " = Menue / Logout")
    print_line("")
    print_line("  " + C.YELLOW + "Gewinn = 2x Einsatz!" + C.RESET)
    print_line("  " + C.MAGENTA + "Streak-Bonus ab 3 Gewinnen!" + C.RESET)
    print_line("")
    print_bottom_frame()
    print(C.DIM + "  Startet in 3 Sekunden..." + C.RESET)
