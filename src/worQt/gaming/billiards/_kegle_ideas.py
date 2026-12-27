"""
KegleIdeas lists the keglebillard strokes a player would think of.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._candidate import Candidate
from ._carom_table import isParked

#  THE LIST (the builder's values; the user's to tune).
#  Where across the pins' cross a white is sent, mm off its middle,
#  square to the white's way.
ACROSS = (0.0, -41.0, 41.0, -82.0, 82.0, -123.0, 123.0)
#  Paces and points struck of a white sent straight at the pins: red
#  rolling, stopped or drawn, which is what keeps red out of the pins.
PACES = (2000.0, 1300.0, 3000.0)
TOPS = (0.0, 0.42, -0.35)
#  A white sent into the pins off one cushion: it has further to go.
BANK_ACROSS = (0.0, -60.0, 60.0)
BANK_PACES = (2500.0, 3500.0)
BANK_TOPS = (0.0, 0.42)
#  Red meeting both whites: paces and points struck.
RED_PACES = (1500.0, 2500.0)
#  A white simply hit, at every thickness, where the budget is not
#  used up by the strokes above: the thickness as a share of two radii
#  (the middle of the range first), then the paces with the points
#  struck.
THICKS = (0.4375, 0.1875, 0.6875, 0.0625, 0.3125, 0.5625, 0.8125, 0.9375)
THICK_STROKES = ((2500.0, 0.42), (2500.0, 0.0), (1500.0, 0.42),
                 (3500.0, 0.0))
#  Those thicknesses, on either side, in order: what lies next to a hit
#  here is a little thicker or thinner.
_IN_ORDER = tuple(sorted(sign * thick for thick in THICKS
                         for sign in (-1.0, 1.0)))
#  The thinnest cut a player would choose, as the cosine of the angle
#  between red's way and the white's.
THINNEST = 0.2
#  mm of air a ball's way keeps from a pin's body, as it is planned.
PIN_AIR = 4.0


class KegleIdeas:
  """
  KegleIdeas lists candidate strokes for a keglebillard position (red
  the cue ball) on the table 'kegle'. 'pinShots': each white sent at
  the pins' cross, straight ('ACROSS' its middle) or off one cushion
  (the cross's mirror image), red aimed at the ghost ball that sends
  the white that way; left out where the cut is thinner than
  'THINNEST', where a ball stands in the way, or where red itself would
  first run into a pin (a foul). 'redShots': red meeting one white and
  going on to the other (4 points), the thickness taken from where a
  rolling or a stopped red leaves the first white (the 30 degree rule
  and the tangent line), kept only where that way passes the other
  white within a ball's width and no pin stands in it.
  """

  def __init__(self, kegle: object, reach: float) -> None:
    self.kegle = kegle
    self.table = kegle.table
    self.radius = kegle.table.radius
    self.reach = reach
    self.pins = kegle.pinSpots()
    self.middle = kegle.middle()
    self.pinReach = self.radius + 0.5 * kegle.pinBody + PIN_AIR

  def candidates(self, balls: tuple, inHand: bool) -> list:
    """The 'candidates' method returns every candidate of 'balls', the
    ones a player thinks of first at the front; red 'inHand', only
    those meeting first a white it may (9.4: one on the middle line or
    past it, seen from red)."""
    straight = self.pinShots(balls, False)
    banked = self.pinShots(balls, True)
    reds = self.redShots(balls)
    listed = straight + reds + banked + self.thickShots(balls)
    if not inHand:
      return listed
    named = {ball.name: ball for ball in balls}
    middle = 0.5 * self.table.length
    side = 1.0 if named['red'].y > middle else -1.0
    return [candidate for candidate in listed
            if (named[candidate.ball].y - middle) * side <= 0.0]

  def thickShots(self, balls: tuple) -> list:
    """The 'thickShots' method returns the strokes that simply hit a
    white at each thickness of 'THICKS' on either side, as
    three-cushion's grid does: what comes of it the engine says."""
    named = {ball.name: ball for ball in balls}
    red = named['red']
    out = []
    if isParked(red.x, red.y):
      return out
    for pace, top in THICK_STROKES:
      for index, thick in enumerate(THICKS):
        for name in ('white', 'yellow'):
          white = named[name]
          other = named['yellow' if name == 'white' else 'white']
          if isParked(white.x, white.y):
            continue
          for sign in (1.0, -1.0):
            angle = self._thickAim(red, white, other, sign * thick)
            if angle is None:
              continue
            made = Candidate(angle, pace, top, 0.0, name, sign * thick,
                             '', '%s hit %+.2f, red %s' % (
                               name, sign * thick, 'rolling' if top > 0.2
                               else 'stopped'))
            made.cell = (('thick', name, pace, top),
                         _IN_ORDER.index(sign * thick))
            out.append(made)
    return out

  def _thickAim(self, red: object, white: object, other: object,
                thick: float) -> float | None:
    """Returns the way to send red at 'white', 'thick' (signed), or
    'None' where the other white or a pin stands in red's way."""
    dx, dy = white.x - red.x, white.y - red.y
    apart = math.hypot(dx, dy)
    share = 2.0 * self.radius * thick / max(apart, 1e-9)
    if abs(share) >= 1.0:
      return None
    angle = math.atan2(dy, dx) + math.asin(share)
    ax, ay = math.cos(angle), math.sin(angle)
    off = 2.0 * self.radius * thick
    run = (math.sqrt(max(apart * apart - off * off, 0.0))
           - math.sqrt(max(4.0 * self.radius ** 2 - off * off, 0.0)))
    if self._ballInWay(red.x, red.y, ax, ay, run, (other,)):
      return None
    if self._pinInWay(red.x, red.y, ax, ay, run):
      return None
    return angle

  def pinShots(self, balls: tuple, banked: bool) -> list:
    """The 'pinShots' method returns the strokes sending a white into
    the pins: straight, or 'banked' off one cushion."""
    named = {ball.name: ball for ball in balls}
    red = named['red']
    out = []
    paces = BANK_PACES if banked else PACES
    tops = BANK_TOPS if banked else TOPS
    for pace in paces:
      for top in tops:
        for name in ('white', 'yellow'):
          white = named[name]
          other = named['yellow' if name == 'white' else 'white']
          if isParked(white.x, white.y) or isParked(red.x, red.y):
            continue
          for cushion in (('left', 'right', 'foot', 'head') if banked
                          else ('',)):
            for across in (BANK_ACROSS if banked else ACROSS):
              found = self.pinAim(red, white, other, cushion, across)
              if found is None:
                continue
              angle, thick = found
              made = Candidate(angle, pace, top, 0.0, name, thick, cushion,
                               self._idea(name, thick, top, cushion,
                                          across))
              made.cell = (('pin', name, cushion, pace, top),
                           int(round(across / 41.0 if not banked
                                     else across / 60.0)))
              out.append(made)
    return out

  def pinAim(self, red: object, white: object, other: object,
             cushion: str, across: float) -> tuple | None:
    """The 'pinAim' method returns the way to send 'red' so 'white'
    leaves for the pins' cross, 'across' mm off its middle, straight or
    off 'cushion', and how thick the hit is; 'None' where a player
    would not think of it."""
    cx, cy = self.middle
    tx, ty = self._mirrored(cx, cy, cushion)
    dx, dy = tx - white.x, ty - white.y
    length = math.hypot(dx, dy)
    if length < 1.0:
      return None
    ux, uy = dx / length, dy / length
    tx, ty = tx - uy * across, ty + ux * across
    dx, dy = tx - white.x, ty - white.y
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    gx = white.x - 2.0 * self.radius * ux
    gy = white.y - 2.0 * self.radius * uy
    ax, ay = gx - red.x, gy - red.y
    run = math.hypot(ax, ay)
    if run < 1.0:
      return None
    ax, ay = ax / run, ay / run
    cut = ax * ux + ay * uy
    if cut < THINNEST:
      return None
    if not self._onCloth(gx, gy):
      return None
    if self._ballInWay(red.x, red.y, ax, ay, run, (other,)):
      return None
    if self._pinInWay(red.x, red.y, ax, ay, run):
      return None
    if cushion:
      leg = self._legTo(white.x, white.y, ux, uy, cushion)
      if leg is None:
        return None
      if self._ballInWay(white.x, white.y, ux, uy, leg, (other,)):
        return None
      if self._pinInWay(white.x, white.y, ux, uy, leg):
        return None
    elif self._ballInWay(white.x, white.y, ux, uy, length, (other,)):
      return None
    thick = (ax * uy - ay * ux)
    return math.atan2(ay, ax), thick

  def redShots(self, balls: tuple) -> list:
    """The 'redShots' method returns the strokes sending red off one
    white onto the other."""
    named = {ball.name: ball for ball in balls}
    red = named['red']
    out = []
    for name in ('white', 'yellow'):
      white = named[name]
      other = named['yellow' if name == 'white' else 'white']
      if any(isParked(ball.x, ball.y) for ball in (white, other, red)):
        continue
      for top in (0.42, 0.0):
        for step in range(-19, 20):
          thick = step / 20.0
          angle = self._caromAim(red, white, other, thick, top > 0.2)
          if angle is None:
            continue
          for pace in RED_PACES:
            made = Candidate(angle, pace, top, 0.0, name, thick, '',
                             'red off %s (%+.2f) onto the other white, %s'
                             % (name, thick, 'rolling' if top > 0.2
                                else 'centre'))
            made.cell = (('red', name, pace, top), step)
            out.append(made)
    return out

  def _caromAim(self, red: object, white: object, other: object,
                thick: float, rolling: bool) -> float | None:
    """Returns the way to send red at 'white', 'thick', if red, as the
    30 degree rule (rolling) or the tangent line (stopped) has it leave,
    then passes 'other' within a ball's width, no pin in its way."""
    dx, dy = white.x - red.x, white.y - red.y
    apart = math.hypot(dx, dy)
    share = 2.0 * self.radius * thick / max(apart, 1e-9)
    if abs(share) >= 1.0:
      return None
    angle = math.atan2(dy, dx) + math.asin(share)
    ax, ay = math.cos(angle), math.sin(angle)
    off = 2.0 * self.radius * thick
    run = (math.sqrt(max(apart * apart - off * off, 0.0))
           - math.sqrt(max(4.0 * self.radius ** 2 - off * off, 0.0)))
    if self._ballInWay(red.x, red.y, ax, ay, run, (other,)):
      return None
    if self._pinInWay(red.x, red.y, ax, ay, run):
      return None
    gx, gy = red.x + run * ax, red.y + run * ay
    ux, uy = (white.x - gx) / (2.0 * self.radius), (
      white.y - gy) / (2.0 * self.radius)
    along = ax * ux + ay * uy
    tx, ty = ax - along * ux, ay - along * uy
    if rolling:
      lx, ly = 5.0 / 7.0 * tx + 2.0 / 7.0 * ax, (5.0 / 7.0 * ty
                                                 + 2.0 / 7.0 * ay)
    else:
      lx, ly = tx, ty
    size = math.hypot(lx, ly)
    if size < 0.05:
      return None
    lx, ly = lx / size, ly / size
    far = (other.x - gx) * lx + (other.y - gy) * ly
    if far <= 0.0:
      return None
    beside = abs((other.x - gx) * ly - (other.y - gy) * lx)
    if beside > 2.0 * self.radius:
      return None
    if self._pinInWay(gx, gy, lx, ly, far):
      return None
    return angle

  def _mirrored(self, x: float, y: float, cushion: str) -> tuple:
    """Returns 'x', 'y' mirrored in the line a ball's middle turns at
    off 'cushion'; as it is for no cushion."""
    reach, table = self.reach, self.table
    if cushion == 'left':
      return 2.0 * reach - x, y
    if cushion == 'right':
      return 2.0 * (table.width - reach) - x, y
    if cushion == 'foot':
      return x, 2.0 * reach - y
    if cushion == 'head':
      return x, 2.0 * (table.length - reach) - y
    return x, y

  def _legTo(self, x: float, y: float, ux: float, uy: float,
             cushion: str) -> float | None:
    """Returns how far it is from 'x', 'y' along 'ux', 'uy' to the line
    of 'cushion', 'None' if it is not met on the cloth or lies at a
    pocket's mouth."""
    reach, table = self.reach, self.table
    if cushion == 'left':
      leg = (reach - x) / ux if ux < -1e-9 else -1.0
    elif cushion == 'right':
      leg = (table.width - reach - x) / ux if ux > 1e-9 else -1.0
    elif cushion == 'foot':
      leg = (reach - y) / uy if uy < -1e-9 else -1.0
    else:
      leg = (table.length - reach - y) / uy if uy > 1e-9 else -1.0
    if leg <= 0.0:
      return None
    hx, hy = x + leg * ux, y + leg * uy
    if not (reach - 1.0 <= hx <= table.width - reach + 1.0
            and reach - 1.0 <= hy <= table.length - reach + 1.0):
      return None
    for px, py in self.kegle.holes():
      if math.hypot(hx - px, hy - py) < 2.5 * self.radius + 40.0:
        return None
    return leg

  def _onCloth(self, x: float, y: float) -> bool:
    """Tells whether a ball's middle may be at 'x', 'y'."""
    reach, table = self.reach, self.table
    return (reach <= x <= table.width - reach
            and reach <= y <= table.length - reach)

  def _ballInWay(self, x: float, y: float, ax: float, ay: float,
                 run: float, others: tuple) -> bool:
    """Tells whether a ball of 'others' on the table stands within a
    ball's width of the way from 'x', 'y' along 'ax', 'ay' for 'run'."""
    for ball in others:
      if isParked(ball.x, ball.y):
        continue
      along = (ball.x - x) * ax + (ball.y - y) * ay
      if along <= 0.0 or along >= run:
        continue
      if abs((ball.x - x) * ay - (ball.y - y) * ax) < 2.0 * self.radius:
        return True
    return False

  def _pinInWay(self, x: float, y: float, ax: float, ay: float,
                run: float) -> bool:
    """Tells whether a pin stands in the way from 'x', 'y' along 'ax',
    'ay' for 'run' mm."""
    for px, py in self.pins:
      along = (px - x) * ax + (py - y) * ay
      if along <= -self.pinReach or along >= run + self.pinReach:
        continue
      if abs((px - x) * ay - (py - y) * ax) < self.pinReach:
        return True
    return False

  def _idea(self, name: str, thick: float, top: float, cushion: str,
            across: float) -> str:
    """Returns the stroke in a player's words."""
    roll = 'rolling' if top > 0.3 else ('stopped' if top > -0.1
                                        else 'drawn')
    cut = abs(thick)
    how = ('full' if cut < 0.2 else 'three quarter' if cut < 0.42
           else 'half ball' if cut < 0.6 else 'quarter ball'
           if cut < 0.8 else 'thin')
    if cushion:
      return '%s %s, off the %s cushion into the pins (%+.0f mm), red %s' % (
        name, how, cushion, across, roll)
    return '%s %s, straight into the pins (%+.0f mm), red %s' % (
      name, how, across, roll)
