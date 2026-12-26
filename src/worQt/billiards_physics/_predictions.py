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
  2 how lively the cushion is as the user works with it, 3 the cushion
  as the user has seen it, 4 the user's answer to the first open
  questions: the rotation persists, 5 the user's next two: side spin
  kicks a slow ball out wide and faster, and most of the energy is
  kept, 6 the user's word where the table's own shots and Mathavan's
  spins fell out: a cushion does not change the vector a ball rolls
  about, so the ball comes off less square than it came. Round 2 was
  the cushion as Mathavan's model has it until the table was stepped
  through time ('setAside')."""
  rounds = (_cloth, _balls, _cushionLively, _cushionAsSeen,
            _rotationPersists, _sideKicksEnergyKept, _rollUnchanged)
  return tuple(each for build in rounds[:last + 1] for each in build())


def setAside() -> tuple[Prediction, ...]:
  """The 'setAside' function returns the predictions no longer taught,
  kept to show how the table fares on them: the speeds and ways out
  of a cushion by the model of Mathavan, Jackson and Parkin. That
  model rubs a ball with one grip all round the nose, up and down it
  as along it, and so takes more than half of a rolling ball's roll;
  the user has it that a cushion does not change the vector a ball
  rolls about (round 6). With friction acting in full at every
  instant the two cannot both hold, and the user's word stands."""
  return _cushionByTheBook()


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

#  How lively the user takes a cushion to be, working out what a rolling
#  ball does at one ("worked out with e 0.8"; the game's constants once
#  fitted to the Korean break had 0.86), and the room given either way.
LIVELY = 0.8
_LIVELY_ROOM = (0.7, 0.92)


def _cushionLively() -> tuple:
  """Returns the prediction of how lively a cushion is, as the user
  works with it."""
  return (
    Prediction('cushion: lively as the user works with it', 'A ball '
               'sliding square into a cushion without spin comes off '
               'it at %.1f of its speed into it, as the user works '
               'with ("worked out with e 0.8: in at 45 rolling, out '
               'at about 16; straight in, back at 2/7 of the speed"): '
               'between %.2f and %.2f, at 0.5, 1.5 and 3 m/s.' % (
                 (LIVELY,) + _LIVELY_ROOM), USER, _livelyNow,
               (_LIVELY_ROOM[0],) * 3, (_LIVELY_ROOM[1],) * 3, 0.05),
  )


def _livelyNow(physics: Physics) -> Tensor:
  """The speed off the cushion over the speed into it of balls
  sliding square in without spin at 0.5, 1.5 and 3 m/s."""
  came = _rows(physics, tuple((0.0, -speed, 0.0, 0.0, 0.0)
                             for speed in (0.5, 1.5, 3.0)))
  return physics.struck(came)[:, 1] / (-came[:, 1])


def _cushionByTheBook() -> tuple:
  """Returns the predictions about the cushion as the literature's
  model has it, in the range the paper measured: set aside
  ('setAside')."""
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
  left = physics.struck(table[:, 0:5])
  return torch.hypot(left[:, 0], left[:, 1]) / torch.hypot(
    table[:, 5], table[:, 6]) - 1.0


def _bookWays(physics: Physics) -> Tensor:
  """How far off the paper's way each ball of the table leaves, in
  degrees along the cushion."""
  table = _rows(physics, MATHAVAN)
  left = physics.struck(table[:, 0:5])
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
               'the same running side, its rim at 1 m/s, turns the '
               'way out more at 0.7 m/s than at 3.5, by a degree at '
               'least, and more of it turns it more.', USER,
               _sideWhenSlow, (1.0, 0.5), (60.0, 60.0), 1.0),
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
  left = physics.struck(ball)
  return _degrees(left[0, 0], left[0, 1])


def _drawBecomesFollow(physics: Physics) -> Tensor:
  """The follow a ball leaves with, as a share of a natural roll, after
  going square in at 2 m/s with the draw of a stroke 0.4 of the radius
  low."""
  left = physics.struck(_rolling(physics, 2.0, 0.0, 0.0, -1.0))
  return (-RADIUS * left[0, 2] / left[0, 1]).reshape(1)


def _sideWhenSlow(physics: Physics) -> Tensor:
  """How many degrees more the same running side, its rim at 1 m/s,
  turns the way out at 0.7 m/s than at 3.5, at 30 degrees in; and how
  many more a rim speed of 1.5 m/s turns it than 0.75 at 1.5 m/s."""
  turned = []
  for speed, rim in ((0.7, 1.0), (3.5, 1.0), (1.5, 1.5), (1.5, 0.75)):
    spin = -rim / RADIUS
    turned.append(_wayOut(physics, _rolling(physics, speed, 30.0, spin))
                  - _wayOut(physics, _rolling(physics, speed, 30.0, 0.0)))
  return torch.stack((turned[0] - turned[1], turned[2] - turned[3]))


def _fasterOut(physics: Physics) -> Tensor:
  """The speed out over the speed in of a ball at 0.3 m/s, 30 degrees
  in, its rim running at 1.5 m/s."""
  left = physics.struck(_rolling(physics, 0.3, 30.0,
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
  left = physics.struck(ball)
  return ((left[0, 2:5] ** 2).sum().sqrt()
          / (ball[0, 2:5] ** 2).sum().sqrt()).reshape(1)


# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
#  ROUND 4: THE ROTATION PERSISTS   # # # # # # # # # # # # # # # # # # # # #
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

#  The balls the rotation is looked at on: how fast, how far off square,
#  how they roll (a natural roll, or the draw of a stroke 0.4 of the
#  radius low), and how much side, of the radius. All come at the
#  cushion from the side, as most balls of the game do: their spin is
#  fast beside their speed into the cushion, twice as fast at the
#  least. A friction takes of a spin what the cushion's push lets it,
#  so a ball square on with a little side may lose all of that side
#  and is not asked about.
_PERSIST = tuple((speed, angle, roll, side)
                 for speed in (0.7, 1.5, 3.0, 5.0)
                 for angle in (60.0, 70.0, 80.0)
                 for roll in (1.0, -1.0) for side in (-0.3, 0.0, 0.3))
#  How much of its rotation a ball may lose or change at a cushion and
#  still have it "mostly persisting": a third, as a vector. The user
#  gave the words; the number is this file's, the user's to set.
MOSTLY = 0.35


def _rotationPersists() -> tuple:
  """Returns the user's answer to the first open questions (tables
  taught alike disagreed most about a ball going into a cushion at an
  angle with draw): "Generally speaking, rotation is mostly persisting
  through hitting a cushion", in the user's words."""
  count = len(_PERSIST)
  return (
    Prediction('cushion: rotation mostly persists', '"Generally '
               'speaking, rotation is mostly persisting through '
               'hitting a cushion": rolling or with draw, with side or '
               'without, from 0.7 to 5 m/s, a ball coming 60 to 80 '
               'degrees off square leaves with its spin changed, as a '
               'vector, by at most %.0f %% of what it was.'
               % (100.0 * MOSTLY), USER, _spinChanged, (0.0,) * count,
               (MOSTLY,) * count, 0.1),
  )


def _spinChanged(physics: Physics) -> Tensor:
  """How much each ball of '_PERSIST' has its spin changed by the
  cushion, the size of the change over the size of the spin."""
  rows = []
  for speed, angle, roll, side in _PERSIST:
    across = speed * math.sin(math.radians(angle))
    into = speed * math.cos(math.radians(angle))
    rows.append((across, -into, roll * into / RADIUS,
                 roll * across / RADIUS, 2.5 * side * speed / RADIUS))
  came = _rows(physics, tuple(rows))
  left = physics.struck(came)
  changed = ((left[:, 2:5] - came[:, 2:5]) ** 2).sum(-1).add(1e-12).sqrt()
  return changed / (came[:, 2:5] ** 2).sum(-1).sqrt()


# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
#  ROUND 5: SIDE KICKS A SLOW BALL OUT, AND THE ENERGY IS KEPT  # # # # # # #
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

#  The slow balls with heavy side the user spoke of: how fast they come,
#  square on, and how fast their rim turns about the upright, m/s: the
#  side of a hard stroke left on a ball that has given its speed away.
_KICKED = ((0.3, 3.0), (0.5, 3.0))
#  How much of its energy, of motion and of spin, a ball keeps at a
#  cushion at the least, "a reasonable loss taken away": more than
#  half. The user gave the words; the number is this file's, the
#  user's to set. (0.7 until the table was stepped through time: a
#  ball square on with side cannot keep that much once friction acts
#  in full.)
KEPT = 0.5
#  The balls the energy is looked at on: how fast, how far off square,
#  how they roll and how much side.
_SPENT = tuple((speed, angle, roll, side)
               for speed in (0.7, 1.5, 3.0, 5.0)
               for angle in (0.0, 30.0, 45.0, 60.0)
               for roll in (1.0, -1.0) for side in (-0.3, 0.0, 0.3))


def _sideKicksEnergyKept() -> tuple:
  """Returns the user's two further predictions about the cushion:
  "If a ball has significant spin around the table perpendicular and
  it *slowly* hits a cushion perpendicularly, it can depart from the
  cushion at as much as 45 degrees *and* at speed that exceeds the
  impact speed", and "Before cushion impact, a ball has energy in the
  form of kinetic and rotational. After impact, it should *still* have
  energy with a reasonable loss taken away"."""
  count = len(_SPENT) + len(_KICKED)
  return (
    Prediction('cushion: heavy side kicks a slow square ball out wide',
               'A ball coming slowly and square at a cushion with '
               'significant spin about the upright "can depart from '
               'the cushion at as much as 45 degrees": at 0.3 and 0.5 '
               'm/s, its rim turning at 3 m/s, it leaves 25 to 48 '
               'degrees off square.', USER, _kickedWays, (25.0,) * 2,
               (48.0,) * 2, 3.0),
    Prediction('cushion: and faster than it came', 'The same balls '
               'leave "at speed that exceeds the impact speed": 1.05 '
               'to 3 times as fast.', USER, _kickedPaces, (1.05,) * 2,
               (3.0,) * 2, 0.1),
    Prediction('cushion: most of the energy is kept', '"Before cushion '
               'impact, a ball has energy in the form of kinetic and '
               'rotational. After impact, it should *still* have '
               'energy with a reasonable loss taken away": rolling or '
               'with draw, with side or without, square on to 60 '
               'degrees off, and the slow ones with heavy side, a '
               'ball keeps %.0f %% of its energy at the least.'
               % (100.0 * KEPT), USER, _energyKept, (KEPT,) * count,
               (1.0,) * count, 0.1),
  )


def _kicked(physics: Physics) -> tuple[Tensor, Tensor]:
  """Returns the slow square balls with heavy side as they come and
  as they leave, a row each."""
  came = _rows(physics, tuple(
    (0.0, -speed, speed / RADIUS, 0.0, rim / RADIUS)
    for speed, rim in _KICKED))
  return came, physics.struck(came)


def _kickedWays(physics: Physics) -> Tensor:
  """How far off square the slow balls with heavy side leave, in
  degrees."""
  _, left = _kicked(physics)
  return _degrees(left[:, 0].abs(), left[:, 1])


def _kickedPaces(physics: Physics) -> Tensor:
  """The speed out over the speed in of the slow balls with heavy
  side."""
  came, left = _kicked(physics)
  return torch.hypot(left[:, 0], left[:, 1]) / (-came[:, 1])


def _energyOf(ball: Tensor) -> Tensor:
  """Returns the energy of balls seen as a law sees them, over half
  the mass: the motion's and the spin's, a solid sphere's."""
  return (ball[:, 0:2] ** 2).sum(-1) + 0.4 * RADIUS ** 2 * (
    ball[:, 2:5] ** 2).sum(-1)


def _energyKept(physics: Physics) -> Tensor:
  """The share of its energy each ball keeps at the cushion: those of
  '_SPENT', then the slow ones with heavy side."""
  rows = []
  for speed, angle, roll, side in _SPENT:
    across = speed * math.sin(math.radians(angle))
    into = speed * math.cos(math.radians(angle))
    rows.append((across, -into, roll * into / RADIUS,
                 roll * across / RADIUS, 2.5 * side * speed / RADIUS))
  came = torch.cat((_rows(physics, tuple(rows)), _kicked(physics)[0]), 0)
  return _energyOf(physics.struck(came)) / _energyOf(came)


# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
#  ROUND 6: THE ROLL'S VECTOR DOES NOT CHANGE   # # # # # # # # # # # # # # #
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

#  The rolling balls the roll's vector is looked at on: how fast, how
#  far off square, and how much side, of the radius.
_ROLLED = tuple((speed, angle, side)
                for speed in (0.7, 1.5, 3.0, 5.0)
                for angle in (0.0, 30.0, 45.0, 60.0)
                for side in (-0.3, 0.0, 0.3))
#  How much of its size the vector a ball rolls about may change at a
#  cushion and still "not change": 30 in a hundred. The user gave the
#  words; the number is this file's, the user's to set. (15 until the
#  table was stepped through time: the nose presses a ball into the
#  slate, and the cloth's rub under that press alone takes a fifth of
#  the roll of a ball square on.)
UNCHANGED = 0.3
#  The rolling balls without side whose way is looked at once they roll
#  again: how fast and how far off square; and how much less square
#  they are to run than they came, in degrees, at the least. This
#  file's number too.
_BENT = tuple((speed, angle) for speed in (1.0, 2.5)
              for angle in (30.0, 45.0, 60.0))
LESS_SQUARE = 5.0


def _rollUnchanged() -> tuple:
  """Returns the user's word (2026-12-25) where the table's own shots
  and the spins of Mathavan's model fell out over how much of its
  roll a cushion leaves a ball: "the angle after cushion impact is
  less perpendicular to it than [before]. This is because, the vector
  around which the ball is rolling does not change by impact with the
  cushion. Thus, after the cushion impact the movement direction of
  the ball is no longer perpendicular to the vector of rotation."""
  return (
    Prediction("cushion: the roll's vector does not change", '"The '
               'vector around which the ball is rolling does not '
               'change by impact with the cushion": a rolling ball, '
               'with side or without, from 0.7 to 5 m/s, square on to '
               '60 degrees off, leaves with the spin it rolls by, '
               'about the two level lines, changed by at most %.0f %% '
               'of its size.' % (100.0 * UNCHANGED), USER, _rollChanged,
               (0.0,) * len(_ROLLED), (UNCHANGED,) * len(_ROLLED), 0.05),
    Prediction('cushion: a rolling ball comes off less square',
               '"The angle after cushion impact is less perpendicular '
               'to it": the ball no longer moving square to the '
               'vector it turns about, the cloth bends its way, and '
               'once it rolls again a ball that rolled in without '
               'side at 30, 45 and 60 degrees off square runs at '
               'least %.0f degrees further off square than it came.'
               % LESS_SQUARE, USER, _lessSquare,
               (LESS_SQUARE,) * len(_BENT), (60.0,) * len(_BENT), 2.0),
  )


def _rollChanged(physics: Physics) -> Tensor:
  """How much the spin each ball of '_ROLLED' rolls by, about the two
  level lines, is changed by the cushion, over its size."""
  rows = []
  for speed, angle, side in _ROLLED:
    across = speed * math.sin(math.radians(angle))
    into = speed * math.cos(math.radians(angle))
    rows.append((across, -into, into / RADIUS, across / RADIUS,
                 2.5 * side * speed / RADIUS))
  came = _rows(physics, tuple(rows))
  left = physics.struck(came)
  changed = ((left[:, 2:4] - came[:, 2:4]) ** 2).sum(-1).add(1e-12).sqrt()
  return changed / (came[:, 2:4] ** 2).sum(-1).sqrt()


def _lessSquare(physics: Physics) -> Tensor:
  """How many degrees further off square than it came each ball of
  '_BENT' runs once it rolls again. On the cloth a ball's slip is cut
  with two sevenths of it going to its speed, so it ends moving as
  five sevenths of its speed and two sevenths of where its spin would
  roll it."""
  rows, came = [], []
  for speed, angle in _BENT:
    across = speed * math.sin(math.radians(angle))
    into = speed * math.cos(math.radians(angle))
    rows.append((across, -into, into / RADIUS, across / RADIUS, 0.0))
    came.append(angle)
  left = physics.struck(_rows(physics, tuple(rows)))
  along = 5.0 / 7.0 * left[:, 0] + 2.0 / 7.0 * RADIUS * left[:, 3]
  off = 5.0 / 7.0 * left[:, 1] - 2.0 / 7.0 * RADIUS * left[:, 2]
  return _degrees(along, off) - _rows(physics, tuple(came))
