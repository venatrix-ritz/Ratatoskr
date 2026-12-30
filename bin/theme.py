"""Colours of the bottom screen: the shared look of Gjallarhorn, Ratatoskr and Gleipnir.

The page is pure black, so an OLED pixel without a line or a letter is off. Nothing that stays lit is filled with BRASS:
what is chosen gets a brass outline and a brass word, and a slider that rests is DIM_BRASS.
"""
from __future__ import annotations

Colour = tuple[float, float, float]


def _rgb(code: int) -> Colour:
    return (code >> 16 & 255) / 255, (code >> 8 & 255) / 255, (code & 255) / 255


BG = _rgb(0x000000)
REST_LINE = _rgb(0x1C3038)  # outlines that are always lit
LINE = _rgb(0x2B4851)       # fill under a finger and of a modifier that waits for the next key
DIM_MIST = _rgb(0x7A8C8C)   # second symbol in the corner of a key
MIST = _rgb(0xA9BDBB)       # labels, keys, the status ribbon
BONE = _rgb(0xF3E6CC)       # values, and the letter on a pressed key
DIM_BRASS = _rgb(0x7A5A20)  # slider at rest, pen strips
BRASS = _rgb(0xF2B441)      # chosen, on, under a finger
SEA = _rgb(0x46C7A8)        # charging, working
EMBER = _rgb(0xF2603F)      # muted, warnings; always with the word
