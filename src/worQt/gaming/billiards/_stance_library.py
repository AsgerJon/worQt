"""
StanceLibrary is what the computer opponent knows of its stick: the blow
of the cue at each point struck, and how far the butt is lifted at each
stance.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import functools
import math
from typing import TYPE_CHECKING

from ._clearance import _FAR, _FINE, _STEEPEST, _TENTH, Clearance
from ._clearance import _crossSection, _laid, _leastRise
from ._cue import _sentBy
from ._kernel_loading import kernelsLoaded

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Callable

  from ._carom_table import Ball, CaromTable
  from ._cue import Contact, Cue

#  How many blows, and as many rises, are kept: more than a decision
#  asks for (a choice; as many blows as '_cue' keeps itself).
_KEPT = 4096
#  How many are reckoned in one launch at the most (a choice).
_LANES = 64


class StanceLibrary:
  """
  StanceLibrary strikes a ball as 'Cue.sent' does with the stick lifted
  as far as 'Clearance.leastRise' says it must be, for many strokes in
  one go and at a fraction of the cost, the same to the last digit. Two
  things of such a stroke are dear, and both are reckoned compiled
  ('_stance_kernels'), many at once, and kept: the blow of 'cue' at a
  point struck, followed step by step, 'blowsOf'; and the least rise
  over the cushions of the table of 'clearance' at a stance, closed in
  on by halving, 'risesOf'. 'sent' strikes.

  The plain 'Cue' and 'Clearance' are the reference, and are asked
  nothing here but what is no reckoning: the point drawn in to where the
  chalk holds, the stance found to be one, the stroke put together from
  its blow. What they refuse is refused here as they refuse it.

  It keeps '_KEPT' blows and rises, the oldest let go first. 'shared'
  returns the one library a process keeps for a cue and a clearance, so
  a decision finds what the one before it learned.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('cue', 'clearance', '__kept_blows__', '__kept_rises__',
               '__blow_launch__', '__rise_launch__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, cue: Cue, clearance: Clearance) -> None:
    """The '__init__' method keeps the 'cue' that strikes and the
    'clearance' of the table it strikes on; nothing is reckoned yet."""
    self.cue = cue
    self.clearance = clearance
    self.__kept_blows__ = {}
    self.__kept_rises__ = {}
    self.__blow_launch__ = None
    self.__rise_launch__ = None

  @staticmethod
  def shared(cue: Cue, clearance: Clearance) -> StanceLibrary:
    """The 'shared' method returns the library this process keeps for
    'cue' and any clearance of the same table, air and stick as
    'clearance'."""
    return _sharedOf(cue, clearance.table(), clearance.air(),
                     clearance.stick())

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def sent(self, ball: Ball, strokes: tuple) -> list[Ball]:
    """The 'sent' method returns 'ball' struck by each of 'strokes',
    (angle, speed, top, side): to leave along 'angle', radians on the
    table, at 'speed' mm/s as a ball struck in the middle leaves, at
    'top' and 'side' drawn in to where the chalk holds, the stick's butt
    lifted as far as the cushion behind the ball makes it; each the very
    ball 'Cue.sent' returns with the rise of 'Clearance.leastRise'."""
    points = [self.cue.hitOf(top, side) for _, _, top, side in strokes]
    ways = [(math.cos(angle), math.sin(angle))
            for angle, _, _, _ in strokes]
    rises = self.risesOf(ball, [way + point
                                for way, point in zip(ways, points)])
    radius = self.clearance.table().radius
    return [_sentBy(self.cue, blow, ball, *way, speed, radius, rise)
            for blow, way, (_, speed, _, _), rise in zip(
              self._blowsAt(points), ways, strokes, rises)]

  def blowsOf(self, points: tuple) -> list[Contact]:
    """The 'blowsOf' method returns the cue's blow at each of 'points',
    (top, side), drawn in to where the chalk holds: the ball's speed and
    spin in the stick's own axes, the ball of radius one, the stick at a
    speed of one ('_cue._contactOf')."""
    return self._blowsAt([self.cue.hitOf(top, side)
                          for top, side in points])

  def risesOf(self, ball: Ball, stances: list) -> list[float]:
    """The 'risesOf' method returns the least rise, in degrees, of the
    stick laid behind 'ball' at each of 'stances', (aimX, aimY, top,
    side), as 'Clearance.leastRise' tells it, and raises where that
    does: for one that is no stance, or that no stick reaches."""
    return _keptOr(self.__kept_rises__,
                   [_laid(ball, *stance) for stance in stances],
                   self._risesSought)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _blowsAt(self, points: list) -> list[Contact]:
    """Returns the blow at each of 'points', drawn in already."""
    return _keptOr(self.__kept_blows__, points, self._blowsFollowed)

  def _blowsFollowed(self, points: list) -> list[Contact]:
    """Returns the blow at each of 'points', followed now."""
    if self.__blow_launch__ is None:
      self.__blow_launch__ = _blowLaunch(self.cue)
    return [tuple(blow) for blow in _launched(self.__blow_launch__, points)]

  def _risesSought(self, lying: list) -> list[float]:
    """Returns the least rise where each stick of 'lying' lies, sought
    now. Where the kernel finds none passing the plain search is asked,
    which raises, saying where."""
    clearance = self.clearance
    table, air, stick = (clearance.table(), clearance.air(),
                         clearance.stick())
    if self.__rise_launch__ is None:
      self.__rise_launch__ = _riseLaunch(table, air, stick)
    return [_leastRise(table, air, stick, *at) if rise < 0.0 else rise
            for at, rise in zip(lying, _launched(self.__rise_launch__,
                                                 lying))]


@functools.lru_cache(maxsize=4)
def _sharedOf(cue: Cue, table: CaromTable, air: float,
              stick: tuple) -> StanceLibrary:
  """Returns the library this process keeps for 'cue' on 'table', its
  'stick' keeping 'air' to the woodwork."""
  return StanceLibrary(cue, Clearance(table, air, stick))


def _keptOr(kept: dict, asked: list, reckoned: Callable) -> list:
  """Returns what 'kept' has under each of 'asked', those it has not
  first 'reckoned', all in one go, and kept; then lets the oldest go
  until no more than '_KEPT' are left."""
  new = [key for key in dict.fromkeys(asked) if key not in kept]
  if new:
    kept.update(zip(new, reckoned(new)))
  out = [kept[key] for key in asked]
  while len(kept) > _KEPT:
    del kept[next(iter(kept))]
  return out


def _launched(launch: tuple, asked: list) -> list:
  """Returns what the kernel of 'launch' ('_recorded') makes of each of
  'asked', '_LANES' at a time."""
  command, given, made = launch[:3]
  out = []
  for begin in range(0, len(asked), _LANES):
    some = asked[begin:begin + _LANES]
    given[:len(some)] = some
    command.set_dim(len(some))
    command.launch()
    out.extend(made[:len(some)].tolist())
  return out


def _recorded(kernel: object, inputs: list, givenType: object,
              madeType: object) -> tuple:
  """Returns a launch of 'kernel' on 'inputs', recorded to be run over
  and over: its command; what it is given, a row a lane of 'givenType',
  and what it makes, of 'madeType', both as numpy sees them; and the
  arrays under all of it, which must live as long."""
  import warp as wp
  given = wp.zeros(_LANES, givenType, 'cpu')
  made = wp.zeros(_LANES, madeType, 'cpu')
  command = wp.launch(kernel, _LANES, [*inputs, given, made], [], [], [],
                      'cpu', None, False, False, True)
  return command, given.numpy(), made.numpy(), (inputs, given, made)


def _blowLaunch(cue: Cue) -> tuple:
  """Returns the launch following the blows of 'cue', what it follows
  them with worked out as '_contactOf' works it out."""
  import warp as wp

  from . import _stance_kernels as kernels
  kernelsLoaded(kernels)
  rules = kernels.BlowRules()
  heavy = cue.weight / cue.ballWeight
  light = cue.endMass / cue.ballWeight
  fall = math.log(cue.liveliness)
  ratio = -fall / math.sqrt(math.pi ** 2 + fall ** 2)
  together = heavy / (1.0 + heavy)
  swing = math.pi / (cue.contact * math.sqrt(1.0 - ratio * ratio))
  rules.masses = wp.vec3d(light, heavy, light)
  rules.stiff = together * swing * swing
  rules.damp = 2.0 * ratio * swing * together
  rules.grip, rules.step = cue.grip, cue.step
  rules.most = int(20.0 * cue.contact / cue.step)
  return _recorded(kernels.blowRun, [rules], wp.vec2d, kernels.Blow)


def _riseLaunch(table: CaromTable, air: float, stick: tuple) -> tuple:
  """Returns the launch seeking the least rises of 'stick' over the
  woodwork of 'table', 'air' clear of it."""
  import warp as wp

  from . import _stance_kernels as kernels
  kernelsLoaded(kernels)
  edges, corners, past = _crossSection(table)
  rules = kernels.RiseRules()
  rules.width, rules.length = float(table.width), float(table.length)
  rules.radius, rules.past = float(table.radius), float(past)
  rules.air, rules.far, rules.steepest = air, _FAR, _STEEPEST
  rules.fine, rules.tenth = _FINE, _TENTH
  rules.radian = math.pi / 180.0
  tenths = [round(k * _TENTH, 1)
            for k in range(math.floor(_STEEPEST / _TENTH) + 2)]
  fixed = [wp.array(list(rows), dtype, None, None, None, None, 'cpu')
           for rows, dtype in ((edges, kernels.Edge), (corners, wp.vec2d),
                               (stick, wp.vec2d), (tenths, wp.float64))]
  return _recorded(kernels.riseRun, [rules, *fixed], kernels.Lying,
                   wp.float64)
