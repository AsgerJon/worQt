"""
SteppedTables are tables of balls being played on through time by the
compiled stepped table, one of them or hundreds in one go.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import itertools
from typing import TYPE_CHECKING

import numpy

from ._carom_table import Ball, isParked
from ._kegle_table import PARKED, PARKED_APART
from ._motion import CUSHIONS, Touch
from ._recorder import STATE, _rowsOf

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._stepped_data import SteppedData

#  mm in a metre: the game counts in mm and mm/s, the stepped table in
#  metres.
_MILLI = 1000.0
#  A ball on the bed slower than this, m/s, its rim and its roll too, and
#  pushed by nothing the cloth does not hold it against, is at rest. A
#  choice: a roll fades by five sevenths a step at its end, and from this
#  speed it would still go 7 millionths of a mm.
_REST = 1e-6
#  Touches a launch has room for, a table, at the least.
_EVENTS = 128
#  The most balls a table is played with: a ball's touches going on are
#  kept as the bits of one number, four for the cushions.
_MOST = 27


class SteppedTables:
  """
  SteppedTables are 'tables' of balls being played on through time by
  the numbers of 'data' ('SteppedData'), in the compiled kernel
  '_stepped._play.played': each until its balls rest or for 'longest'
  seconds, the last step 'cut' short to end there, or, not cut, the
  balls told as they are then on their way through it. With a 'rate',
  the balls are sampled that many times a second, 'size' samples a
  'run' at the most.

  'run' plays every table on, in one launch, and is called until all
  are 'over'; 'rows' and 'touches' are then what the last run gave of a
  table, 'balls' how its balls lie now, 'clock' how long it has been
  played, 'rests' whether its balls all lie still. Each table is played
  by itself: one alone and one among hundreds come out the same, to the
  last digit, and so do samples at any rate and runs of any size.

  The balls keep their names and, left alone, the very numbers they
  were handed in with. Every table must have as many balls as the
  others. A ball that goes over a cushion and off the table is told by a
  touch of kind 'off', and lies from then on where the game keeps the
  balls out of play ('isParked'), in a place no other lies in; one handed
  in there stays there, and no ball touches it. A ball that is nowhere on
  the cloth, at its height, nor there, one further under it than the cloth
  gives, two further into each other than any balls go, or a number that is
  none, raises: no table can be played on from there. Balls handed in with
  no height, all of a table, one of them in a cushion, are taken as deep in
  the cloth as that presses them ('Physics._pressedIn').
  """

  __slots__ = ('__given_tables__', '__given_rows__', '__given_metres__',
               '__play_arrays__', '__play_inputs__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, data: SteppedData, tables: tuple, longest: float,
               cut: bool, rate: float = 0.0, size: int = 0,
               still: float = _REST) -> None:
    """The '__init__' method lays the 'tables' out for the kernel. With
    'still' nought balls are never put to rest, and a table is the
    research's own, step for step, for as long as it is played."""
    tables = tuple(tuple(balls) for balls in tables)
    count = len(tables[0]) if tables else 0
    if not 0 < count <= _MOST:
      raise ValueError('a table is played with 1 to %d balls, not %d'
                       % (_MOST, count))
    if any(len(balls) != count for balls in tables):
      raise ValueError('tables played in one go have as many balls each')
    rows = numpy.array([_rowsOf(balls) for balls in tables], float)
    metres = rows[:, :, _TOLD] / _SCALES
    _refused(data.measures, metres, self._strayed(data.measures, metres))
    self.__given_tables__ = tables
    self.__given_rows__ = rows
    self.__given_metres__ = metres
    self._laidOut(data, longest, cut, rate, size, still)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def run(self, ) -> None:
    """The 'run' method plays every table not over on: to its end, or
    until its samples fill the run."""
    import warp as wp

    from ._stepped import _play
    wp.launch(_play.played, len(self.__given_tables__),
              self.__play_inputs__, [], [], [], 'cpu')

  def over(self, ) -> bool:
    """The 'over' method tells whether every table has been played to
    its end."""
    return True if self._array('ended').all() else False

  def rests(self, table: int = 0) -> bool:
    """The 'rests' method tells whether the balls of 'table' all lie
    still, pushed by nothing."""
    from ._stepped import _play
    return bool(self._array('ended')[table] == _play.RESTED)

  def clock(self, table: int = 0) -> float:
    """The 'clock' method returns how long 'table' has been played, in
    seconds."""
    return float(self._array('clocks')[table])

  def steps(self, table: int = 0) -> tuple[int, int, int]:
    """The 'steps' method returns how many steps of time 'table' has
    been played by: long ones, fine and finest."""
    return tuple(self._array('steps')[table].tolist())

  def balls(self, table: int = 0) -> tuple[Ball, ...]:
    """The 'balls' method returns the balls of 'table' as they are now;
    a ball nothing has moved is the ball handed in."""
    out = []
    metres, turns = self._array('balls')[table], self._array('turns')[table]
    for k, ball in enumerate(self.__given_tables__[table]):
      if numpy.array_equal(metres[k], self.__given_metres__[table, k]):
        out.append(ball)
        continue
      x, y, vx, vy, wx, wy, wz, z, vz = (metres[k] * _SCALES).tolist()
      out.append(Ball(ball.name, x, y, tuple(turns[k].tolist()), vx, vy,
                      wx, wy, wz, False, z, vz))
    return tuple(out)

  def rows(self, table: int = 0) -> numpy.ndarray:
    """The 'rows' method returns the samples of 'table' the last run
    took: samples by balls by 'STATE'. The first of a shot are the balls
    as they were handed in, and so is a ball as long as nothing has
    moved it."""
    filled = int(self._array('filled')[table])
    rows = numpy.array(self._array('states')[table, :filled])
    given = self.__given_rows__[table]
    start = self.__given_metres__[table] * _SCALES
    same = (rows[:, :, _TOLD] == start).all(2)
    if filled and int(self._array('taken')[table]) == filled:
      same[0] = True
    return numpy.where(same[:, :, None], given[None], rows)

  def touches(self, table: int = 0) -> tuple:
    """The 'touches' method returns the touches of 'table' that began
    in the last run, each its time and its 'Touch', in the order they
    began."""
    names = [ball.name for ball in self.__given_tables__[table]]
    logged = int(self._array('logs')[table])
    out = []
    from ._stepped import _play
    for time, kind, one, other in self._array('events')[table][
        :logged].tolist():
      if kind == _play.OFF:
        touch = Touch('off', names[int(one)], '')
      elif kind == _play.BALL:
        touch = Touch('ball', names[int(one)], names[int(other)])
      else:
        touch = Touch('cushion', names[int(one)], CUSHIONS[int(other)])
      out.append((time, touch))
    return tuple(sorted(out))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _strayed(self, measures: dict, metres: numpy.ndarray) -> numpy.ndarray:
    """Returns which balls of 'metres', tables by balls, lie off the cloth
    further than any cushion gives at their height."""
    x, y, z = (metres[:, :, k] for k in (0, 1, 7))
    least = _leastOf(measures, z)
    return (x < least) | (x > measures['WIDTH'] - least) | (
      y < least) | (y > measures['LENGTH'] - least)

  def _array(self, name: str) -> numpy.ndarray:
    """Returns the kernel's array 'name' as it is now, not a copy."""
    return self.__play_arrays__[name].numpy()

  def _laidOut(self, data: SteppedData, longest: float, cut: bool,
               rate: float, size: int, still: float) -> None:
    """Makes the arrays the kernel plays the tables in."""
    physics, numbers, widest = data.compiled()
    import warp as wp

    from ._stepped import _play
    from ._stepped._parts import BallChange, TableBall
    tables, count = self.__given_metres__.shape[:2]
    room = max(_EVENTS, 2 * (4 * count + count * count))
    rules = _play.PlayRules()
    rules.longest, rules.rate = float(longest), float(rate)
    rules.still = float(still)
    rules.parked = PARKED / _MILLI
    rules.apart = PARKED_APART / _MILLI
    rules.cut = 1 if cut else 0

    def laid(values: numpy.ndarray, dtype: type) -> wp.array:
      return wp.array(values, dtype, None, None, None, None, 'cpu')

    def bare(shape: tuple, dtype: type) -> wp.array:
      return wp.zeros(shape, dtype, 'cpu')

    sampled = (tables, size, count) if rate > 0.0 else (1, 1, 1)
    self.__play_arrays__ = {
      'balls': laid(self.__given_metres__, TableBall),
      'places': laid(_placesOf(self.__given_rows__), wp.int32),
      'owed': bare((tables, count), wp.vec2d),
      'turns': laid(self.__given_rows__[:, :, 2:6], wp.vec4d),
      'clocks': bare(tables, wp.float64),
      'goings': laid(numpy.full((tables, count), _play.UNSEEN), wp.int32),
      'taken': bare(tables, wp.int32),
      'ended': bare(tables, wp.int32),
      'afters': bare((tables, count), TableBall),
      'owes': bare((tables, count), wp.vec2d),
      'kicks': bare((tables, count), BallChange),
      'loads': bare((tables, count), wp.float64),
      'hiddens': bare((tables, 2 * widest), wp.float64),
      'states': bare((*sampled, STATE), wp.float64),
      'filled': bare(tables, wp.int32),
      'events': bare((tables, room), wp.vec4d),
      'logs': bare(tables, wp.int32),
      'steps': bare((tables, 3), wp.int32)}
    self.__play_inputs__ = [physics, rules, numbers,
                            *self.__play_arrays__.values()]


#  Which numbers of a ball's state the kernel tells it by, in its order:
#  where it is, its speed, its spin, its height and its speed up; and what
#  they are in metres times to be the game's, in mm, a spin as it is.
_TOLD = (0, 1, 6, 7, 8, 9, 10, 12, 13)
_SCALES = numpy.array([_MILLI] * 4 + [1.0] * 3 + [_MILLI] * 2)


def _placesOf(rows: numpy.ndarray) -> numpy.ndarray:
  """Returns the number of the place each ball of 'rows', tables by balls
  by 'STATE', is laid aside in if it goes off the table ('_play.parkedAt'):
  its own number, or, where a ball handed in off the table lies there
  already, the balls having been told in another order then, the first
  after all the balls' that nothing lies in."""
  tables, count = rows.shape[:2]
  places = numpy.tile(numpy.arange(count), (tables, 1))
  aside = isParked(rows[:, :, 0], rows[:, :, 1])
  for table in numpy.flatnonzero(aside.any(1)).tolist():
    taken = {round((PARKED - y) / PARKED_APART)
             for y in rows[table, aside[table], 1].tolist()}
    free = (place for place in itertools.count(count) if place not in taken)
    places[table] = [place if place not in taken else next(free)
                     for place in range(count)]
  return places


def _refused(measures: dict, metres: numpy.ndarray,
             off: numpy.ndarray) -> None:
  """Raises if the balls of 'metres' cannot be played on from: a number
  that is none, a ball 'off' the cloth further than any cushion gives at
  its height and not laid aside, one further under the cloth than that
  gives, or two balls further into each other than any balls go."""
  if not numpy.isfinite(metres).all():
    raise ValueError('a ball is told by numbers, not %r'
                     % (metres[~numpy.isfinite(metres)].tolist(),))
  x, y, z = (metres[:, :, k] for k in (0, 1, 7))
  aside = isParked(x * _MILLI, y * _MILLI)
  if (off & ~aside).any():
    raise ValueError('a ball lies on the cloth between the cushions, '
                     'not at %r m' % (metres[off & ~aside][
                       0, (0, 1, 7)].tolist(),))
  if (z < -measures['SUNK']).any():
    raise ValueError('a ball lies %.3f mm under where it lies at rest'
                     % (-_MILLI * z.min(),))
  apart = numpy.sqrt((x[:, :, None] - x[:, None, :]) ** 2
                     + (y[:, :, None] - y[:, None, :]) ** 2
                     + (z[:, :, None] - z[:, None, :]) ** 2)
  apart[:, range(x.shape[1]), range(x.shape[1])] = numpy.inf
  if apart.min() < 2.0 * measures['RADIUS'] - measures['CLOSEST']:
    raise ValueError('no two balls come as near as %.2f mm, middle to '
                     'middle' % (apart.min() * _MILLI,))


def _leastOf(measures: dict, z: numpy.ndarray) -> numpy.ndarray:
  """Returns how near a nose line, or how far past it, the middle of a
  ball at each of the heights 'z' may be and still be on the table: as
  deep as any cushion gives, or, over its top, as far as that goes."""
  radius, back = measures['RADIUS'], measures['BACK']
  steepest = back / numpy.hypot(back, measures['CREST'] - measures['NOSE'])
  told = measures['SINE'] - z / radius
  sine = numpy.maximum(told, -steepest)
  cosine = numpy.sqrt(1.0 - sine * sine)
  reach = radius * (cosine + sine / cosine * (sine - told))
  return numpy.maximum(reach - measures['DEEPEST'], -back)
