"""
StrokeLanes are whole three-cushion strokes played side by side in the
compiled kernel, each on a table of its own.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy

from ._carom_table import Ball
from ._kernel_loading import kernelsLoaded
from ._motion import CUSHIONS, Touch, _firstQuarticRoot, _rulesOf

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._motion import Motion

#  How many strokes a launch plays at the most, and how many contacts
#  each has room for: one that begins more, a ball rattling between two
#  others, is not played here. Choices, both.
_LANES = 24
_ROOM = 128


class StrokeLanes:
  """
  StrokeLanes play whole strokes of three balls on the table of a
  'motion', compiled ('_stroke_kernels.strokeRun'), many side by side
  and each by itself: 'played' returns of each what 'Motion.played'
  returns, to the last digit, at some fifteenth of its cost, but for the
  balls' turns, which only show their dots: they stay as they were. Its
  arrays are made once and its launch recorded once, so a stroke alone
  costs little more than one among many.

  When two balls meet is a root the kernel does not seek itself: where
  one may be, a stroke waits for it, is told the very root
  'Motion.meetTime' would find, and goes on.

  'knows' tells whether a motion is one it can play: one without
  pockets, on a cloth with friction whose spins and rolls end, its
  cushions' push rising straight with what they give; another is
  refused, a 'ValueError'. And a stroke it cannot play out, a glide
  having missed a contact or more contacts begun than it has room for,
  it returns as 'None': 'Motion.playedAll' then plays that one plain.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('__lane_arrays__', '__lane_views__', '__lane_launch__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, motion: Motion) -> None:
    """The '__init__' method makes the lanes for strokes on 'motion',
    which must be one it 'knows'."""
    if not StrokeLanes.knows(motion):
      raise ValueError('strokes are not played compiled on a table with '
                       'pockets, nor on a cloth without friction, nor off '
                       'a cushion that stiffens: %r' % (motion,))
    import warp as wp

    from . import _stroke_kernels as kernels
    kernelsLoaded(kernels)
    strokes = kernels.Strokes()
    room = {'events': (_LANES, _ROOM)}
    for name, field in kernels.Strokes.vars.items():
      ndim, dtype = field.type.ndim, field.type.dtype
      shape = room.get(name, _LANES if ndim == 1 else (_LANES, 3))
      setattr(strokes, name, wp.zeros(shape, dtype, 'cpu'))
    self.__lane_arrays__ = strokes
    self.__lane_views__ = {name: getattr(strokes, name).numpy()
                           for name in kernels.Strokes.vars}
    self.__lane_launch__ = wp.launch(
      kernels.strokeRun, _LANES,
      [_rulesOf(motion), _clothRulesOf(motion), 0.0, strokes], [], [], [],
      'cpu', None, False, False, True)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @staticmethod
  def knows(motion: Motion) -> bool:
    """The 'knows' method tells whether strokes on 'motion' can be
    played compiled."""
    cloth, cushion = motion.cloth, motion.cushion
    ends = (cloth.sliding * cloth.gravity, cloth.rollingDecay(),
            cloth.spinDecay(motion.table.radius), cloth.spinTail,
            cloth.spinStop)
    if motion.pockets is not None or not min(ends) > 0.0:
      return False
    return True if cushion.stiffening == 1.0 and cloth.rollBack >= 0.0 \
      else False

  def played(self, tables: list, seconds: float) -> list:
    """The 'played' method plays every one of 'tables', each a tuple of
    three balls, for 'seconds', and returns for each the balls then and
    the contacts that began, in order, or 'None' for one it could not
    play out."""
    out = []
    for begin in range(0, len(tables), _LANES):
      some = tables[begin:begin + _LANES]
      self._laid(some)
      self._run(float(seconds))
      out.extend(self._told(some))
    return out

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _laid(self, tables: list) -> None:
    """Lays 'tables' out, one a lane, not yet played; the lanes left
    over are done."""
    from . import _stroke_kernels as kernels
    views, count = self.__lane_views__, len(tables)
    rows = numpy.array([[(ball.x, ball.y, *ball[4:10]) for ball in balls]
                        for balls in tables])
    views['place'][:count] = rows[:, :, 0:2]
    views['speed'][:count] = rows[:, :, 2:4]
    views['spin'][:count] = rows[:, :, 4:7]
    views['settling'][:count] = rows[:, :, 7]
    views['wakes'][:] = -1.0
    for name in ('passed', 'known', 'logged', 'groups'):
      views[name][:] = 0
    views['status'][:count] = kernels.RUNS
    views['status'][count:] = kernels.DONE

  def _run(self, seconds: float) -> None:
    """Plays the lanes laid out for 'seconds', telling them the roots
    they ask for till none does."""
    from . import _stroke_kernels as kernels
    views, launch = self.__lane_views__, self.__lane_launch__
    launch.set_param_at_index(2, seconds)
    while True:
      launch.launch()
      asking = numpy.flatnonzero(views['status'] == kernels.ASKS).tolist()
      if not asking:
        return
      for lane in asking:
        self._answered(lane)

  def _answered(self, lane: int) -> None:
    """Tells 'lane' the roots it asks for, below nought for none."""
    views = self.__lane_views__
    known, span = int(views['known'][lane]), float(views['span'][lane])
    for pair in range(3):
      if known >> pair & 1:
        root = _firstQuarticRoot(views['quartic'][lane, pair].tolist(),
                                 span)
        views['root'][lane, pair] = -1.0 if root is None else root

  def _told(self, tables: list) -> list:
    """Returns what became of each of 'tables', as 'played' does."""
    from . import _stroke_kernels as kernels
    views, count = self.__lane_views__, len(tables)
    lanes = zip(tables, *(views[name][:count].tolist() for name in (
      'status', 'place', 'speed', 'spin', 'settling', 'logged')))
    out = []
    for lane, (balls, status, *moved, logged) in enumerate(lanes):
      if status != kernels.DONE:
        out.append(None)
        continue
      after = tuple(
        Ball(ball.name, *place, ball.turn, *speed, *spin,
             True if settling else False)
        for ball, place, speed, spin, settling in zip(balls, *moved))
      events = views['events'][lane, :logged].tolist()
      out.append((after, _touchesOf([ball.name for ball in balls],
                                    events)))
    return out


def _touchesOf(names: list, events: list) -> tuple:
  """Returns the contacts of 'events' among the balls 'names' as
  'Motion' logs them: moment by moment, those of one moment sorted."""
  moments = {}
  for moment, kind, first, second in events:
    touch = (Touch('cushion', names[first], CUSHIONS[second]) if kind == 0
             else Touch('ball', names[first], names[second]))
    moments.setdefault(moment, []).append(touch)
  return tuple(touch for some in moments.values()
               for touch in sorted(some))


def _clothRulesOf(motion: Motion) -> object:
  """Returns the kernel's 'ClothRules' for 'motion', each as 'Cloth' and
  'Motion' work it out."""
  from . import _stroke_kernels as kernels
  cloth, radius = motion.cloth, motion.table.radius
  rules = kernels.ClothRules()
  rules.reach = motion.reach()
  rules.push = cloth.sliding * cloth.gravity
  rules.slides = 7.0 * cloth.sliding * cloth.gravity
  rules.slow = cloth.rollingDecay()
  rules.spinDecay = cloth.spinDecay(radius)
  rules.spinTail, rules.spinStop = cloth.spinTail, cloth.spinStop
  rules.knee = max(rules.spinDecay * cloth.spinTail, cloth.spinStop)
  rules.back = math.sqrt(2.0 * cloth.rollingDecay() * cloth.rollBack)
  rules.storing = motion.cushion.stiffness() * motion.reach() / radius
  rules.swing = motion.carom.frequency()
  rules.turn = 2.5 / radius
  return rules
