"""
The hard rules of the learned table, each with the search that looks
for a breach of it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import copy
import itertools
import math
from typing import TYPE_CHECKING

import torch

from ._cloth_law import ClothLaw
from ._collision_law import CollisionLaw
from ._cushion_law import CushionLaw
from ._geometry import backFrom, leanOf, offAny, overlapsOf, roomOf
from ._geometry import seenAlong
from ._hard_rule import HardRule
from ._heights import BALL, SEEN, lineOf, offOf, reachOf, tilted, widened
from ._measures import CLOSEST, CREST, CUSHIONS, DEEPEST, FINE, FINEST
from ._measures import GRAVITY, HAIR, INERTIA, LENGTH, MASS, NOSE, RADIUS
from ._measures import REACH, SUNK, WIDTH
from ._parts import lengthOf, rolledOf
from ._watched_walls import WatchedWalls

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor

  from ._physics import Physics

#  How many situations each search tries, how many of them in the air,
#  how many tables of three balls it plays, how many balls or pairs it
#  throws in the air, how many it lets bounce or sends at a cushion, how
#  many pairs it lays all but touching, and how many tables of three it
#  plays once for each way of naming the balls.
_TRIED = 4096
_ALOFT = 2048
_TABLES = 128
_THROWN = 256
_SENT = 96
_BESIDE = 512
_NAMED = 48
#  What a mirror along a cushion, or across the line of two balls'
#  middles, does to a ball seen as a law sees it, and the turning of
#  the two ends of that line about: which ball is called the first.
_MIRROR = (-1.0, 1.0, 1.0, -1.0, -1.0, 1.0, 1.0)
_ABOUT = (-1.0, -1.0, -1.0, -1.0, 1.0, 1.0, 1.0)
#  A ball seen as a law sees it, each number as its motion: the spins
#  times the radius, the height over a hundredth of a second, so that
#  every number is a speed.
_SPEEDS = (1.0, 1.0, RADIUS, RADIUS, RADIUS, 100.0, 1.0)
#  How deep the cloth's resistance to rolling can hold a ball lying in a
#  cushion, in metres: at the most it may be, against the softest spring a
#  cushion may learn, it is six thousandths of a millimetre.
_HELD = 1e-5
#  What becomes of a ball in a corner seen across the corner's diagonal:
#  which of its numbers each number is, and with what sign. Such a mirror
#  turns the spins about the level lines round as well.
_ACROSS = (1, 0, 3, 2, 5, 4, 6, 7, 8)
_SIGNS = (1.0, 1.0, 1.0, 1.0, -1.0, -1.0, -1.0, 1.0, 1.0)


def hardRules() -> tuple[HardRule, ...]:
  """The 'hardRules' function returns the rules the learned table must
  obey whatever it has learned, in the order they were laid down."""
  return (
    HardRule('rigid spheres', "A ball is a rigid sphere: it has a "
             "place, a height, a speed and a spin and nothing else, and "
             "its speed and spin change only by impulses acting where "
             "it is touched, at a cushion's nose, at the slate under "
             "it, at another ball, and by its own weight, which turns "
             "nothing; but that the cloth's own resistance to rolling "
             "and to turning wears its spin down.", _rigid, 2e-3),
    HardRule('pushes only', 'A cushion, the slate and a ball push; '
             'none of them ever pulls, and the slate does not push a '
             'ball in the air at all.', _pushes, 1e-6),
    HardRule('friction within its share', 'A friction is never more '
             'than its share of the push it belongs to, at the nose, '
             'at the slate, under a ball that lands too, and between '
             'two balls.', _friction, 1e-5),
    HardRule('they part', 'Two balls that met part along the line of '
             'their middles as it then is, in space; a ball lying on '
             'the cloth that comes at a cushion is never left going '
             'into it faster than it came; and the cushion drives no '
             'ball further out, however it lies, while the ball is '
             'lower than its top.', _parts, 1e-5),
    HardRule('no energy of nothing', 'The energy of the balls, of '
             'their motion, their spin and their height, never rises: '
             'not on the cloth, not through a cushion, not when two '
             'meet, not when the cloth pulls two together that lie '
             'thousandths of a millimetre apart, not over a whole table '
             'played, looked at whenever no ball of it is in a cushion, '
             'pressed against another or landing.', _energy, 2e-4),
    HardRule('momentum is traded', 'What one ball gains of momentum '
             'from the other as two meet, along the cloth and up, the '
             'other loses, exactly; only the slate under them, and '
             'their weight, add to the two.', _momentum, 2e-4),
    HardRule('mirror images', 'A situation mirrored comes out '
             'mirrored: along a cushion, across the line of two '
             "balls' middles, and on the cloth; it makes no difference "
             'which of two balls is called the first, nor which way '
             'the cloth is looked along.', _mirror, 2e-3),
    HardRule('every cushion alike', 'The four cushions send the same '
             'ball back the same way, each seen from itself: as the law '
             'has it and as a table is played.', _alike, 2e-3),
    HardRule('rest stays rest', 'A ball lying at rest without spin, '
             'touched by nothing or laid touching another ball or a '
             'cushion, stays as it lies, wherever on the table that '
             'is.', _rest, 0.0),
    HardRule('no overlap, none past a cushion', 'No two balls are ever '
             'pressed deeper into each other than a ball gives, three '
             'millimetres; none sinks into a cushion deeper than the '
             'rubber gives, two centimetres past the place where it '
             'first touches at its height, nor into the cloth deeper '
             'than three millimetres; so only a ball higher than the '
             'nose passes over it. It is the springs that see to that: '
             'the walls behind them never have to move a ball. And one '
             'that has gone off the table touches nothing any more and '
             'never comes back.', _apart, 0.0),
    HardRule('the same every time', 'The same table played twice goes '
             'the same way: nothing is left to chance.', _same, 0.0),
    HardRule('no contact gives energy', 'No contact puts energy in. '
             "Over a ball's whole time in a cushion, over a meeting and "
             "over a landing, however slow, the push of a cushion's "
             'nose, the push between two balls and the push of the slate '
             'give back no more than they took and held, and no '
             'friction does work '
             'for the slip it acts on: not at the nose, not at the '
             'slate under the ball, not between two balls.', _gives,
             2e-4),
    HardRule('flight', 'A ball in the air is moved by its weight alone: '
             'its speed along the table and its spin stay as they are, '
             'to the last digit, and it falls 9.81 m/s faster every '
             'second.', _flight, 2e-4),
    HardRule('the cloth lifts nothing', 'A ball lying on the cloth, '
             'rolling, sliding or turning as it likes, stays down until '
             'something other than the cloth touches it.', _lying, 0.0),
    HardRule('a hop dies', 'A ball left to bounce never comes higher '
             'than it was before, and in the end it lies still on the '
             'cloth, up and down.', _hops, 1e-5),
    HardRule('no way is up in the air', 'Two balls that meet in the air '
             'know nothing of up and down: the same meeting turned any '
             'way in space comes out turned.', _turnedAbout, 1e-2),
    HardRule('down or off', 'Every ball comes down in the end: it lies '
             'on the cloth inside the cushions or is off the table; '
             'none hangs in the rubber or stands on the nose.',
             _downOrOff, 0.0),
    HardRule('names make no difference', 'It makes no difference in '
             'which order the balls of a table are named, three that '
             'meet at once as well, nor in which order the cushions '
             'are: a corner mirrored across its diagonal sends a ball '
             'back mirrored.', _named, 0.0),
    HardRule('a ball that gets there touches', 'A ball rolling on to '
             'another or on to a cushion that lies a hair ahead of it '
             'gets there and presses it, however slowly it rolls and '
             'wherever on the table they lie.', _arriving, 0.0),
    HardRule('the cloth does not know how fast a ball travels', 'The '
             'same slip over the cloth under the same press is rubbed '
             'away as fast, the same roll slowed as fast and the same '
             'side worn off as fast, however fast the ball travels.',
             _travelling, 1e-3),
    HardRule('the wall is never needed', 'A cushion stops a ball sent '
             'square at it at up to 10 m/s by its own push, before the '
             'depth no ball gets to: played on the table, where that '
             'depth is a wall, it comes off as fast as it does where '
             'there is none.', _walled, 1e-2),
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


#  ----- the situations tried ----------------------------------------------

def _coming(physics: Physics, chance: torch.Generator) -> Tensor:
  """Returns balls coming at a cushion, seen from it: any speed along
  it, into it from a crawl to a smash, any spin a cue could give and
  more; the last '_ALOFT' of them in the air, as high as a ball on the
  cushion's top lies, rising or falling."""
  low = (-4.0, -6.0, -250.0, -250.0, -250.0)
  high = (4.0, -0.02, 250.0, 250.0, 250.0)
  return torch.cat((
    widened(_drawn(physics, chance, low, high, _TRIED - _ALOFT), SEEN),
    _drawn(physics, chance, low + (0.0, -1.0), high + (CREST, 1.0),
           _ALOFT)), 0)


def _closing(physics: Physics, chance: torch.Generator) -> tuple:
  """Returns pairs of balls closing on each other, seen along the
  level line under that of their middles; in the last '_ALOFT' of them
  both may be in the air."""
  pairs = []
  for low, high in (((-3.0, 0.02), (3.0, 6.0)), ((-3.0, -3.0), (3.0, 0.0))):
    low, high = low + (-250.0,) * 3, high + (250.0,) * 3
    pairs.append(torch.cat((
      widened(_drawn(physics, chance, low, high, _TRIED - _ALOFT), SEEN),
      _drawn(physics, chance, low + (0.0, -1.0), high + (0.04, 1.0),
             _ALOFT)), 0))
  return tuple(pairs)


def _landing(physics: Physics, chance: torch.Generator) -> Tensor:
  """Returns balls on the table just touching the cloth and coming
  down on it at a tenth of a metre a second to three, moving and
  spinning any way."""
  balls = _drawn(physics, chance,
                 (0.7, 1.4, -4.0, -4.0, -250.0, -250.0, -250.0, 0.0, -3.0),
                 (0.7, 1.4, 4.0, 4.0, 250.0, 250.0, 250.0, 0.0, -0.1),
                 _TRIED // 4)
  balls[:, 7] = physics.slate.sink
  return balls


def _nosed(physics: Physics, chance: torch.Generator) -> tuple:
  """Returns balls in the air pressed up to a centimetre into the left
  cushion, no higher than its nose touches them; the same one step
  later, as short a step as a table is ever played by; and what the
  nose gave each in that step, their weight left out: an impulse across
  the table, along it and up, in N s."""
  balls = _drawn(physics, chance,
                 (0.0, 1.0, -5.0, -4.0, -250.0, -250.0, -250.0, 0.0004,
                  -1.5),
                 (0.01, 1.8, 0.5, 4.0, 250.0, 250.0, 250.0, 0.036, 1.5))
  balls = torch.cat((reachOf(balls, None).unsqueeze(-1) - balls[..., 0:1],
                     balls[..., 1:]), -1)
  left = physics.played(balls.unsqueeze(1), FINEST).squeeze(1)
  return balls, left, _gained(balls, left, FINEST)


def _gained(balls: Tensor, left: Tensor, seconds: float) -> Tensor:
  """Returns the impulse on each of 'balls' that made it 'left'
  'seconds' later, its weight left out: across the table, along it and
  up, in N s."""
  gain = left[..., (2, 3, 8)] - balls[..., (2, 3, 8)]
  return MASS * (gain + gain.new_tensor((0.0, 0.0, GRAVITY * seconds)))


def _highPairs(physics: Physics, chance: torch.Generator, deep: float,
               ahead: float) -> tuple:
  """Returns pairs of balls a fifth of a metre over the bed and as far
  from two of the cushions, where a place is known ten times as well as
  at the table's far end; up to 'deep' into each other, or 'ahead'
  seconds from touching; the line of their middles any way in space,
  moving and spinning any way but closing at half a metre a second at
  the least: their middles, their speeds and their spins, each across
  the table, along it and up."""
  rows = _drawn(physics, chance,
                (-1.0,) * 3 + (-2.0,) * 6 + (-150.0,) * 6 + (0.0,),
                (1.0,) * 3 + (2.0,) * 6 + (150.0,) * 6 + (deep,), _THROWN)
  way = rows[:, 0:3] / lengthOf(rows[:, 0:3]).unsqueeze(-1)
  middle = rows.new_tensor((0.2, 0.2, 0.2))
  speed, spin = rows[:, 3:9].reshape(-1, 2, 3), rows[:, 9:15]
  closing = ((speed[:, 0] - speed[:, 1]) * way).sum(-1, True)
  speed = torch.stack((speed[:, 0] + way * (0.5 - closing).clamp_min(0.0),
                       speed[:, 1]), 1)
  half = way * (RADIUS + 0.5 * (ahead * closing.clamp_min(0.5)
                                - rows[:, 15:16]))
  return (torch.stack((middle - half, middle + half), 1), speed,
          spin.reshape(-1, 2, 3))


def _told(middle: Tensor, speed: Tensor, spin: Tensor) -> Tensor:
  """Returns balls on the table told by their middles, their speeds and
  their spins, each across the table, along it and up."""
  return torch.cat((middle[..., 0:2], speed[..., 0:2], spin,
                    middle[..., 2:3] - RADIUS, speed[..., 2:3]), -1)


def _tables(physics: Physics, chance: torch.Generator) -> Tensor:
  """Returns tables of three balls, each in its own third of the
  length, moving and spinning any way; every other ball, by chance, up
  to eight centimetres in the air, rising or falling. In every other table
  the second lies close ahead of the first and is about to be hit by it
  ('_sentAt'): left to themselves hardly any two of three balls meet in a
  fifth of a second."""
  third = LENGTH / 3.0
  balls = []
  for k in range(3):
    balls.append(_drawn(
      physics, chance,
      (RADIUS, k * third + 2.0 * RADIUS, -5.0, -5.0, -150.0, -150.0,
       -150.0, 0.0, -1.0),
      (WIDTH - RADIUS, (k + 1) * third - 2.0 * RADIUS, 5.0, 5.0, 150.0,
       150.0, 150.0, 0.08, 1.0), _TABLES))
  tables = torch.stack(balls, 1)
  aloft = (torch.rand(_TABLES, 3, 1, generator=chance) < 0.5).to(tables)
  tables = torch.cat((tables[..., 0:7], tables[..., 7:9] * aloft), -1)
  tables[::2, 0:2] = _sentAt(physics, chance, tables)[::2]
  return tables


def _sentAt(physics: Physics, chance: torch.Generator,
            tables: Tensor) -> Tensor:
  """Returns the first two balls of each of 'tables' so laid out that they
  meet within a hundredth of a second, closing at half a metre a second to
  six, full or thin: the second towards the middle of the table from the
  first, going along with it across the line they close along, spinning as
  it did, and as high as the first or lower, rising as fast."""
  way, thin, closing, ahead, goes, high = _drawn(
    physics, chance, (0.0, -1.2, 0.5, 0.0005, 0.0, 0.0),
    (0.5 * math.pi, 1.2, 6.0, 0.01, 4.0, 1.0), len(tables)).unbind(-1)
  first, second = tables[:, 0].clone(), tables[:, 1].clone()
  room = 4.0 * RADIUS
  first[:, 0] = first[:, 0].clamp(room, WIDTH - room)
  first[:, 1] = first[:, 1].clamp(room, LENGTH - room)
  middle = first.new_tensor((0.5 * WIDTH, 0.5 * LENGTH))
  line = torch.stack((torch.cos(way), torch.sin(way)), -1) * torch.where(
    first[:, 0:2] < middle, 1.0, -1.0)
  aside = torch.stack((line[:, 1], -line[:, 0]), -1)
  drifts = (first[:, 2:4] * aside).sum(-1)
  off = thin * RADIUS
  far = torch.sqrt(4.0 * RADIUS * RADIUS - off * off) + closing * ahead
  second[:, 0:2] = first[:, 0:2] + line * far.unsqueeze(-1) + (
    aside * off.unsqueeze(-1))
  for ball, fast in ((first, goes), (second, goes - closing)):
    ball[:, 2:4] = line * fast.unsqueeze(-1) + aside * drifts.unsqueeze(-1)
  second[:, 7], second[:, 8] = first[:, 7] * high, first[:, 8]
  return torch.stack((first, second), 1)


def _sent(physics: Physics, chance: torch.Generator) -> Tensor:
  """Returns tables of one ball sent hard at the foot cushion from close
  by, lying or up to six centimetres in the air: about half of them go
  over it."""
  return _drawn(physics, chance,
                (0.3, 0.05, -2.0, -8.0, -250.0, -250.0, -250.0, 0.0, -1.0),
                (1.1, 0.15, 2.0, -1.0, 250.0, 250.0, 250.0, 0.06, 1.0),
                _SENT).unsqueeze(1)


def _beside(physics: Physics, chance: torch.Generator) -> Tensor:
  """Returns tables of two balls up to three hundredths of a millimetre
  apart, both at rest but that the first spins, its rim at a centimetre
  a second to fifty, about any level line: the cloth pulls it any way. The
  slower the spin the less it hides of what a push gives, and the nearer
  the balls the harder a step too long would push them: small ones of
  both are drawn the oftenest."""
  rows = _drawn(physics, chance, (0.2, 0.2, 0.0, 0.0, 0.0, 0.0),
                (WIDTH - 0.2, LENGTH - 0.2, 2.0 * math.pi, 2.0 * math.pi,
                 1.0, 1.0), _BESIDE)
  x, y, way, turn, spin, apart = rows.unbind(-1)
  spin, apart = (0.01 + 0.49 * spin ** 2) / RADIUS, 3e-5 * apart ** 2
  tables = torch.zeros(_BESIDE, 2, BALL + 2).to(rows)
  tables[:, 0, 0], tables[:, 0, 1] = x, y
  tables[:, 0, 4], tables[:, 0, 5] = (spin * torch.cos(turn),
                                      spin * torch.sin(turn))
  tables[:, 1, 0] = x + (2.0 * RADIUS + apart) * torch.cos(way)
  tables[:, 1, 1] = y + (2.0 * RADIUS + apart) * torch.sin(way)
  return tables


def _split(physics: Physics, chance: torch.Generator) -> Tensor:
  """Returns tables of three balls: two laid touching, the line of
  their middles any way, and a third, spinning any way, about to hit
  them where they touch, or one of them first."""
  rows = _drawn(physics, chance, (0.3, 0.3, 0.0, 0.0, 0.5, 0.0, -80.0,
                                  -80.0, -80.0),
                (WIDTH - 0.3, LENGTH - 0.3, math.pi, 2.0 * math.pi, 6.0,
                 0.0005, 80.0, 80.0, 80.0), _NAMED)
  x, y, way, comes, speed, ahead = rows[:, 0:6].unbind(-1)
  line = torch.stack((torch.cos(way), torch.sin(way)), -1) * RADIUS
  goes = torch.stack((torch.cos(comes), torch.sin(comes)), -1)
  #  How far before the middle of the two the third is as it touches the
  #  nearer: it runs at that middle.
  beside = (line * goes).sum(-1).abs()
  back = beside + torch.sqrt(beside * beside + 3.0 * RADIUS * RADIUS)
  middle = torch.stack((x, y), -1)
  tables = torch.zeros(_NAMED, 3, BALL + 2).to(rows)
  tables[:, 0, 0:2] = middle - goes * (back + speed * ahead).unsqueeze(-1)
  tables[:, 0, 2:4] = goes * speed.unsqueeze(-1)
  tables[:, 0, 4:7] = rows[:, 6:9]
  tables[:, 1, 0:2], tables[:, 2, 0:2] = middle - line, middle + line
  return tables


def _cornered(physics: Physics, chance: torch.Generator) -> Tensor:
  """Returns tables of one ball going into the corner of the left and
  the foot cushion, from four millimetres off both to two in; every
  other one, by chance, up to three centimetres in the air."""
  balls = _drawn(physics, chance,
                 (REACH - 0.002, REACH - 0.002, -4.0, -4.0, -150.0, -150.0,
                  -150.0, 0.0, -0.5),
                 (REACH + 0.004, REACH + 0.004, 0.0, 0.0, 150.0, 150.0,
                  150.0, 0.03, 0.5), _NAMED)
  aloft = (torch.rand(_NAMED, 1, generator=chance) < 0.5).to(balls)
  return torch.cat((balls[:, 0:7], balls[:, 7:9] * aloft), -1).unsqueeze(1)


def _laid(physics: Physics, chance: torch.Generator) -> Tensor:
  """Returns tables of three balls at rest: two laid touching anywhere
  and any way, the third laid at one of the cushions."""
  rows = _drawn(physics, chance, (0.2, 0.2, 0.0, 0.1),
                (WIDTH - 0.2, LENGTH - 0.2, 2.0 * math.pi, 0.9), _TABLES)
  x, y, way, share = rows.unbind(-1)
  tables = torch.zeros(_TABLES, 3, BALL + 2).to(rows)
  tables[:, 0, 0], tables[:, 0, 1] = x, y
  tables[:, 1, 0] = x + 2.0 * RADIUS * torch.cos(way)
  tables[:, 1, 1] = y + 2.0 * RADIUS * torch.sin(way)
  for at, (_, (nx, ny), _) in enumerate(CUSHIONS):
    each = slice(at, None, len(CUSHIONS))
    near, on = (0, 1) if nx != 0.0 else (1, 0)
    ends = (WIDTH, LENGTH)
    tables[each, 2, near] = REACH if nx + ny > 0.0 else ends[near] - REACH
    tables[each, 2, on] = share[each] * ends[on]
  return tables


#  ----- the searches ------------------------------------------------------

def _energyOf(physics: Physics, ball: Tensor) -> Tensor:
  """Returns the energy of a ball seen as a law sees it."""
  return 0.5 * MASS * ((ball[..., 0:2] ** 2).sum(-1) + ball[..., 6] ** 2
                       ) + 0.5 * INERTIA * (ball[..., 2:5] ** 2).sum(-1) + (
    physics.slate.storedIn(ball[..., 5]))


def _off(one: Tensor, other: Tensor) -> Tensor:
  """Returns how far two balls seen as a law sees them are apart at
  the most, every number as a speed."""
  scale = one.new_tensor(_SPEEDS)
  return ((one - other) * scale).abs().max()


def _rigid(physics: Physics, chance: torch.Generator) -> Tensor:
  """The ball leaving a cushion is the ball coming plus its impulses,
  each at its own lever, its speed exactly and its spin but for what
  the cloth's own resistance to rolling and turning can have worn off
  under the slate's push; so are two balls parting. Its speed up is
  what the nose, the slate and its weight gave it, but for the little
  that is let go as a ball is laid on the bed. And in a single step the
  turning a ball gets at a nose or from another ball is that of the
  impulse it gets, at the place where they touch, worked out from the
  nose's height or the two middles alone ('_levered')."""
  came = _coming(physics, chance)
  (_, up, along, floor, toTable, slateAlong, off, lift, bySine, byCosine,
   weight) = physics.impulsesOf(came).unbind(-1)
  reach, nothing = RADIUS / INERTIA, torch.zeros_like(up)
  told = came + torch.stack((
    (along + slateAlong) / MASS, (off + toTable) / MASS,
    reach * (toTable - up), reach * (bySine - slateAlong),
    reach * byCosine, nothing, (lift + floor - weight) / MASS), -1)
  #  The most the cloth can wear off a spin, as a rim speed, for each
  #  newton second the slate pushes: rolling resistance and twist.
  wear = (2.5 * ClothLaw.DRAG / MASS + RADIUS * ClothLaw.TWIST / (
    MASS * GRAVITY)) * ClothLaw.SPAN
  #  The most a ball laid on the bed may still have moved up or down, and
  #  room for it to be laid down four times in one contact: a choice.
  laid = 4.0 * math.sqrt(GRAVITY * physics.slate.sink)

  def worstOf(left: Tensor, told: Tensor, floor: Tensor) -> Tensor:
    """The worst any of the balls 'left' is off what was 'told'."""
    gap = ((left - told) * left.new_tensor(_SPEEDS)).abs()
    return torch.stack((
      gap[..., 0:2].max(),
      (gap[..., 2:5] - (wear * floor).unsqueeze(-1)).max(),
      gap[..., 6].max() - laid)).max()

  worst = torch.maximum(_levered(physics, chance),
                        worstOf(physics.struck(came), told, floor))
  one, other = _closing(physics, chance)
  (_, _, _, firstAcross, firstAlong, secondAcross, secondAlong, floorOne,
   floorOther, across, level, lift, aboutAcross, aboutLevel, aboutUp, weight
   ) = physics.metImpulsesOf(one, other).unbind(-1)
  first, second = physics.parted(one, other)
  for left, came, way, x, y, floor in (
      (first, one, -1.0, firstAcross, firstAlong, floorOne),
      (second, other, 1.0, secondAcross, secondAlong, floorOther)):
    #  The slate's friction acts at the ball's lowest point.
    told = came + torch.stack((
      (way * across + x) / MASS, (way * level + y) / MASS,
      reach * (aboutAcross + y), reach * (aboutLevel - x),
      reach * aboutUp, nothing, (way * lift + floor - weight) / MASS), -1)
    worst = torch.maximum(worst, worstOf(left, told, floor))
  return worst


def _levered(physics: Physics, chance: torch.Generator) -> Tensor:
  """How far, as a rim speed, a step's turning of a ball is off what
  the step's impulse on it gives at the place where the ball is
  touched: balls pressed into a nose at any height, and pairs pressed
  together in the air. Where that place is is worked out here, from the
  measures and the balls' places alone."""
  balls, left, impulse = _nosed(physics, chance)
  sine = (NOSE - RADIUS - balls[:, 7]) / RADIUS
  way = torch.stack((-torch.sqrt(1.0 - sine * sine), torch.zeros_like(sine),
                     sine), -1)
  lever = RADIUS * RADIUS / INERTIA

  def worstOf(balls: Tensor, left: Tensor, way: Tensor,
              impulse: Tensor) -> Tensor:
    """The worst of balls touched a radius from their middles along
    'way'."""
    turned = RADIUS * (left[..., 4:7] - balls[..., 4:7])
    return (turned - lever * torch.linalg.cross(way, impulse)).abs().max()

  worst = worstOf(balls, left, way, impulse)
  middle, speed, spin = _highPairs(physics, chance, 0.1 * CLOSEST, 0.0)
  balls = _told(middle, speed, spin)
  left = physics.played(balls, FINEST)
  impulse = _gained(balls, left, FINEST)
  way = middle[:, 1] - middle[:, 0]
  way = way / lengthOf(way).unsqueeze(-1)
  return torch.maximum(worst, torch.maximum(
    worstOf(balls[:, 0], left[:, 0], way, impulse[:, 0]),
    worstOf(balls[:, 1], left[:, 1], -way, impulse[:, 1])))


def _pushes(physics: Physics, chance: torch.Generator) -> Tensor:
  """The nose's push, the slate's and the push between two balls are
  never below nought, over a whole contact and at an instant; and the
  slate's on a ball in the air is nought."""
  came, (one, other) = _coming(physics, chance), _closing(physics, chance)
  impulses = physics.impulsesOf(came)
  between = physics.metImpulsesOf(one, other)
  landed = physics.landImpulsesOf(_landing(physics, chance))
  #  At an instant: how deep in a cushion and in another ball, how high,
  #  how fast up and how hard pressed, any way they go together.
  depth, height, rising, load = _drawn(
    physics, chance, (-0.001, -0.002, -4.0, -40.0),
    (DEEPEST, 0.002, 4.0, 40.0)).unbind(-1)
  slate = physics.slate.carried(height, rising, load,
                                physics.slate.BEAT)[0]
  aloft = torch.where(height >= physics.slate.sink, slate, 0.0)
  pushes = (impulses[..., 0], impulses[..., 3], between[..., 1],
            between[..., 7:9], landed[..., 0], slate,
            physics.cushion.forces(came, depth)[..., 0],
            physics.collision.forces(one, other, 0.1 * depth)[..., 1])
  return torch.stack([-push.min() for push in pushes] + [aloft.max()]).max()


def _friction(physics: Physics, chance: torch.Generator) -> Tensor:
  """Each friction is within its share of its push: the nose's
  within the larger of its two grips, that between two balls within
  the most balls ever grip, the slate's within the most the cloth
  ever grips, in a cushion, in a meeting and over a landing."""
  cushion, most = physics.cushion, ClothLaw.GRIP * ClothLaw.GRIP_SPAN
  push, up, along, floor, toTable, slateAlong = physics.impulsesOf(
    _coming(physics, chance))[..., 0:6].unbind(-1)
  grip = torch.maximum(cushion.upGrip(), cushion.alongGrip())
  traded = physics.metImpulsesOf(*_closing(physics, chance))
  landed = physics.landImpulsesOf(_landing(physics, chance))
  return torch.stack([
    (torch.hypot(one, other) - share * pushed).max()
    for one, other, share, pushed in (
      (up, along, grip, push), (toTable, slateAlong, most, floor),
      (traded[..., 0], traded[..., 2], CollisionLaw.TIGHTEST,
       traded[..., 1]),
      (traded[..., 3], traded[..., 4], most, traded[..., 7]),
      (traded[..., 5], traded[..., 6], most, traded[..., 8]),
      (landed[..., 1], landed[..., 2], most, landed[..., 0]))]).max()


def _parts(physics: Physics, chance: torch.Generator) -> Tensor:
  """Two balls that met do not close along the line of their middles; a
  ball that came along the bed is not left going into a cushion faster
  than it came; and in no single step does the nose drive a ball out
  that is lower than where the nose's friction, at the most it ever
  grips, could beat its push."""
  came = _coming(physics, chance)[:_TRIED - _ALOFT]
  left = physics.struck(came)
  one, other = _closing(physics, chance)
  line = physics.metLineOf(one, other).unbind(-1)
  first, second = (seenAlong(ball, *line)
                   for ball in physics.parted(one, other))
  lean = leanOf(first, second, torch.zeros_like(first[..., 0]))
  balls, _, impulse = _nosed(physics, chance)
  rides = NOSE - RADIUS + RADIUS * math.sin(math.atan(
    1.0 / CushionLaw.TIGHTEST))
  out = torch.where(balls[:, 7] < rides, -impulse[:, 0] / MASS, 0.0)
  return torch.stack((
    (came[..., 1] - left[..., 1]).max(),
    (tilted(first, lean)[..., 1] - tilted(second, lean)[..., 1]).max(),
    out.max())).max()


def _energy(physics: Physics, chance: torch.Generator) -> Tensor:
  """The energy after is never more than the energy before, as a
  share of it: through a cushion, between two balls, on the cloth for
  a short time and a long, and over tables played, balls in the air
  among them and pairs all but touching that the cloth pulls together
  ('_beside'). A table played is looked at whenever none of its balls is
  in a cushion or pressing on the slate's spring and no two are pressed
  together: while they are, a spring holds a part of the energy, and a
  step of time reckons that part only to within the step."""
  came = _coming(physics, chance)
  had = _energyOf(physics, came)
  worst = ((_energyOf(physics, physics.struck(came)) - had) / had).max()
  one, other = _closing(physics, chance)
  had = _energyOf(physics, one) + _energyOf(physics, other)
  first, second = physics.parted(one, other)
  worst = torch.maximum(worst, ((
    _energyOf(physics, first) + _energyOf(physics, second) - had) / had
  ).max())
  tables = _tables(physics, chance)
  bed = tables[..., 0:7]
  for seconds in (0.001, 0.01, 0.05):
    had = physics.energyOf(bed)
    rubbed = physics.cloth.rubbed(bed, seconds)
    worst = torch.maximum(worst, (
      (physics.energyOf(rubbed) - had) / had).max())
  return torch.stack((worst, _risen(physics, tables, 10, 0.04),
                      _risen(physics, _beside(physics, chance), 3, 0.004)
                      )).max()


def _risen(physics: Physics, tables: Tensor, looks: int,
           seconds: float) -> Tensor:
  """Returns by how much the energy of any of 'tables' is ever over what
  it was as it was last free ('_free'), as a share of that, played on and
  looked at 'looks' times, 'seconds' apart; no bounds at all where a
  number is lost."""
  had = physics.energyOf(tables)
  worst = torch.zeros(()).to(had)
  for _ in range(looks):
    tables = physics.played(tables, seconds, 0.002)
    has = physics.energyOf(tables)
    if bool(has.isnan().any()):
      return torch.full_like(worst, math.inf)
    free = _free(physics, tables)
    rose = torch.where(free, (has - had) / (had + 1e-9),
                       torch.zeros_like(has))
    worst = torch.maximum(worst, rose.max())
    had = torch.where(free, has, had)
  return worst


def _free(physics: Physics, tables: Tensor) -> Tensor:
  """Tells of each table whether none of its balls is in a cushion or
  on the slate's spring and no two of them are pressed together."""
  off = offAny(tables)
  free = ((tables[..., 7:9] == 0.0).all(-1)
          | (tables[..., 7] >= physics.slate.sink)).all(-1)
  free = free & (roomOf(tables, off) >= 0.0).all(-1).all(0)
  return free & (overlapsOf(tables, off) <= 0.0).all(-1)


def _momentum(physics: Physics, chance: torch.Generator) -> Tensor:
  """The two balls' speeds summed change by what the slate's friction
  under them gives the two, and by nothing else; and in the air, where
  no slate is, by their weight's part and nothing else, up too."""
  one, other = _closing(physics, chance)
  first, second = physics.parted(one, other)
  traded = physics.metImpulsesOf(one, other)
  slate = (traded[..., 3:5] + traded[..., 5:7]) / MASS
  worst = ((first + second - one - other)[..., 0:2] - slate).abs().max()
  balls = _told(*_highPairs(physics, chance, 0.0, 2.5 * FINEST))
  left = physics.played(balls, 0.001)
  return torch.maximum(worst, _gained(balls, left, 0.001).sum(-2).abs(
    ).max() / MASS)


def _mirror(physics: Physics, chance: torch.Generator) -> Tensor:
  """Mirrored in, mirrored out: at a cushion, between two balls, the
  two balls called the other way round, and on the cloth turned and
  mirrored."""
  came = _coming(physics, chance)
  mirror, about = came.new_tensor(_MIRROR), came.new_tensor(_ABOUT)
  worst = _off(physics.struck(came * mirror),
               physics.struck(came) * mirror)
  one, other = _closing(physics, chance)
  first, second = physics.parted(one, other)
  for sign in (mirror, None):
    if sign is None:
      a, b = physics.parted(other * about, one * about)
      a, b = b * about, a * about
    else:
      a, b = physics.parted(one * sign, other * sign)
      a, b = a * sign, b * sign
    worst = torch.maximum(worst, torch.maximum(_off(a, first),
                                               _off(b, second)))
  balls = _tables(physics, chance)[:, 0, 0:7]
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
  seen from that cushion; and on a table played a ball that comes along
  the bed, just touching a cushion, comes off all four alike, seen from
  each: how far apart they are when a fiftieth of a second has gone. One in
  the air may land meanwhile, and how it then comes back up hangs on the
  last digit of when."""
  came = _coming(physics, chance)[::4]
  told = physics.struck(came)
  worst = torch.zeros(()).to(came.device)
  nothing = torch.zeros(came.shape[0], BALL + 2).to(came.device)
  #  Where along the cushions those played touch: far from any corner.
  sent = came[:len(came) // 2:4]
  on = _drawn(physics, chance, (0.5,), (0.9,), len(sent))[:, 0]
  first = None
  for cushion, (_, (nx, ny), along) in enumerate(CUSHIONS):
    nx, ny = came.new_tensor(nx), came.new_tensor(ny)
    back = physics.bounced(backFrom(nothing, came, nx, ny), cushion)
    worst = torch.maximum(worst, _off(
      seenAlong(back[..., 2:], nx, ny), told))
    balls = backFrom(nothing[:len(sent)], sent, nx, ny)
    balls[:, 0] = nx * (along + REACH - HAIR) + ny.abs() * on
    balls[:, 1] = ny * (along + REACH - HAIR) + nx.abs() * on
    left = seenAlong(physics.played(balls.unsqueeze(1), 0.02)[:, 0, 2:],
                     nx, ny)
    first = left if first is None else first
    worst = torch.maximum(worst, _off(left, first))
  return worst


def _rest(physics: Physics, chance: torch.Generator) -> Tensor:
  """Balls at rest stay exactly as they lie, on the cloth alone and
  on a table played, a coarse step at a time and a fine one: alone, two
  laid touching anywhere on the table, one laid at a cushion, three in a
  row laid touching, one laid in a corner and one touching it and a
  cushion; and beside a ball in the air."""
  tables = _tables(physics, chance)[..., 0:2]
  angle = _drawn(physics, chance, (0.0,), (2.0 * math.pi,), _TABLES)
  way = 2.0 * RADIUS * torch.cat((torch.cos(angle), torch.sin(angle)), -1)
  middle = way.new_tensor((0.5 * WIDTH, 0.5 * LENGTH))
  row = middle + torch.stack((-way, torch.zeros_like(way), way), 1)
  near, apart = REACH, REACH + 2.0 * RADIUS
  corners = tables.new_tensor((
    ((near, near), (apart, near), (WIDTH - near, LENGTH - near)),
    ((WIDTH - near, near), (WIDTH - near, apart), (near, LENGTH - near))))
  tables = torch.cat((tables, row, corners), 0)
  tables = torch.cat((tables, torch.zeros(*tables.shape[:-1], 7).to(
    tables)), -1)
  tables = torch.cat((tables, _laid(physics, chance)), 0)
  rubbed = physics.cloth.rubbed(tables[..., 0:7], 0.01)
  worst = (rubbed - tables[..., 0:7]).abs().max()
  above = tables.clone()
  above[:_TABLES:4, 0, 7] = 0.3
  for began in (tables, above):
    lies = (began[..., 7] == 0.0).unsqueeze(-1)
    for seconds, step in ((0.05, 0.002), (0.005, FINE)):
      gap = physics.played(began, seconds, step) - began
      worst = torch.maximum(worst, torch.where(lies, gap, 0.0).abs().max())
  return worst


def _apart(physics: Physics, chance: torch.Generator) -> Tensor:
  """Over tables played: how far the walls behind the springs ever had to
  move a ball, in metres, at any step of the play ('WatchedWalls'); looked
  at every little while, how much deeper two balls are pressed into each
  other than a ball gives, or one lies in a cushion than the rubber gives
  at its height, or in the cloth; and how far a ball off the table has
  moved since it went. Tables of three balls, two of them about to meet in
  every other one, and single balls sent hard at a cushion."""
  watched = copy.copy(physics)
  watched.walls = WatchedWalls()
  worst = torch.zeros(()).to(_deviceOf(physics))
  for tables in (_tables(physics, chance), _sent(physics, chance)):
    for _ in range(10):
      before, gone = tables, offOf(tables)
      tables = watched.played(before, 0.02, 0.002)
      off = offAny(tables)
      moved = torch.where(gone, (tables - before).abs().amax(-1), 0.0)
      deep = [moved, -roomOf(tables, off) - DEEPEST, -SUNK - tables[..., 7]]
      if tables.shape[-2] > 1:
        deep.append(overlapsOf(tables, off) - CLOSEST)
      worst = torch.stack([worst] + [each.max() for each in deep]).max()
  return worst.clamp_min(watched.walls.furthest())


def _same(physics: Physics, chance: torch.Generator) -> Tensor:
  """The same tables played twice come out the same to the last
  digit."""
  tables = _tables(physics, chance)
  return (physics.played(tables, 0.05, 0.002)
          - physics.played(tables, 0.05, 0.002)).abs().max()


def _gives(physics: Physics, chance: torch.Generator) -> Tensor:
  """The work of each contact as a share of an energy it had to draw on.
  A push's, of a cushion's nose over a ball's whole time in it and of two
  balls on each other over a meeting, each summed step by step
  ('Physics.worksOf', 'Physics.metWorksOf'), as a share of the energy the
  two close with along the line they push along ('_ofClosing'): beside the
  energy of a ball that spins, what a slow touch gives too much is nothing
  to be seen, and every fourth on the bed is slow, a crawl to a tenth of a
  metre a second. The frictions' at the
  nose, at the slate and between the balls, and the slate's push, as a share
  of all the energy there was before; the slate's push may give what its
  spring held before as well: a ball lying at rest presses it in. Over a
  landing the slate's push and the cloth's friction ('Physics.landWorksOf')
  as shares of the energy the ball came DOWN with. The most of them all."""
  held = physics.slate.heldIn
  came, (one, other) = _coming(physics, chance), _closing(physics, chance)
  falls = _landing(physics, chance)
  bed = _TRIED - _ALOFT
  for balls in (came, one, other):
    balls[:bed:4, 1] *= 0.02
  works = physics.worksOf(came)
  had = _energyOf(physics, came)
  _, cosine, tangent, _ = lineOf(came[..., 5])
  into = cosine * (tangent * came[..., 6] - came[..., 1])
  worst = [works[..., 0] / _ofClosing(MASS, into, bed),
           works[..., 1] / had, works[..., 2] / had,
           (works[..., 3] - held(came[..., 5])) / had]
  works = physics.metWorksOf(one, other)
  had = _energyOf(physics, one) + _energyOf(physics, other)
  lean = leanOf(one, other, torch.zeros_like(had))
  into = tilted(one, lean)[..., 1] - tilted(other, lean)[..., 1]
  worst += [works[..., 0] / _ofClosing(0.5 * MASS, into, bed),
            works[..., 1] / had, (works[..., 2] - held(one[..., 5])
                                  - held(other[..., 5])) / had]
  worst.append(physics.landWorksOf(falls) / (
    0.5 * MASS * falls[..., 8:9] ** 2))
  return torch.stack([each.max() for each in worst]).max()


def _ofClosing(mass: float, into: Tensor, bed: int) -> Tensor:
  """Returns the energy with which 'mass' closes at 'into' m/s; taken as a
  centimetre a second at the least for the first 'bed' of them, which lie on
  the bed, and as thirty for those in the air. One that all but goes past is
  pressed in by its weight and by the cloth rather than by its speed; and as
  a ball rises past a nose it is told how deep it is by its height, whose
  last digit is worth as much as so slow a ball has."""
  least = torch.where(torch.arange(len(into)).to(into) < bed, 0.01, 0.3)
  return 0.5 * mass * torch.maximum(into, least) ** 2


def _flight(physics: Physics, chance: torch.Generator) -> Tensor:
  """Balls thrown over open cloth, too high to land within a fifth of
  a second: how far their speeds up are off a thrown thing's, in m/s,
  and their places and heights, a hundredth of a millimetre counting as
  a tenth of a millimetre a second; no bounds at all where a speed along
  the table or a spin has changed by as much as its last digit."""
  seconds = 0.2
  balls = _drawn(physics, chance,
                 (0.5, 1.0, -1.0, -1.0, -200.0, -200.0, -200.0, 0.01, -1.0),
                 (0.9, 1.8, 1.0, 1.0, 200.0, 200.0, 200.0, 0.2, 2.0),
                 _THROWN)
  fallen = 0.5 * GRAVITY * seconds ** 2
  balls[:, 7] += (fallen - balls[:, 8] * seconds).clamp_min(0.0)
  left = physics.played(balls.unsqueeze(1), seconds).squeeze(1)
  if not torch.equal(left[:, 2:7], balls[:, 2:7]):
    return left.new_tensor(math.inf)
  way = left[:, (0, 1, 7)] - balls[:, (0, 1, 7)] - (
    balls[:, (2, 3, 8)] * seconds)
  way = way + way.new_tensor((0.0, 0.0, fallen))
  rise = left[:, 8] - balls[:, 8] + GRAVITY * seconds
  return torch.maximum(10.0 * way.abs().max(), rise.abs().max())


def _lying(physics: Physics, chance: torch.Generator) -> Tensor:
  """How high, or how fast up or down, a ball on open cloth ever is as
  it rolls, slides and turns, on tables carried with heights because
  another ball of each is in the air."""
  balls = _drawn(physics, chance,
                 (0.4, 0.9, -4.0, -4.0, -250.0, -250.0, -250.0),
                 (1.0, 1.9, 4.0, 4.0, 250.0, 250.0, 250.0), _THROWN)
  above = torch.zeros(_THROWN, BALL + 2).to(balls)
  above[:, 0:2], above[:, 7] = 0.1, 0.4
  tables = torch.stack((widened(balls, BALL), above), 1)
  worst = torch.zeros(()).to(balls)
  for _ in range(5):
    tables = physics.played(tables, 0.01)
    worst = torch.maximum(worst, tables[:, 0, 7:9].abs().max())
  return worst


def _hops(physics: Physics, chance: torch.Generator) -> Tensor:
  """Balls dropped from a millimetre to twenty centimetres with any
  spin, played for as long as the slate's own liveliness lets the
  highest of them bounce: how much higher than it was one ever comes, in
  metres, told in the air by its height and its speed up together; no
  bounds at all where one does not lie in the end."""
  balls = _drawn(physics, chance,
                 (0.66, 1.3, -0.3, -0.3, -150.0, -60.0, -150.0, 0.001,
                  -0.5),
                 (0.76, 1.5, 0.3, 0.3, 150.0, 60.0, 150.0, 0.2, 0.5),
                 _SENT).unsqueeze(1)
  lively = physics.slate.LIVELY
  top = float(_topOf(balls).max())
  lasts = (1.0 + lively) / (1.0 - lively) * math.sqrt(2.0 * top / GRAVITY)
  lasts += 0.5 / GRAVITY
  last = _topOf(balls)
  worst = torch.zeros(()).to(balls)
  for _ in range(int(math.ceil(lasts / 0.05))):
    balls = physics.played(balls, 0.05)
    now = _topOf(balls)
    aloft = balls[..., 7] >= physics.slate.sink
    worst = torch.maximum(worst, torch.where(aloft, now - last, 0.0).max())
    last = torch.where(aloft, torch.minimum(now, last), last)
  if bool((balls[..., 7:9] != 0.0).any()):
    return torch.full_like(worst, math.inf)
  return worst


def _topOf(balls: Tensor) -> Tensor:
  """Returns how high the top of the flight is that balls in the air are
  on, whether they are still going up or have passed it."""
  return balls[..., 7] + balls[..., 8] ** 2 / (2.0 * GRAVITY)


def _turnedAbout(physics: Physics, chance: torch.Generator) -> Tensor:
  """Pairs that meet in the air, and the same pairs turned about a
  line across the table: how far the balls, their weight's part left
  out, come out of it other than turned, as speeds."""
  middle, speed, spin = _highPairs(physics, chance, 0.0, 2.5 * FINEST)
  cosine, sine = math.cos(1.1), math.sin(1.1)

  def tipped(way: Tensor) -> Tensor:
    """What points across the table, along it and up, turned."""
    x, y, z = way.unbind(-1)
    return torch.stack((x, cosine * y - sine * z, sine * y + cosine * z),
                       -1)

  def after(middle: Tensor, speed: Tensor, spin: Tensor) -> tuple:
    """The speeds and the spins of the pairs as they have parted."""
    left = physics.played(_told(middle, speed, spin), 0.001)
    fallen = left.new_tensor((0.0, 0.0, GRAVITY * 0.001))
    return left[..., (2, 3, 8)] + fallen, RADIUS * left[..., 4:7]

  centre = 0.5 * (middle[:, 0:1] + middle[:, 1:2])
  turned = after(centre + tipped(middle - centre), tipped(speed),
                 tipped(spin))
  return torch.stack([(told - tipped(each)).abs().max() for told, each in
                      zip(turned, after(middle, speed, spin))]).max()


def _downOrOff(physics: Physics, chance: torch.Generator) -> Tensor:
  """How many of the balls sent at a cushion at any height have, after
  six seconds, never yet come to lie on the cloth inside the cushions
  nor gone off the table: free of the rubber, but for what the cloth can
  hold against its spring ('_HELD'). One that has not stirred from one look
  to the next never will, and is played no further."""
  tables, hangs = _sent(physics, chance), 0
  for _ in range(24):
    before, tables = tables, physics.played(tables, 0.25)
    lies = (tables[..., 7:9] == 0.0).all(-1)
    down = lies & (roomOf(tables, None) > -_HELD).all(0)
    over = (down | offOf(tables)).all(-1)
    stuck = ~over & (tables == before).all(-1).all(-1)
    hangs += int(stuck.sum())
    tables = tables[~(over | stuck)]
    if not len(tables):
      break
  return torch.tensor(float(hangs + len(tables)))


def _named(physics: Physics, chance: torch.Generator) -> Tensor:
  """How far apart tables come out that are the same but for the names,
  every number as a speed: three balls meeting, called each of the six
  ways three can be, and a ball in a corner beside the same seen across
  the corner's diagonal. It is the same to the last digit: every force is
  reckoned from the balls as a step begins, what one of two gets is worked
  out as the other's turned round, and on a ball of three no more than two
  others act and no more than two cushions, whose sums do not hang on
  which comes first. Of four balls the last digit would."""
  tables, corners = _split(physics, chance), _cornered(physics, chance)
  scale = tables.new_tensor(_SPEEDS[5:6] * 2 + _SPEEDS)
  told = []
  for names in itertools.permutations(range(3)):
    left = torch.zeros_like(tables)
    left[:, names] = physics.played(tables[:, names], 0.002)
    told.append(left)
  about, signs = list(_ACROSS), corners.new_tensor(_SIGNS)
  image = physics.played(corners[..., about] * signs, 0.03)
  gap = image[..., about] * signs - physics.played(corners, 0.03)
  return torch.stack([((each - told[0]) * scale).abs().max()
                      for each in told] + [(gap * scale).abs().max()]).max()


def _arriving(physics: Physics, chance: torch.Generator) -> Tensor:
  """How many of balls rolling at two to fifty millimetres a second on to
  a ball at rest, or on to a cushion, a quarter of a thousandth of a
  second away have after four thousandths not yet touched it, as a share
  of them: a ball that was touched has moved, and one that touches a
  cushion is in it, or going off it. Half of the pairs lie along the
  table in its far half, where a place is told the most coarsely."""
  count = _TABLES
  rows = _drawn(physics, chance, (0.2, 0.2, 0.0, 0.002, 0.0002, 0.1),
                (WIDTH - 0.2, LENGTH - 0.2, 2.0 * math.pi, 0.05, 0.0003,
                 0.9), count)
  x, y, way, speed, ahead, share = rows.unbind(-1)
  along = torch.arange(count).to(x) < count // 2
  way = torch.where(along, 0.5 * math.pi, way)
  y = torch.where(along, 0.5 * (y + LENGTH - 0.2), y)
  goes = torch.stack((torch.cos(way), torch.sin(way)), -1)
  tables = torch.zeros(count, 2, BALL + 2).to(rows)
  tables[:, 1, 0], tables[:, 1, 1] = x, y
  tables[:, 0, 0:2] = tables[:, 1, 0:2] - goes * (
    2.0 * RADIUS + speed * ahead).unsqueeze(-1)
  tables[:, 0, 2:7] = _rolling(goes, speed)
  left = physics.played(tables, 0.004)
  missed = (left[:, 1, 2:4] == 0.0).all(-1).sum()
  balls = torch.zeros(count, 1, BALL + 2).to(rows)
  for at, (_, (nx, ny), _) in enumerate(CUSHIONS):
    each = slice(at, None, len(CUSHIONS))
    near, on = (0, 1) if nx != 0.0 else (1, 0)
    ends, off = (WIDTH, LENGTH), REACH + (speed * ahead)[each]
    balls[each, 0, near] = off if nx + ny > 0.0 else ends[near] - off
    balls[each, 0, on] = share[each] * ends[on]
    balls[each, 0, 2:7] = _rolling(-goes.new_tensor((nx, ny)).expand(
      len(off), 2), speed[each])
  left = physics.played(balls, 0.004)
  within = (roomOf(left, None) < 0.0).any(0)[:, 0]
  turned = (left[:, 0, 2:4] * balls[:, 0, 2:4]).sum(-1) < 0.0
  return (missed + (~(within | turned)).sum()).to(rows) / (2.0 * count)


def _rolling(goes: Tensor, speed: Tensor) -> Tensor:
  """Returns the speeds and the spins of balls rolling along the unit
  lines 'goes' at 'speed': (vx, vy, wx, wy, wz)."""
  vx, vy = (goes * speed.unsqueeze(-1)).unbind(-1)
  return torch.stack((vx, vy, -vy / RADIUS, vx / RADIUS,
                      torch.zeros_like(vx)), -1)


def _travelling(physics: Physics, chance: torch.Generator) -> Tensor:
  """How differently the cloth rubs the same slip, the same side, the same
  roll and the same press under balls that travel at other speeds, over a
  thousandth of a second: the change of the slip and of the roll, in m/s,
  and of the side, in rad/s. The slip the friction takes is seven halves of
  the speed it gives the ball, told along the slip; what the cloth's
  resistance takes of a roll is what is gone of it beside what that same
  friction gave it, five halves of the speed. Three balls: the second has
  the slip of the first and rolls at another speed, the third has the roll
  of the first and slips at another speed, all roll square to their slip,
  and so each travels at a speed of its own. The resistance turns the first
  two back differently, which square to the slip changes it by next to
  nothing."""
  slip, way, one, other, side, load, more = _drawn(
    physics, chance, (0.3, 0.0, 0.0, 0.0, -250.0, 1.0, 0.3),
    (8.0, 2.0 * math.pi, 7.0, 7.0, 250.0, 5.0, 8.0)).unbind(-1)
  along = torch.stack((torch.cos(way), torch.sin(way)), -1)
  square = torch.stack((-along[:, 1], along[:, 0]), -1)
  told = []
  for slips, roll in ((slip, one), (slip, other), (more, one)):
    turned = square * roll.unsqueeze(-1)
    speed = along * slips.unsqueeze(-1) - turned
    balls = torch.cat((torch.zeros_like(speed), speed, torch.stack((
      turned[:, 1] / RADIUS, -turned[:, 0] / RADIUS, side), -1)), -1)
    left = physics.cloth.rubbed(balls, 0.001, load)
    gained = left[:, 2:4] - speed
    rolls = RADIUS * torch.stack((-left[:, 5], left[:, 4]), -1)
    told.append((3.5 * (gained * along).sum(-1),
                 ((rolls - turned - 2.5 * gained) * square).sum(-1),
                 left[:, 6] - side))
  first, second, third = told
  return torch.stack([(a - b).abs().max() for a, b in (
    (first[0], second[0]), (first[1], third[1]), (first[2], second[2]),
    (first[2], third[2]))]).max()


def _walled(physics: Physics, chance: torch.Generator) -> Tensor:
  """Balls sent square at each of the four cushions at 5 to 10 m/s,
  spinning any way, from where they first touch it: how far off what
  'struck' has for them, which knows no wall, they come off played on the
  table, as a share of the speed they came with. A ball that is out rubs on
  over the cloth, and what is told is the speed that rubbing leaves it with
  once it rolls ('rolledOf'), the same however long it has rubbed."""
  rows = _drawn(physics, chance, (5.0, -100.0, -100.0, -100.0, 0.1),
                (10.0, 100.0, 100.0, 100.0, 0.9), _SENT)
  speed, share = rows[:, 0], rows[:, 4]
  came = torch.cat((torch.zeros_like(rows[:, 0:1]), -rows[:, 0:1],
                    rows[:, 1:4]), -1)

  def rolls(seen: Tensor) -> Tensor:
    """How fast off the cushion a ball seen from it will roll."""
    return rolledOf(seen[:, 1], -RADIUS * seen[:, 2])

  told, worst = rolls(physics.struck(came)), torch.zeros(()).to(rows)
  for _, (nx, ny), along in CUSHIONS:
    nx, ny = rows.new_tensor(nx), rows.new_tensor(ny)
    on = share * (LENGTH if ny == 0.0 else WIDTH)
    balls = torch.zeros(_SENT, BALL).to(rows)
    balls[:, 0] = nx * (along + REACH) + ny.abs() * on
    balls[:, 1] = ny * (along + REACH) + nx.abs() * on
    balls = backFrom(balls, came, nx, ny).unsqueeze(1)
    left = seenAlong(physics.played(balls, 0.016)[:, 0, 2:], nx, ny)
    worst = torch.maximum(worst, ((rolls(left) - told).abs() / speed).max())
  return worst
