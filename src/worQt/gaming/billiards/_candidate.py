"""
Candidate is a stroke as meant, and how the opponent thought of it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math


class Candidate:
  """
  Candidate is a stroke as meant: the way the cue ball leaves, 'angle'
  in radians on the table; 'speed' in mm/s as a ball struck in the
  middle leaves; the point struck, 'top' and 'side', shares of the
  radius. And how it was thought of: the ball it meets first, 'ball';
  how thick, 'thick', nought full, one a miss, above nought with the
  cue ball passing on the object ball's left; the cushion it goes off
  first, 'via', empty for a direct hit; and an 'idea' in words.

  'rating' is filled in by the opponent: the share of its neighbours in
  aim, pace and point struck that score (three-cushion) or their mean
  points (keglebillard); 'asMeant' what it makes struck exactly;
  'tried' how many neighbours were played, 'total' what they made in
  all and 'fouls' how many were fouls; 'cell' is its place in the list
  it came from, by which its neighbours there are found, 'prior' what
  those promise, and 'place' where red in hand is put down for it.
  """

  __slots__ = ('angle', 'speed', 'top', 'side', 'ball', 'thick', 'via',
               'idea', 'rating', 'asMeant', 'tried', 'total', 'fouls',
               'cell', 'prior', 'place')

  def __init__(self, angle: float, speed: float, top: float, side: float,
               ball: str, thick: float, via: str, idea: str) -> None:
    self.angle = angle
    self.speed = speed
    self.top = top
    self.side = side
    self.ball = ball
    self.thick = thick
    self.via = via
    self.idea = idea
    self.rating = 0.0
    self.asMeant = 0.0
    self.tried = 0
    self.total = 0.0
    self.fouls = 0
    self.cell = None
    self.prior = 0.0
    self.place = None

  def stroke(self, ) -> tuple:
    """The 'stroke' method returns angle, speed, top and side."""
    return self.angle, self.speed, self.top, self.side

  def moved(self, aim: float, pace: float, top: float,
            side: float) -> tuple:
    """The 'moved' method returns the stroke with its aim off by 'aim'
    degrees, its speed by the share 'pace' and its point struck by 'top'
    and 'side' radii: a neighbour."""
    return (self.angle + math.radians(aim), self.speed * (1.0 + pace),
            self.top + top, self.side + side)

  def unnatural(self, ) -> float:
    """The 'unnatural' method returns how far the stroke is from the
    neutral one, a soft rolling ball without English: nought for it,
    about one for a hard stroke at the edge of the tip's hold."""
    hard = max(self.speed - 1500.0, 0.0) / 3500.0
    english = abs(self.side) / 0.6
    low = max(0.4 - self.top, 0.0) / 1.0
    return 0.5 * hard + 0.35 * english + 0.15 * low

  def row(self, ) -> dict:
    """The 'row' method returns the candidate as plain values."""
    return {'angle': round(math.degrees(self.angle) % 360.0, 3),
            'speed': round(self.speed, 1), 'top': round(self.top, 3),
            'side': round(self.side, 3), 'ball': self.ball,
            'thick': round(self.thick, 4), 'via': self.via,
            'idea': self.idea, 'rating': round(self.rating, 3),
            'asMeant': self.asMeant, 'tried': self.tried,
            'fouls': self.fouls}
