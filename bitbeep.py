#!/usr/bin/env python3

import gpiod
import time
import sys
import re

# Configuration for Physical Pin PC5
# GPIO Line calcs
# Port | ID
#  A   | 0
#  B   | 1
#  C   | 2
#  D   | 3

# gpiochip0 is port A
# gpiochip1 is port B, C & D
# (run gpiodetect in terminal)

CHIP = 'gpiochip1'  # The GPIO chip name
BUZZER_LINE_OFFSET = 69  # PC5 GPIO number = (port_id * 32) + pin_number

# Musical notes to frequency
NOTE_FREQUENCIES = {
    "C3": 130.81, # Do
    "C3#": 138.59, # Do#
    "D3": 146.83, # Re
    "D3#": 155.56, # Re#
    "E3": 164.81, # Mi
    "F3": 174.61, # Fa
    "F3#": 185.00, # Fa#
    "G3": 196.00, # Sol
    "G3#": 207.65, # Sol#
    "A3": 220.00, # La
    "A3#": 233.08, # La#
    "B3": 246.94, # Si
    "C4": 261.63, # Do
    "C4#": 277.18, # Do#
    "D4": 293.66, # Re
    "D4#": 311.13, # Re#
    "E4": 329.63, # Mi
    "F4": 349.23, # Fa
    "F4#": 370.00, # Fa#
    "G4": 392.00, # Sol
    "G4#": 415.30, # Sol#
    "A4": 440.00, # Standard tuning pitch (La)
    "A4#": 466.16, # La#
    "B4": 493.88, # Si
    "C5": 523.25, # Do
    "C5#": 554.37, # Do#
    "D5": 587.33, # Re
    "D5#": 622.25, # Re#
    "E5": 659.25, # Mi
    "F5": 698.46, # Fa
    "F5#": 739.99, # Fa#
    "G5": 783.99, # Sol
    "G5#": 830.61, # Sol#
    "A5": 880.00, # La
    "A5#": 932.33, # La#
    "B5": 987.77  # Si
}
NOTES = ["C3", "C#3", "D3", "D#3", "E3", "F3", "F#3", "G3", "G#3", "A3", "A#3", "B3", "C4", "C#4", "D4", "D#4", "E4", "F4", "F#4", "G4", "G#4", "A4", "A#4", "B4", "C5", "C#5", "D5", "D#5", "E5", "F5", "F#5", "G5", "G#5", "A5", "A#5", "B5", "C6", "C#6", "D6", "D#6", "E6", "F6", "F#6", "G6", "G#6", "A6", "A#6", "B6", "C7", "C#7", "D7", "D#7", "E7", "F7", "F#7", "G7", "G#7", "A7", "A#7", "B7"]

def note_to_index(note: str) -> int:
    try:
        return NOTES.index(note)
    except ValueError:
        return -1

def note_to_freq(note_index: int) -> float:
    return 440 * 2 ** ((note_index - 49) / 12)

def load_song(file_path: str) -> list:
    try:
        with open(file_path, 'r') as f:
            line = f.readline()
            name_and_data = line.split(':')
            print(f"Loading {name_and_data[0]}")
            d, o, b = process_rtttl_params(name_and_data[1])
            print(f"Parsed RTTTL params: d={d}, o={o}, b={b}")
            notes = process_song(name_and_data[2], d, o, b)
    except Exception as e:
        print(f"Error loading song in {file_path}: {e}")
        sys.exit(1)
    return notes

def process_rtttl_params(params: str) -> (int,int,int):
    d_str, o_str, b_str = params.split(",")
    d = int(d_str.split("=")[1])
    o = int(o_str.split("=")[1])
    b = int(b_str.split("=")[1])
    return d, o, b

def process_song(notes: str, default_d: int, default_o: int, default_b: int) -> list[tuple[int, int]]:
    # Regex: optional duration, note name with accidental (#/b), optional dot, optional octave
    pattern = re.compile(r"(\d*)([a-gp][#b]?)(\.?)(\d*)", re.IGNORECASE)

    bps: float = default_b / 60 # Beats per second (quarter notes)

    parsed = []
    for match in pattern.finditer(notes):
        duration, note, dotted, octave = match.groups()
        definitive_duration = int(duration) if duration else int(duration) + int(duration)/2 if dotted else default_d
        real_octave = octave if octave else str(default_o)

        play_duration: float = bps / definitive_duration
        parsed.append((
            play_duration,
            note_to_freq(note_to_index(note.upper() + real_octave)) if note != "p" else 0,
        ))
    return parsed

def play_song(list_notes: list):
    try:
        for duration, frequency in list_notes:
            time.sleep(duration) if frequency == 0 else play_frequency(frequency, duration)
            time.sleep(0.01) # Small delay between notes to distinguish them
    except KeyboardInterrupt:
        print("\nSong playback stopped by user.")

def play_frequency(frequency: float, duration: float):
    period = 1.0 / frequency
    # half_period = period / 2

    start_time = time.monotonic()
    while time.monotonic() - start_time < duration:
        buzzer_line.set_value(1)
        time.sleep(period)
        buzzer_line.set_value(0)
        # time.sleep(half_period)

# Get the GPIO chip and line
chip = gpiod.Chip(CHIP)
buzzer_line = chip.get_line(BUZZER_LINE_OFFSET)

# Request the line as an output
buzzer_line.request(consumer="bitbeep", type=gpiod.LINE_REQ_DIR_OUT)

# load notes
if len(sys.argv) < 2:
    print("Usage: python3 bitbeep.py <song_file>")
    sys.exit(1)
song_notes = load_song(sys.argv[1])

# play
try:
    print(f"Speaking on GPIO {BUZZER_LINE_OFFSET} (Ctrl+C to stop)")
    play_song(song_notes)

except KeyboardInterrupt:
    print("\nScript stopped by user.")

finally:
    # Cleanup: release the line and close the chip
    buzzer_line.release()
    chip.close()

