"""
The shots the tables are asked to play: every one a player can lay out
on whole diamonds.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from ._club_shot import ClubShot

#  A ball alone, sent into the long cushion at 0 across: where it
#  lies, the point it is aimed at, and a word for the lay.
_ALONE = (((1.0, 1.0), (0.0, 1.5), 'steep, near'),
          ((1.0, 1.0), (0.0, 2.0), 'at 45 degrees, near'),
          ((2.0, 1.0), (0.0, 3.0), 'at 45 degrees, far'),
          ((1.0, 1.0), (0.0, 3.0), 'shallow, near'))
#  The cue ball sent up the middle of the table onto a second ball: how
#  thick the second is hit, on its right side.
_ONTO = ((0.25, 'a quarter full'), (0.5, 'half full'),
         (0.75, 'three quarters full'))
#  The strokes: the tip above the middle and to the right of it, in
#  radii, and the speeds, a medium stroke and a firm one, in m/s.
_HEIGHTS = ((0.3, 'follow'), (0.0, 'centre'), (-0.3, 'draw'))
_SIDES = ((0.3, 'right'), (0.0, 'no side'), (-0.3, 'left'))
_SPEEDS = (2.0, 3.5)


def clubShots() -> tuple[ClubShot, ...]:
  """The 'clubShots' function returns the shots the tables are asked
  to play, each laid out on whole diamonds: a ball alone into a long
  cushion, steep, at 45 degrees from near and from far, and shallow;
  and the cue ball up the middle of the table onto a second ball, a
  quarter, half and three quarters full. Each is struck with follow,
  at the middle and with draw, with side either way and without,
  medium and firm."""
  shots = []
  for speed in _SPEEDS:
    for high, height in _HEIGHTS:
      for side, hand in _SIDES:
        stroke = '%.1f m/s, %s, %s' % (speed, height, hand)
        for place, aim, lay in _ALONE:
          shots.append(ClubShot('alone, %s: %s' % (lay, stroke),
                                (place,), aim, speed, high, side))
        for thick, hit in _ONTO:
          shots.append(ClubShot(
            'onto a ball, %s: %s' % (hit, stroke),
            ((2.0, 1.0), (2.0, 3.0)), (1.0, thick, 1.0), speed, high,
            side))
  return tuple(shots)
