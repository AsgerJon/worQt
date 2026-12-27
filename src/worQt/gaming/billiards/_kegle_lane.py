"""
KegleLane is the place keglebillard's balls and pins are moved in by the
compiled kernels: their arrays, made once, and the launches on them.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import functools
from typing import TYPE_CHECKING

from ._carom_table import Ball
from ._kegle_table import HOLE_NAMES
from ._kernel_loading import kernelsLoaded
from ._motion import CUSHIONS, Touch, _firstQuarticRoot

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._kegle_motion import KegleMotion
  from ._kegle_pins import PinField
  from ._kegle_table import KegleTable

#  How many contacts beginning a launch has room for; the kernel hands
#  back, and is launched again, before it runs out.
_ROOM = 1024


class KegleLane:
  """
  KegleLane is where so many balls, 'count', and the pins of a 'field',
  as many and made as they are, are moved by the kernels on the table of
  a 'motion' ('KegleMotion'): 'laid' lays balls and pins out in it,
  'stepped' steps them through what they meet ('_kegle_kernels.
  kegleRun'), 'glided' moves the balls over the cloth to the next thing
  to be stepped ('_kegle_glide_kernels.glideRun'), and 'balls' and
  'raised' read the balls and the pins back. Both hand back the contacts
  that began, each a 'Touch', in order.

  The arrays are made once and the launches recorded once, which is most
  of what a short launch costs, so one lane serves one shot after
  another; but one at a time: what is laid out takes the place of what
  lay there. The balls' dots are turned if the lane has 'dots'; without,
  as the computer opponent's head has it, the balls keep the turn they
  were laid with, and all else is the same to the last digit.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('motion', 'count', 'dots', '__laid_names__',
               '__laid_turns__', '__laid_numbers__', '__lane_arrays__',
               '__lane_views__', '__step_launch__', '__glide_launch__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, motion: KegleMotion, field: PinField, count: int,
               dots: bool) -> None:
    """The '__init__' method makes the arrays for 'count' balls and the
    pins of 'field', nothing laid out in them yet."""
    import warp as wp

    #  The kernels' module is imported before Warp is started: that
    #  tells Warp to start without the lines it writes otherwise (a
    #  process whose first shot went through the pins wrote them into
    #  the game's output).
    from . import _kegle_kernels as kernels
    from ._kegle_pins import _rulesOf as pinRulesOf
    from ._motion import _rulesOf as hitRulesOf
    kernelsLoaded(kernels)
    self.motion, self.count = motion, count
    self.dots = True if dots else False
    self.__laid_names__ = self.__laid_turns__ = ()
    self.__laid_numbers__ = ()
    pins = len(field.pins)
    if pins > kernels.MOST_PINS:
      raise ValueError('a lane holds %d pins at the most, not %d'
                       % (kernels.MOST_PINS, pins))
    kinds = {
      'place': (wp.vec2d, count), 'speed': (wp.vec2d, count),
      'spin': (wp.vec3d, count), 'settling': (wp.int32, count),
      'turn': (wp.vec4d, count if self.dots else 0),
      'going': (wp.int32, count), 'pinGoing': (wp.int32, count),
      'pinNow': (wp.int32, count), 'lifts': (wp.float64, count),
      'pinP': (wp.vec3d, pins), 'pinV': (wp.vec3d, pins),
      'pinQ': (wp.quatd, pins), 'pinW': (wp.vec3d, pins),
      'awake': (wp.int32, pins), 'credit': (wp.int32, pins),
      'mover': (wp.int32, pins), 'quiet': (wp.float64, pins),
      'held': (wp.int32, pins), 'propped': (wp.int32, pins),
      'events': (wp.vec4i, _ROOM), 'out': (wp.float64, 6)}
    fixed = {
      'spheres': (wp.vec2d, [(z, size) for _, _, z, size in field.spheres]),
      'holes': (wp.vec2d, list(motion.table.pockets().holes)),
      'jaws': (wp.vec3d, [(x, y, float(side))
                          for x, y, side in motion.engine().jawsOf()])}
    self.__lane_arrays__ = {
      name: wp.zeros(size, dtype, 'cpu')
      for name, (dtype, size) in kinds.items()}
    for name, (dtype, rows) in fixed.items():
      self.__lane_arrays__[name] = wp.array(rows, dtype, None, None, None,
                                            None, 'cpu')
    self.__lane_views__ = {name: array.numpy() for name, array
                           in self.__lane_arrays__.items()}
    told = {'hits': hitRulesOf(motion.motion),
            'rules': pinRulesOf(field, motion.motion.cloth),
            'pockets': _pocketRulesOf(motion.table), 'red': -1,
            'begun': 0.0, 'start': 0.0, 'seconds': 0.0, 'whole': 1,
            'most': 100000000, 'settles': 0, 'stops': 0, 'home': 0}
    self.__step_launch__ = _recorded(kernels.kegleRun, told,
                                     self.__lane_arrays__)
    self.__glide_launch__ = None

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def laid(self, balls: tuple[Ball, ...], field: PinField,
           going: tuple) -> None:
    """The 'laid' method lays 'balls' and the pins of 'field' out, the
    contacts of the balls 'going' on already, a number each as the
    kernels hold them ('_kegle_motion._goingOf'); as many of both as the
    lane was made for, else it raises."""
    views, pins = self.__lane_views__, field.pins
    if (len(balls), len(pins)) != (self.count, len(views['awake'])):
      raise ValueError('a lane made for %d balls and %d pins cannot hold '
                       '%d and %d' % (self.count, len(views['awake']),
                                      len(balls), len(pins)))
    names = [ball.name for ball in balls]
    self.__laid_names__ = names
    self.__laid_turns__ = [ball.turn for ball in balls]
    self.__laid_numbers__ = [str(pin.number) for pin in pins]
    if balls:
      rows = [ball[4:10] for ball in balls]
      views['place'][:] = [ball[1:3] for ball in balls]
      views['speed'][:] = [row[0:2] for row in rows]
      views['spin'][:] = [row[2:5] for row in rows]
      views['settling'][:] = [1 if row[5] else 0 for row in rows]
      views['going'][:] = going
      if self.dots:
        views['turn'][:] = self.__laid_turns__
    for name in ('pinGoing', 'pinNow', 'lifts', 'held'):
      views[name][:] = 0
    if pins:
      views['pinP'][:] = [pin.p for pin in pins]
      views['pinV'][:] = [pin.v for pin in pins]
      views['pinQ'][:] = [(*pin.q[1:], pin.q[0]) for pin in pins]
      views['pinW'][:] = [pin.w for pin in pins]
      views['awake'][:] = [2 if pin.off else 1 if pin.awake else 0
                           for pin in pins]
      for name in ('credit', 'mover'):
        views[name][:] = [names.index(ball) if ball in names else -1
                          for ball in (getattr(pin, name) for pin in pins)]
      views['quiet'][:] = [pin.quiet for pin in pins]
      views['propped'][:] = [1 if pin.propped else 0 for pin in pins]
    self.__step_launch__.set_param_by_name(
      'red', names.index('red') if 'red' in names else -1)

  def stepped(self, begun: float, start: float, seconds: float, whole: bool,
              settles: bool, stops: bool, home: int) -> tuple:
    """The 'stepped' method launches the steps, as 'kegleRun' tells of
    them: from 'start' on a run begun at 'begun', 'seconds' of it at
    most, its steps 'whole' or the last cut short; ended also as the
    balls rest with pins moving on that no longer matter, 'settles', as a
    foul of red's is certain, 'stops', or as red, put down in hand at the
    end 'home', comes over the middle line or meets a ball. Returns the
    time now, how it ended ('out' [2]), whether red came over the line,
    and the contacts that began."""
    launch = self.__step_launch__
    for name, value in (('begun', begun), ('start', start),
                        ('seconds', seconds), ('whole', 1 if whole else 0),
                        ('settles', 1 if settles else 0),
                        ('stops', 1 if stops else 0), ('home', home)):
      launch.set_param_by_name(name, value)
    launch.launch()
    now, _, ended, logged, over, _ = self.__lane_views__['out'].tolist()
    return now, int(ended), over > 0.0, self._touchesOf(int(logged))

  def glided(self, zones: tuple, left: float, home: int,
             anyway: bool) -> tuple:
    """The 'glided' method moves the balls, three, over the cloth till
    something is to be stepped, for 'left' seconds at most, the pins'
    'zones' as 'KegleMotion.zonesOf' has them; begun 'anyway', though a
    ball is near a pin, where the steps found nothing to do. Returns how
    long it took, whether something is to be stepped now, whether red,
    in hand from the end 'home', came over the middle line, and the
    contacts that began. A glide that left a ball sunk into something, a
    contact missed, raises, as 'Motion.glided' does."""
    from . import _kegle_glide_kernels as kernels
    if self.__glide_launch__ is None:
      self._glideRecorded()
    views, launch = self.__lane_views__, self.__glide_launch__
    told, quartics = views['told'], views['quartics']
    views['pinGoing'][:] = 0
    if zones:
      views['zones'][:len(zones)] = zones
    passed, over, touches = 0.0, False, []
    told[0] = (left, home, len(zones), 1 if anyway else 0, 0, 0.0)
    while True:
      launch.launch()
      gone, ended, logged, asked, span, came = views['out'].tolist()
      passed += gone
      over = True if over or came > 0.0 else False
      touches.extend(self._touchesOf(int(logged)))
      if ended != kernels.ASKS:
        break
      root = -1.0
      for quartic in quartics[:int(asked)].tolist():
        time = _firstQuarticRoot(quartic, span)
        if time is not None:
          root = span = time
      told[0] = (left - passed, home, len(zones), 1, 1, root)
    if ended == kernels.MISSED:
      raise RuntimeError('a glide left a ball sunk into a cushion or a '
                         'ball: a contact was missed, the balls at %r'
                         % (self.balls(),))
    return passed, ended == kernels.BUSY, over, touches

  def balls(self, ) -> tuple[Ball, ...]:
    """The 'balls' method returns the balls as they are now."""
    views = self.__lane_views__
    turns = views['turn'].tolist() if self.dots else self.__laid_turns__
    return tuple(
      Ball(name, *place, tuple(turn), *speed, *spin,
           True if settling else False)
      for name, turn, place, speed, spin, settling in zip(
        self.__laid_names__, turns, *(views[key].tolist() for key in (
          'place', 'speed', 'spin', 'settling'))))

  def pinsMoved(self, ) -> bool:
    """The 'pinsMoved' method tells whether any pin has been set going
    since they were laid out."""
    views = self.__lane_views__
    return True if (views['credit'] >= 0).any() or views['awake'].any() \
      else False

  def raised(self, field: PinField) -> None:
    """The 'raised' method sets the pins of 'field', those laid out, as
    they are now."""
    views, names = self.__lane_views__, self.__laid_names__
    rows = zip(field.pins, *(views[key].tolist() for key in (
      'pinP', 'pinV', 'pinQ', 'pinW', 'awake', 'credit', 'mover', 'quiet',
      'propped')))
    for pin, p, v, (x, y, z, w), spin, awake, credit, mover, quiet, \
        propped in rows:
      pin.p, pin.v, pin.q, pin.w = p, v, [w, x, y, z], spin
      pin.awake, pin.off = awake == 1, awake == 2
      pin.credit = names[credit] if credit >= 0 else ''
      pin.mover = names[mover] if mover >= 0 else ''
      pin.quiet, pin.propped = quiet, propped == 1

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _glideRecorded(self, ) -> None:
    """Records the launch of the glides, asked for the first time, on the
    arrays there are and those it has besides."""
    import warp as wp

    from . import _kegle_glide_kernels as kernels
    from ._motion import _rulesOf as hitRulesOf
    from ._stroke_lanes import _clothRulesOf
    kernelsLoaded(kernels)
    arrays, views, motion = (self.__lane_arrays__, self.__lane_views__,
                             self.motion)
    for name, dtype, size in (('zones', wp.vec3d, len(views['awake'])),
                              ('told', kernels.Told, 1),
                              ('quartics', kernels.Quartic,
                               kernels.MOST_ASKED)):
      arrays[name] = wp.zeros(size, dtype, 'cpu')
      views[name] = arrays[name].numpy()
    balls = kernels.Balls()
    for name in ('place', 'speed', 'spin', 'settling'):
      setattr(balls, name, arrays[name])
    told = {'hits': hitRulesOf(motion.motion), 'balls': balls,
            'cloth': _clothRulesOf(motion.motion),
            'pockets': _pocketRulesOf(motion.table),
            'red': self.__laid_names__.index('red')}
    self.__glide_launch__ = _recorded(kernels.glideRun, told, arrays)

  def _touchesOf(self, logged: int) -> list[Touch]:
    """Returns the 'logged' contacts the kernel wrote last, (group, kind,
    first, second), each a 'Touch': group by group, sorted within
    one."""
    names, numbers = self.__laid_names__, self.__laid_numbers__
    groups = {}
    for group, kind, first, second in self.__lane_views__['events'][
        :logged].tolist():
      one = names[first]
      if kind == 0:
        touch = Touch('cushion', one, CUSHIONS[second])
      elif kind == 1:
        touch = Touch('ball', one, names[second])
      elif kind == 2:
        touch = Touch('pin', one, numbers[second])
      else:
        touch = Touch('pocket', one, HOLE_NAMES[second])
      groups.setdefault(group, []).append(touch)
    return [touch for group in sorted(groups)
            for touch in sorted(groups[group])]


def _recorded(kernel: object, told: dict, arrays: dict) -> object:
  """Returns the launch of 'kernel', one thread, recorded to be run over
  and over: each of its arguments, by its name, what 'told' has for it,
  else the array of 'arrays'."""
  import warp as wp
  names = [each.label for each in kernel.adj.args]
  return wp.launch(kernel, 1, [told[name] if name in told else arrays[name]
                               for name in names],
                   [], [], [], 'cpu', None, False, False, True)


@functools.lru_cache(maxsize=16)
def _pocketRulesOf(table: KegleTable) -> object:
  """Returns the kernel's 'PocketRules' for the pockets of 'table'."""
  from . import _kegle_kernels as kernels
  from ._kegle_table import PARKED, PARKED_APART
  pockets = table.pockets()
  rules = kernels.PocketRules()
  rules.corner, rules.half = float(pockets.corner), float(pockets.half)
  rules.radius, rules.parked = float(pockets.radius), PARKED
  rules.apart = PARKED_APART
  return rules
