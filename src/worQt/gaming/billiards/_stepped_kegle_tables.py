"""
SteppedKegleTables are keglebillard tables, balls and pins, being played
on through time by the compiled stepped table.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy

from ._cloth import Cloth
from ._kegle_pins import _rulesOf
from ._kegle_table import HOLE_NAMES
from ._kernel_loading import kernelsLoaded
from ._motion import CUSHIONS, Touch
from ._recorder import PIN_STATE
from ._stepped_tables import _EVENTS, _MILLI, _REST, SteppedTables, _leastOf

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._kegle_pins import PinField
  from ._stepped_data import SteppedData

#  mm: how far two pins, or a ball and a pin, may be handed in pressed into
#  each other: a choice, more than twice what the hardest stroke presses
#  them, 1.3.
_INTO = 3.0
#  mm: far from everything, where the places of the pins a table lacks are
#  kept, out of play.
_NOWHERE = -5000.0


class SteppedKegleTables(SteppedTables):
  """
  SteppedKegleTables are 'tables' of balls being played on through time
  by the numbers of 'data', as 'SteppedTables' plays three-cushion's, each
  among the pins of its field of 'fields' ('PinField') and over the pockets
  of the 'KegleTable' that is of, in the compiled kernel
  '_stepped._kegle_play.keglePlayed'. A table is played till its balls
  rest: pins that move on then and can neither stand again nor reach a ball
  or a pin still standing do not hold it, and a ball may come to rest up on
  fallen pins, its height then not nought.

  'touches' tells a ball at a pin and one gone into a pocket besides, of
  kinds 'pin' and 'pocket', as 'KegleMotion' does; 'pinRows' gives the
  pins' samples beside 'rows'; 'raised' sets the pins of a field as they
  are now. With a 'rate' a run ends before a step whose samples might not
  fit it, so it has 'size' of them at the most, or, where that is more, as
  many as one step may hold.

  Asked for what the computer opponent asks: a table 'stops' as soon as a
  foul of red's is certain; and with 'homes', one a table, 1 where red was
  put down in hand at the head's end, -1 at the foot's, 0 where it was not,
  'firstWhite' tells whether it had come over the middle line as it first
  met a white, and where that lay.

  All the fields must be of one table, shape and 'PinContacts'. A ball may
  be handed in in a pocket's slot. A pin laid further into another or into
  a ball than any go raises, as a ball does that lies nowhere it can be.
  """

  __slots__ = ('__given_fields__', '__given_homes__', '__red_stops__',
               '__play_launch__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, data: SteppedData, tables: tuple, fields: tuple,
               longest: float, cut: bool, rate: float = 0.0, size: int = 0,
               stops: bool = False, homes: tuple = ()) -> None:
    """The '__init__' method lays the 'tables' and their 'fields' of pins
    out for the kernel."""
    fields, homes = tuple(fields), tuple(homes) or (0,) * len(tables)
    if not len(tables) == len(fields) == len(homes):
      raise ValueError('%d tables have a field of pins each, and an end red '
                       'came from, not %d and %d'
                       % (len(tables), len(fields), len(homes)))
    kinds = {(field.table, field.shape, field.contacts) for field in fields}
    if len(kinds) > 1:
      raise ValueError('tables played in one go have pins of one kind, not '
                       'of %d' % len(kinds))
    self.__given_fields__ = fields
    self.__given_homes__ = homes
    self.__red_stops__ = True if stops else False
    super().__init__(data, tables, longest, cut, rate, size, _REST)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def run(self, ) -> None:
    """The 'run' method plays every table not over on: to its end, or
    until its samples fill the run."""
    self.__play_launch__.launch()

  def touches(self, table: int = 0) -> tuple:
    """The 'touches' method returns the touches of 'table' that began
    in the last run, each its time and its 'Touch', in the order they
    began."""
    from ._stepped import _kegle_play, _pin_steps, _play
    names = [ball.name for ball in self.__given_tables__[table]]
    logged = int(self._array('logs')[table])
    seconds = {_play.OFF: lambda _: '', _play.BALL: names.__getitem__,
               _play.CUSHION: CUSHIONS.__getitem__, _pin_steps.PIN: str,
               _kegle_play.POCKET: HOLE_NAMES.__getitem__}
    kinds = {_play.OFF: 'off', _play.BALL: 'ball', _play.CUSHION: 'cushion',
             _pin_steps.PIN: 'pin', _kegle_play.POCKET: 'pocket'}
    return tuple(sorted(
      (time, Touch(kinds[int(kind)], names[int(one)],
                   seconds[int(kind)](int(other))))
      for time, kind, one, other in self._array('events')[table][
        :logged].tolist()))

  def pinRows(self, table: int = 0) -> numpy.ndarray:
    """The 'pinRows' method returns the pins' samples of 'table' the last
    run took, those of 'rows': samples by the field's pins by
    'PIN_STATE'."""
    filled = int(self._array('filled')[table])
    numbers = [pin.number for pin in self.__given_fields__[table].pins]
    return numpy.array(self._array('pinStates')[table, :filled][:, numbers])

  def raised(self, table: int, field: PinField) -> None:
    """The 'raised' method sets the pins of 'field', those 'table' was
    handed in with, as they are now."""
    names = [ball.name for ball in self.__given_tables__[table]]
    now = {name: self._array(name)[table].tolist() for name in (
      'p', 'v', 'q', 'w', 'awake', 'credit', 'mover', 'quiet', 'propped')}
    for pin in field.pins:
      k = pin.number
      pin.p, pin.v, pin.w = now['p'][k], now['v'][k], now['w'][k]
      x, y, z, w = now['q'][k]
      pin.q = [w, x, y, z]
      awake, credit, mover = (now[name][k] for name in ('awake', 'credit',
                                                        'mover'))
      pin.awake, pin.off = awake == 1, awake == 2
      pin.credit = names[credit] if credit >= 0 else ''
      pin.mover = names[mover] if mover >= 0 else ''
      pin.quiet, pin.propped = now['quiet'][k], now['propped'][k] > 0
    field.idle = float(self._array('idles')[table])

  def firstWhite(self, table: int = 0) -> tuple | None:
    """The 'firstWhite' method returns, for red put down in hand on
    'table', whether it had come over the middle line as it first met a
    white, and where along the table that white's middle was then, in mm:
    'KegleShot.firstWhite'; 'None' if it has met none."""
    over, met, y = self._array('firsts')[table].tolist()
    return (over > 0.0, y * _MILLI) if met > 0.0 else None

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _slots(self, measures: dict) -> object:
    """Returns the kernel's 'SlotMeasures' for the pockets of the fields'
    table."""
    from ._stepped import _slots as kernels
    pockets = self.__given_fields__[0].table.pockets()
    slots = kernels.SlotMeasures()
    slots.pieces = kernels.CUT
    slots.corner = pockets.corner / _MILLI
    slots.half = pockets.half / _MILLI
    slots.radius = pockets.radius / _MILLI
    slots.behind = -pockets.holes[0][0] / _MILLI
    return slots

  def _strayed(self, measures: dict, metres: numpy.ndarray) -> numpy.ndarray:
    """Returns which balls of 'metres' lie off the cloth further than any
    cushion gives at their height, one in a pocket's slot only where it is
    that deep in the slot's end ('_slots.edgeOf')."""
    pockets = self.__given_fields__[0].table.pockets()
    corner, half = pockets.corner / _MILLI, pockets.half / _MILLI
    wide, long = measures['WIDTH'], measures['LENGTH']
    back = measures['BACK']
    slope = (measures['CREST'] - measures['NOSE']) / back
    x, y, z = (metres[:, :, k] for k in (0, 1, 7))
    longs = ((corner, 0.5 * long - half), (0.5 * long + half, long - corner))
    out = numpy.zeros(x.shape, bool)
    for off, along, stretches in (
        (x, y, longs), (wide - x, y, longs),
        (y, x, ((corner, wide - corner),)),
        (long - y, x, ((corner, wide - corner),))):
      beside = numpy.min([numpy.maximum(numpy.maximum(
        low - along, along - high), 0.0) for low, high in stretches], 0)
      least = _leastOf(measures, z + slope * numpy.where(
        beside > 0.0, numpy.clip(off, -back, 0.0), 0.0))
      room = numpy.where(beside > 0.0, numpy.hypot(
        numpy.maximum(off, 0.0), beside), off)
      out |= (room < least) | (off < -back)
    return out

  def _laidOut(self, data: SteppedData, longest: float, cut: bool,
               rate: float, size: int, still: float) -> None:
    """Makes the arrays the kernel plays the tables in: three-cushion's
    and the pins'."""
    import warp as wp
    #  The most samples a step may hold: those of its length, the first of
    #  a shot and the last.
    most = math.ceil(data.measures['STEP'] * rate) + 2
    super()._laidOut(data, longest, cut, rate, max(size, most), still)
    from ._stepped import _kegle_play as kernels
    from ._stepped._parts import BallChange
    kernelsLoaded(kernels)
    fields, arrays = self.__given_fields__, self.__play_arrays__
    tables, count = self.__given_metres__.shape[:2]
    pins = len(fields[0].table.pinSpots())
    names = [[ball.name for ball in balls]
             for balls in self.__given_tables__]
    pinRules = _rulesOf(fields[0], Cloth(), _MILLI * data.measures['MASS'])
    rules = kernels.KegleRules()
    rules.stops, rules.most = 1 if self.__red_stops__ else 0, most
    told = self._pinsTold(names, pins)
    _pinsRefused(fields[0], told, self.__given_metres__)

    def laid(values: object, dtype: type) -> wp.array:
      return wp.array(values, dtype, None, None, None, None, 'cpu')

    def bare(shape: tuple, dtype: type) -> wp.array:
      return wp.zeros(shape, dtype, 'cpu')

    kinds = {'p': wp.vec3d, 'v': wp.vec3d, 'q': wp.quatd, 'w': wp.vec3d,
             'since': wp.float64, 'quiet': wp.float64}
    field = {name: laid(values, kinds.get(name, wp.int32))
             for name, values in told.items()}
    field['held'] = bare((tables, pins), wp.int32)
    field['wasP'] = bare((tables, pins), wp.vec3d)
    field['wasQ'] = bare((tables, pins), wp.quatd)
    pinTables = kernels.PinTables()
    for name, array in field.items():
      setattr(pinTables, name, array)
    step = 5 * count + count * count + count * pins
    arrays['events'] = bare((tables, max(_EVENTS, 2 * step)), wp.vec4d)
    shape = (tables, max(size, most), pins) if rate > 0.0 else (tables, 1, 1)
    besides = {
      'pinStates': bare((*shape, PIN_STATE), wp.float64),
      'pinGoings': bare((tables, count), wp.int32),
      'pushes': bare((tables, count), BallChange),
      'lifts': bare((tables, count), wp.float64),
      'flats': bare((tables, count), wp.vec2d),
      'idles': laid([each.idle for each in fields], wp.float64),
      'reds': laid([each.index('red') if 'red' in each else -1
                    for each in names], wp.int32),
      'homes': laid(self.__given_homes__, wp.int32),
      'firsts': bare(tables, wp.vec3d)}
    physics, play, numbers = self.__play_inputs__[:3]
    spheres = laid([(z, r) for _, _, z, r in fields[0].spheres], wp.vec2d)
    self.__play_inputs__ = [
      physics, self._slots(data.measures), pinRules, play, rules, numbers,
      spheres, bare(0, wp.vec2d), *arrays.values(), pinTables,
      *besides.values()]
    self.__play_arrays__ = {**arrays, **field, **besides}
    #  Told once and launched as often as a shot has stretches: the telling
    #  took a third as long again as the playing.
    self.__play_launch__ = wp.launch(
      kernels.keglePlayed, tables, self.__play_inputs__, [], [], [], 'cpu',
      None, False, False, True)

  def _pinsTold(self, names: list, pins: int) -> dict:
    """Returns the pins of every table as the kernel is told them, tables
    by 'pins', each in the place of its number and those a table lacks out
    of play; 'names' are the balls', table by table."""
    tables = len(names)
    out = {'p': numpy.full((tables, pins, 3), _NOWHERE),
           'v': numpy.zeros((tables, pins, 3)),
           'q': numpy.tile((0.0, 0.0, 0.0, 1.0), (tables, pins, 1)),
           'w': numpy.zeros((tables, pins, 3)),
           'awake': numpy.full((tables, pins), 2),
           'credit': numpy.full((tables, pins), -1),
           #  A pin credited before is not credited anew: that was long ago.
           'since': numpy.full((tables, pins), -math.inf),
           'mover': numpy.full((tables, pins), -1),
           'quiet': numpy.zeros((tables, pins)),
           'propped': numpy.zeros((tables, pins))}
    for table, field in enumerate(self.__given_fields__):
      for pin in field.pins:
        k = pin.number
        for name in ('p', 'v', 'w', 'quiet', 'propped'):
          out[name][table, k] = getattr(pin, name)
        out['q'][table, k] = (*pin.q[1:], pin.q[0])
        out['awake'][table, k] = 2 if pin.off else 1 if pin.awake else 0
        for name in ('credit', 'mover'):
          ball = getattr(pin, name)
          if ball in names[table]:
            out[name][table, k] = names[table].index(ball)
    return out


def _pinsRefused(field: PinField, told: dict, metres: numpy.ndarray
                 ) -> None:
  """Raises if a pin as 'told' to the kernel, shaped as those of 'field',
  cannot be played on from: a number that is none, one laid further than
  '_INTO' into another, or into a ball of 'metres'."""
  if not all(numpy.isfinite(told[name]).all() for name in 'pvqw'):
    raise ValueError('a pin is told by numbers, not %r'
                     % ([told[name].tolist() for name in 'pvqw'],))
  heights = numpy.array([z for _, _, z, _ in field.spheres])
  sizes = numpy.array([size for _, _, _, size in field.spheres])
  x, y, z, w = numpy.moveaxis(told['q'], 2, 0)
  axes = numpy.stack((2.0 * (x * z + w * y), 2.0 * (y * z - w * x),
                      1.0 - 2.0 * (x * x + y * y)), 2)
  #  Tables by pins by spheres by three.
  places = told['p'][:, :, None] + heights[:, None] * axes[:, :, None]
  there = told['awake'] < 2
  radius = field.table.table.radius
  balls = metres[:, :, (0, 1, 7)] * _MILLI + (0.0, 0.0, radius)
  #  Pins standing clear of each other and of every ball, as most shots
  #  begin, are told by their feet alone.
  if (axes[there][:, 2] == 1.0).all():
    feet = told['p'][:, :, None, :2]
    apart = numpy.hypot(*numpy.moveaxis(
      feet - told['p'][:, None, :, :2], 3, 0))[
        there[:, :, None] & there[:, None] & ~numpy.eye(
          there.shape[1], dtype=bool)]
    beside = numpy.hypot(*numpy.moveaxis(
      feet - balls[:, None, :, :2], 3, 0))[there]
    if (apart > 2.0 * field.widest).all() and (
        beside > radius + field.widest).all():
      return
  for k in range(there.shape[1]):
    mine = places[:, k, :, None]
    gaps = numpy.linalg.norm(mine - balls[:, None], None, 3) - sizes[
      :, None] - radius
    if (gaps.min((1, 2))[there[:, k]] < -_INTO).any():
      raise ValueError('a pin lies %.2f mm deep in a ball'
                       % -gaps[there[:, k]].min())
    for j in range(k + 1, there.shape[1]):
      both = there[:, k] & there[:, j]
      if not both.any():
        continue
      gaps = numpy.linalg.norm(mine[both] - places[both, j][:, None], None,
                               3) - sizes[:, None] - sizes
      if gaps.min() < -_INTO:
        raise ValueError('two pins lie %.2f mm deep in each other'
                         % -gaps.min())
