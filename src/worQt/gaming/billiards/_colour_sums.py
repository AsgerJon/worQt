"""
The '_colour_sums' module reckons with colours as they are written,
'#rrggbb': their parts, a mix of two, how bright one is and how plainly
one shows on another, and one changed no further than it takes to be
read on a ground or told from another colour.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

#  Into how many steps the way from a colour to black or to white is cut.
_STEPS = 100
#  How much a difference in red, in green and in blue tells to the eye.
_TELLING = (0.30, 0.59, 0.11)


def partsOf(colour: str) -> tuple[int, int, int]:
  """The 'partsOf' function returns the red, green and blue of 'colour',
  nought to 255."""
  red, green, blue = (int(colour[k:k + 2], 16) for k in (1, 3, 5))
  return red, green, blue


def mixedOf(colour: str, other: str, share: float) -> str:
  """The 'mixedOf' function returns 'colour' with 'share' of 'other' in
  it, nought to one, part by part."""
  return '#%02x%02x%02x' % tuple(
    round(part + (to - part) * share)
    for part, to in zip(partsOf(colour), partsOf(other)))


def brightnessOf(colour: str) -> float:
  """The 'brightnessOf' function returns how much light a screen sends
  for 'colour', nought for black and one for white."""
  light = [part / 255.0 for part in partsOf(colour)]
  red, green, blue = (part / 12.92 if part <= 0.04045
                      else ((part + 0.055) / 1.055) ** 2.4
                      for part in light)
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrastOf(colour: str, other: str) -> float:
  """The 'contrastOf' function returns how plainly 'colour' shows on
  'other', or 'other' on it: one for the same, 21 for black on white; a
  text is easily read from about 4.5 on (the web's measure, WCAG)."""
  dim, bright = sorted((brightnessOf(colour), brightnessOf(other)))
  return (bright + 0.05) / (dim + 0.05)


def farOf(colour: str, other: str) -> float:
  """The 'farOf' function returns how far 'colour' is from 'other' to
  the eye, about: nought for the same, 255 from black to white."""
  return math.sqrt(sum(told * (a - b) ** 2 for told, a, b in zip(
    _TELLING, partsOf(colour), partsOf(other))))


def readableOf(colour: str, ground: str, least: float) -> str:
  """The 'readableOf' function returns 'colour', or, where it shows on
  the dark 'ground' less plainly than 'least' ('contrastOf'), the
  nearest paler one that does; none does on too light a ground, which
  raises."""
  for step in range(_STEPS + 1):
    paler = mixedOf(colour, '#ffffff', step / _STEPS)
    if contrastOf(paler, ground) >= least:
      return paler
  raise ValueError('nothing is paler than %s by %s' % (ground, least))


def apartOf(colour: str, other: str, least: float) -> str:
  """The 'apartOf' function returns 'colour', or, where it is nearer to
  'other' than 'least' ('farOf'), the nearest darker or paler one that
  is not: the way it differs already, a colour just as light as the
  other darker unless both are dark; and the other way where there is
  no room for it that way."""
  mine, its = brightnessOf(colour), brightnessOf(other)
  darker = mine < its or (mine == its and mine > 0.18)
  ends = ('#000000', '#ffffff') if darker else ('#ffffff', '#000000')
  return next(shade for shade in (
    mixedOf(colour, end, step / _STEPS)
    for end in ends for step in range(_STEPS + 1))
    if farOf(shade, other) >= least)
