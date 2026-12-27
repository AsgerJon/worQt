"""
CaromIdeas lists the three-cushion strokes a player would think of.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

from ._candidate import Candidate
from ._race_plan import RacePlan

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._carom_table import Ball, CaromTable

#  THE LIST (the builder's values, chosen on positions other than those
#  it was measured on; the user's to tune). The paces and the points
#  struck are the engine's own ('RacePlan').
#  Thickness of the hit on the first ball, nought full, one a miss: the
#  ghost ball's middle that share of two radii off the line of middles.
#  Thin before full: of the thin hits most score, so a list cut short
#  holds the best.
THICKS = tuple((k + 0.5) / 12.0 for k in range(11, -1, -1))
#  English, a share of the radius to the shooter's right.
SIDES = (0.0, 0.4, -0.4)
#  Cushion first, and two cushions first: where across the mirrored
#  ghost ball to aim, in ball widths off its middle (wider than a direct
#  hit: the mirror is only a guess of what the cushion does), always
#  rolling.
BANK_OFFSETS = (0.0, -0.5, 0.5, -1.0, 1.0, -1.5, 1.5)
DOUBLE_OFFSETS = (0.0, -0.75, 0.75, -1.5, 1.5)
BANK_TOP = 0.42
#  The cushions, by name, and how near one, in mm, the cue ball may lie
#  and still be sent off it first.
_CUSHIONS = ('left', 'right', 'foot', 'head')
_LEAST_RUN = 1.0

_THICK_WORDS = ((0.2, 'full'), (0.42, 'three quarter'), (0.6, 'half ball'),
                (0.8, 'quarter ball'), (2.0, 'thin'))


class CaromIdeas:
  """
  CaromIdeas lists candidate strokes for a three-cushion position on
  'table', the way a player thinks of them, at the paces and heights of
  'plan' (the plan of the engine as before, if none is given).
  'directs' has each object ball as the first ball, hit at every
  thickness of 'THICKS' the plan has on either side (the aim at the
  ghost ball), struck with each English of 'SIDES'; a ghost ball the
  third ball stands in the way of is left out. 'banks' has the cue ball
  going off one cushion first, aimed at the ghost ball's mirror image in
  the line the ball's middle turns at, 'reach' in front of the nose;
  'doubles' off two, aimed at the image of that image.
  Each comes in an order that leaves the best whenever the list is cut
  short: rolling strokes before others, without English first, and thin
  hits before full ones.

  A candidate's 'cell' is its place in the list: the ball, the cushions
  before it, pace, top and side; and a number, one more for the next
  thicker or thinner of the kind.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, table: CaromTable, reach: float,
               plan: RacePlan = None) -> None:
    """The '__init__' method keeps the 'table', how far from a cushion's
    nose a ball's middle turns, 'reach', and the 'plan'."""
    self.table = table
    self.radius = table.radius
    self.reach = reach
    self.plan = RacePlan.named('classic') if plan is None else plan

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def listed(self, balls: tuple[Ball, ...], cue: str,
             opening: bool) -> tuple[list[Candidate], list[Candidate]]:
    """The 'listed' method returns every candidate of 'balls' for the
    ball 'cue', the direct ones and those off a cushion first: at an
    'opening' the direct hits on red alone, for the rules ask red to be
    met first, and those at the plan's hardest pace too."""
    if opening:
      paces = dict.fromkeys((*self.plan.paces, self.plan.hardest))
      return self.directs(balls, cue, ('red',), tuple(paces)), []
    firsts = tuple(ball.name for ball in balls if ball.name != cue)
    return (self.directs(balls, cue, firsts),
            self.banks(balls, cue, firsts)
            + self.doubles(balls, cue, firsts))

  def directs(self, balls: tuple[Ball, ...], cue: str,
              firsts: tuple[str, ...],
              paces: tuple[float, ...] = None) -> list[Candidate]:
    """The 'directs' method returns the direct candidates of 'balls'
    for the ball 'cue', the first ball one of 'firsts', at each of
    'paces', the plan's own if none are given."""
    named = {ball.name: ball for ball in balls}
    me, aims = named[cue], []
    for name in firsts:
      others = [ball for ball in balls if ball.name not in (cue, name)]
      for thick in THICKS:
        if thick < self.plan.fullest:
          continue
        for hit in (thick, -thick):
          angle = self.aimOf(me, named[name], hit, others)
          if angle is not None:
            aims.append((name, hit, angle))
    out = []
    for top in self.plan.tops:
      for pace in self.plan.paces if paces is None else paces:
        for side in SIDES:
          for name, hit, angle in aims:
            out.append(Candidate(angle, pace, top, side, name, hit, '',
                                 self._idea(name, hit, top, side, '')))
            out[-1].cell = ((name, '', pace, top, side),
                            math.floor(12.0 * hit))
    return out

  def banks(self, balls: tuple[Ball, ...], cue: str,
            firsts: tuple[str, ...]) -> list[Candidate]:
    """The 'banks' method returns the candidates of 'balls' for the
    ball 'cue' off one cushion first."""
    named = {ball.name: ball for ball in balls}
    me, aims = named[cue], []
    for name in firsts:
      others = [ball for ball in balls if ball.name not in (cue, name)]
      for cushion in _CUSHIONS:
        for offset in BANK_OFFSETS:
          angle = self.bankOf(me, named[name], cushion, offset, others)
          if angle is not None:
            aims.append((name, (cushion,), offset,
                         sorted(BANK_OFFSETS).index(offset), angle))
    return self._offCushions(aims, self.plan.bankPaces)

  def doubles(self, balls: tuple[Ball, ...], cue: str,
              firsts: tuple[str, ...]) -> list[Candidate]:
    """The 'doubles' method returns the candidates of 'balls' for the
    ball 'cue' off two cushions first, 'via' the first of them."""
    named = {ball.name: ball for ball in balls}
    me, aims = named[cue], []
    others = [ball for ball in balls if ball.name != cue]
    for name in firsts:
      for one in _CUSHIONS:
        for two in _CUSHIONS:
          if one == two:
            continue
          for offset in DOUBLE_OFFSETS:
            angle = self.doubleOf(me, named[name], (one, two), offset,
                                  others)
            if angle is not None:
              aims.append((name, (one, two), offset,
                           sorted(DOUBLE_OFFSETS).index(offset), angle))
    return self._offCushions(aims, self.plan.doublePaces)

  def aimOf(self, me: Ball, target: Ball, thick: float,
            others: list[Ball]) -> float | None:
    """The 'aimOf' method returns the way to send 'me' to hit 'target'
    'thick' (signed: above nought the cue ball passes on its left), or
    'None' where one of 'others' stands in the way."""
    angle = self._acrossOf(target.x - me.x, target.y - me.y, thick)
    if angle is None:
      return None
    apart = math.hypot(target.x - me.x, target.y - me.y)
    off = 2.0 * self.radius * thick
    run = (math.sqrt(max(apart * apart - off * off, 0.0))
           - math.sqrt(max(4.0 * self.radius * self.radius - off * off,
                           0.0)))
    if self._blocked(me.x, me.y, angle, run, others):
      return None
    return angle

  def bankOf(self, me: Ball, target: Ball, cushion: str, offset: float,
             others: list[Ball]) -> float | None:
    """The 'bankOf' method returns the way to send 'me' off 'cushion'
    first onto 'target', aimed 'offset' ball widths off the middle of
    its mirror image; 'None' where the cushion is not met on the cloth
    or a ball stands in the way of the first leg."""
    reach, table = self.reach, self.table
    mx, my = self._mirrored(target.x, target.y, cushion)
    angle = self._acrossOf(mx - me.x, my - me.y, offset)
    if angle is None:
      return None
    ax, ay = math.cos(angle), math.sin(angle)
    run = self._runsOf(me, ax, ay).get(cushion, -1.0)
    if run <= 0.0:
      return None
    hx, hy = me.x + run * ax, me.y + run * ay
    if not (reach - 1.0 <= hx <= table.width - reach + 1.0
            and reach - 1.0 <= hy <= table.length - reach + 1.0):
      return None
    if self._blocked(me.x, me.y, angle, run, others + [target]):
      return None
    return angle

  def doubleOf(self, me: Ball, target: Ball, cushions: tuple[str, str],
               offset: float, others: list[Ball]) -> float | None:
    """The 'doubleOf' method returns the way to send 'me' off the two
    'cushions', in that order, onto 'target', aimed 'offset' ball widths
    off the middle of its image mirrored in the second and then in the
    first; 'None' where another cushion is met before the first, the
    ball lies at it already, or one of 'others', all the balls but 'me',
    stands in the way of the first leg."""
    one, two = cushions
    mx, my = self._mirrored(*self._mirrored(target.x, target.y, two), one)
    angle = self._acrossOf(mx - me.x, my - me.y, offset)
    if angle is None:
      return None
    runs = self._runsOf(me, math.cos(angle), math.sin(angle))
    met = min(runs, key=runs.get)
    if met != one or runs[met] < _LEAST_RUN:
      return None
    if self._blocked(me.x, me.y, angle, runs[met], others):
      return None
    return angle

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _offCushions(self, aims: list, paces: tuple) -> list[Candidate]:
    """Returns the cushion first candidates of 'aims', (ball, cushions,
    offset, its place among the offsets, angle), rolling, at each of
    'paces' and with each English."""
    out = []
    for pace in paces:
      for side in SIDES:
        for name, cushions, offset, place, angle in aims:
          way = ' then '.join(cushions)
          out.append(Candidate(
            angle, pace, BANK_TOP, side, name, offset, cushions[0],
            self._idea(name, offset, BANK_TOP, side, way)))
          out[-1].cell = ((name, way, pace, BANK_TOP, side), place)
    return out

  def _acrossOf(self, dx: float, dy: float,
                across: float) -> float | None:
    """Returns the way that passes a middle 'dx', 'dy' off by 'across'
    ball widths, on its left above nought; 'None' if it lies nearer."""
    share = 2.0 * self.radius * across / max(math.hypot(dx, dy), 1e-9)
    if abs(share) >= 1.0:
      return None
    return math.atan2(dy, dx) + math.asin(share)

  def _mirrored(self, x: float, y: float, cushion: str) -> tuple:
    """Returns 'x', 'y' mirrored in the line a ball's middle turns at
    by 'cushion'."""
    reach, table = self.reach, self.table
    if cushion == 'left':
      return 2.0 * reach - x, y
    if cushion == 'right':
      return 2.0 * (table.width - reach) - x, y
    if cushion == 'foot':
      return x, 2.0 * reach - y
    return x, 2.0 * (table.length - reach) - y

  def _runsOf(self, me: Ball, ax: float, ay: float) -> dict[str, float]:
    """Returns how far 'me' goes along 'ax', 'ay' to the line it turns
    at by each cushion it is sent towards."""
    reach, table, runs = self.reach, self.table, {}
    if ax < -1e-9:
      runs['left'] = (reach - me.x) / ax
    if ax > 1e-9:
      runs['right'] = (table.width - reach - me.x) / ax
    if ay < -1e-9:
      runs['foot'] = (reach - me.y) / ay
    if ay > 1e-9:
      runs['head'] = (table.length - reach - me.y) / ay
    return runs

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
