"""
The exams of the learned table: whole shots, and balls off the bed, it is
looked at by after each round and never taught.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch

from ._club_shot import ClubShot
from ._geometry import offAny, roomOf
from ._heights import BALL, heightOf, offOf
from ._landings import landings
from ._measures import CUSHIONS, DIAMOND, FINE, FINEST, GRAVITY, RADIUS
from ._measures import REACH, STEP
from ._parts import rolledOf
from ._prediction import Prediction
from ._predictions import BOOKS, MOSTLY, NOTED, USER_PUT, _deviceOf, _rows
from ._predictions import _PERSIST, _spinChanged, rolledSpeeds

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor

  from ._physics import Physics

#  A stroke as told, as 'landings' takes it.
_AS_TOLD = ((1.0, 0.0, 0.0, 0.0),)
#  How far from a cushion, in diamonds, the middle of a ball frozen to it
#  is told: a thousandth of a millimetre off it, so that no rounding has
#  it lie inside.
_FROZEN = (REACH + 1e-6) / DIAMOND
#  The speeds at which balls roll into a cushion for the first exam.
_PACES = (0.2, 0.3, 0.5, 0.7, 1.0, 1.5, 2.0, 3.0, 4.5, 6.0)
#  The least a ball counts as running up the table where another is
#  told as so many times as fast, in m/s.
_CREEPS = 0.05


def exams() -> tuple[Prediction, ...]:
  """The 'exams' function returns what a table is only looked at by: whole
  shots of the user's, played from the stroke, and what a ball does off
  the bed. Each is a 'Prediction', with who says so and the numbers a
  table showing it would give; but it is in no round's list and gives no
  loss. What a table was never taught, and shows all the same, is worth
  more than what it was; and one it does not show is a question, to the
  model or to the user. Every number asked for is this file's, except
  where the statement has it from somebody."""
  steady = 2 * (len(_PACES) - 1)
  return (
    Prediction('cushion: harder in is harder out', 'A ball rolling into a '
               'cushion, square and at 45 degrees, runs off it the '
               'faster, once it rolls again, the faster it came, from 0.2 '
               'to 6 m/s: by at least 0.1 m/s for each m/s. Told is how '
               'much faster for each m/s, from each speed to the next, '
               'square, then at 45 degrees.', 'any player, not yet put to '
               'the user; the number is ours', _harderOut, (0.1,) * steady,
               (3.0,) * steady, 0.1),
    Prediction('cushion: rotation changed by a third at most', 'The '
               'user has rotation "mostly persisting" through a cushion. '
               'Until 2026-12-26 we read that as at most 35 %% of the spin '
               'changed, as a vector; what is taught now is at most '
               '%.0f %%. Both numbers are ours, and which he means he has '
               'not been asked: so this is what the first would miss. '
               'Told is the share changed of the balls the teaching asks '
               'about.' % (100.0 * MOSTLY), USER_PUT, _spinChanged,
               (0.0,) * len(_PERSIST), (0.35,) * len(_PERSIST), 0.1),
    Prediction("shot: the user's draw quiz", 'Ball 2 frozen on the short '
               'cushion half a diamond from the corner, ball 1 two '
               'diamonds up the middle of the table, sent to take ball 2 '
               'along the cushion, the next shot at the far end. The '
               'user: draw, not follow, which brakes the ball at that '
               'cushion. At 3 and 4 m/s, the tip half a radius low or '
               'high, draw sends ball 1 up the table at least 1.2 times '
               'as fast. Told is how many times, at 3 and at 4 m/s.',
               USER_PUT, _drawQuiz, (1.2,) * 2, (100.0,) * 2, 0.1),
    Prediction("shot: the user's second quiz, draw with left", 'Ball 1 a '
               'diamond from ball 2 and both by the short cushion, '
               'straight in at the corner, the next shot at the far end. '
               'The user: draw with left side, which brings ball 1 back '
               'to the long cushion behind it and kicks it up the table; '
               'right walks it towards the corner there. At 3 m/s, a '
               'tenth off full, left side leaves that cushion at least '
               '0.2 m/s faster up the table than right. Told is how much '
               'faster, in m/s, once rolling.', USER_PUT, _leftQuiz,
               (0.2,), (5.0,), 0.1),
    Prediction('shot: Tokyo drift', 'Slow with heavy top spin, a ball '
               'hits the same cushion several times. Ball 2 frozen on '
               'the cushion, ball 1 full on it from 45, 60 and 75 degrees '
               'off square at 2 m/s, the tip half a radius high, so that '
               'it gives its speed away and keeps its top spin: two '
               'touches at least before any other cushion. Told is how '
               'many, three at the most.', NOTED, _tokyoDrift,
               (2.0,) * 3, (3.0,) * 3, 1.0),
    Prediction('shot: doubling the long cushion', 'A ball sent flat into '
               'the long cushion close to the corner, 80 degrees off '
               'square, goes long, short and back to the same long with '
               'reverse side, and never without. Told is whether it came '
               'back, 1 or 0, at 1.5 and at 3 m/s: with half a radius of '
               'reverse side, then without side.', 'a shot carom players '
               'know, not yet put to the user; how flat is ours', _doubled,
               (1.0, 1.0, 0.0, 0.0), (1.0, 1.0, 0.0, 0.0), 1.0),
    Prediction('slate: a dropped ball comes back at half its speed',
               'Down on the cloth at 0.5, 1 and 2 m/s, falls of 1.3, 5 and '
               '20 cm, a ball comes up at 0.4 to 0.6 of it. The half is '
               "given to the slate's law, not learned: told is what the "
               'steps of time make of it. A ball dropped at the club '
               'would settle it.', BOOKS, _dropped, (0.4,) * 3, (0.6,) * 3,
               0.05),
    Prediction('balls: a full rolling hit hardly hops ball 1', 'Ball 2 '
               "rubs ball 1's front upwards as it stops it dead. Rolling "
               'full into it at 2, 4 and 6 m/s ball 1 hops a millimetre '
               'at the most, not to be seen, as the two grip each other '
               'the less the faster they slip. Told is the hop in '
               'millimetres.', 'our own sum: the grip Marlow measured '
               'the throw of pool balls by, from memory, turned upwards; '
               'nobody measured a hop', _hops, (0.0,) * 3, (1.0,) * 3, 0.2),
    Prediction('cushion: fast with heavy top spin a ball jumps', 'Fast '
               'with heavy top spin, a ball often jumps off the table. '
               'Across the table into a cushion at 5, 6 and 7 m/s, square '
               'and 20 degrees off, turning 1.25 times as fast as it '
               'rolls: 10 mm up in the mean, and one ball of three off '
               'the table. Told is how many millimetres the six balls '
               'rise and which share goes off, coming along the bed; then '
               'the same of balls that come 10 mm up in the air, as from '
               'a cue held up. Which of the two the user has seen he has '
               'not been asked. The one lifts a ball so far only where '
               "the nose rubs it so hard that nothing of its roll is "
               "left, which goes against his word that the roll's vector "
               'does not change; what the slate gives back of a hard '
               'press lifts it by millimetres.', NOTED, _jumps,
               (10.0, 1.0 / 3.0) * 2, (1000.0, 1.0) * 2, 1.0),
  )


def _harderOut(physics: Physics) -> Tensor:
  """How much faster balls rolling at a cushion run off it once they roll
  again, for each m/s they came faster, between each two of '_PACES' that
  follow each other: square on, then 45 degrees off. One that would roll
  back into the cushion has only the speed it has along it."""
  speeds = _rows(physics, _PACES)
  told = []
  for angle in (0.0, math.radians(45.0)):
    across, into = speeds * math.sin(angle), speeds * math.cos(angle)
    along, off = rolledSpeeds(physics.struck(torch.stack((
      across, -into, into / RADIUS, across / RADIUS,
      torch.zeros_like(speeds)), -1)))
    runs = torch.hypot(along, off.clamp_min(0.0))
    told.append((runs[1:] - runs[:-1]) / (speeds[1:] - speeds[:-1]))
  return torch.cat(told)


def _drawQuiz(physics: Physics) -> Tensor:
  """How many times as fast ball 1 runs up the table off the short
  cushion with draw as with follow, at 3 and at 4 m/s. It is sent at the
  place beside ball 2 where it takes it along the cushion, a millimetre
  clear of the cushion itself."""
  beside = (0.5 + 2.0 * RADIUS / DIAMOND, (REACH + 0.001) / DIAMOND)
  runs = _runsUp(physics, tuple(
    ClubShot('draw quiz', ((2.0, 2.0), (0.5, _FROZEN)), beside, speed, high)
    for speed in (3.0, 4.0) for high in (-0.5, 0.5)), 'foot', 1.0)
  return runs[0::2] / runs[1::2].clamp_min(_CREEPS)


def _leftQuiz(physics: Physics) -> Tensor:
  """How much faster ball 1 runs up the table off the long cushion behind
  it with left side than with right, in m/s: 3 m/s, the tip 0.44 of the
  radius low and 0.4 aside, a tenth of a ball's width off full on the side
  of the short cushion."""
  runs = _runsUp(physics, tuple(
    ClubShot('left quiz', ((3.0, 0.375), (2.0, 0.25)), (1.0, 0.9, -1.0),
             3.0, -0.44, side) for side in (-0.4, 0.4)), 'right', 4.0)
  return runs[0:1] - runs[1:2]


def _runsUp(physics: Physics, shots: tuple, cushion: str,
            seconds: float) -> Tensor:
  """Returns how fast the cue ball of each of 'shots' runs up the table
  once it rolls again after its first touch of the cushion named
  'cushion', in m/s; no number for one that has not been off it within
  'seconds'."""
  number = [name for name, _, _ in CUSHIONS].index(cushion)
  balls = torch.stack([shot.balls() for shot in shots]).to(
    _deviceOf(physics))
  told = torch.full_like(balls[:, 0, 0], float('nan'))
  within = torch.isfinite(told)

  def noted(_: Tensor, after: Tensor) -> Tensor:
    """Notes the speeds as the cue balls come off the cushion, and tells
    which have."""
    nonlocal told, within
    pressed = roomOf(after, offAny(after))[number, :, 0] < 0.0
    off = within & ~pressed & torch.isnan(told)
    told = torch.where(off, rolledOf(after[:, 0, 3],
                                     -RADIUS * after[:, 0, 4]), told)
    within = within | pressed
    return ~torch.isnan(told)

  physics.played(balls, seconds, STEP, FINE, FINEST, noted)
  return told


def _tokyoDrift(physics: Physics) -> Tensor:
  """How many times ball 1 touches the cushion ball 2 is frozen to before
  any other, full on ball 2 with follow from 45, 60 and 75 degrees off
  square, two centimetres away; within 1.6 s."""
  apart = (0.02 + 2.0 * RADIUS) / DIAMOND
  shots = []
  for angle in (45.0, 60.0, 75.0):
    way = math.radians(angle)
    shots.append(ClubShot('Tokyo drift', (
      (2.0 - apart * math.sin(way), _FROZEN + apart * math.cos(way)),
      (2.0, _FROZEN)), (1.0, 1.0, 1.0), 2.0, 0.5))
  touched = torch.stack([each[0, 0, :, 0] for each in landings(
    physics, tuple(shots), _AS_TOLD, 1.6)])
  same = (touched == touched.new_tensor(2.0)).to(touched)
  return torch.cumprod(same, -1).sum(-1).to(_deviceOf(physics))


def _doubled(physics: Physics) -> Tensor:
  """Whether a ball sent into the long cushion 80 degrees off square, 0.8
  of a diamond from the corner, touches long, short and the same long, 1
  or 0: at 1.5 and at 3 m/s with reverse side, and at both without."""
  way = math.radians(80.0)
  touches = (REACH / DIAMOND, 0.8)
  place = (touches[0] + 1.5 * math.cos(way), 0.8 + 1.5 * math.sin(way))
  told = landings(physics, tuple(
    ClubShot('doubling', (place,), touches, speed, 0.0, side)
    for side in (0.5, 0.0) for speed in (1.5, 3.0)), _AS_TOLD, 2.0)
  route = told[0].new_tensor((0.0, 2.0, 0.0))
  return torch.stack([(each[0, 0, :, 0] == route).all() for each in told]
                     ).to(next(physics.parameters()))


def _dropped(physics: Physics) -> Tensor:
  """The speed up over the speed down of balls that come down on the
  cloth at 0.5, 1 and 2 m/s."""
  down = _rows(physics, (0.5, 1.0, 2.0))
  balls = torch.zeros_like(down).unsqueeze(-1).repeat(1, BALL + 2)
  balls[:, 7], balls[:, 8] = physics.slate.sink, -down
  return physics.landed(balls)[:, 8] / down


def _hops(physics: Physics) -> Tensor:
  """How high ball 1 hops, in millimetres, rolling full into ball 2 at 2,
  4 and 6 m/s."""
  fast = _rows(physics, (2.0, 4.0, 6.0))
  one = torch.zeros_like(fast).unsqueeze(-1).repeat(1, BALL + 2)
  other = one.clone()
  one[:, 3], one[:, 4] = fast, -fast / RADIUS
  other[:, 1] = 2.0 * RADIUS
  first, _ = physics.collided(one, other)
  return 1000.0 * (first[:, 7] + first[:, 8].clamp_min(0.0) ** 2
                   / (2.0 * GRAVITY))


def _jumps(physics: Physics) -> Tensor:
  """How much higher than they came six fast balls with heavy top spin
  get after a long cushion, in millimetres, the mean, and the share of
  them that goes off the table, within 0.6 s: balls that come along the
  bed, then balls that come 10 mm up."""
  rows = []
  for high in (0.0, 0.01):
    for speed in (5.0, 6.0, 7.0):
      for angle in (0.0, math.radians(20.0)):
        into, up = speed * math.cos(angle), speed * math.sin(angle)
        turn = 1.25 / RADIUS
        rows.append(((REACH + 0.005, 4.0 * DIAMOND, -into, up, -turn * up,
                      -turn * into, 0.0, high, 0.0),))
  balls = _rows(physics, tuple(rows))
  came, most = balls[:, 0, 7], balls[:, 0, 7]

  def noted(_: Tensor, after: Tensor) -> Tensor:
    """Notes how high the balls are, and tells that none is over."""
    nonlocal most
    if heightOf(after, BALL) is not None:
      most = torch.maximum(most, after[:, 0, 7])
    return torch.zeros_like(most, dtype=torch.bool)

  balls = physics.played(balls, 0.6, STEP, FINE, FINEST, noted)
  rose = 1000.0 * (most - came).reshape(2, -1).mean(-1)
  off = offOf(balls)[:, 0].to(rose).reshape(2, -1).mean(-1)
  return torch.stack((rose, off), -1).reshape(-1)
