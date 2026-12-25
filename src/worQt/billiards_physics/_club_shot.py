"""
ClubShot is a shot a player can lay out at a table and watch.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch

from ._measures import CUSHIONS, DIAMOND, LENGTH, RADIUS, REACH, WIDTH

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor

#  How far off its middle a tip may meet a ball, in radii: further out
#  it slides off.
MISCUE = 0.6


class ClubShot:
  """
  ClubShot is a shot a player can lay out at a table and watch (the
  user: "ask some really good questions that I can settle by dipping
  down to the local billards club"). Places are told in diamonds,
  counted from one corner of the table: 'across' from the long cushion
  there, nought to four, and 'along' from the short one, nought to
  eight, each from the cushion's nose.

  'places' is where the balls lie, the cue ball first. 'aim' is where
  the cue ball is sent: a point, (across, along), which its middle
  runs at; or another ball, (its number, how thick it is hit, above
  nought for the thinnest to one for full, -1 for its left side as the
  player looks and 1 for its right). 'speed' is how fast the cue ball
  leaves the tip, in m/s. 'high' and 'side' are where the tip meets
  it, above its middle and to the right of it as the player looks, in
  radii.

  There is no cue in this research: a level stick is taken, which
  gives the ball its speed along the aim and the spin of a tip that
  far off the middle, two and a half times the offset times the speed
  over the radius. 'balls' is the table as struck, for a table to
  play; 'words' is the shot as a player is told it.
  """

  __slots__ = ('__shot_name__', '__shot_places__', '__shot_aim__',
               '__shot_speed__', '__shot_high__', '__shot_side__')

  def __init__(self, name: str, places: tuple, aim: tuple, speed: float,
               high: float = 0.0, side: float = 0.0) -> None:
    """The '__init__' method keeps the shot. It raises for a ball not
    on the cloth, two balls in one place, an aim that is no point and
    no other ball, a hit not above nought or over full, a speed not
    above nought, and a tip so far off the middle that it miscues."""
    places = tuple((float(across), float(along))
                   for across, along in places)
    if not places:
      raise ValueError('a shot has a cue ball')
    for across, along in places:
      x, y = across * DIAMOND, along * DIAMOND
      if not (REACH <= x <= WIDTH - REACH and REACH <= y <= LENGTH - REACH):
        raise ValueError('no ball lies at %r across, %r along'
                         % (across, along))
    for one in range(len(places)):
      for other in range(one + 1, len(places)):
        gap = math.hypot(places[one][0] - places[other][0],
                         places[one][1] - places[other][1])
        if gap * DIAMOND < 2.0 * RADIUS:
          raise ValueError('balls %d and %d lie in each other'
                           % (one + 1, other + 1))
    aim = tuple(float(value) for value in aim)
    if len(aim) == 3:
      ball, thick, hand = aim
      if ball != int(ball) or not 1 <= int(ball) < len(places):
        raise ValueError('the cue ball is sent at another ball, not %r'
                         % (aim[0],))
      if not 0.0 < thick <= 1.0 or hand not in (-1.0, 1.0):
        raise ValueError('a ball is hit above nought to full, on its '
                         'left (-1) or its right (1), not %r, %r'
                         % (thick, hand))
    elif len(aim) != 2 or aim == places[0]:
      raise ValueError('an aim is a point or a ball, not %r' % (aim,))
    if speed <= 0.0:
      raise ValueError('a shot has a speed above nought, not %r'
                       % (speed,))
    if math.hypot(high, side) > MISCUE:
      raise ValueError('a tip %r high and %r to the side miscues'
                       % (high, side))
    self.__shot_name__ = name
    self.__shot_places__ = places
    self.__shot_aim__ = aim
    self.__shot_speed__ = float(speed)
    self.__shot_high__ = float(high)
    self.__shot_side__ = float(side)

  def name(self, ) -> str:
    """The 'name' method returns the shot's name."""
    return self.__shot_name__

  def places(self, ) -> tuple:
    """The 'places' method returns where the balls lie, the cue ball
    first, each (across, along) in diamonds."""
    return self.__shot_places__

  def speed(self, ) -> float:
    """The 'speed' method returns how fast the cue ball leaves the
    tip, in m/s."""
    return self.__shot_speed__

  def tip(self, ) -> tuple[float, float]:
    """The 'tip' method returns where the tip meets the cue ball:
    above its middle and to the right of it, in radii."""
    return self.__shot_high__, self.__shot_side__

  def heading(self, turn: float = 0.0) -> float:
    """The 'heading' method returns the way the cue ball is sent, in
    radians from across the table towards along it, turned 'turn'
    further to the player's left."""
    x, y = self.__shot_places__[0]
    aim = self.__shot_aim__
    if len(aim) == 2:
      return math.atan2(aim[1] - y, aim[0] - x) + turn
    ball, thick, hand = aim
    toX, toY = self.__shot_places__[int(ball)]
    apart = math.hypot(toX - x, toY - y) * DIAMOND
    past = (1.0 - thick) * 2.0 * RADIUS
    return math.atan2(toY - y, toX - x) - hand * math.asin(
      past / apart) + turn

  def balls(self, pace: float = 1.0, lift: float = 0.0, shift: float = 0.0,
            turn: float = 0.0) -> Tensor:
    """The 'balls' method returns the table as struck, a row to a
    ball, (x, y, vx, vy, wx, wy, wz): the cue ball leaving the tip,
    the others at rest. The stroke may be told a little off: 'pace'
    times as fast, the tip 'lift' higher and 'shift' further right, in
    radii, the aim turned 'turn' radians to the player's left."""
    way = self.heading(turn)
    speed = self.__shot_speed__ * pace
    vx, vy = speed * math.cos(way), speed * math.sin(way)
    roll = 2.5 * (self.__shot_high__ + lift) / RADIUS
    spin = 2.5 * (self.__shot_side__ + shift) * speed / RADIUS
    rows = [(across * DIAMOND, along * DIAMOND, 0.0, 0.0, 0.0, 0.0, 0.0)
            for across, along in self.__shot_places__]
    rows[0] = rows[0][0:2] + (vx, vy, -roll * vy, roll * vx, spin)
    return torch.tensor(rows)

  def spinWord(self, ) -> str:
    """The 'spinWord' method returns what the side is at the first
    cushion the aim runs at, 'running' or 'reverse'; nothing where
    there is no side, or where the cue ball is sent at a ball."""
    side = self.__shot_side__
    if side == 0.0 or len(self.__shot_aim__) == 3:
      return ''
    x, y = (value * DIAMOND for value in self.__shot_places__[0])
    way = self.heading()
    vx, vy = math.cos(way), math.sin(way)
    first, soonest = None, math.inf
    for _, (nx, ny), along in CUSHIONS:
      into = -(vx * nx + vy * ny)
      if into <= 1e-9:
        continue
      when = (x * nx + y * ny - along - REACH) / into
      if when < soonest:
        first, soonest = (nx, ny), when
    #  Running side turns the ball the way it rolls along the cushion:
    #  for a ball going along the cushion's line, below nought.
    along = vx * first[1] - vy * first[0]
    return 'running' if side * along < 0.0 else 'reverse'

  def words(self, ) -> str:
    """The 'words' method returns the shot as a player is told it:
    where the balls lie, where the cue ball is sent, how hard, and
    where the tip meets it."""
    told = ['Cue ball at %s' % _placed(self.__shot_places__[0])]
    for number, place in enumerate(self.__shot_places__[1:], 2):
      told.append('ball %d at %s' % (number, _placed(place)))
    aim = self.__shot_aim__
    if len(aim) == 2:
      told.append('aimed at the point %s' % _placed(aim))
    else:
      told.append('aimed to hit ball %d %s on its %s side' % (
        int(aim[0]) + 1, _thick(aim[1]),
        'left' if aim[2] < 0.0 else 'right'))
    speed = self.__shot_speed__
    told.append('struck at %.1f m/s (it would cross the width of the '
                'table in %.1f s)' % (speed, WIDTH / speed))
    high, side = self.__shot_high__, self.__shot_side__
    height = ('at the height of its middle' if high == 0.0 else
              '%.2g of the radius %s its middle (%s)' % (
                abs(high), 'above' if high > 0.0 else 'below',
                'follow' if high > 0.0 else 'draw'))
    spin = self.spinWord()
    aside = ('no side' if side == 0.0 else '%.2g of the radius to the %s'
             '%s' % (abs(side), 'right' if side > 0.0 else 'left',
                     ' (%s side)' % spin if spin else ''))
    told.append('the tip %s, %s' % (height, aside))
    return '; '.join(told) + '.'


def _placed(place: tuple) -> str:
  """Returns a place in words, in diamonds."""
  return '%.3g across, %.3g along' % (place[0], place[1])


def _thick(thick: float) -> str:
  """Returns how thick a ball is hit, in a player's words."""
  named = {1.0: 'full', 0.75: 'three quarters full', 0.5: 'half full',
           0.25: 'a quarter full'}
  return named.get(thick, '%.2g full' % thick)
