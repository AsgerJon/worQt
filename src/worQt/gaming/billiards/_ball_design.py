"""
BallDesign is how the balls look: their colours and the marks that
show how they turn.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import re

#  The kinds of marks a ball may carry to show how it turns.
MARKS = ('none', 'circles', 'rectangles')
#  The most marks a ball carries: its shader looks at no more.
MOST = 24
#  The balls' own colours until chosen otherwise, as '#rrggbb': the
#  ivory white, the yellow and the red of a carom set.
BODIES = {'white': '#f2ecd9', 'yellow': '#f5b21b', 'red': '#c4141b'}
#  What a ball is drawn with where it is flat, a disc, a trail or a
#  button, while it has its own colour: red a brighter red than the
#  ball itself, which a lamp lights.
_TINTS = {'red': '#e0262d'}
#  Radians: how far each mark's long side is turned from the one
#  before, so no two bars of a ball lie alike.
TWIST = math.pi / 3.0
#  Radians: the golden angle, each mark's turn about the ball from the
#  one before where they are spread evenly.
GOLDEN = math.pi * (3.0 - math.sqrt(5.0))
#  mm: the longest a mark is, a third of the way round the ball.
LONGEST = 60.0
_COLOUR = re.compile('#[0-9a-f]{6}')


class BallDesign:
  """
  BallDesign is how the balls look (the user: "make the rotation
  indicators be customizable: no indicators, circular indicators,
  rectangular indicators. Then for either, have variable colour, shape,
  size and amount of indicators. Besides the above, also make the
  colours of the balls be customizable. I have seen the red ball in
  carambole be blue instead. I want the default be yellow, white and
  red with relatively large rectangular black indicators as in Korea.
  In PBA/LPBA").

  The marks show how a ball turns: 'marks' is their kind, one of
  'MARKS'; 'count' how many a ball carries, up to 'MOST'; 'color'
  their colour, '#rrggbb'; 'length' how long one is, in mm along the
  ball's surface, a circle's width across; 'width' how wide a
  rectangle is; 'corners' how round its corners are, nought sharp, one
  its ends half circles. 'bodies' are the colours of the balls
  themselves, 'white', 'yellow' and 'red' by their names in the game,
  whatever colour they are given: the rules and the words go by the
  names.

  As made with nothing said it is the default the user asked for, the
  ball of the Korean tours (the Helix Vision Black set, looked at in
  its maker's pictures): six black bars, long and narrow with round
  ends, each lying its own way, on ivory, yellow and red. 'dotted' is
  the six round dots of a Super Aramith Pro-Cup set, as the balls were
  before; 'plain' has no marks. A design is never changed: 'withMarks',
  'withCount', 'withColor', 'withLength', 'withWidth', 'withCorners'
  and 'withBody' each return another. 'saved' and 'fromSaved' write it
  as plain values and read it back, a design that cannot be read back
  being the default.

  The marks lie where 'placesOf' says, each its middle and the way its
  long side runs: six on the ball's own axes, as the faces of a cube;
  any other count spread evenly round the ball, a spiral from pole to
  pole. The ball's shader ('gui/ball.frag') reckons the same places by
  the same sums.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('__design_values__',)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, marks: str = 'rectangles', count: int = 6,
               color: str = '#0e0e0e', length: float = 26.0,
               width: float = 5.0, corners: float = 1.0,
               bodies: dict = None) -> None:
    """The '__init__' method keeps the design: the kind of 'marks',
    their 'count', 'color', 'length' and 'width' in mm, how round their
    'corners' are, and the balls' own colours 'bodies', those of
    'BODIES' for the balls it does not name. A kind not in 'MARKS', a
    count not from nought to 'MOST', a colour not '#rrggbb', a length
    or width not above nought, a length past 'LONGEST', a width past
    the length, corners not from nought to one and a ball not of the
    game raise."""
    if marks not in MARKS:
      raise ValueError('the marks are one of %r, not %r' % (MARKS, marks))
    if count != int(count) or not 0 <= count <= MOST:
      raise ValueError('a ball carries from nought to %d marks, not %r'
                       % (MOST, count))
    length, width, corners = float(length), float(width), float(corners)
    if not 0.0 < width <= length <= LONGEST:
      raise ValueError('a mark is above nought and at most %r mm long, '
                       'and no wider than long, not %r by %r'
                       % (LONGEST, length, width))
    if not 0.0 <= corners <= 1.0:
      raise ValueError("a mark's corners are from nought, sharp, to "
                       "one, round, not %r" % (corners,))
    colours = dict(BODIES)
    for name, colour in (bodies or {}).items():
      if name not in BODIES:
        raise ValueError('the balls are %r, not %r'
                         % (tuple(BODIES), name))
      colours[name] = _colour(colour)
    self.__design_values__ = (
      marks, int(count), _colour(color), length, width, corners,
      tuple(colours[name] for name in BODIES))

  @classmethod
  def dotted(cls, ) -> BallDesign:
    """The 'dotted' method returns the balls as a Super Aramith Pro-Cup
    set has them: six round black dots, 7.5 mm across."""
    return cls('circles', 6, '#0e0e0e', 7.5, 7.5, 1.0)

  @classmethod
  def plain(cls, ) -> BallDesign:
    """The 'plain' method returns the balls without marks."""
    return cls('none')

  @classmethod
  def fromSaved(cls, saved: object) -> BallDesign:
    """The 'fromSaved' method returns the design 'saved' was written
    from ('saved'); the default for anything that is no design."""
    try:
      marks, count, color, length, width, corners, bodies = saved
      return cls(str(marks), int(count), str(color), float(length),
                 float(width), float(corners),
                 dict(zip(BODIES, (str(body) for body in bodies))))
    except (TypeError, ValueError):
      return cls()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PYTHON API   # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __eq__(self, other: object) -> bool:
    """Designs of the same values are the same."""
    if not isinstance(other, BallDesign):
      return NotImplemented
    return self.__design_values__ == other.__design_values__

  def __hash__(self, ) -> int:
    return hash(self.__design_values__)

  def __repr__(self, ) -> str:
    return 'BallDesign(%r, %r, %r, %r, %r, %r, %r)' % (
      *self.__design_values__[:6], self.bodies())

  def __reduce__(self, ) -> tuple:
    """A design goes to another process as its values."""
    return BallDesign, (*self.__design_values__[:6], self.bodies())

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def marks(self, ) -> str:
    """The 'marks' method returns the kind of marks, one of 'MARKS'."""
    return self.__design_values__[0]

  def count(self, ) -> int:
    """The 'count' method returns how many marks a ball is given,
    whether or not its kind shows any ('shown')."""
    return self.__design_values__[1]

  def color(self, ) -> str:
    """The 'color' method returns the marks' colour, '#rrggbb'."""
    return self.__design_values__[2]

  def length(self, ) -> float:
    """The 'length' method returns how long a mark is, in mm along the
    ball's surface: a rectangle's long side, a circle's width across."""
    return self.__design_values__[3]

  def width(self, ) -> float:
    """The 'width' method returns how wide a rectangle is, in mm."""
    return self.__design_values__[4]

  def corners(self, ) -> float:
    """The 'corners' method returns how round a rectangle's corners
    are: nought sharp, one its ends half circles."""
    return self.__design_values__[5]

  def bodies(self, ) -> dict:
    """The 'bodies' method returns the balls' own colours, by name."""
    return dict(zip(BODIES, self.__design_values__[6]))

  def bodyOf(self, name: str) -> str:
    """The 'bodyOf' method returns the colour of the ball 'name'
    itself, '#rrggbb'; a ball not of the game raises."""
    return self.bodies()[name]

  def tintOf(self, name: str) -> str:
    """The 'tintOf' method returns the colour the ball 'name' is drawn
    with where it is flat, a disc, a trail, a button: its own colour,
    but, while red is the red it was made, the brighter red such
    drawings always had."""
    body = self.bodyOf(name)
    return _TINTS.get(name, body) if body == BODIES[name] else body

  def shown(self, ) -> int:
    """The 'shown' method returns how many marks a ball shows: its
    count, none where the kind is 'none'."""
    return 0 if self.marks() == 'none' else self.count()

  def halves(self, ) -> tuple[float, float, float]:
    """The 'halves' method returns a mark as the ball's shader draws
    it, in mm along the surface: half its length, half its width and
    the radius of its corners. A circle is as wide as long and all
    corner."""
    half = 0.5 * self.length()
    if self.marks() == 'circles':
      return half, half, half
    wide = 0.5 * self.width()
    return half, wide, self.corners() * wide

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def withMarks(self, marks: str) -> BallDesign:
    """The 'withMarks' method returns the design with marks of the kind
    'marks'."""
    return self._with(0, marks)

  def withCount(self, count: int) -> BallDesign:
    """The 'withCount' method returns the design with 'count' marks a
    ball."""
    return self._with(1, count)

  def withColor(self, color: str) -> BallDesign:
    """The 'withColor' method returns the design with marks of the
    colour 'color'."""
    return self._with(2, color)

  def withLength(self, length: float) -> BallDesign:
    """The 'withLength' method returns the design with marks 'length'
    mm long, and no wider than that."""
    return self._with(4, min(self.width(), length))._with(3, length)

  def withWidth(self, width: float) -> BallDesign:
    """The 'withWidth' method returns the design with rectangles
    'width' mm wide, and no shorter than that."""
    return self._with(3, max(self.length(), width))._with(4, width)

  def withCorners(self, corners: float) -> BallDesign:
    """The 'withCorners' method returns the design with rectangles'
    corners as round as 'corners'."""
    return self._with(5, corners)

  def withBody(self, name: str, color: str) -> BallDesign:
    """The 'withBody' method returns the design with the ball 'name'
    itself of the colour 'color'."""
    bodies = self.bodies()
    bodies[name] = color
    return self._with(6, bodies)

  def saved(self, ) -> list:
    """The 'saved' method returns the design as plain values, to be
    kept and read back by 'fromSaved'."""
    values = self.__design_values__
    return [*values[:6], list(values[6])]

  def placesOf(self, ) -> tuple:
    """The 'placesOf' method returns where the marks shown lie on a
    ball, in its own axes: for each its middle, the way out to it from
    the ball's middle, and the way its long side runs along the
    surface, both of length one and square to each other. Six lie on
    the axes, as the faces of a cube, their long sides along the axes
    too, each axis the way of two bars on faces not opposite: however
    the ball turns, a bar shows it. Any other count is spread evenly,
    each 'GOLDEN' further round and a step nearer the other pole, each
    long side turned 'TWIST' from the one before."""
    count, places = self.shown(), []
    for index in range(count):
      out = _middleOf(index, count)
      if count == 6:
        axis = (index // 2 + 1 + index % 2) % 3
        places.append((out, tuple(1.0 if k == axis else 0.0
                                  for k in range(3))))
        continue
      other = (0.0, 1.0, 0.0) if abs(out[1]) < 0.9 else (1.0, 0.0, 0.0)
      first = _unit(_cross(other, out))
      second = _cross(out, first)
      turn = TWIST * index
      along = tuple(first[k] * math.cos(turn) + second[k] * math.sin(turn)
                    for k in range(3))
      places.append((out, along))
    return tuple(places)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _with(self, index: int, value: object) -> BallDesign:
    """Returns the design with the value at 'index' replaced."""
    values = [*self.__design_values__[:6], self.bodies()]
    values[index] = value
    return BallDesign(*values)


def _colour(colour: str) -> str:
  """Returns 'colour' as '#rrggbb' in small letters; raises for what is
  no such colour."""
  text = str(colour).lower()
  if _COLOUR.fullmatch(text) is None:
    raise ValueError("a colour is '#rrggbb', not %r" % (colour,))
  return text


def _middleOf(index: int, count: int) -> tuple[float, float, float]:
  """Returns the way out to the middle of mark 'index' of 'count', of
  length one, as 'ball.frag' has it."""
  if count == 6:
    sign = 1.0 if index % 2 == 0 else -1.0
    return tuple(sign if axis == index // 2 else 0.0 for axis in range(3))
  height = 1.0 - (2.0 * index + 1.0) / count
  across = math.sqrt(max(1.0 - height * height, 0.0))
  turn = GOLDEN * index
  return across * math.cos(turn), height, across * math.sin(turn)


def _cross(first: tuple, second: tuple) -> tuple[float, float, float]:
  """Returns the cross product of 'first' and 'second'."""
  return (first[1] * second[2] - first[2] * second[1],
          first[2] * second[0] - first[0] * second[2],
          first[0] * second[1] - first[1] * second[0])


def _unit(way: tuple) -> tuple[float, float, float]:
  """Returns 'way' at length one."""
  size = math.sqrt(sum(value * value for value in way))
  return way[0] / size, way[1] / size, way[2] / size
