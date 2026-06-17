#!/usr/bin/env python3
"""
Test-Script fuer die 5x3 Slot-Engine mit Paylines.
Zeigt Grid, Gewinnlinien und Payouts an.
"""

import sys
import time

# Config importieren
sys.path.insert(0, '.')
import config
from modules.slot_engine import SlotEngine, PAYLINES
from modules import cmd_display as cmd


def print_grid(grid):
    """Zeigt das 5x3 Grid im Terminal."""
    print("\n    W1  W2  W3  W4  W5")
    print("   +---+---+---+---+---+")
    for row in range(3):
        row_label = ["Oben ", "Mitte", "Unten"][row]
        symbols = [grid[reel][row] for reel in range(5)]
        display = " | ".join([config.SYMBOL_LCD.get(s, '?') for s in symbols])
        print(f"{row_label} | {display} |")
        if row < 2:
            print("   +---+---+---+---+---+")
    print("   +---+---+---+---+---+\n")


def print_payline(payline, line_num):
    """Visualisiert eine Payline."""
    grid = [['.' for _ in range(3)] for _ in range(5)]
    for reel, row in enumerate(payline):
        grid[reel][row] = 'X'
    
    print(f"Linie {line_num}:")
    for row in range(3):
        line = " ".join([grid[reel][row] for reel in range(5)])
        print(f"  {line}")
    print()


def main():
    print("=" * 50)
    print("   5x3 SLOT ENGINE TEST")
    print("=" * 50)
    
    # Engine erstellen
    engine = SlotEngine(
        symbols_weights=config.SYMBOLS,
        payouts=config.PAYOUTS,
        num_reels=5,
        num_rows=3,
        multiplier_levels=config.MULTIPLIER_LEVELS,
        free_spins_table=config.FREE_SPINS_TABLE,
    )
    
    # Paylines anzeigen
    print("\n--- PAYLINES ---")
    for i, pl in enumerate(PAYLINES):
        print(f"Linie {i+1}: {pl}")
    
    # Symbol-Payouts anzeigen
    print("\n--- PAYOUTS (pro Linie) ---")
    for sym, pays in config.PAYOUTS.items():
        pay_str = ", ".join([f"{k}x={v}x" for k, v in pays.items()])
        print(f"  {sym}: {pay_str}")
    
    print("\n--- FREISPIELE ---")
    for count, spins in config.FREE_SPINS_TABLE.items():
        print(f"  {count}x BONUS = {spins} Freispiele")
    
    # Test-Spins
    print("\n" + "=" * 50)
    print("   TEST-SPINS")
    print("=" * 50)
    
    bet = 10
    total_bet = 0
    total_win = 0
    
    for spin_num in range(5):
        print(f"\n--- SPIN {spin_num + 1} (Einsatz: {bet} EUR) ---")
        
        grid = engine.spin()
        print_grid(grid)
        
        result = engine.evaluate(grid, bet, active_lines=9)
        
        total_bet += bet
        total_win += result['total_payout']
        
        if result['is_win']:
            print(f"GEWINN! +{result['total_payout']:.2f} EUR")
            
            if result['line_wins']:
                print("\nGewinnende Linien:")
                for win in result['line_wins']:
                    print(f"  Linie {win['line_num']}: {win['count']}x {win['symbol']} "
                          f"= {win['payout']:.2f} EUR (x{win['total_mult']})")
            
            if result['is_bonus']:
                print(f"\nBONUS! +{result['free_spins_won']} FREISPIELE!")
            
            if result['is_jackpot']:
                print("\n*** JACKPOT! ***")
        else:
            print("Kein Gewinn.")
        
        time.sleep(0.5)
    
    # Statistik
    print("\n" + "=" * 50)
    print("   STATISTIK")
    print("=" * 50)
    print(f"Gesetzt:  {total_bet:.2f} EUR")
    print(f"Gewonnen: {total_win:.2f} EUR")
    print(f"Netto:    {total_win - total_bet:+.2f} EUR")
    print(f"RTP:      {(total_win / total_bet * 100):.1f}%")
    
    # Grafischer Test mit cmd_display
    print("\n" + "=" * 50)
    print("   GRAFISCHER TEST (5 Sekunden)")
    print("=" * 50)
    input("Enter druecken zum Starten...")
    
    grid = engine.spin()
    result = engine.evaluate(grid, bet, active_lines=9)
    
    cmd.draw_state(
        grid=grid,
        balance=1000,
        bet=bet,
        last_win=result['total_payout'],
        winning_positions=result.get('winning_positions', set()),
        line_wins=result.get('line_wins', []),
        message=cmd.build_result_message(result),
    )
    
    time.sleep(5)
    print("\nTest beendet!")


if __name__ == '__main__':
    main()
