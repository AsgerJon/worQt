"""
Onlooker is the player as he steps back from the table to look on: where
his eye is, and what it looks at.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import Callable

from ._vectors import eased, mixed, softened

#  s and degrees, ALL CHOICES.
BACK, HOME = 1.1, 0.9  # to step back from the table, and to it again
HURRY = 0.55  # back from it to see a ball fall, which takes no longer
PACE = 1900.0  # mm/s his eye goes from one place to another, at the least
SHORTEST = 0.8  # s it takes at the least
CALM, QUICK = 0.38, 0.07  # s his gaze is behind what he looks at, or follows
NARROWEST, VIEW, WIDEST = 43.0, 50.0, 60.0  # taken in, bottom to top
SIGHT = 2400.0  # mm
BREADTH = 330.0  # mm he takes up to either side of his middle
_EDGE = math.radians(4.0)  # kept clear at either side of the picture
_LOOKS = 10  # how many times along a way it is looked where the eye is
#  Radians: with what must be in the picture so much more than it takes in,
#  he is in the middle of it.
FAR_OFF = math.radians(40.0)


class Onlooker:
  """
  Onlooker is the player's eye drawn back from the table. 'share' is how
  much of the way back it is, nought at the table's own camera; 'eye'
  where it is taken to, 'towards' the point it looks at and 'degrees'
  how much it takes in. 'back' says where to, 'home' sends it to the
  table again, 'moved' takes it to another place meanwhile, 'looked' what
  it is to see; 'advance' moves all of it on. Nothing of it jumps.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('drawn', '_even', '_from', '_to', '_gone', '_takes', '_yaw',
               '_pitch', 'degrees', '_wanted', '_calm', '_backs')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, ) -> None:
    """The '__init__' method has him at the table."""
    self.drawn = False
    self._even = 0.0  # the share in even time
    self._from = self._to = None
    self._gone, self._takes = 0.0, 1.0
    self._yaw = self._pitch = None
    self.degrees = VIEW
    self._wanted = None
    self._calm, self._backs = CALM, BACK

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @property
  def share(self, ) -> float:
    """The 'share' property is how much of the way back the eye is."""
    return eased(self._even)

  @property
  def eye(self, ) -> tuple | None:
    """The 'eye' property is where the eye is taken to; 'None' at the
    table."""
    if self._to is None:
      return None
    return mixed(self._from, self._to, eased(self._gone / self._takes))

  @property
  def towards(self, ) -> tuple:
    """The 'towards' property is a point along its sight, as far off as
    what is mostly looked at."""
    x, y, z = self.eye
    flat = math.cos(self._pitch)
    return (x - SIGHT * flat * math.sin(self._yaw),
            y + SIGHT * math.sin(self._pitch),
            z - SIGHT * flat * math.cos(self._yaw))

  def back(self, place: tuple, takes: float = BACK) -> None:
    """The 'back' method has him step back from the table to 'place',
    (x, y, z), in 'takes' seconds, or, back already, go there."""
    self._backs = takes
    if self.drawn or self._even > 0.0:
      self.drawn = True
      self._moved(place)
      return
    self.drawn = True
    self._from = self._to = tuple(place)
    self._gone, self._takes = 1.0, 1.0
    self._yaw = self._pitch = None

  def wayTo(self, table: Callable[[float], tuple], place: tuple) -> tuple:
    """The 'wayTo' method returns where his eye would be on its way to
    'place', were he sent there now, each (seconds from now, its place),
    till it is there; 'table' returns where the table's camera will be, so
    many seconds from now."""
    start = self.eye if self.drawn or self._even > 0.0 else place
    apart = math.dist(start, place)
    takes = max(apart / PACE, SHORTEST) if apart >= 1.0 else 0.0
    until, found = max(takes, (1.0 - self._even) * BACK), []
    for k in range(_LOOKS + 1):
      seconds = until * k / _LOOKS
      to = mixed(start, place, eased(min(seconds / takes, 1.0))) \
          if takes else place
      share = eased(min(self._even + seconds / BACK, 1.0))
      found.append((seconds, steppedBack(table(seconds), to, share)))
    return tuple(found)

  def eyeIn(self, table: Callable[[float], tuple], seconds: float) -> tuple:
    """The 'eyeIn' method returns where his eye will be so many seconds
    from now, going on as it does, 'table' as 'wayTo' has it."""
    if self._to is None:
      return table(seconds)
    step = seconds / self._backs if self.drawn else -seconds / HOME
    share = eased(min(max(self._even + step, 0.0), 1.0))
    gone = min((self._gone + seconds) / self._takes, 1.0)
    return steppedBack(table(seconds), mixed(self._from, self._to,
                                             eased(gone)), share)

  def home(self, ) -> None:
    """The 'home' method sends him to the table again."""
    self.drawn = False

  def atOnce(self, ) -> None:
    """The 'atOnce' method has him at the table with no way there: the
    table left, or another looked at."""
    self.drawn, self._even = False, 0.0
    self._from = self._to = self._wanted = None

  def looked(self, crown: tuple, needs: tuple, others: tuple,
             aspect: float) -> None:
    """The 'looked' method has him see the opponent, 'crown' the top of
    his head, whole from side to side, 'needs', places that are to be in
    the picture too, and as many of 'others' as go with them, the picture
    'aspect' times as wide as tall. Where they do not go into one picture,
    he coming from his chair and the ball far away, he is in it, to the
    side away from them, the less so the farther they are. The crown is
    kept under the corner that shows the table from above. 'None' for the
    crown looks at the places alone."""
    if self._to is None:
      return
    eye = self.eye
    ways = [_wayTo(eye, place) for place in needs]
    first = ways[0][0]
    turns = [_turnTo(first, way[0]) for way in ways]
    top = None
    if crown is not None:
      top = _wayTo(eye, crown)
      far = max(math.hypot(crown[0] - eye[0], crown[2] - eye[2]), 600.0)
      broad = math.atan(BREADTH / far)
      turn = _turnTo(first, top[0])
      turns += [turn - broad, turn + broad]
    low, high = min(turns), max(turns)
    if top is not None:
      low, high = _heldIn(turns[-2:], low, high, 2.0 * _halfWide(
        WIDEST, aspect) - 2.0 * _EDGE)
    room = 2.0 * _halfWide(VIEW, aspect) - 2.0 * _EDGE
    for turn in sorted((_turnTo(first, _wayTo(eye, place)[0])
                        for place in others), key=abs):
      if max(high, turn) - min(low, turn) < room:
        low, high = min(low, turn), max(high, turn)
    half = min(0.5 * (high - low) + _EDGE, math.radians(80.0))
    degrees = 2.0 * math.degrees(math.atan(math.tan(half) / aspect))
    degrees = min(max(degrees, NARROWEST), WIDEST)
    tall = math.radians(degrees)
    middle = first + 0.5 * (low + high)
    pitch = min(way[1] for way in ways) + 0.34 * tall
    if top is not None:
      #  Lower in the picture to the right, where the corner is.
      aside = _turnTo(middle, top[0]) / half
      over = 0.23 - 0.07 * min(max(-2.0 * aside, 0.0), 1.0)
      pitch = min(pitch, top[1] - over * tall)
      pitch = max(pitch, top[1] - (over + 0.08) * tall)
    pitch = min(max(pitch, math.radians(-50.0)), math.radians(-5.0))
    self._wanted = middle, pitch, degrees
    self._calm = CALM

  def followed(self, place: tuple) -> None:
    """The 'followed' method has him follow a ball at 'place', in the
    middle of the picture."""
    if self._to is None:
      return
    yaw, pitch = _wayTo(self.eye, place)
    self._wanted = yaw, pitch + math.radians(4.0), WIDEST
    self._calm = QUICK

  def advance(self, seconds: float) -> None:
    """The 'advance' method moves him on by 'seconds'."""
    step = seconds / self._backs if self.drawn else -seconds / HOME
    self._even = min(max(self._even + step, 0.0), 1.0)
    if self._to is None:
      return
    if not self.drawn and self._even <= 0.0:
      self.atOnce()
      return
    self._gone = min(self._gone + seconds, self._takes)
    if self._wanted is None:
      return
    yaw, pitch, degrees = self._wanted
    if self._yaw is None:
      self._yaw, self._pitch, self.degrees = yaw, pitch, degrees
      return
    share = 1.0 - math.exp(-seconds / self._calm)
    self._yaw += share * _turnTo(self._yaw, yaw)
    self._pitch += share * (pitch - self._pitch)
    self.degrees += share * (degrees - self.degrees)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _moved(self, place: tuple) -> None:
    """Takes the eye on to 'place' from where it is."""
    if math.dist(place, self._to) < 1.0:
      return
    here = self.eye
    self._from, self._to = here, tuple(place)
    self._gone = 0.0
    self._takes = max(math.dist(here, place) / PACE, SHORTEST)


def steppedBack(table: tuple, place: tuple, share: float) -> tuple:
  """The 'steppedBack' function returns where the eye is 'share' of the way
  from the table's camera, at 'table', to 'place': round the table, not
  over it, as the scene has it ('carom.qml' 'watchEye', the same sums)."""
  start = math.atan2(table[0], table[2])
  turn = _turnTo(start, math.atan2(place[0], place[2]))
  far = math.hypot(table[0], table[2])
  out = far + (math.hypot(place[0], place[2]) - far) * share
  way = start + turn * share
  return (out * math.sin(way), table[1] + (place[1] - table[1]) * share,
          out * math.cos(way))


def _heldIn(him: list, low: float, high: float,
            most: float) -> tuple[float, float]:
  """Returns what of 'low' to 'high' a picture taking in 'most' shows, 'him'
  whole in it, all radians: to one side of it as long as nearly all of it
  goes in, ever nearer the middle the more does not."""
  over = high - low - most
  if over <= 0.0:
    return low, high
  first = him[0] if high - him[1] > him[0] - low else him[1] - most
  middle = 0.5 * (him[0] + him[1] - most)
  first += softened(over / FAR_OFF) * (middle - first)
  return first, first + most


def _halfWide(degrees: float, aspect: float) -> float:
  """Returns how far either side a picture 'degrees' tall takes in, in
  radians, 'aspect' times as wide as tall."""
  return math.atan(math.tan(math.radians(0.5 * degrees)) * aspect)


def _wayTo(eye: tuple, place: tuple) -> tuple[float, float]:
  """Returns how one at 'eye' turns and lifts his gaze to see 'place', in
  radians, as the scene turns a camera."""
  x, y, z = (place[k] - eye[k] for k in range(3))
  return math.atan2(-x, -z), math.atan2(y, max(math.hypot(x, z), 1.0))


def _turnTo(start: float, end: float) -> float:
  """Returns the way from the turn 'start' to 'end', the short way
  round."""
  return (end - start + math.pi) % (2.0 * math.pi) - math.pi
