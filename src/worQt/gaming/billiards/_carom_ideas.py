"""
CaromIdeas lists the three-cushion strokes a player would think of.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._candidate import Candidate

#  THE LIST (the builder's values, chosen on positions other than those
#  it was measured on; the user's to tune).
#  Thickness of the hit on the first ball, nought full, one a miss: the
#  ghost ball's middle that share of two radii off the line of middles.
THICKS = tuple((k + 0.5) / 12.0 for k in range(12))
#  The thicknesses between those, tried where the budget is not used up
#  (a ball hidden, a ghost ball out of reach).
FINER = tuple((k + 1.0) / 12.0 for k in range(11))
#  Paces, mm/s as a ball struck in the middle leaves: medium first, then
#  the user's own break pace, then soft. Nothing harder is thought of.
PACES = (3000.0, 4000.0, 2200.0)
#  Points struck: rolling, and a little above the middle.
TOPS = (0.42, 0.15)
#  English, a share of the radius to the shooter's right.
SIDES = (0.0, 0.4, -0.4)
#  Cushion first: where across the mirrored ghost ball to aim, in ball
#  widths off its middle (wider than a direct hit: the mirror is only a
#  guess of what the cushion does).
BANK_OFFSETS = (0.0, -0.5, 0.5, -1.0, 1.0, -1.5, 1.5)
BANK_PACES = (2200.0, 3000.0)
BANK_SIDES = (0.0, 0.4, -0.4)

_THICK_WORDS = ((0.2, 'full'), (0.42, 'three quarter'), (0.6, 'half ball'),
                (0.8, 'quarter ball'), (2.0, 'thin'))


class CaromIdeas:
  """
  CaromIdeas lists candidate strokes for a three-cushion position on
  'table', the way a player thinks of them. 'directs' has each
  object ball as the first ball, hit at every thickness of 'THICKS' on
  either side (the aim at the ghost ball), at the paces 'PACES', struck
  at 'TOPS' and 'SIDES'; a ghost ball the third ball stands in the way
  of is left out. 'finer' has the thicknesses between. 'banks' has the
  cue ball going off one cushion first,
  aimed at the ghost ball's mirror image in the line the ball's middle
  turns at, 'reach' in front of the nose. Both come in an order that
  leaves a fair spread whenever the list is cut short: the most natural
  strokes of every thickness first.
  """

  def __init__(self, table: object, reach: float) -> None:
    self.table = table
    self.radius = table.radius
    self.reach = reach
    self.thicks = THICKS
    self.paces = PACES
    self.tops = TOPS
    self.sides = SIDES

  def directs(self, balls: tuple, cue: str, firsts: tuple) -> list:
    """The 'directs' method returns the direct candidates of 'balls'
    for the ball 'cue', the first ball one of 'firsts'."""
    return self._directs(balls, cue, firsts, self.thicks)

  def finer(self, balls: tuple, cue: str, firsts: tuple) -> list:
    """The 'finer' method returns the direct candidates at the
    thicknesses between those of 'directs'."""
    return self._directs(balls, cue, firsts, FINER)

  def _directs(self, balls: tuple, cue: str, firsts: tuple,
               thicks: tuple) -> list:
    """Returns the direct candidates at the thicknesses 'thicks'."""
    named = {ball.name: ball for ball in balls}
    me = named[cue]
    out = []
    for pace in self.paces:
      for top in self.tops:
        for side in self.sides:
          for name in firsts:
            target = named[name]
            others = [ball for ball in balls
                      if ball.name not in (cue, name)]
            for thick in thicks:
              for sign in (1.0, -1.0):
                angle = self.aimOf(me, target, sign * thick, others)
                if angle is None:
                  continue
                made = Candidate(angle, pace, top, side, name,
                                 sign * thick, '', self._idea(
                                   name, sign * thick, top, side, ''))
                made.cell = ((name, pace, top, side),
                             int(round(sign * thick * 24.0)))
                out.append(made)
    return out

  def banks(self, balls: tuple, cue: str, firsts: tuple) -> list:
    """The 'banks' method returns the cushion first candidates of
    'balls' for the ball 'cue'."""
    named = {ball.name: ball for ball in balls}
    me = named[cue]
    out = []
    for pace in BANK_PACES:
      for side in BANK_SIDES:
        for name in firsts:
          target = named[name]
          others = [ball for ball in balls if ball.name not in (cue, name)]
          for cushion in ('left', 'right', 'foot', 'head'):
            for offset in BANK_OFFSETS:
              angle = self.bankOf(me, target, cushion, offset, others)
              if angle is None:
                continue
              out.append(Candidate(angle, pace, 0.42, side, name, offset,
                                   cushion, self._idea(name, offset, 0.42,
                                                       side, cushion)))
    return out

  def aimOf(self, me: object, target: object, thick: float,
            others: list) -> float | None:
    """The 'aimOf' method returns the way to send 'me' to hit 'target'
    'thick' (signed: above nought the cue ball passes on its left), or
    'None' where one of 'others' stands in the way."""
    dx, dy = target.x - me.x, target.y - me.y
    apart = math.hypot(dx, dy)
    share = 2.0 * self.radius * thick / max(apart, 1e-9)
    if abs(share) >= 1.0:
      return None
    angle = math.atan2(dy, dx) + math.asin(share)
    off = 2.0 * self.radius * thick
    run = (math.sqrt(max(apart * apart - off * off, 0.0))
           - math.sqrt(max(4.0 * self.radius * self.radius - off * off,
                           0.0)))
    if self._blocked(me.x, me.y, angle, run, others):
      return None
    return angle

  def bankOf(self, me: object, target: object, cushion: str,
             offset: float, others: list) -> float | None:
    """The 'bankOf' method returns the way to send 'me' off 'cushion'
    first onto 'target', aimed 'offset' ball widths off the middle of
    its mirror image; 'None' where the cushion is not met on the cloth
    or a ball stands in the way of the first leg."""
    reach, table = self.reach, self.table
    if cushion == 'left':
      mx, my = 2.0 * reach - target.x, target.y
    elif cushion == 'right':
      mx, my = 2.0 * (table.width - reach) - target.x, target.y
    elif cushion == 'foot':
      mx, my = target.x, 2.0 * reach - target.y
    else:
      mx, my = target.x, 2.0 * (table.length - reach) - target.y
    dx, dy = mx - me.x, my - me.y
    apart = math.hypot(dx, dy)
    share = 2.0 * self.radius * offset / max(apart, 1e-9)
    if abs(share) >= 1.0:
      return None
    angle = math.atan2(dy, dx) + math.asin(share)
    ax, ay = math.cos(angle), math.sin(angle)
    if cushion == 'left':
      run = (reach - me.x) / ax if ax < -1e-9 else -1.0
    elif cushion == 'right':
      run = (table.width - reach - me.x) / ax if ax > 1e-9 else -1.0
    elif cushion == 'foot':
      run = (reach - me.y) / ay if ay < -1e-9 else -1.0
    else:
      run = (table.length - reach - me.y) / ay if ay > 1e-9 else -1.0
    if run <= 0.0:
      return None
    hx, hy = me.x + run * ax, me.y + run * ay
    if not (reach - 1.0 <= hx <= table.width - reach + 1.0
            and reach - 1.0 <= hy <= table.length - reach + 1.0):
      return None
    if self._blocked(me.x, me.y, angle, run, others + [target]):
      return None
    return angle

  def _blocked(self, x: float, y: float, angle: float, run: float,
               others: list) -> bool:
    """Tells whether a ball of 'others' stands within a ball's width of
    the way from 'x', 'y' along 'angle' for 'run' mm."""
    ax, ay = math.cos(angle), math.sin(angle)
    for ball in others:
      along = (ball.x - x) * ax + (ball.y - y) * ay
      if along <= 0.0 or along >= run:
        continue
      off = abs((ball.x - x) * ay - (ball.y - y) * ax)
      if off < 2.0 * self.radius:
        return True
    return False

  def _idea(self, name: str, thick: float, top: float, side: float,
            cushion: str) -> str:
    """Returns the stroke in a player's words."""
    how = next(word for limit, word in _THICK_WORDS if abs(thick) < limit)
    hand = 'left' if thick > 0.0 else 'right'
    roll = 'rolling' if top > 0.3 else ('above centre' if top > 0.05
                                        else 'centre')
    if side == 0.0:
      english = 'no English'
    elif cushion:
      english = '%s English' % ('right' if side > 0.0 else 'left')
    else:
      english = '%s English' % ('running' if side * thick < 0.0
                                else 'reverse')
    if cushion:
      return '%s cushion first onto %s (%+.1f), %s, %s' % (
        cushion, name, thick, roll, english)
    return '%s %s on its %s, %s, %s' % (name, how, hand, roll, english)
