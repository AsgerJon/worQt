"""
The predictions the learned table is taught by, round by round, each
with who says so.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch

from ._mathavan_table import MATHAVAN
from ._measures import GRAVITY, RADIUS
from ._prediction import Prediction

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor

  from ._physics import Physics

#  Who says so.
USER = 'the user, at the table'
BOOKS = 'the literature'
MATHAVAN_2010 = 'Mathavan, Jackson and Parkin 2010'
ENGINE = "the game's engine, after Alciatore"


def predictions(last: int) -> tuple[Prediction, ...]:
  """The 'predictions' function returns the predictions of the rounds
  up to and with round 'last': round 0 the cloth, 1 two balls meeting,
  2 the cushion as the literature has it, 3 the cushion as the user
  has seen it."""
  rounds = (_cloth, _balls, _cushionByTheBook, _cushionAsSeen)
  return tuple(each for build in rounds[:last + 1] for each in build())


def _deviceOf(physics: Physics) -> torch.device:
  """Returns where the table 'physics' is kept."""
  return next(physics.parameters()).device


def _rows(physics: Physics, rows: tuple) -> Tensor:
  """Returns 'rows' as numbers where the table 'physics' is kept."""
  return torch.tensor(rows).to(_deviceOf(physics))


def _degrees(across: Tensor, along: Tensor) -> Tensor:
  """Returns the angle of a way, 'across' against 'along', degrees."""
  return torch.rad2deg(torch.atan2(across, along))


# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
#  ROUND 0: THE CLOTH   # # # # # # # # # # # # # # # # # # # # # # # # # # #
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

def _cloth() -> tuple:
  """Returns the predictions about a ball alone on the cloth."""
  return (
    Prediction('cloth: a rolling ball slows gently', 'A rolling ball '
               'loses speed as a rolling resistance of 0.005 to 0.015 '
               'of the radius has it, 0.035 to 0.105 m/s a second, at '
               'a crawl and at pace.', BOOKS, _rollingSlows,
               (0.035,) * 3, (0.105,) * 3, 0.03),
    Prediction('cloth: a sliding ball is gripped by a fifth', 'Under a '
               'ball sliding without spin the cloth grips with 0.17 to '
               '0.24 of its weight, slow and fast.', BOOKS, _slidingGrip,
               (0.17,) * 3, (0.24,) * 3, 0.03),
    Prediction('cloth: a spin in place lasts three seconds', 'A ball '
               'not moving but spinning about the upright "dies no '
               'faster than 3 seconds", from a lazy spin and a hard '
               'one.', USER, _spinLasts, (3.0,) * 3, (60.0,) * 3, 1.0),
    Prediction('cloth: draw bleeds off within about a metre', 'Struck '
               'half a radius low at 2 m/s, a ball has lost its draw '
               'after 0.6 to 1.1 m.', USER, _drawBleeds, (0.6,), (1.1,),
               0.2),
  )


def _rollingSlows(physics: Physics) -> Tensor:
  """How fast balls rolling at 0.3, 1.0 and 2.5 m/s lose speed."""
  fast = _rows(physics, (0.3, 1.0, 2.5))
  nothing = torch.zeros_like(fast)
  balls = torch.stack((nothing, nothing, nothing, fast, -fast / RADIUS,
                       nothing, nothing), -1)
  after = physics.rolledOn(balls, 0.2, 0.02)
  return (fast - after[..., 3]) / 0.2


def _slidingGrip(physics: Physics) -> Tensor:
  """The share of their weight balls sliding without spin at 1, 2.5
  and 5 m/s are gripped with."""
  fast = _rows(physics, (1.0, 2.5, 5.0))
  nothing = torch.zeros_like(fast)
  balls = torch.stack((nothing, nothing, nothing, fast, nothing, nothing,
                       nothing), -1)
  after = physics.cloth.rubbed(balls, 0.02)
  slip = after[..., 3] + RADIUS * after[..., 4]
  return (fast - slip) / (3.5 * GRAVITY * 0.02)


def _spinLasts(physics: Physics) -> Tensor:
  """How long spins in place of 15, 40 and 80 rad/s last, in seconds:
  the spin's steps summed, each over how fast the cloth wears it."""
  lasts = []
  for spin in (15.0, 40.0, 80.0):
    steps = (torch.arange(24).to(_deviceOf(physics)) + 0.5) * spin / 24.0
    wear = physics.cloth.twistOf(steps * RADIUS, torch.zeros_like(steps))
    lasts.append((spin / 24.0 / wear).sum())
  return torch.stack(lasts)


def _drawBleeds(physics: Physics) -> Tensor:
  """How far a ball struck half a radius low at 2 m/s has gone when
  its draw is spent, in metres."""
  ball = _rows(physics, ((0.0, 0.0, 0.0, 2.0, 2.5 / RADIUS, 0.0, 0.0),))
  gone, far = None, ball[..., 1]
  for _ in range(60):
    after = physics.rolledOn(ball, 0.02, 0.02)
    if gone is None and after[0, 4].item() <= 0.0:
      share = ball[0, 4] / (ball[0, 4] - after[0, 4])
      gone = ball[0, 1] + share * (after[0, 1] - ball[0, 1])
    ball, far = after, after[0, 1]
  return (far if gone is None else gone).reshape(1)


# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
#  ROUND 1: TWO BALLS MEETING   # # # # # # # # # # # # # # # # # # # # # # #
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

def _balls() -> tuple:
  """Returns the predictions about two balls meeting."""
  return (
    Prediction('balls: a full stun hit stops ball 1', 'Struck full and '
               'without spin at 2 m/s, ball 1 keeps at most 6 % of its '
               'speed and ball 2 leaves with 92 % at least.', BOOKS,
               _fullStun, (0.0, 0.92), (0.06, 1.0), 0.03),
    Prediction('balls: the thirty degree rule', 'A rolling ball 1 '
               'leaves at 27 to 34 degrees off its way "for anything '
               'from a quarter-ball to a three-quarter-ball hit".',
               USER, _thirtyDegrees, (27.0,) * 3, (34.0,) * 3, 3.0),
    Prediction('balls: a stun hit parts them square', 'Without spin, '
               'half ball, the two leave 86 to 92 degrees apart.',
               BOOKS, _stunSquare, (86.0,), (92.0,), 3.0),
    Prediction('balls: side throws ball 2 the other way, less when '
               'hard', 'Right side on ball 1, a full hit, sends ball 2 '
               'to the left: 1 to 3 degrees at 0.5 m/s, 0.1 to 1 at '
               '4 m/s (0.3 of the radius of side).', ENGINE, _throw,
               (1.0, 0.1), (3.0, 1.0), 0.5),
    Prediction('balls: spin passes on in part, more when slow', 'Ball '
               '2 gets a part of ball 1\'s side spin, turned the other '
               'way, at most half; a larger part at 0.5 m/s than at '
               '4 m/s.', USER, _spinPasses, (0.005, 0.002), (0.5, 1.0),
               0.02),
  )


def _hit(physics: Physics, speed: float, share: float, roll: float,
         side: float) -> tuple:
  """Returns ball 1 and ball 2 as they part: ball 1 going up the table
  at 'speed', rolling 'roll' of a natural roll, with 'side' of the
  radius of side, meets ball 2 at rest covering 'share' of it."""
  return _hits(physics, ((speed, share, roll, side),))


def _hits(physics: Physics, hits: tuple) -> tuple:
  """Returns the first and the second balls of 'hits' as they part,
  each hit a speed, a share, a roll and a side as '_hit' has them, a
  row each."""
  ones, others = [], []
  for speed, share, roll, side in hits:
    off = 2.0 * RADIUS * (1.0 - share)
    ones.append((0.0, 0.0, 0.0, speed, -roll * speed / RADIUS, 0.0,
                 2.5 * side * speed / RADIUS))
    others.append((off, math.sqrt(4.0 * RADIUS ** 2 - off ** 2), 0.0, 0.0,
                   0.0, 0.0, 0.0))
  return physics.collided(_rows(physics, tuple(ones)),
                          _rows(physics, tuple(others)))


def _fullStun(physics: Physics) -> Tensor:
  """The speeds of ball 1 and ball 2 after a full hit without spin,
  as shares of ball 1's before."""
  first, second = _hit(physics, 2.0, 1.0, 0.0, 0.0)
  return torch.stack((torch.hypot(first[0, 2], first[0, 3]),
                      torch.hypot(second[0, 2], second[0, 3]))) / 2.0


def _thirtyDegrees(physics: Physics) -> Tensor:
  """How far off its way a rolling ball 1 ends, in degrees, after a
  quarter, a half and a three-quarter ball hit at 1.5 m/s, once it
  rolls again."""
  first, _ = _hits(physics, tuple((1.5, share, 1.0, 0.0)
                                   for share in (0.25, 0.5, 0.75)))
  first = physics.rolledOn(first, 1.6, 0.02)
  return _degrees(first[:, 2].abs(), first[:, 3])


def _stunSquare(physics: Physics) -> Tensor:
  """The angle between the two balls' ways after a half ball hit
  without spin, in degrees."""
  first, second = _hit(physics, 2.0, 0.5, 0.0, 0.0)
  a, b = first[0, 2:4], second[0, 2:4]
  cosine = (a * b).sum() / ((a * a).sum().sqrt() * (b * b).sum().sqrt())
  return torch.rad2deg(torch.acos(cosine.clamp(-1.0, 1.0))).reshape(1)


def _throw(physics: Physics) -> Tensor:
  """How far to the left ball 2 leaves, in degrees, hit full by a ball
  1 with right side, at 0.5 and at 4 m/s."""
  thrown = []
  for speed in (0.5, 4.0):
    _, second = _hit(physics, speed, 1.0, 0.0, 0.3)
    thrown.append(_degrees(-second[0, 2], second[0, 3]))
  return torch.stack(thrown)


def _spinPasses(physics: Physics) -> Tensor:
  """The part of ball 1's side spin ball 2 gets, turned the other way,
  at 0.5 m/s, and how much larger it is there than at 4 m/s."""
  parts = []
  for speed in (0.5, 4.0):
    _, second = _hit(physics, speed, 1.0, 0.0, 0.3)
    parts.append(-second[0, 6] / (2.5 * 0.3 * speed / RADIUS))
  return torch.stack((parts[0], parts[0] - parts[1]))


# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
#  ROUND 2: THE CUSHION BY THE BOOK   # # # # # # # # # # # # # # # # # # # #
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

def _cushionByTheBook() -> tuple:
  """Returns the predictions about the cushion as the literature's
  model has it, in the range the paper measured."""
  count = len(MATHAVAN)
  return (
    Prediction("cushion: Mathavan's speeds", 'Rolling balls of 0.5 to '
               '2.5 m/s, square on to 60 degrees off, with up to half '
               'the side there is, leave at the speed the paper\'s '
               'model gives, within 4 %.', MATHAVAN_2010, _bookSpeeds,
               (-0.04,) * count, (0.04,) * count, 0.04),
    Prediction("cushion: Mathavan's ways", 'The same balls leave '
               'along the way the paper\'s model gives, within 2 '
               'degrees.', MATHAVAN_2010, _bookWays, (-2.0,) * count,
               (2.0,) * count, 2.0),
  )


def _bookSpeeds(physics: Physics) -> Tensor:
  """How much faster than the paper's model each ball of the table
  leaves, as a share."""
  table = _rows(physics, MATHAVAN)
  left = physics.cushion.struck(table[:, 0:5])
  return torch.hypot(left[:, 0], left[:, 1]) / torch.hypot(
    table[:, 5], table[:, 6]) - 1.0


def _bookWays(physics: Physics) -> Tensor:
  """How far off the paper's way each ball of the table leaves, in
  degrees along the cushion."""
  table = _rows(physics, MATHAVAN)
  left = physics.cushion.struck(table[:, 0:5])
  return _degrees(left[:, 0], left[:, 1]) - _degrees(table[:, 5],
                                                     table[:, 6])


# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
#  ROUND 3: THE CUSHION AS SEEN   # # # # # # # # # # # # # # # # # # # # # #
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

def _cushionAsSeen() -> tuple:
  """Returns the predictions about the cushion the user has made at
  the table."""
  return (
    Prediction('cushion: draw comes out as follow', 'A ball going '
               'square into a cushion with draw leaves it with follow: '
               'the spin survives and the way has turned.', USER,
               _drawBecomesFollow, (0.1,), (3.0,), 0.2),
    Prediction('cushion: side counts for more when slow, and with '
               'more of it', "Side spin's effect at the cushion "
               '"grows with the spin and shrinks with the speed": '
               'running side turns the way out more at 0.7 m/s than '
               'at 3.5, by a degree at least, and more of it turns it '
               'more.', USER, _sideWhenSlow, (1.0, 0.5), (60.0, 60.0),
               1.0),
    Prediction('cushion: slow with heavy side, out faster than in',
               'A ball left slow and spinning hard, 0.3 m/s with the '
               'side of a 1 m/s stroke, running, leaves the cushion '
               'faster than it came.', USER, _fasterOut, (1.05,),
               (4.0,), 0.2),
    Prediction('cushion: reverse side steepens at 45 degrees',
               'Coming in at 45 degrees, a ball with reverse side '
               'leaves more squarely than one without, by 3 degrees '
               'at least.', USER, _reverseSteepens, (3.0,), (45.0,),
               2.0),
    Prediction('cushion: hard and near square comes off squarer',
               'At 5 m/s and 10 degrees off square a ball leaves at '
               'no more than three quarters of the angle it leaves at '
               'when played at 1.5 m/s.', USER, _hardSquarer, (0.0,),
               (0.75,), 0.2),
    Prediction('cushion: the spin barely changes', 'Rolling in at 45 '
               'degrees and 2 m/s, a ball keeps 75 to 105 % of its '
               'spin: "the spin vector barely changes but the '
               'velocity does".', USER, _spinSurvives, (0.75,), (1.05,),
               0.1),
  )


def _rolling(physics: Physics, speed: float, angle: float, side: float,
             roll: float = 1.0) -> Tensor:
  """Returns a ball coming at a cushion at 'speed', 'angle' degrees
  off square, moving along the cushion's own line, rolling 'roll' of
  a natural roll, with a spin about the upright of 'side' rad/s;
  below nought is running side."""
  across = speed * math.sin(math.radians(angle))
  into = speed * math.cos(math.radians(angle))
  return _rows(physics, ((across, -into, roll * into / RADIUS,
                          roll * across / RADIUS, side),))


def _wayOut(physics: Physics, ball: Tensor) -> Tensor:
  """Returns the angle off square a ball leaves the cushion at."""
  left = physics.cushion.struck(ball)
  return _degrees(left[0, 0], left[0, 1])


def _drawBecomesFollow(physics: Physics) -> Tensor:
  """The follow a ball leaves with, as a share of a natural roll, after
  going square in at 2 m/s with the draw of a stroke 0.4 of the radius
  low."""
  left = physics.cushion.struck(_rolling(physics, 2.0, 0.0, 0.0, -1.0))
  return (-RADIUS * left[0, 2] / left[0, 1]).reshape(1)


def _sideWhenSlow(physics: Physics) -> Tensor:
  """How many degrees more running side turns the way out at 0.7 m/s
  than at 3.5, at 30 degrees in; and how many more 0.4 of the radius
  of side turns it than 0.2 at 1.5 m/s."""
  turned = []
  for speed, side in ((0.7, 0.4), (3.5, 0.4), (1.5, 0.4), (1.5, 0.2)):
    spin = -2.5 * side * speed / RADIUS
    turned.append(_wayOut(physics, _rolling(physics, speed, 30.0, spin))
                  - _wayOut(physics, _rolling(physics, speed, 30.0, 0.0)))
  return torch.stack((turned[0] - turned[1], turned[2] - turned[3]))


def _fasterOut(physics: Physics) -> Tensor:
  """The speed out over the speed in of a ball at 0.3 m/s, 30 degrees
  in, its rim running at 1.5 m/s."""
  left = physics.cushion.struck(_rolling(physics, 0.3, 30.0,
                                         -1.5 / RADIUS))
  return (torch.hypot(left[0, 0], left[0, 1]) / 0.3).reshape(1)


def _reverseSteepens(physics: Physics) -> Tensor:
  """How many degrees more squarely a ball at 45 degrees and 1.5 m/s
  leaves with reverse side, 0.4 of the radius, than without."""
  spin = 2.5 * 0.4 * 1.5 / RADIUS
  return (_wayOut(physics, _rolling(physics, 1.5, 45.0, 0.0))
          - _wayOut(physics, _rolling(physics, 1.5, 45.0, spin))
          ).reshape(1)


def _hardSquarer(physics: Physics) -> Tensor:
  """The angle out at 5 m/s over the angle out at 1.5 m/s, both
  rolling in 10 degrees off square."""
  return (_wayOut(physics, _rolling(physics, 5.0, 10.0, 0.0))
          / _wayOut(physics, _rolling(physics, 1.5, 10.0, 0.0))
          ).reshape(1)


def _spinSurvives(physics: Physics) -> Tensor:
  """The size of a ball's spin as it leaves over its size as it came,
  rolling in at 45 degrees and 2 m/s."""
  ball = _rolling(physics, 2.0, 45.0, 0.0)
  left = physics.cushion.struck(ball)
  return ((left[0, 2:5] ** 2).sum().sqrt()
          / (ball[0, 2:5] ** 2).sum().sqrt()).reshape(1)
