"""
SteppedTrenches are the trenches of one shot aimed on the stepped
table: the ways ball 1 and ball 2 go, cut from the shot as that table
plays it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy

from ._carom_table import Ball, isParked
from ._recorder import Recording
from ._stepped_kegle_motion import SteppedKegleMotion
from ._stepped_kegle_recorder import SteppedKegleRecorder
from ._stepped_recorder import SteppedRecorder
from ._trenches import Trench

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Iterator

  from ._cue import Cue
  from ._stepped_motion import SteppedMotion

#  Samples a second a shot is followed at for its trenches, and samples
#  a stretch, a tenth of a second of the table's: no more is played than
#  the stretch the last trench ends in. Both are choices. The rate does
#  not change the shot; between two samples a ball is carried on by its
#  speed, which here leaves its place at a touch some hundredths of a mm
#  off.
_RATE = 250.0
_SIZE = 25
#  Seconds a shot is followed at the most, as a shot struck is.
_LONGEST = 60.0
#  mm: how far a trench drawn may lie from the way sampled. A choice, a
#  long way under what a screen shows; it leaves a roll its two ends.
_SLACK = 0.05
#  mm: ball 1 going on no further than this after its hit has no trench
#  from there. A choice: it has stopped, to any eye.
_LEAST_WAY = 1.0
#  A sample this share of a sample's time from a touch is taken as at
#  it.
_AT = 1e-6


class SteppedTrenches:
  """
  SteppedTrenches are the trenches of one shot on the stepped table of
  'motion', three-cushion's ('SteppedMotion') or keglebillard's
  ('SteppedKegleMotion'): the ball 'cue' struck with the cue
  'stick' along 'aimX', 'aimY' at 'speed' mm/s, at 'top' and 'side' as
  shares of the radius, the butt lifted 'rise' degrees, as 'Cue.sent'
  sends it, the other balls lying still where they are.

  They are what 'Trenches' finds for the game's own engine, each a
  'Trench': ball 1's way to the first cushion or ball it touches, or to
  its rest; if that is a ball, that ball's way on from the hit, and, if
  it goes on at all, ball 1's, each to the next cushion or ball or its
  rest, or to where it goes off the table, over a cushion it does not
  touch. But where 'Trenches' reckons with the cloth alone, the two
  parting as frictionless balls, here the shot itself is played, as it
  will be when struck, and its ways are cut where the balls first touch:
  the throw and the spin handed on in the hit are in them.

  In keglebillard the shot is played with the pins that stand clear of
  the balls. A trench runs on through a pin, bent as the pin bends the
  ball's way, and ends in a pocket the ball goes into. A ball waiting in
  its pocket has none.

  'trenchesOf(balls)' plays the shot here and now. 'stretches(balls)'
  yields the same, once: the name and the shape a 'Recorder' has, so a
  'ShotWorker' finds them in a process of its own, as it plays a shot,
  and nobody aiming waits for it. Two are equal when they are the same
  shot on the same table.
  """

  __slots__ = ('motion', 'stick', 'cue', 'aimX', 'aimY', 'speed', 'top',
               'side', 'rise')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, motion: SteppedMotion | SteppedKegleMotion,
               stick: Cue, cue: str, aimX: float, aimY: float,
               speed: float, top: float, side: float,
               rise: float = 0.0) -> None:
    """The '__init__' method keeps the table and the shot; an aim of no
    length raises, there being no way to send the ball."""
    if not math.hypot(aimX, aimY) > 0.0:
      raise ValueError('a shot is aimed some way, not along %r, %r'
                       % (aimX, aimY))
    self.motion = motion
    self.stick = stick
    self.cue = cue
    self.aimX, self.aimY, self.speed = aimX, aimY, speed
    self.top, self.side, self.rise = top, side, rise

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  Python API   # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __eq__(self, other: object) -> bool:
    """The '__eq__' method tells whether 'other' are the trenches of the
    same shot on the same table."""
    if not isinstance(other, SteppedTrenches):
      return NotImplemented
    return self._fields() == other._fields()

  def __hash__(self, ) -> int:
    """The '__hash__' method returns the same for equal trenches."""
    return hash(self._fields())

  def __reduce__(self, ) -> tuple:
    """Lets the trenches be asked of another process."""
    return SteppedTrenches, self._fields()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def struckOf(self, balls: tuple[Ball, ...]) -> tuple[Ball, ...]:
    """The 'struckOf' method returns 'balls' with the ball 'cue' just
    struck and the others still where they are. No such ball raises."""
    if self.cue not in [ball.name for ball in balls]:
      raise ValueError('%r is not among the balls %r'
                       % (self.cue, tuple(ball.name for ball in balls)))
    table = self.motion.table
    radius = table.table.radius if self._isKegler() else table.radius
    lain = tuple(Ball(ball.name, ball.x, ball.y, ball.turn)
                 for ball in balls)
    return tuple(self.stick.sent(ball, self.aimX, self.aimY, self.speed,
                                 self.top, self.side, radius, self.rise)
                 if ball.name == self.cue else ball for ball in lain)

  def stretches(self, balls: tuple[Ball, ...]) -> Iterator[tuple]:
    """The 'stretches' method yields the trenches from 'balls' as they
    lie, once ('trenchesOf')."""
    yield self.trenchesOf(balls)

  def trenchesOf(self, balls: tuple[Ball, ...]) -> tuple[Trench, ...]:
    """The 'trenchesOf' method returns the trenches of the shot from
    'balls' as they lie: ball 1's, then, if it meets a ball, that
    ball's, then ball 1's on from there, if it goes on; none if ball 1 is
    off the table."""
    struck = self.struckOf(balls)
    if any(isParked(ball.x, ball.y) for ball in struck
           if ball.name == self.cue):
      return ()
    recorder = self._recorderOf(balls)
    recording = Recording(tuple(ball.name for ball in struck), _RATE)
    for stretch in recorder.stretches(struck):
      recording = recording.joined(stretch)
      if self._isKnown(recording.touches):
        break
    states = numpy.concatenate(recording.parts)
    touches = recording.touches
    first = _touchAfter(touches, self.cue, -1)
    trench = self._trenchOf(self.cue, recording.names, states, touches, -1)
    if trench.end != 'ball':
      return (trench,)
    met = self._trenchOf(trench.met, recording.names, states, touches,
                         first)
    after = self._trenchOf(self.cue, recording.names, states, touches,
                           first, trench.endPlace())
    if after.distance() > _LEAST_WAY:
      return trench, met, after
    return trench, met

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _fields(self, ) -> tuple:
    """Returns what the trenches are of, in order."""
    return (self.motion, self.stick, self.cue, self.aimX, self.aimY,
            self.speed, self.top, self.side, self.rise)

  def _isKegler(self, ) -> bool:
    """Tells whether the shot is keglebillard's."""
    return isinstance(self.motion, SteppedKegleMotion)

  def _recorderOf(self, balls: tuple[Ball, ...]) -> (
      SteppedRecorder | SteppedKegleRecorder):
    """Returns what plays the shot of 'balls', keglebillard's with the
    pins set up for it."""
    if self._isKegler():
      return SteppedKegleRecorder(self.motion, _RATE, _SIZE, _LONGEST,
                                  self.motion.table.pinsPlaced(balls))
    return SteppedRecorder(self.motion, _RATE, _SIZE, _LONGEST)

  def _isKnown(self, touches: tuple) -> bool:
    """Tells whether every trench has ended by 'touches', the contacts
    of the shot so far: ball 1's at a cushion, or, at a ball, the two
    balls' on from there each at a touch of its own."""
    first = _touchAfter(touches, self.cue, -1)
    if first is None:
      return False
    touch = touches[first][1]
    if touch.kind != 'ball':
      return True
    return all(_touchAfter(touches, name, first) is not None
               for name in (touch.first, touch.second))

  def _trenchOf(self, name: str, names: tuple, states: numpy.ndarray,
                touches: tuple, since: int, start: tuple = None) -> Trench:
    """Returns the trench of ball 'name', one of 'names', from the touch
    numbered 'since', the start of the shot for -1, to its next, or to
    its rest: 'states' are the shot's samples, 'touches' its contacts.
    'start' is where the ball is as it sets off, where it lay if not
    given."""
    begun = touches[since][0] if since >= 0 else 0.0
    rows = states[:, names.index(name)]
    if start is None:
      start = float(rows[0, 0]), float(rows[0, 1])
    #  The first sample the ball is on its way in.
    low = int(math.floor(begun * _RATE + _AT)) + 1 if since >= 0 else 0
    index = _touchAfter(touches, name, since)
    if index is None:
      return Trench(name, _thinned([start, *rows[low:, :2].tolist()]),
                    'stop')
    until, touch = touches[index]
    high = int(math.floor(until * _RATE + _AT))
    if touch.kind in ('off', 'pocket') and isParked(*rows[high, :2]):
      high -= 1
    points = [start, *rows[low:high + 1, :2].tolist()]
    if high >= low:
      x, y, vx, vy = rows[high, (0, 1, 6, 7)].tolist()
      wait = until - high / _RATE
      points.append((x + vx * wait, y + vy * wait))
    else:
      #  It touches again before a sample is taken: it has gone nowhere.
      points.append(start)
    if touch.kind != 'ball':
      return Trench(name, _thinned(points), touch.kind)
    met = touch.second if touch.first == name else touch.first
    return Trench(name, _thinned(points), 'ball', met)


def _touchAfter(touches: tuple, name: str, index: int) -> int | None:
  """Returns the number of the first of 'touches' past 'index' that the
  ball 'name' is in, a pin's not counted; 'None' if there is none."""
  for k in range(index + 1, len(touches)):
    touch = touches[k][1]
    if touch.kind != 'pin' and name in (touch.first, touch.second):
      return k
  return None


def _thinned(places: list) -> tuple[tuple[float, float], ...]:
  """Returns the way through 'places' by as few of them as leave none
  further than '_SLACK' off it, both its ends among them (Ramer, Douglas
  and Peucker's): a roll by its two ends, a slide by a place where it
  has bent."""
  points = numpy.asarray(places, float)
  kept, spans = {0, len(points) - 1}, [(0, len(points) - 1)]
  while spans:
    low, high = spans.pop()
    if high - low < 2:
      continue
    ex, ey = points[high] - points[low]
    inner = points[low + 1:high] - points[low]
    size = math.hypot(ex, ey)
    if size > 0.0:
      along = (inner[:, 0] * ex + inner[:, 1] * ey) / (size * size)
      along = numpy.clip(along, 0.0, 1.0)
      inner = inner - along[:, None] * numpy.array((ex, ey))
    off = numpy.hypot(inner[:, 0], inner[:, 1])
    furthest = int(off.argmax())
    if off[furthest] > _SLACK:
      middle = low + 1 + furthest
      kept.add(middle)
      spans.extend(((low, middle), (middle, high)))
  return tuple((float(x), float(y)) for x, y in points[sorted(kept)])
