"""
The hard rules of the learned table, each with the search that looks
for a breach of it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch

from ._hard_rule import HardRule
from ._measures import COSINE, INERTIA, LENGTH, MASS, RADIUS, REACH, SINE
from ._measures import CUSHIONS, WIDTH
from ._physics import _backFrom, _seenAlong

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor

  from ._physics import Physics

#  How many situations each search tries, and how many tables it plays.
_TRIED = 4096
_TABLES = 128
#  What a mirror along a cushion, or across the line of two balls'
#  middles, does to a ball seen as a law sees it, and the turning of
#  the two ends of that line about: which ball is called the first.
_MIRROR = (-1.0, 1.0, 1.0, -1.0, -1.0)
_ABOUT = (-1.0, -1.0, -1.0, -1.0, 1.0)
#  A ball seen as a law sees it, each number as its motion: the spins
#  times the radius, so that every number is a speed.
_SPEEDS = (1.0, 1.0, RADIUS, RADIUS, RADIUS)


def hardRules() -> tuple[HardRule, ...]:
  """The 'hardRules' function returns the rules the learned table must
  obey whatever it has learned, in the order they were laid down."""
  return (
    HardRule('rigid spheres', "A ball is a rigid sphere: it has a "
             "place, a speed and a spin and nothing else, and its "
             "speed and spin change only by impulses acting where it "
             "is touched, at a cushion's nose, at the slate under it, "
             "at another ball.", _rigid, 2e-3),
    HardRule('pushes only', 'A cushion, the slate and a ball push; '
             'none of them ever pulls.', _pushes, 1e-6),
    HardRule('friction within its share', 'A friction is never more '
             'than its share of the push it belongs to, at the nose, '
             'at the slate and between two balls.', _friction, 1e-5),
    HardRule('they part', 'A ball leaves the cushion that sent it '
             'back, and two balls that met part.', _parts, 1e-5),
    HardRule('no energy of nothing', 'The energy of the balls, of '
             'their motion and their spin, never rises: not on the '
             'cloth, not at a cushion, not when two meet, not over a '
             'whole table played.', _energy, 2e-4),
    HardRule('momentum is traded', 'What one ball gains of momentum '
             'as two meet the other loses, exactly.', _momentum, 2e-4),
    HardRule('mirror images', 'A situation mirrored comes out '
             'mirrored: along a cushion, across the line of two '
             "balls' middles, and on the cloth; it makes no difference "
             'which of two balls is called the first, nor which way '
             'the cloth is looked along.', _mirror, 2e-3),
    HardRule('every cushion alike', 'The four cushions send the same '
             'ball back the same way, each seen from itself.', _alike,
             2e-3),
    HardRule('rest stays rest', 'A ball at rest without spin, touched '
             'by nothing, stays as it lies.', _rest, 0.0),
    HardRule('no overlap, none past a cushion', 'No two balls are ever '
             'nearer than two radii, middle to middle, and none lies '
             'past the place where it touches a cushion.', _apart, 2e-5),
    HardRule('the same every time', 'The same table played twice goes '
             'the same way: nothing is left to chance.', _same, 0.0),
    HardRule('no contact gives energy', 'No contact puts energy in. '
             "Reckoned over a bounce or a meeting, the push of a "
             "cushion's nose and the push between two balls give back "
             'no more than they took, and no friction does work for '
             'the slip it acts on: not at the nose, not at the slate '
             'under the ball, not between two balls.', _gives, 2e-5),
  )


def _deviceOf(physics: Physics) -> torch.device:
  """Returns where the table 'physics' is kept."""
  return next(physics.parameters()).device


def _drawn(physics: Physics, chance: torch.Generator, low: tuple,
           high: tuple, count: int = _TRIED) -> Tensor:
  """Returns 'count' rows drawn by 'chance', each number between its
  'low' and its 'high', where the table 'physics' is kept."""
  low, high = torch.tensor(low), torch.tensor(high)
  rows = torch.rand(count, len(low), generator=chance) * (high - low) + low
  return rows.to(_deviceOf(physics))


def _coming(physics: Physics, chance: torch.Generator) -> Tensor:
  """Returns balls coming at a cushion, seen from it: any speed along
  it, into it from a crawl to a smash, any spin a cue could give and
  more."""
  return _drawn(physics, chance, (-4.0, -6.0, -250.0, -250.0, -250.0),
                (4.0, -0.02, 250.0, 250.0, 250.0))


def _closing(physics: Physics, chance: torch.Generator) -> tuple:
  """Returns pairs of balls closing on each other, seen along the line
  of their middles."""
  one = _drawn(physics, chance, (-3.0, 0.02, -250.0, -250.0, -250.0),
               (3.0, 6.0, 250.0, 250.0, 250.0))
  other = _drawn(physics, chance, (-3.0, -3.0, -250.0, -250.0, -250.0),
                 (3.0, 0.0, 250.0, 250.0, 250.0))
  return one, other


def _tables(physics: Physics, chance: torch.Generator) -> Tensor:
  """Returns tables of three balls, each in its own third of the
  length, moving and spinning any way."""
  third = LENGTH / 3.0
  balls = []
  for k in range(3):
    balls.append(_drawn(
      physics, chance,
      (REACH, k * third + 2.0 * RADIUS, -5.0, -5.0, -150.0, -150.0,
       -150.0),
      (WIDTH - REACH, (k + 1) * third - 2.0 * RADIUS, 5.0, 5.0, 150.0,
       150.0, 150.0), _TABLES))
  return torch.stack(balls, 1)


def _energyOf(ball: Tensor) -> Tensor:
  """Returns the energy of a ball seen as a law sees it."""
  return 0.5 * MASS * (ball[..., 0:2] ** 2).sum(-1) + 0.5 * INERTIA * (
    ball[..., 2:5] ** 2).sum(-1)


def _off(one: Tensor, other: Tensor) -> Tensor:
  """Returns how far two balls seen as a law sees them are apart at
  the most, every number as a speed."""
  scale = one.new_tensor(_SPEEDS)
  return ((one - other) * scale).abs().max()


def _rigid(physics: Physics, chance: torch.Generator) -> Tensor:
  """The ball leaving a cushion is the ball coming plus its impulses,
  each at its own lever; so are two balls parting."""
  came = _coming(physics, chance)
  push, up, along, _, toTable, slateAlong = physics.cushion.impulsesOf(
    came).unbind(-1)
  reach = RADIUS / INERTIA
  told = came + torch.stack((
    (along + slateAlong) / MASS,
    (COSINE * push + SINE * up + toTable) / MASS,
    reach * (toTable - up), reach * (SINE * along - slateAlong),
    reach * COSINE * along), -1)
  worst = _off(physics.cushion.struck(came), told)
  one, other = _closing(physics, chance)
  across, along, up = physics.collision.impulseOf(one, other).unbind(-1)
  nothing = torch.zeros_like(up)
  turn = torch.stack((nothing, nothing, -reach * up, nothing,
                      reach * across), -1)
  move = torch.stack((across, along, nothing, nothing, nothing), -1) / MASS
  first, second = physics.collision.parted(one, other)
  return torch.maximum(worst, torch.maximum(
    _off(first, one - move + turn), _off(second, other + move + turn)))


def _pushes(physics: Physics, chance: torch.Generator) -> Tensor:
  """The nose's push, the slate's and the push between two balls are
  never below nought."""
  impulses = physics.cushion.impulsesOf(_coming(physics, chance))
  least = torch.minimum(impulses[..., 0].min(), impulses[..., 3].min())
  between = physics.collision.impulseOf(*_closing(physics, chance))
  return -torch.minimum(least, between[..., 1].min())


def _friction(physics: Physics, chance: torch.Generator) -> Tensor:
  """Each friction is within its share of its push."""
  cushion = physics.cushion
  push, up, along, floor, toTable, slateAlong = cushion.impulsesOf(
    _coming(physics, chance)).unbind(-1)
  nose = (torch.hypot(up, along) - cushion.noseGrip() * push).max()
  slate = (torch.hypot(toTable, slateAlong)
           - cushion.slateGrip() * floor).max()
  across, along, up = physics.collision.impulseOf(
    *_closing(physics, chance)).unbind(-1)
  balls = (torch.hypot(across, up) - physics.collision.grip() * along).max()
  return torch.maximum(nose, torch.maximum(slate, balls))


def _parts(physics: Physics, chance: torch.Generator) -> Tensor:
  """A ball leaves the cushion; two balls that met do not close."""
  left = physics.cushion.struck(_coming(physics, chance))
  first, second = physics.collision.parted(*_closing(physics, chance))
  return torch.maximum(-left[..., 1].min(),
                       (first[..., 1] - second[..., 1]).max())


def _energy(physics: Physics, chance: torch.Generator) -> Tensor:
  """The energy after is never more than the energy before, as a
  share of it: at a cushion, between two balls, on the cloth for a
  short time and a long, and over tables played."""
  came = _coming(physics, chance)
  had = _energyOf(came)
  worst = ((_energyOf(physics.cushion.struck(came)) - had) / had).max()
  one, other = _closing(physics, chance)
  had = _energyOf(one) + _energyOf(other)
  first, second = physics.collision.parted(one, other)
  worst = torch.maximum(worst, (
    (_energyOf(first) + _energyOf(second) - had) / had).max())
  tables = _tables(physics, chance)
  for seconds in (0.001, 0.01, 0.05):
    had = physics.energyOf(tables)
    rubbed = physics.cloth.rubbed(tables, seconds)
    worst = torch.maximum(worst, (
      (physics.energyOf(rubbed) - had) / had).max())
  had = physics.energyOf(tables)
  for _ in range(10):
    tables = physics.played(tables, 0.04, 0.002)
    has = physics.energyOf(tables)
    worst = torch.maximum(worst, ((has - had) / (had + 1e-9)).max())
    had = has
  return worst


def _momentum(physics: Physics, chance: torch.Generator) -> Tensor:
  """The two balls' speeds summed are the same after as before."""
  one, other = _closing(physics, chance)
  first, second = physics.collision.parted(one, other)
  return ((first + second - one - other)[..., 0:2]).abs().max()


def _mirror(physics: Physics, chance: torch.Generator) -> Tensor:
  """Mirrored in, mirrored out: at a cushion, between two balls, the
  two balls called the other way round, and on the cloth turned and
  mirrored."""
  came = _coming(physics, chance)
  mirror, about = came.new_tensor(_MIRROR), came.new_tensor(_ABOUT)
  worst = _off(physics.cushion.struck(came * mirror),
               physics.cushion.struck(came) * mirror)
  one, other = _closing(physics, chance)
  first, second = physics.collision.parted(one, other)
  for sign in (mirror, None):
    if sign is None:
      a, b = physics.collision.parted(other * about, one * about)
      a, b = b * about, a * about
    else:
      a, b = physics.collision.parted(one * sign, other * sign)
      a, b = a * sign, b * sign
    worst = torch.maximum(worst, torch.maximum(_off(a, first),
                                               _off(b, second)))
  balls = _tables(physics, chance)[:, 0, :]
  rubbed = physics.cloth.rubbed(balls, 0.01)
  turn = 0.7
  cosine, sine = math.cos(turn), math.sin(turn)
  for image in (lambda ball: _turned(ball, cosine, sine),
                lambda ball: ball * ball.new_tensor(
                  (-1.0, 1.0, -1.0, 1.0, 1.0, -1.0, -1.0))):
    gap = physics.cloth.rubbed(image(balls), 0.01) - image(rubbed)
    gap = gap * gap.new_tensor((1.0, 1.0, 1.0, 1.0, RADIUS, RADIUS,
                                RADIUS))
    worst = torch.maximum(worst, gap.abs().max())
  return worst


def _turned(ball: Tensor, cosine: float, sine: float) -> Tensor:
  """Returns a ball on the cloth turned about the upright."""
  x, y, vx, vy, wx, wy, wz = ball.unbind(-1)
  return torch.stack((cosine * x - sine * y, sine * x + cosine * y,
                      cosine * vx - sine * vy, sine * vx + cosine * vy,
                      cosine * wx - sine * wy, sine * wx + cosine * wy,
                      wz), -1)


def _alike(physics: Physics, chance: torch.Generator) -> Tensor:
  """Each of the four cushions sends a ball back as the law has it,
  seen from that cushion."""
  came = _coming(physics, chance)
  told = physics.cushion.struck(came)
  worst = torch.zeros(()).to(came.device)
  nothing = torch.zeros(came.shape[0], 7).to(came.device)
  for cushion, (_, (nx, ny), _) in enumerate(CUSHIONS):
    nx, ny = came.new_tensor(nx), came.new_tensor(ny)
    sent = physics.bounced(_backFrom(nothing, came, nx, ny), cushion)
    worst = torch.maximum(worst, _off(_seenAlong(sent, nx, ny), told))
  return worst


def _rest(physics: Physics, chance: torch.Generator) -> Tensor:
  """Balls at rest stay exactly as they lie, on the cloth alone and
  on a table played."""
  tables = _tables(physics, chance)
  tables = torch.cat((tables[..., 0:2], torch.zeros_like(tables[..., 2:7])),
                     -1)
  rubbed = physics.cloth.rubbed(tables, 0.01)
  played = physics.played(tables, 0.05, 0.002)
  return torch.maximum((rubbed - tables).abs().max(),
                       (played - tables).abs().max())


def _apart(physics: Physics, chance: torch.Generator) -> Tensor:
  """Over tables played, looked at every little while: how far two
  balls ever overlap, or one lies past a cushion, in metres."""
  tables = _tables(physics, chance)
  worst = torch.zeros(()).to(tables.device)
  for _ in range(20):
    tables = physics.played(tables, 0.02, 0.002)
    x, y = tables[..., 0], tables[..., 1]
    past = torch.stack(((REACH - x).max(), (x - WIDTH + REACH).max(),
                        (REACH - y).max(), (y - LENGTH + REACH).max())).max()
    worst = torch.maximum(worst, past)
    for i in range(3):
      for j in range(i + 1, 3):
        gap = tables[:, i, 0:2] - tables[:, j, 0:2]
        short = 2.0 * RADIUS - (gap * gap).sum(-1).sqrt()
        worst = torch.maximum(worst, short.max())
  return worst


def _same(physics: Physics, chance: torch.Generator) -> Tensor:
  """The same tables played twice come out the same to the last
  digit."""
  tables = _tables(physics, chance)
  return (physics.played(tables, 0.1, 0.002)
          - physics.played(tables, 0.1, 0.002)).abs().max()


def _gives(physics: Physics, chance: torch.Generator) -> Tensor:
  """The work of each contact over a bounce and over a meeting, its
  impulse times the mean of its touching point's speed before and
  after, as a share of the energy before: the nose's push, the nose's
  friction, the slate's friction; the push between two balls and
  their friction. The most of them."""
  came = _coming(physics, chance)
  push, up, along, _, toTable, slateAlong = physics.cushion.impulsesOf(
    came).unbind(-1)
  vt, vn, wt, wn, wz = (0.5 * (came + physics.cushion.struck(came))
                        ).unbind(-1)
  works = torch.stack((
    push * COSINE * vn,
    up * (vn * SINE - RADIUS * wt)
    + along * (vt + RADIUS * (wn * SINE + wz * COSINE)),
    toTable * (vn + RADIUS * wt) + slateAlong * (vt - RADIUS * wn)), -1)
  worst = (works / _energyOf(came).unsqueeze(-1)).max()
  one, other = _closing(physics, chance)
  first, second = physics.collision.parted(one, other)
  across, along, up = physics.collision.impulseOf(one, other).unbind(-1)
  a, b = 0.5 * (one + first), 0.5 * (other + second)
  works = torch.stack((
    along * (b[..., 1] - a[..., 1]),
    -across * (a[..., 0] - b[..., 0] - RADIUS * (a[..., 4] + b[..., 4]))
    - up * RADIUS * (a[..., 2] + b[..., 2])), -1)
  had = (_energyOf(one) + _energyOf(other)).unsqueeze(-1)
  return torch.maximum(worst, (works / had).max())
