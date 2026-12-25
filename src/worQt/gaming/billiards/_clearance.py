"""
Clearance is the room the stick needs over the cushions: how far its
butt must be lifted for the stick to pass over the cushion and rail
behind the cue ball.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import functools
import math
from typing import TYPE_CHECKING

from ._carom_table import isParked
from ._table_shapes import CUE_BUTT, CUE_SHAFT, CUE_TIP, UNDERCUT

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._carom_table import Ball, CaromTable

#  How much air, in mm, the stick keeps to the cloth of a cushion and
#  the wood of a rail it passes over. A value of this piece's own, the
#  user's to tune.
AIR = 1.0
#  The stick as wide as the cue drawn in the scene ('_table_shapes'):
#  (along it from the tip, radius) in mm, the tip, the joint and the
#  butt's end, straight between them, a hair fuller than the drawn
#  shaft just behind the ferrule.
STICK = ((CUE_TIP[0][0], CUE_TIP[0][1]), CUE_SHAFT[-1],
         (CUE_BUTT[-1][0], CUE_BUTT[-2][1]))
#  Degrees: the least rise is told to a tenth, the next above what it
#  takes.
_TENTH = 0.1
#  Degrees: the steepest a stick is tried at.
_STEEPEST = 89.0
#  Degrees: how finely the least rise is closed in on before it is
#  told to a tenth.
_FINE = 0.002
#  mm: gaps are told up to this much; a rail that cannot come nearer
#  is not looked at.
_FAR = 50.0


class Clearance:
  """
  Clearance is the room the stick needs over the cushions (the user:
  "have the cue inclination and impact position respect cushions. Thus,
  if the cue ball is near the cushion and a shot happens perpendicularly
  from the cushion, the horizontal cue can impact only at the top of the
  cue ball. To make a 'center' shot in this position, the cue would have
  to be inclined"). The stick lies behind the cue ball along the aim,
  its tip on the point struck, and runs back and up from there by its
  rise; where a cushion and its rail lie under it, it must pass over
  them. 'leastRise' is how far the butt must be lifted for that, in
  degrees, nought where a level stick passes; 'clears' tells whether a
  given rise does; 'gapOf' how near the stick comes.

  So the rise and the point struck go together: the lower the point,
  the lower the stick lies and the more it must be lifted over a
  cushion close behind the ball. A ball frozen to a cushion, struck
  straight away from it, takes a stick near level only at the very top
  of what the chalk holds; in the middle it takes the butt up some
  twenty degrees, low on the ball sixty. Far from the cushion behind it
  the rail still lifts the stick a degree or two, as every real stick
  is; a stick is level only where its butt reaches no rail.

  The table is 'table's own woodwork, as it is drawn: a cushion's nose
  'nose' above the cloth on the noses' line, its top sloping up to
  'top' where the rail begins, 'cushion' back, the rail flat from there
  to its outer edge, its face under the nose cut back. The stick is
  'stick', (along it from the tip, radius) in mm, straight between its
  points and never narrowing towards the butt ('STICK': the cue drawn
  in the scene), as it lies with its tip on the ball; it keeps 'air' mm
  to cloth and wood ('AIR'). It is reckoned exactly: the stick as the
  balls it is made of along its length, each rail a bar of one
  cross-section; looked at along the cushion the gap between them is
  least at an end of the stick, at its joint, or where it passes a
  corner of the cross-section, and nowhere else.

  Left out, said rather than hidden: the other balls and keglebillard's
  pins, which a stick passes through; the slots over keglebillard's
  pockets, the cushions counted whole; a rail's rounded outer edge,
  counted square; in a corner each cushion counts as running on through
  the other, so a stick straight over the corner is lifted a hair more
  than it need be; the stick lies along the aim, not off it by the
  squirt.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('__clearance_table__', '__clearance_air__',
               '__clearance_stick__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, table: CaromTable, air: float = None,
               stick: tuple = None) -> None:
    """The '__init__' method keeps the 'table' whose cushions the stick
    passes over, how much 'air', in mm, it keeps to them, 'AIR' if not
    given, and the 'stick', 'STICK' if not given. Air below nought
    raises, and so does a stick that is not two points at least, from
    its tip at nought on, each further along and no narrower than the
    one before, widening no faster towards the butt than before."""
    air = AIR if air is None else float(air)
    if air < 0.0:
      raise ValueError('the air a stick keeps to a cushion is nought '
                       'or more, not %r mm' % (air,))
    stick = STICK if stick is None else tuple(
      (float(along), float(radius)) for along, radius in stick)
    _refused(stick)
    self.__clearance_table__ = table
    self.__clearance_air__ = air
    self.__clearance_stick__ = stick

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def table(self, ) -> CaromTable:
    """The 'table' method returns the table whose cushions the stick
    passes over."""
    return self.__clearance_table__

  def air(self, ) -> float:
    """The 'air' method returns how much air, in mm, the stick keeps to
    a cushion or rail."""
    return self.__clearance_air__

  def stick(self, ) -> tuple:
    """The 'stick' method returns the stick's outline, (along it from
    the tip, radius) in mm."""
    return self.__clearance_stick__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def leastRise(self, ball: Ball, aimX: float, aimY: float, top: float,
                side: float) -> float:
    """The 'leastRise' method returns how far the stick's butt must be
    lifted, in degrees, for the stick to pass over every cushion and
    rail, laid behind 'ball' along 'aimX', 'aimY' on the table with its
    tip on the point 'top' up and 'side' to the right of the ball's
    middle, shares of the radius on the face the ball shows the stick:
    nought where a level stick passes, else the least rise that does,
    told to the tenth of a degree above. A ball in a pocket, an aim of
    no length and a point off the ball's face raise."""
    return _leastRise(self.__clearance_table__, self.__clearance_air__,
                      self.__clearance_stick__,
                      *_laid(ball, aimX, aimY, top, side))

  def clears(self, ball: Ball, aimX: float, aimY: float, top: float,
             side: float, rise: float) -> bool:
    """The 'clears' method tells whether the stick, its butt lifted
    'rise' degrees, passes over every cushion and rail with its air,
    laid behind 'ball' along 'aimX', 'aimY' with its tip on the point
    'top' and 'side'. Raises as 'gapOf' does."""
    return self.gapOf(ball, aimX, aimY, top, side, rise) >= (
      self.__clearance_air__)

  def gapOf(self, ball: Ball, aimX: float, aimY: float, top: float,
            side: float, rise: float) -> float:
    """The 'gapOf' method returns how near the stick comes to a cushion
    or rail, in mm, its butt lifted 'rise' degrees, laid behind 'ball'
    along 'aimX', 'aimY' with its tip on the point 'top' and 'side':
    the least gap between its wood and theirs, told up to '_FAR', the
    most it says; below nought where the stick lies in them, at least
    as deep as told. A rise below nought or past ninety raises, as a
    cue refuses it, and so do a ball in a pocket, an aim of no length
    and a point off the ball's face."""
    rise = float(rise)
    if not 0.0 <= rise <= 90.0:
      raise ValueError("a cue's 'rise' is from nought to ninety "
                       "degrees, not %r" % (rise,))
    return _gapOf(self.__clearance_table__, self.__clearance_stick__,
                  *_laid(ball, aimX, aimY, top, side), rise)


def _refused(stick: tuple) -> None:
  """Raises a 'ValueError' for a 'stick' the gap cannot be reckoned
  for: fewer than two points, not from its tip at nought, a point not
  further along than the one before, a radius not above nought, or one
  narrowing, or widening faster, towards the butt."""
  if len(stick) < 2 or stick[0][0] != 0.0:
    raise ValueError('a stick is two points at least, (along, radius), '
                     'from its tip at nought, not %r' % (stick,))
  slopes = []
  for (along, radius), (further, wider) in zip(stick, stick[1:]):
    if not further > along or not radius > 0.0 or not wider > 0.0:
      raise ValueError('a stick runs on from point to point, each of a '
                       'radius above nought, not %r' % (stick,))
    slopes.append((wider - radius) / (further - along))
  steady = all(later <= sooner + 1e-12
               for sooner, later in zip(slopes, slopes[1:]))
  if min(slopes) < 0.0 or not steady:
    raise ValueError('a stick never narrows towards its butt, nor '
                     'widens faster there than before, as %r does'
                     % (stick,))


def _laid(ball: Ball, aimX: float, aimY: float, top: float,
          side: float) -> tuple:
  """Returns where the stick lies: the middle of 'ball', the aim
  'aimX', 'aimY' of length one, and the point struck, 'top' and 'side';
  raises for a ball in a pocket, an aim of no length and a point off
  the ball's face."""
  if isParked(ball.x, ball.y):
    raise ValueError('the ball %r lies in a pocket: no stick is laid '
                     'behind it' % (ball.name,))
  length = math.hypot(aimX, aimY)
  if not length > 0.0:
    raise ValueError('a stick is laid along an aim of some length, not '
                     '(%r, %r)' % (aimX, aimY))
  top, side = float(top), float(side)
  if top * top + side * side > 1.0:
    raise ValueError('the point struck is on the face of the ball, not '
                     '%r up and %r to the right of its middle, in radii'
                     % (top, side))
  return (float(ball.x), float(ball.y), aimX / length, aimY / length,
          top, side)


@functools.lru_cache(maxsize=1024)
def _leastRise(table: CaromTable, air: float, stick: tuple, x: float,
               y: float, hx: float, hy: float, top: float,
               side: float) -> float:
  """Returns the least rise, in degrees, to the tenth above, at which
  'stick' passes 'air' clear of every cushion and rail of 'table',
  laid behind the ball at 'x', 'y' along 'hx', 'hy' with its tip on the
  point 'top' and 'side': nought if it does level; else closed in on
  by halving, a steeper stick passing where a flatter one does, and
  the tenth told tried itself, the next tried where it does not pass.
  Raises if not even a stick stood near upright passes."""

  def passes(rise: float) -> bool:
    """Tells whether the stick lifted 'rise' degrees passes."""
    return _gapOf(table, stick, x, y, hx, hy, top, side, rise) >= air

  if passes(0.0):
    return 0.0
  if not passes(_STEEPEST):
    raise ValueError('no stick reaches the point %r up and %r to the '
                     'right of the ball at (%r, %r), not even near '
                     'upright: a cushion is in its place'
                     % (top, side, x, y))
  low, high = 0.0, _STEEPEST
  while high - low > _FINE:
    middle = 0.5 * (low + high)
    if passes(middle):
      high = middle
    else:
      low = middle
  tenths = math.floor(high / _TENTH)
  while not passes(min(round(tenths * _TENTH, 1), _STEEPEST)):
    tenths += 1
  return min(round(tenths * _TENTH, 1), _STEEPEST)


def _gapOf(table: CaromTable, stick: tuple, x: float, y: float,
           hx: float, hy: float, top: float, side: float,
           rise: float) -> float:
  """Returns the least gap, in mm, between 'stick', its butt lifted
  'rise' degrees, and the cushions and rails of 'table', the stick laid
  behind the ball at 'x', 'y' along 'hx', 'hy' with its tip on the
  point 'top' and 'side'; at most '_FAR'. Each rail is looked at along
  its cushion: there it is one cross-section, the stick's middle line
  a straight line over it, and the gap along that line, less the
  stick's radius, has one lowest place ('_gapAlong')."""
  radius = table.radius
  lean = math.radians(rise)
  sine, cosine = math.sin(lean), math.cos(lean)
  deep = math.sqrt(max(1.0 - top * top - side * side, 0.0))
  #  The point struck: forward of the ball's middle along the aim, to
  #  its right, and up from the cloth; the stick runs back and up from
  #  there, a step of one along it being 'backX', 'backY', 'sine'.
  forward = (top * sine - deep * cosine) * radius
  tipX = x + hx * forward + hy * side * radius
  tipY = y + hy * forward - hx * side * radius
  tipZ = radius + (deep * sine + top * cosine) * radius
  backX, backY = -hx * cosine, -hy * cosine
  edges, corners, past = _crossSection(table)
  length, widest = stick[-1][0], stick[-1][1]
  #  Each rail: how far out past its nose line the tip is and how fast
  #  the stick runs out; where along the cushion the tip is and how
  #  fast the stick runs along it; and how far the rail runs.
  rails = ((-tipX, -backX, tipY, backY, table.length),
           (tipX - table.width, backX, tipY, backY, table.length),
           (-tipY, -backY, tipX, backX, table.width),
           (tipY - table.length, backY, tipX, backX, table.width))
  least = _FAR
  for out, outStep, run, runStep, extent in rails:
    first, last = 0.0, length
    if runStep != 0.0:
      one = (-past - run) / runStep
      other = (extent + past - run) / runStep
      first = max(first, min(one, other))
      last = min(last, max(one, other))
    elif not -past <= run <= extent + past:
      continue
    if first > last:
      continue
    if max(out + first * outStep, out + last * outStep) < -(
        widest + _FAR):
      continue
    gap = _gapAlong(stick, edges, corners, out, tipZ, outStep, sine,
                    first, last)
    if gap < least:
      least = gap
  return least


def _gapAlong(stick: tuple, edges: tuple, corners: tuple, out: float,
              up: float, outStep: float, upStep: float, first: float,
              last: float) -> float:
  """Returns the least gap between 'stick' and a rail's cross-section
  of 'edges', the stick's middle line seen along the cushion: 'out'
  past the nose line and 'up' from the cloth at its tip, a step of one
  along the stick moving it 'outStep' and 'upStep'; looked at from
  'first' to 'last' along the stick. The gap from a point to the
  cross-section, which bulges nowhere inwards, less a radius that
  widens ever slower, has one lowest place along a straight line: at
  an end, at a joint of the stick, or where the line passes one of
  'corners' as near as the widening lets it; so those are tried, each
  with the true gap. That holds for a stick clear of the wood. One
  lying in it has a place tried inside or within its own radius of the
  wood, every corner of the cross-section being square or blunter, so
  it is never told clear; how deep it lies is then told at the least."""

  def gapAt(along: float) -> float:
    """Returns the gap at 'along' the stick."""
    return _gapTo(edges, out + along * outStep, up + along * upStep) - (
      _radiusAt(stick, along))

  tried = [first, last]
  tried.extend(along for along, _ in stick[1:-1] if first < along < last)
  speed = outStep * outStep + upStep * upStep
  if speed > 1e-18:
    for cornerOut, cornerUp in corners:
      offOut, offUp = cornerOut - out, cornerUp - up
      foot = (offOut * outStep + offUp * upStep) / speed
      apart = abs(offOut * upStep - offUp * outStep) / math.sqrt(speed)
      for (along, radius), (further, wider) in zip(stick, stick[1:]):
        widening = (wider - radius) / (further - along)
        if speed <= widening * widening:
          continue
        nearest = foot + widening * apart / math.sqrt(
          speed * (speed - widening * widening))
        low, high = max(first, along), min(last, further)
        if low <= high:
          tried.append(min(max(nearest, low), high))
  return min(gapAt(along) for along in tried)


def _radiusAt(stick: tuple, along: float) -> float:
  """Returns the radius of 'stick' at 'along' it from the tip, straight
  between its points."""
  for (near, radius), (far, wider) in zip(stick, stick[1:]):
    if along <= far:
      return radius + (wider - radius) * (along - near) / (far - near)
  return stick[-1][1]


def _gapTo(edges: tuple, out: float, up: float) -> float:
  """Returns how far the point 'out', 'up' is from the cross-section of
  'edges', each an edge's start, its way of length one, its length and
  its outward square: the least way to an edge from outside, and,
  inside, below nought, how deep under the nearest edge."""
  inside, nearest, deepest = True, math.inf, -math.inf
  for startOut, startUp, wayOut, wayUp, length, squareOut, squareUp in (
      edges):
    offOut, offUp = out - startOut, up - startUp
    over = offOut * squareOut + offUp * squareUp
    if over > 0.0:
      inside = False
    if over > deepest:
      deepest = over
    along = min(max(offOut * wayOut + offUp * wayUp, 0.0), length)
    apartOut, apartUp = offOut - along * wayOut, offUp - along * wayUp
    apart = apartOut * apartOut + apartUp * apartUp
    if apart < nearest:
      nearest = apart
  return deepest if inside else math.sqrt(nearest)


@functools.lru_cache(maxsize=16)
def _crossSection(table: CaromTable) -> tuple:
  """Returns a cushion and its rail of 'table' as one cross-section,
  out from the nose line and up from the cloth: its edges, each its
  start, its way of length one, its length and its outward square,
  going round anticlockwise; its corners above the cloth, the nose, the
  cushion's top and the rail's outer edge; and how far it reaches past
  the nose line. The face under the nose is cut back 'UNDERCUT' at the
  cloth, as the cushion is drawn."""
  past = table.cushion + table.rail
  points = ((UNDERCUT, 0.0), (past, 0.0), (past, table.top),
            (table.cushion, table.top), (0.0, table.nose))
  edges = []
  for (startOut, startUp), (endOut, endUp) in zip(
      points, points[1:] + points[:1]):
    length = math.hypot(endOut - startOut, endUp - startUp)
    wayOut, wayUp = (endOut - startOut) / length, (endUp - startUp) / length
    edges.append((startOut, startUp, wayOut, wayUp, length, wayUp,
                  -wayOut))
  return tuple(edges), points[2:], past
