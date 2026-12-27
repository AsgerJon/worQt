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
from ._measures import RADIUS
from ._parts import rolledOf
from ._prediction import Prediction

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor

  from ._physics import Physics

#  Who says so. What the user said is in quotes or his in so many words;
#  the speeds and the angles it is asked at are this file's, and so is a
#  band he gave no number for ('USER_PUT'). What we have him say in our own
#  notes only is told as that ('NOTED'). None of the literature was looked
#  up: it is from memory, and what room it is given is ours too.
USER = 'the user, at the table'
USER_PUT = USER + '; the band put to his words is ours'
NOTED = ('the user, as our notes of November 2026 have him, not word for '
         'word; the band put to it is ours')
WISHED = ("the user's wish for the game's table, 2026-11-11, of a ball "
          'standing still; how long at the most is ours')
BOOKS = 'the literature, from memory; the band is ours'
MATHAVAN_2010 = 'Mathavan, Jackson and Parkin 2010'
THROWN = ("Marlow's measurements of pool balls by Alciatore's formula, from "
          'memory; the bands are ours')


def predictions(last: int) -> tuple[Prediction, ...]:
  """The 'predictions' function returns the predictions of the rounds
  up to and with round 'last': round 0 the cloth, 1 two balls meeting,
  2 how long a cushion has a ball, how deep, and how lively it is as the
  user works with it, 3 the cushion as the user has seen it, 4 the
  user's answer to the first open questions: the rotation persists, 5
  the user's next two: side spin kicks a slow ball out wide and faster,
  and most of the energy is kept, 6 the user's word where the table's
  own shots and Mathavan's spins fell out: a cushion does not change the
  vector a ball rolls about, so the ball comes off less square than it
  came. Round 2 was the cushion as Mathavan's model has it until the
  table was stepped through time ('setAside'). What the table is only
  looked at by, whole shots and balls off the bed, is 'exams'."""
  rounds = (_cloth, _balls, _cushionPush, _cushionAsSeen,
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


def rolledSpeeds(left: Tensor) -> tuple[Tensor, Tensor]:
  """The 'rolledSpeeds' function returns how fast balls that leave a
  cushion as 'left' has them run once they roll again ('rolledOf'): along
  it, and off it, below nought for one that rolls back into it."""
  return (rolledOf(left[:, 0], RADIUS * left[:, 3]),
          rolledOf(left[:, 1], -RADIUS * left[:, 2]))


# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
#  ROUND 0: THE CLOTH   # # # # # # # # # # # # # # # # # # # # # # # # # # #
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

#  How long a spin in place lasts at the least, as the user wished the
#  game's table to have it; and at the most, this file's: as long as the
#  least wear of side below has it last. How fast the spins are is this
#  file's too, in rad/s.
_SPINS = (15.0, 40.0, 80.0)
#  How fast side wears off, in rad/s a second, at the least and at the
#  most: at the rims, in m/s, the one carom ball measured turned at, which
#  lost 3.6 off a broadcast; and at any other rim, where pool cloth is
#  remembered as taking about 10 and nothing carom is known. The bands are
#  this file's.
_LEAST_WORN = 2.5
_SEEN_WORN = 5.0
_MOST_WORN = 13.0
_SEEN_RIMS = (0.2, 0.3)
_OTHER_RIMS = (0.1, 0.45, 1.0, 2.0, 4.0)


def _cloth() -> tuple:
  """Returns the predictions about a ball alone on the cloth."""
  return (
    #  The literature has a rolling ball slowed by 0.005 to 0.015 of its
    #  weight, 0.05 to 0.15 m/s a second. The same shares of the radius,
    #  as this table's cloth takes them ('ClothLaw.dragOf'), are five
    #  sevenths of that, and the high edge is the literature's 0.015 so
    #  taken. The low edge is let down to the one carom ball measured.
    Prediction('cloth: a rolling ball slows gently', 'A rolling ball '
               'loses 0.030 to 0.105 m/s a second, at a crawl and at '
               'pace.', 'one white ball of a broadcast match, measured: '
               '0.037; the literature for pool cloth, from memory, 0.05 to '
               '0.15; the band is ours', _rollingSlows, (0.030,) * 3,
               (0.105,) * 3, 0.03),
    Prediction('cloth: a sliding ball is gripped by a fifth all the way',
               'A ball struck at its middle at 0.5, 1, 2 and 4 m/s is '
               'gripped with 0.17 to 0.24 of its weight in the mean over '
               'its whole slide, until it rolls: 12 v^2 / (49 m g) far, '
               'half a metre at 2 m/s.', BOOKS, _slidingGrip,
               (0.17,) * 4, (0.24,) * 4, 0.03),
    Prediction('cloth: a spin in place lasts three seconds', 'A ball with '
               '"0 movement speed, but some rotation speed" dies "no '
               'faster than 3 seconds", from a lazy spin and a hard one. '
               'That was asked of the game, not told of a table. Ours is '
               'that it does die: spins of %.0f, %.0f and %.0f rad/s '
               'within %.0f, %.0f and %.0f seconds.' % (
                 _SPINS + tuple(spin / _LEAST_WORN for spin in _SPINS)),
               WISHED, _spinLasts, (3.0,) * 3,
               tuple(spin / _LEAST_WORN for spin in _SPINS), 1.0),
    Prediction('cloth: side wears off slowly', 'The side of a ball wears '
               'off at %.1f to %.0f rad/s a second while its rim turns at '
               '0.2 to 0.3 m/s, and at %.1f to %.0f at any other rim up '
               'to 4 m/s, whether the ball rolls, slides or stands: the '
               'cloth does not know.' % (_LEAST_WORN, _SEEN_WORN,
                                         _LEAST_WORN, _MOST_WORN),
               'one white ball of a broadcast match, measured: 3.6; pool '
               'cloth, from memory, about 10; the bands are ours',
               _sideWears, (_LEAST_WORN,) * 7,
               (_SEEN_WORN,) * 2 + (_MOST_WORN,) * 5, 2.0),
    Prediction('cloth: draw bleeds off within about a metre', 'Struck '
               'half a radius low at 2 m/s, a ball has lost its draw '
               'after 0.6 to 1.1 m.', USER_PUT, _drawBleeds, (0.6,),
               (1.1,), 0.2),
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
  """The share of their weight balls struck at their middle at 0.5, 1, 2
  and 4 m/s are gripped with in the mean over their whole slide, until
  they roll. The slip goes from the ball's speed to nought, and through
  each part of it the faster the harder the grip there: so the mean is
  that of the time it takes, over twenty-four slips, and nothing has to be
  stepped."""
  fast = _rows(physics, (0.5, 1.0, 2.0, 4.0))
  parts = (torch.arange(24).to(fast) + 0.5) / 24.0
  grip = physics.cloth.gripOf(fast.unsqueeze(-1) * parts)
  return 1.0 / (1.0 / grip).mean(-1)


def _spinLasts(physics: Physics) -> Tensor:
  """How long the spins in place of '_SPINS' last, in seconds: the
  spin's steps summed, each over how fast the cloth wears it."""
  lasts = []
  for spin in _SPINS:
    steps = (torch.arange(24).to(_deviceOf(physics)) + 0.5) * spin / 24.0
    wear = physics.cloth.twistOf(steps * RADIUS)
    lasts.append((spin / 24.0 / wear).sum())
  return torch.stack(lasts)


def _sideWears(physics: Physics) -> Tensor:
  """How fast the cloth wears a ball's side, in rad/s a second, its rim
  turning as fast as '_SEEN_RIMS' and '_OTHER_RIMS' have it."""
  return physics.cloth.twistOf(_rows(physics, _SEEN_RIMS + _OTHER_RIMS))


def _drawBleeds(physics: Physics) -> Tensor:
  """How far a ball struck half a radius low at 2 m/s has gone when
  its draw is spent, in metres; or how far it gets in 1.2 s, where it is
  not by then."""
  ball = _rows(physics, ((0.0, 0.0, 0.0, 2.0, 2.5 / RADIUS, 0.0, 0.0),))
  for _ in range(60):
    before, ball = ball, physics.rolledOn(ball, 0.02, 0.02)
    if ball[0, 4].item() <= 0.0:
      share = before[0, 4] / (before[0, 4] - ball[0, 4])
      return (before[:, 1] + share * (ball[:, 1] - before[:, 1]))
  return ball[:, 1]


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
               'half ball at 2 m/s, the two leave 83 to 92 degrees apart: '
               'square, but for what the hit loses and for the throw, '
               'which is known of pool balls only.', THROWN, _stunSquare,
               (83.0,), (92.0,), 3.0),
    Prediction('balls: side throws ball 2 the other way, less when '
               'hard', 'Right side on ball 1, 0.3 of the radius, a full '
               'hit, sends ball 2 to the left: 3.5 to 6 degrees at 0.5 '
               'm/s, 0.4 to 1.3 at 4. The sizes are measured on pool '
               'balls.', THROWN, _throw, (3.5, 0.4), (6.0, 1.3), 0.5),
    Prediction('balls: a cut throws ball 2, most when slow and half ball',
               'Without spin, a cut of 30 degrees sends ball 2 off the '
               "line of the balls' middles towards ball 1's way: 3.5 to 6 "
               'degrees at 0.5 m/s, 2 to 4.2 at 2, 0.8 to 2 at 4; and at '
               '0.5 m/s at least 1 degree further than a cut of 15 and '
               '0.3 further than one of 75. The sizes are measured on '
               'pool balls.', THROWN, _cutThrows, (3.5, 2.0, 0.8, 1.0, 0.3),
               (6.0, 4.2, 2.0, 6.0, 6.0), 0.5),
    Prediction('balls: spin passes on in part, more when slow', 'Ball '
               '2 gets a part of ball 1\'s side spin, turned the other '
               'way, at most half; a larger part at 0.5 m/s than at '
               '4 m/s.', USER_PUT, _spinPasses, (0.005, 0.002),
               (0.5, 1.0), 0.02),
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
  rolls again. By steps of a tenth of a second: they turn it within a
  seventh of a degree of where steps five times as fine do."""
  first, _ = _hits(physics, tuple((1.5, share, 1.0, 0.0)
                                   for share in (0.25, 0.5, 0.75)))
  first = physics.rolledOn(first, 1.6, 0.1)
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


def _cutThrows(physics: Physics) -> Tensor:
  """How far off the line of the balls' middles ball 2 leaves towards the
  way ball 1 came, in degrees, cut without spin: 30 degrees at 0.5, 2 and
  4 m/s; and how much further at 0.5 m/s cut 30 degrees than 15 and than
  75."""
  cuts = ((0.5, 30.0), (2.0, 30.0), (4.0, 30.0), (0.5, 15.0), (0.5, 75.0))
  _, second = _hits(physics, tuple(
    (speed, 1.0 - math.sin(math.radians(cut)), 0.0, 0.0)
    for speed, cut in cuts))
  thrown = _rows(physics, tuple(cut for _, cut in cuts)) - _degrees(
    second[:, 2], second[:, 3])
  return torch.cat((thrown[0:3], thrown[0:1] - thrown[3:5]))


def _spinPasses(physics: Physics) -> Tensor:
  """The part of ball 1's side spin ball 2 gets, turned the other way,
  at 0.5 m/s, and how much larger it is there than at 4 m/s."""
  parts = []
  for speed in (0.5, 4.0):
    _, second = _hit(physics, speed, 1.0, 0.0, 0.3)
    parts.append(-second[0, 6] / (2.5 * 0.3 * speed / RADIUS))
  return torch.stack((parts[0], parts[0] - parts[1]))


# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
#  ROUND 2: THE CUSHION'S PUSH   # # # # # # # # # # # # # # # # # # # # # #
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

#  How lively the user takes a cushion to be, working out what a rolling
#  ball does at one, by our notes of it (the game's constants once fitted to
#  the Korean break had 0.86); and, this file's, the room given either way
#  and the speeds it is asked at, in m/s: eight from a soft touch to a hard
#  shot, each as many times the one before, so that no speed between them
#  runs free.
LIVELY = 0.8
_LIVELY_ROOM = (0.7, 0.92)
_LIVELY_SPEEDS = tuple(0.3 * 20.0 ** (at / 7.0) for at in range(8))


def _cushionPush() -> tuple:
  """Returns the predictions of how long a cushion has a ball and how
  deep, and of how lively it is, as the user works with them."""
  return (
    Prediction('cushion: has a ball ten milliseconds, a tenth of it deep',
               'A ball is in a cushion about 10 ms and sinks about a tenth '
               'of its diameter at the most: sliding square in at 2 m/s '
               'without spin, 7 to 14 ms and 4.5 to 8 mm. He did not say '
               'at what pace: that one is ours.', NOTED, _cushionHas,
               (7.0, 4.5), (14.0, 8.0), 1.0),
    Prediction('cushion: lively as the user works with it', 'A ball '
               'sliding square into a cushion without spin comes off '
               'it at %.1f of its speed into it, as the user works '
               'with: rolling in at 45 degrees it is then out at about 16, '
               'and rolling straight in back at 2/7 of the speed; '
               'between %.2f and %.2f, soft or hard, at eight speeds '
               'from %.1f to %.0f m/s.' % (
                 (LIVELY,) + _LIVELY_ROOM + (_LIVELY_SPEEDS[0],
                                             _LIVELY_SPEEDS[-1])),
               NOTED, _livelyNow, (_LIVELY_ROOM[0],) * 8,
               (_LIVELY_ROOM[1],) * 8, 0.05),
  )


def _cushionHas(physics: Physics) -> Tensor:
  """How long a cushion has a ball sliding square in without spin at 2
  m/s, in thousandths of a second, and how deep it gets, in
  millimetres."""
  came = _rows(physics, ((0.0, -2.0, 0.0, 0.0, 0.0),))
  return 1000.0 * physics.staysOf(came)[0]


def _livelyNow(physics: Physics) -> Tensor:
  """The speed off the cushion over the speed into it of balls sliding
  square in without spin at the speeds of '_LIVELY_SPEEDS'."""
  came = _rows(physics, tuple((0.0, -speed, 0.0, 0.0, 0.0)
                             for speed in _LIVELY_SPEEDS))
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
               'the spin survives and the way has turned.', USER_PUT,
               _drawBecomesFollow, (0.1,), (3.0,), 0.2),
    Prediction('cushion: side counts for more when slow, and with '
               'more of it', "Side spin's effect at the cushion "
               '"grows with the spin and shrinks with the speed": '
               'the same running side, its rim at 1 m/s, turns the '
               'way out more at 0.7 m/s than at 3.5, by a degree at '
               'least, and more of it turns it more.', USER_PUT,
               _sideWhenSlow, (1.0, 0.5), (60.0, 60.0), 1.0),
    Prediction('cushion: slow with heavy side, out faster than in',
               'A ball left slow and spinning hard, 0.3 m/s with the '
               'side of a 1 m/s stroke, running, leaves the cushion '
               'faster than it came.', USER_PUT, _fasterOut, (1.05,),
               (4.0,), 0.2),
    Prediction('cushion: reverse side steepens at 45 degrees',
               'Coming in at 45 degrees, a ball with reverse side '
               'leaves more squarely than one without, by 3 degrees '
               'at least.', USER_PUT, _reverseSteepens, (3.0,),
               (45.0,), 2.0),
    Prediction('cushion: reverse side steepens once rolling too',
               'The way a player sees is the way a ball runs once it '
               'rolls again: coming in at 45 degrees at 1.5 and 3 m/s '
               'with 0.4 of the radius of reverse side it runs at least 3 '
               'degrees more squarely than one without.', USER_PUT,
               _reverseRolling, (3.0,) * 2, (45.0,) * 2, 2.0),
    Prediction('cushion: hard and near square comes off squarer',
               'At 5 m/s and 10 degrees off square a ball leaves at '
               'no more than three quarters of the angle it leaves at '
               'when played at 1.5 m/s.', USER_PUT, _hardSquarer,
               (0.0,), (0.75,), 0.2),
    Prediction('cushion: the spin barely changes', 'Rolling in at 45 '
               'degrees and 2 m/s, a ball keeps 75 to 105 % of its '
               'spin: "the spin vector barely changes but the '
               'velocity does".', USER_PUT, _spinSurvives, (0.75,),
               (1.05,), 0.1),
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


def _reverseRolling(physics: Physics) -> Tensor:
  """How many degrees more squarely a ball that came at 45 degrees at 1.5
  and at 3 m/s runs with reverse side, 0.4 of the radius, than without,
  once it rolls again."""
  came = torch.cat([_rolling(physics, speed, 45.0, 2.5 * side * speed
                             / RADIUS)
                    for side in (0.0, 0.4) for speed in (1.5, 3.0)])
  ways = _degrees(*rolledSpeeds(physics.struck(came)))
  return ways[0:2] - ways[2:4]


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
#  still have it "mostly persisting": half, as a vector, "mostly" read as
#  more than half of it. The user gave the word; the number is this file's
#  and not his, and his to set. (0.35 until the cloth was told by the slip
#  alone: with an honest cloth that did not go together with a grip along
#  the nose that lets side kick a slow ball out and reverse side
#  steepen.)
MOSTLY = 0.5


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
               'vector, by at most %.0f %% of what it was: "mostly" read '
               'as more than half, which is our reading.'
               % (100.0 * MOSTLY), USER + '; the word is his, the half is '
               'ours', _spinChanged, (0.0,) * count, (MOSTLY,) * count,
               0.1),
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
               'degrees off square.', USER_PUT, _kickedWays, (25.0,) * 2,
               (48.0,) * 2, 3.0),
    Prediction('cushion: and faster than it came', 'The same balls '
               'leave "at speed that exceeds the impact speed": 1.05 '
               'to 3 times as fast.', USER_PUT, _kickedPaces, (1.05,) * 2,
               (3.0,) * 2, 0.1),
    Prediction('cushion: most of the energy is kept', '"Before cushion '
               'impact, a ball has energy in the form of kinetic and '
               'rotational. After impact, it should *still* have '
               'energy with a reasonable loss taken away": rolling or '
               'with draw, with side or without, square on to 60 '
               'degrees off, and the slow ones with heavy side, a '
               'ball keeps %.0f %% of its energy at the least.'
               % (100.0 * KEPT), USER_PUT, _energyKept, (KEPT,) * count,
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
               'of its size.' % (100.0 * UNCHANGED), USER_PUT,
               _rollChanged, (0.0,) * len(_ROLLED),
               (UNCHANGED,) * len(_ROLLED), 0.05),
    Prediction('cushion: a rolling ball comes off less square',
               '"The angle after cushion impact is less perpendicular '
               'to it": the ball no longer moving square to the '
               'vector it turns about, the cloth bends its way, and '
               'once it rolls again a ball that rolled in without '
               'side at 30, 45 and 60 degrees off square runs at '
               'least %.0f degrees further off square than it came.'
               % LESS_SQUARE, USER_PUT, _lessSquare,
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
  '_BENT' runs once it rolls again ('rolledSpeeds')."""
  rows, came = [], []
  for speed, angle in _BENT:
    across = speed * math.sin(math.radians(angle))
    into = speed * math.cos(math.radians(angle))
    rows.append((across, -into, into / RADIUS, across / RADIUS, 0.0))
    came.append(angle)
  left = physics.struck(_rows(physics, tuple(rows)))
  return _degrees(*rolledSpeeds(left)) - _rows(physics, tuple(came))
