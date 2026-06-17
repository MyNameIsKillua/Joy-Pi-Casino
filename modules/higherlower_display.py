# modules/higherlower_display.py - Terminal-Anzeige fuer Higher/Lower

import os
from modules.cmd_display import (
    C, FRAME_WIDTH, clear_screen, print_top_frame, print_bottom_frame,
    print_line, print_separator, pad_center,
)
from modules.higherlower_engine import (
    STATE_GUESS, STATE_RESULT, STATE_CONTINUE,
    RESULT_WIN, RESULT_LOSE, CHOICE_HIGHER, CHOICE_LOWER,
)


def _print_header():
    clear_screen()
    print_top_frame()
    print_line(pad_center(C.YELLOW + C.BOLD + "*** HIGHER / LOWER ***" + C.RESET, FRAME_WIDTH - 2))
    print_top_frame()


def _print_wallet(balance, bet, streak=0, potential_win=0):
    print_line("  Guthaben:    " + C.GREEN + C.BOLD + "{} EUR".format(int(balance)) + C.RESET +
               "     Einsatz:  " + C.YELLOW + "{} EUR".format(int(bet)) + C.RESET)
    if streak > 0:
        print_line("  Streak:      " + C.MAGENTA + C.BOLD + "{}x".format(streak) + C.RESET +
                   "     Gewinn:   " + C.GREEN + "{} EUR".format(int(potential_win)) + C.RESET)
    print_separator()


def _print_number_display(current, next_num=None, show_next=False):
    """Zeigt die Zahlen gross an."""
    print_line("")
    
    if show_next and next_num:
        # Beide Zahlen nebeneinander
        print_line(pad_center(
            C.CYAN + C.BOLD + "[  {}  ]".format(str(current).center(2)) + C.RESET +
            "   -->   " +
            C.YELLOW + C.BOLD + "[  {}  ]".format(str(next_num).center(2)) + C.RESET,
            FRAME_WIDTH - 2
        ))
    else:
        # Nur aktuelle Zahl
        print_line(pad_center(C.CYAN + C.BOLD + ".-------." + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.CYAN + C.BOLD + "|       |" + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.CYAN + C.BOLD + "|   {}  |".format(str(current).center(2)) + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.CYAN + C.BOLD + "|       |" + C.RESET, FRAME_WIDTH - 2))
        print_line(pad_center(C.CYAN + C.BOLD + "'-------'" + C.RESET, FRAME_WIDTH - 2))
    
    print_line("")


def _print_guess_prompt(engine):
    print_separator()
    print_line("")
    print_line("  Ist die naechste Zahl HOEHER oder NIEDRIGER?")
    print_line("")
    print_line("    " + C.GREEN + C.BOLD + "[OBEN]" + C.RESET + "   = HOEHER")
    print_line("    " + C.RED + C.BOLD + "[UNTEN]" + C.RESET + "  = NIEDRIGER")
    print_line("")
    print_line("  Naechster Multiplikator: " + C.YELLOW + "{}x".format(engine.get_next_multiplier()) + C.RESET)
    print_line("")


def _print_continue_prompt(engine):
    print_separator()
    print_line("")
    print_line(pad_center(C.GREEN + C.BOLD + "RICHTIG!" + C.RESET, FRAME_WIDTH - 2))
    print_line("")
    print_line("  Aktueller Gewinn: " + C.GREEN + C.BOLD + "{} EUR".format(int(engine.payout)) + C.RESET +
               " ({}x)".format(engine.get_current_multiplier()))
    print_line("")
    print_line("    " + C.YELLOW + C.BOLD + "[LINKS]" + C.RESET + "  = Weiterspielen ({}x moeglich)".format(
        engine.get_next_multiplier()))
    print_line("    " + C.GREEN + C.BOLD + "[RECHTS]" + C.RESET + " = Auszahlen ({} EUR)".format(
        int(engine.payout)))
    print_line("")


def _print_result(engine):
    print_separator()
    print_line("")

    if engine.result_code == RESULT_WIN:
        print_line(pad_center(C.GREEN + C.BOLD + ">> AUSGEZAHLT! +{} EUR <<".format(
            int(engine.payout)) + C.RESET, FRAME_WIDTH - 2))
    else:
        print_line(pad_center(C.RED + C.BOLD + "-- FALSCH! -{} EUR --".format(
            int(engine.current_bet)) + C.RESET, FRAME_WIDTH - 2))
    print_line("")


def _print_controls(state):
    if state == STATE_GUESS:
        print(C.DIM + "  [OBEN]=Hoeher  [UNTEN]=Niedriger" + C.RESET)
    elif state == STATE_CONTINUE:
        print(C.DIM + "  [LINKS]=Weiterspielen  [RECHTS]=Auszahlen" + C.RESET)
    else:
        print(C.DIM + "  [LINKS]=Neue Runde  [OBEN/UNTEN]=Einsatz +/-" + C.RESET)


def draw_table(engine, balance, bet):
    """Zeichnet den kompletten Higher/Lower Screen."""
    _print_header()
    _print_wallet(balance, bet, engine.streak, engine.payout)
    
    if engine.state == STATE_GUESS:
        _print_number_display(engine.current_number)
        _print_guess_prompt(engine)
    elif engine.state == STATE_CONTINUE:
        _print_number_display(engine.current_number, engine.next_number, show_next=True)
        _print_continue_prompt(engine)
    else:
        if engine.next_number:
            _print_number_display(engine.current_number, engine.next_number, show_next=True)
        else:
            _print_number_display(engine.current_number)
        _print_result(engine)
    
    print_bottom_frame()
    _print_controls(engine.state)


def show_welcome_higherlower():
    """Kurze Einfuehrung."""
    clear_screen()
    print_top_frame()
    print_line(pad_center(C.YELLOW + C.BOLD + "*** HIGHER / LOWER ***" + C.RESET, FRAME_WIDTH - 2))
    print_top_frame()
    print_line("")
    print_line(pad_center(C.WHITE + "Ist die naechste Zahl hoeher oder niedriger?" + C.RESET, FRAME_WIDTH - 2))
    print_line(pad_center(C.DIM + "Je laenger die Streak, desto mehr Gewinn!" + C.RESET, FRAME_WIDTH - 2))
    print_line("")
    print_separator()
    print_line("  " + C.CYAN + "[OBEN]" + C.RESET + "   = Hoeher raten / Einsatz +")
    print_line("  " + C.CYAN + "[UNTEN]" + C.RESET + "  = Niedriger raten / Einsatz -")
    print_line("  " + C.CYAN + "[LINKS]" + C.RESET + "  = Weiterspielen / Neue Runde")
    print_line("  " + C.CYAN + "[RECHTS]" + C.RESET + " = Auszahlen (im Weiterspielen-Screen)")
    print_line("")
    print_line("  " + C.YELLOW + "Multiplikatoren:" + C.RESET)
    print_line("  1x=1.5  2x=2.0  3x=3.0  4x=4.0  5x=6.0  6x=8.0  7x=10.0")
    print_line("")
    print_bottom_frame()
    print(C.DIM + "  Startet in 3 Sekunden..." + C.RESET)
