"""
StillLife is the things a billiards game is played with, table, balls
and pins, seen at a corner of the table: lit once, coloured as often as
asked.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy

from .. import CaromTable, KeglePin, KegleTable
from .._table_shapes import DIAMOND, GAP, UNDERCUT
from ._still_lens import StillLens
from ._still_light import eased, lampsSeen, lightOn, linearOf, mirrored
from ._still_light import pinOutline, shadeOn, writtenOf
from ._viewpoint import Viewpoint

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from typing import Iterator

  from .. import BallDesign, Livery

#  How each game's things lie, in mm from the corner of the cushions'
#  noses, x along the cushion at the back, y towards the viewer: each
#  ball's middle and how it is turned, a quaternion scalar first, so its
#  marks show; the middle of the pins' cross and how far it is turned,
#  degrees; the view: from where, at what, and how many mm across the
#  picture takes in there, one of its own 'SHAPE'; and the lens over a
#  pin's waist: how far right of and over the picture's middle its own
#  is, how wide it is to its rim, mm where the picture looks, and how
#  many mm of the pin it shows from its middle to its rim.
_LAID = {
  'carom': {
    'white': (96.0, 146.0, (0.34, -0.85, 0.41, 0.01)),
    'yellow': (178.0, 80.0, (0.80, -0.45, 0.40, -0.01)),
    'red': (258.0, 144.0, (0.03, -0.38, 0.21, -0.90)),
    'pins': None,
    'view': ((330.0, 1300.0, 560.0), (162.0, 60.0, 8.0), 366.0),
    'lens': None,
  },
  'kegler': {
    'white': (80.0, 158.0, (0.34, -0.85, 0.41, 0.01)),
    'yellow': (144.0, 96.0, (0.80, -0.45, 0.40, -0.01)),
    'red': (210.0, 160.0, (0.03, -0.38, 0.21, -0.90)),
    'pins': (332.0, 114.0, 31.0),
    'view': ((314.0, 1300.0, 500.0), (220.0, 70.0, 36.0), 436.0),
    'lens': (-3.0, 48.0, 31.0, 8.2),
  },
}
#  The picture's shape the views are chosen for, across by down: a wider
#  one takes in more to the sides, a taller one more above and below.
SHAPE = (760, 330)
#  How strongly the cloth's light comes up into what stands on it.
_BOUNCE = 0.55
#  The rails' wood in each game, light and dark, as the scene has it; the
#  diamonds inlaid in it, the leather in a pocket and the dark beyond.
_WOODS = {'carom': ('#2a1d14', '#060404'), 'kegler': ('#b8844f', '#6b4526')}
_INLAY, _LEATHER, _DARK = '#fff4dc', '#0c0b0a', '#0c0c0e'
_HOLE = '#040404'
#  The lens' rim and the lines from it to the pin, and the dark along
#  them; how wide the rim and the lines are, pixels in a picture as large
#  as 'SHAPE'.
_RIM, _RIM_DARK = '#ece6d8', '#141416'
_RIM_WIDE, _LINE_WIDE = 2.6, 1.3
#  mm: how far along the cushions the picture goes on, past its edges.
_FAR = 620.0
#  mm: how high the rings round a pin's waist are, and half as high as
#  one is, as the scene draws them.
_RINGS = (64.0, 66.5, 69.0)
_RING_HALF = 0.4
#  How strongly glowing rings shine by themselves, and the glow round them:
#  how strong it is in the middle and how many mm out it is gone, near on
#  the wood and far in the air.
_RING_SHINE = 1.2
_GLOWS = ((0.22, 11.0), (0.035, 26.0))
_BALLS = ('white', 'yellow', 'red')
#  How much light falls on what stands upright and faces the viewer, a
#  pin: that is a pin in full light.
_SIDE = 0.86
#  How many pixels apart the shade on the table is worked out: it is
#  soft, and what lies between follows.
_STEP = 4


class StillLife:
  """
  StillLife is what a 'game' is played with, in one picture (the user: "one
  image always visible showing the cloth, cushions, the three balls and for
  kegler also the pins"): a corner of its table, the cloth, two cushions
  and the rails' wood, keglebillard's with its pocket; the three balls with
  the marks of 'design', as large as they are, where 'BallDesign.placesOf'
  has them; and keglebillard's five pins in their cross, a lens over the
  waist of one, whose rings are else a hair wide and their colour not to be
  judged. It is seen in true perspective, 'wide' by 'tall' pixels, by the
  light of the lamps over the table, soft, the cloth's own light coming up
  under the balls.

  The light is worked out once, a piece of the picture at a time
  ('pieces', or all of them, 'lit'), as the share of it each colour of a
  livery sends to each pixel. 'coloured' puts a livery's colours to
  those shares: a few milliseconds, so the picture follows a colour as
  it is dragged. Cloth in full light is the colour chosen, to the digit,
  and so is the brightest of a ball or a pin.

  'maskOf' tells how much of each pixel shows a thing, 'thingAt' which
  thing a pixel shows, and 'outlineOf' where a line round a thing runs.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('__life_game__', '__life_size__', '__life_view__',
               '__life_lens__', '__life_shares__', '__life_fixed__',
               '__life_masks__', '__life_shapes__', '__life_windows__',
               '__life_design__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, game: str, design: BallDesign, wide: int,
               tall: int, view: tuple = None) -> None:
    """The '__init__' method sets the things of 'game' up, the balls
    with the marks of 'design', for a picture 'wide' by 'tall' pixels,
    not lit yet ('pieces', 'lit'): all of them in it, whatever its
    shape. Told a 'view', from where, at what and how many mm across,
    it is seen so instead, and without the lens: what a lens shows."""
    self.__life_game__ = game
    self.__life_design__ = design
    self.__life_size__ = int(wide), int(tall)
    self.__life_lens__ = _LAID[game]['lens'] if view is None else None
    if view is None:
      place, target, across = _LAID[game]['view']
      wider = (wide / tall) / (SHAPE[0] / SHAPE[1])
      view = place, target, across * max(wider, 1.0)
    self.__life_view__ = Viewpoint(*view, wide, tall)
    self.__life_shares__ = {}
    self.__life_fixed__ = numpy.empty((3, tall, wide), numpy.float32)
    self.__life_fixed__[:] = linearOf(_DARK)[:, None, None]
    self.__life_masks__ = {}
    self.__life_shapes__ = {}
    self.__life_windows__ = {}

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def game(self, ) -> str:
    """The 'game' method returns the game whose things these are."""
    return self.__life_game__

  def size(self, ) -> tuple[int, int]:
    """The 'size' method returns how many pixels the picture is across
    and down."""
    return self.__life_size__

  def pieces(self, ) -> Iterator[str]:
    """The 'pieces' method lights the picture a piece at a time, the
    farthest from the viewer first, and tells the thing each is of: what
    asks for them may see to other things in between. After the last the
    picture can be 'coloured'."""
    for lay in (self._layRails, self._layBed, self._layCushions):
      lay()
      yield 'table'
    for _, name, place in self._standing():
      if name == 'pins':
        self._layPin(place)
      else:
        self._layBall(name)
      yield name
    if self.__life_lens__ is not None:
      self._layLens(*self.__life_lens__)
      yield 'pins'
    self.__life_windows__ = {role: _cropped(share) for role, share
                             in self.__life_shares__.items()}
    self.__life_shares__ = {}

  def lit(self, ) -> StillLife:
    """The 'lit' method lights all of the picture at once, and returns
    it."""
    for _ in self.pieces():
      continue
    return self

  def coloured(self, livery: Livery) -> numpy.ndarray:
    """The 'coloured' method returns the picture in the colours of
    'livery', a number a pixel, down by across, as a screen's 32 bit
    picture has them; a livery of the other game, or a picture not lit
    yet, raises."""
    if not self.__life_windows__:
      raise RuntimeError('the picture is not lit yet')
    if livery.game() != self.__life_game__:
      raise ValueError('a picture of %s cannot be coloured by %r' % (
        self.__life_game__, livery))
    bounce = linearOf(livery.bounce())
    light = self.__life_fixed__.copy()
    for (thing, second, lit), (window, share) in (
        self.__life_windows__.items()):
      if lit == 'glow' and not livery.glows(thing):
        continue
      colour = linearOf(livery.secondaryOf(thing) if second
                        else livery.primaryOf(thing))
      if lit == 'bounce':
        colour = colour * bounce
      for part, strength in zip(light, colour.tolist()):
        part[window] += strength * share
    return writtenOf(light)

  def maskOf(self, thing: str) -> numpy.ndarray:
    """The 'maskOf' method returns how much of each pixel shows 'thing',
    one of the livery's things, nought to one, what stands before it
    taken off; of the table its cloth and cushions."""
    return self.__life_masks__[thing]

  def thingAt(self, x: float, y: float) -> str:
    """The 'thingAt' method returns the thing the pixel 'x' from the
    left and 'y' from the top shows, the table where it shows the
    rails' wood; an empty string where it shows none or is outside the
    picture."""
    wide, tall = self.__life_size__
    if not (0 <= x < wide and 0 <= y < tall):
      return ''
    seen = {thing: float(mask[int(y), int(x)])
            for thing, mask in self.__life_masks__.items()}
    most = max(seen, key=seen.get)
    if seen[most] <= 0.4:
      return ''
    return 'table' if most == 'wood' else most

  def outlineOf(self, thing: str, near: float, far: float) -> numpy.ndarray:
    """The 'outlineOf' method returns how much of each pixel a line round
    'thing' covers, from 'near' to 'far' pixels off its edge: outside
    it, but round the cloth and the cushions inside, along their edge
    and the picture's, behind what stands on the table."""
    shape = self.__life_shapes__[thing]
    if thing != 'table':
      return numpy.maximum(_grown(shape, far) - _grown(shape, near), 0.0)
    tall, wide = shape.shape
    outside = numpy.ones((tall + 2, wide + 2), numpy.float32)
    outside[1:-1, 1:-1] = 1.0 - shape
    line = numpy.maximum(_grown(outside, far) - _grown(outside, near),
                         0.0)[1:-1, 1:-1]
    for other, before in self.__life_shapes__.items():
      if other != 'table':
        line = line * (1.0 - before)
    return line

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _standing(self, ) -> list:
    """Returns what stands on the table, the farthest from the viewer
    first: how far off it is, below nought, its thing, and where."""
    laid, out = _LAID[self.__life_game__], []
    eye = self.__life_view__.place()
    for name in _BALLS:
      out.append((name, laid[name][:2]))
    for place in _pinPlaces(self.__life_game__):
      out.append(('pins', place))
    return sorted((-math.hypot(x - eye[0], y - eye[1]), name, (x, y))
                  for name, (x, y) in out)

  def _put(self, cover: numpy.ndarray, window: tuple, thing: str) -> None:
    """Covers what was laid before with 'cover' in 'window', and counts
    it as 'thing's, if it is a thing's."""
    past = 1.0 - cover
    for part in self.__life_fixed__:
      part[window] *= past
    for share in self.__life_shares__.values():
      share[window] *= past
    for mask in self.__life_masks__.values():
      mask[window] *= past
    if thing:
      self._own(self.__life_masks__, thing)[window] += cover

  def _send(self, window: tuple, light: numpy.ndarray,
            colour: numpy.ndarray | tuple = (1.0, 1.0, 1.0)) -> None:
    """Sends 'light' to the pixels of 'window' whatever the livery, in
    'colour', white if not given."""
    for part, strength in zip(self.__life_fixed__, colour):
      part[window] += strength * light

  def _shaded(self, normal: tuple, points: numpy.ndarray,
              shape: tuple) -> tuple:
    """Returns the shade of the balls and the pins ('shadeOn') at
    'points', one a pixel of a window of 'shape', on a surface facing
    'normal': worked out some pixels apart and spread between them."""
    laid, radius = _LAID[self.__life_game__], CaromTable().radius
    balls = tuple(((*laid[name][:2], radius), radius) for name in _BALLS)
    grid = points.reshape((*shape, 3))
    rows, columns = (numpy.unique(numpy.append(
      numpy.arange(0, size, _STEP), size - 1)) for size in shape)
    sparse = grid[rows][:, columns]
    shades = shadeOn(numpy.array(normal, numpy.float32),
                     sparse.reshape((-1, 3)), balls,
                     _pinPlaces(self.__life_game__))
    return tuple(_spread(shade.reshape(sparse.shape[:2]), rows, columns,
                         shape).ravel() for shade in shades)

  def _own(self, kept: dict, key: object) -> numpy.ndarray:
    """Returns the picture 'kept' under 'key', an empty one kept first
    if there is none."""
    if key not in kept:
      wide, tall = self.__life_size__
      kept[key] = numpy.zeros((tall, wide), numpy.float32)
    return kept[key]

  def _share(self, thing: str, second: bool, lit: str) -> numpy.ndarray:
    """Returns the share of the light that the first or 'second' colour
    of 'thing' sends to each pixel, 'lit' by the 'lamps' or by the
    cloth's 'bounce', or its own 'glow'."""
    return self._own(self.__life_shares__, (thing, second, lit))

  # \_____________
  #  The table   ]
  # /¨¨¨¨¨¨¨¨¨¨¨¨¨

  def _layRails(self, ) -> None:
    """Lays the rails' tops with their diamonds, the farthest of the
    table: each piece of it is a flat one reaching in under the next."""
    table = CaromTable()
    top, deep, out = table.top, table.cushion, table.cushion + table.rail
    self._layRail(((-out, -out, top), (_FAR, -out, top), (_FAR, -40.0, top),
                   (-40.0, -40.0, top), (-out, -40.0, top)), 0)
    self._layRail(((-out, -deep, top), (-deep, -deep, top),
                   (-40.0, -40.0, top), (-40.0, _FAR, top),
                   (-out, _FAR, top)), 1)
    self._layDiamonds(table)

  def _layBed(self, ) -> None:
    """Lays the cloth on the bed, and in keglebillard the pocket in the
    corner: the leather on its back, and the hole."""
    deep, top = CaromTable().cushion, CaromTable().top
    kegle = KegleTable(CaromTable())
    pocketed, slot = self.__life_game__ == 'kegler', kegle.pockets().corner
    if pocketed:
      for x, y in ((slot, -deep), (-deep, slot)):
        self._layPlain(((-deep, -deep, top), (x, y, top), (x, y, -9.0),
                        (-deep, -deep, -9.0)), _LEATHER, '')
    self._layCloth(((-deep, -deep, 0.0), (_FAR, -deep, 0.0),
                    (_FAR, _FAR, 0.0), (-deep, _FAR, 0.0)))
    if pocketed:
      (x, y), *_ = kegle.holes()
      radius = 0.5 * kegle.pocket
      self._layPlain(tuple(
        (x + radius * math.cos(turn), y + radius * math.sin(turn), 0.0)
        for turn in numpy.linspace(0.0, 2.0 * math.pi, 49)[:-1]), _HOLE, '')

  def _layCushions(self, ) -> None:
    """Lays the two cushions, the one at the back first, mitred into the
    corner, or in keglebillard cut off square over the pocket."""
    cut = None
    if self.__life_game__ == 'kegler':
      cut = KegleTable(CaromTable()).pockets().corner
    self._layCushion(0, cut)
    self._layCushion(1, cut)

  def _layPlain(self, corners: tuple, colour: str, thing: str) -> None:
    """Lays a flat shape of a 'colour' no livery changes, a part of
    'thing', or of none."""
    cover, window = _windowed(self.__life_view__.cover(corners))
    self._put(cover, window, thing)
    self._send(window, cover, linearOf(colour))

  def _layRail(self, corners: tuple, side: int) -> None:
    """Lays the top of a rail, its wood's grain along it: the one at the
    back, 'side' nought, or the one at the left."""
    view, table = self.__life_view__, CaromTable()
    cover, window = _windowed(view.cover(corners))
    where = _pixels(window)
    points = view.meeting((0.0, 0.0, 1.0), table.top, where)
    along, across = points[:, side], points[:, 1 - side]
    light, dark = (linearOf(tone) for tone in _WOODS[self.__life_game__])
    fine = view.pixelsAt((200.0, -100.0, table.top))
    grain = _grainOf(along + 500.0, across, table.top, fine)[:, None]
    wood = dark + (light - dark) * grain
    #  The joint between the rail and the corner's block, and a sheen.
    joint = numpy.abs(along + table.cushion + 0.5 * GAP) < 0.5 * GAP
    wood = numpy.where(joint[:, None], 0.15 * wood, wood)
    rays = view.rays()[where]
    rays = rays / numpy.linalg.norm(rays, None, 1)[:, None]
    back = rays * numpy.array((1.0, 1.0, -1.0), numpy.float32)
    sheen = 0.020 * lampsSeen(back, 0.42)
    self._put(cover, window, 'wood')
    for part, tone in zip(self.__life_fixed__, wood.T):
      part[window] += cover * (tone + sheen).reshape(cover.shape)

  def _layDiamonds(self, table: CaromTable) -> None:
    """Lays the first diamond of each rail in its top, its short way
    along the cushion."""
    long, short, _ = DIAMOND
    for side, step in ((0, table.width / 4.0), (1, table.length / 8.0)):
      corners = []
      for along, across in ((-0.5 * short, 0.0), (0.0, -0.5 * long),
                            (0.5 * short, 0.0), (0.0, 0.5 * long)):
        spot = [step + along, across - table.diamondOut]
        corners.append((*(spot if side == 0 else reversed(spot)),
                        table.top))
      self._layPlain(tuple(corners), _INLAY, 'wood')

  def _layCloth(self, corners: tuple) -> None:
    """Lays the cloth on the bed, in the shade of the cushions, of the
    balls and of the pins."""
    view = self.__life_view__
    cover, window = _windowed(view.cover(corners))
    if not cover.size:
      return
    where = _pixels(window)
    points = view.meeting((0.0, 0.0, 1.0), 0.0, where)
    level = (0.0, 0.0, 1.0)
    lit = lightOn(numpy.array((level,), numpy.float32),
                  self._shaded(level, points, cover.shape))
    #  The cushions hide some of the room from the cloth along them.
    nose = CaromTable().nose
    for side in (0, 1):
      off = numpy.maximum(points[:, 1 - side], 0.0)
      lit = lit - 0.55 * 0.5 * (1.0 - off / numpy.hypot(off, nose))
    #  The lamps are over the table: a little less light at the edges.
    middle = 0.5 * numpy.array(self.__life_size__, numpy.float32)
    rows, columns = where
    off = numpy.hypot((columns - middle[0]) / middle[0],
                      (rows - middle[1]) / middle[1])
    lit = numpy.maximum(lit, 0.03) * (1.0 - 0.16 * off * off)
    lit = numpy.minimum(lit / (0.97 * lit.max()), 1.0)
    self._put(cover, window, 'table')
    self._share('table', False, 'lamps')[window] += (
      cover * lit.reshape(cover.shape))
    self._own(self.__life_shapes__, 'table')[window] += cover

  def _layCushion(self, side: int, cut: float | None) -> None:
    """Lays a cushion, the one at the back, 'side' nought, or the one at
    the left: its face, from the cloth up to the nose, then its top,
    from the nose up to the rail; mitred into the corner, or 'cut' off
    square so far from it, over a pocket."""
    table = CaromTable()
    nose, top, deep = table.nose, table.top, table.cushion
    lean = (top - nose) / deep
    under = UNDERCUT / nose
    #  Across the cushion, from its nose out: the plane's normal, how far
    #  out along it, and the edges, out and up.
    face = ((1.0, -under), -UNDERCUT,
            ((UNDERCUT, 0.0), (0.0, nose), (-0.04 * UNDERCUT, 1.04 * nose)))
    crown = ((lean, 1.0), nose, ((0.0, nose), (deep, top)))
    for part, (slope, level, edges) in (('face', face), ('top', crown)):
      corners = []
      for (out, up), end in zip((*edges, *reversed(edges)),
                                (*[0] * len(edges), *[1] * len(edges))):
        start = -out if cut is None else cut
        if side == 0 and cut is None:
          start = start - 4.0
        along = _FAR if end else start
        corners.append((along, -out, up) if side == 0
                       else (-out, along, up))
      self._layFelt(side, tuple(corners), slope, level, part)

  def _layFelt(self, side: int, corners: tuple, slope: tuple, level: float,
               part: str) -> None:
    """Lays one flat 'part' of a cushion, its face or its top, clothed:
    its plane 'level' out along 'slope', towards the cloth and up."""
    view, nose = self.__life_view__, CaromTable().nose
    cover, window = _windowed(view.cover(corners))
    if not cover.size:
      return
    towards, up = slope
    normal = (0.0, towards, up) if side == 0 else (towards, 0.0, up)
    points = view.meeting(normal, level, _pixels(window))
    #  The nose is rounded: near it the two parts face the same way.
    bend = numpy.clip(numpy.abs(points[:, 2] - nose) / 5.0
                      if part == 'face'
                      else -points[:, 1 - side] / 7.0, 0.0, 1.0)[:, None]
    round_ = numpy.zeros((1, 3), numpy.float32)
    round_[0, 1 - side], round_[0, 2] = 0.72, 0.70
    flat = numpy.array(normal, numpy.float32)[None, :]
    flat = flat / numpy.linalg.norm(flat)
    normals = round_ + (flat - round_) * (bend * bend * (3.0 - 2.0 * bend))
    normals = normals / numpy.linalg.norm(normals, None, 1)[:, None]
    lit = lightOn(normals, self._shaded(tuple(flat[0]), points,
                                        cover.shape))
    if part == 'face':
      low = numpy.clip(points[:, 2] / nose, 0.0, 1.0)
      lit = lit * (0.55 + 0.45 * low)
    self._put(cover, window, 'table')
    self._share('table', True, 'lamps')[window] += (
      cover * lit.reshape(cover.shape))
    shape = self._own(self.__life_shapes__, 'table')
    shape[window] = numpy.maximum(shape[window], cover)

  # \_______________________
  #  What stands on it      ]
  # /¨¨¨¨¨¨¨¨¨¨¨¨¨¨¨¨¨¨¨¨¨¨¨

  def _layBall(self, name: str) -> None:
    """Lays the ball 'name', polished, with the marks of the design
    unless it is keglebillard's plain white."""
    view, radius = self.__life_view__, CaromTable().radius
    x, y, turn = _LAID[self.__life_game__][name]
    middle = numpy.array((x, y, radius), numpy.float32)
    window = self._about(middle, radius)
    rays = view.rays()[window]
    if not rays.size:
      return
    size = numpy.linalg.norm(rays, None, 2)
    rays = rays / size[:, :, None]
    way = middle - view.place()
    nearest = rays @ way
    past = numpy.sqrt(numpy.maximum(
      float(way @ way) - nearest * nearest, 0.0))
    fine = view.pixelsAt(tuple(middle))
    cover = numpy.clip(0.5 + (radius - past) * fine, 0.0, 1.0)
    into = numpy.sqrt(numpy.maximum(radius * radius - past * past, 0.0))
    normals = ((nearest - into)[:, :, None] * rays - way) / radius
    normals = normals / numpy.linalg.norm(normals, None, 2)[:, :, None]
    flat = normals.reshape((-1, 3))
    lit = lightOn(flat).reshape(cover.shape)
    up = normals[:, :, 2]
    #  The cloth right under the ball lies in its own shade.
    open_ = numpy.clip((1.0 + up) / 0.55, 0.0, 1.0)
    lit = lit / max(float(lit.max()), 1.0) * (0.55 + 0.45 * open_)
    glow = _BOUNCE * (0.5 - 0.5 * up) * open_
    marked = numpy.zeros(cover.shape, numpy.float32)
    if self.__life_game__ == 'carom' or name != 'white':
      marked = _marksOn(_turnedBack(flat, turn), self.__life_design__,
                        radius, fine * radius).reshape(cover.shape)
    facing = -(normals * rays).sum(2)
    clear = 0.04 + 0.96 * numpy.clip(1.0 - facing, 0.0, 1.0) ** 5
    back = mirrored(rays.reshape((-1, 3)), flat)
    lamps = lampsSeen(back, 0.13).reshape(cover.shape)
    dull = 1.0 - 0.8 * marked
    down = numpy.clip(-3.0 * back[:, 2], 0.0, 1.0).reshape(cover.shape)
    self._put(cover, window, name)
    for second, part in ((False, 1.0 - marked), (True, marked)):
      if not numpy.any(part):
        continue
      self._share(name, second, 'lamps')[window] += cover * lit * part
      self._share(name, second, 'bounce')[window] += cover * glow * part
    self._share('table', False, 'lamps')[window] += (
      cover * dull * clear * down * open_ * 0.8)
    self._send(window, cover * dull * clear * (
      9.0 * lamps + 0.05 * (1.0 - down)))
    self._own(self.__life_shapes__, name)[window] = cover

  def _layPin(self, place: tuple[float, float]) -> None:
    """Lays a pin standing at 'place', smooth wood, the rings round its
    waist."""
    view, pin = self.__life_view__, KeglePin()
    x, y = place
    middle = numpy.array((x, y, 0.5 * pin.height()), numpy.float32)
    window = self._about(middle, 0.5 * pin.height() + 4.0, 14.0)
    rays = view.rays()[window]
    if not rays.size:
      return
    sideways = rays / numpy.hypot(rays[:, :, 0], rays[:, :, 1])[:, :, None]
    sinking = sideways[:, :, 2]
    dx, dy = x - view.place()[0], y - view.place()[1]
    along = dx * sideways[:, :, 0] + dy * sideways[:, :, 1]
    aside = numpy.abs(dx * sideways[:, :, 1] - dy * sideways[:, :, 0])
    height = view.place()[2] + along * sinking
    heights, radii = pinOutline()

    def outline(level_: numpy.ndarray) -> numpy.ndarray:
      """The pin's radius at each height."""
      return numpy.interp(level_, heights, radii).astype(numpy.float32)

    inside = numpy.full(aside.shape, -1e6, numpy.float32)
    for step in (-9.0, -6.0, -3.0, 0.0, 3.0, 6.0):
      off = numpy.sqrt(aside * aside + step * step)
      inside = numpy.maximum(inside,
                             outline(height + step * sinking) - off)
    down, across = numpy.gradient(inside)
    slope = numpy.maximum(numpy.hypot(down, across), 1e-3)
    cover = numpy.clip(0.5 + inside / slope, 0.0, 1.0)
    #  Where the ray meets the wood: its height and how far before the
    #  axis, one worked out from the other till both stand.
    met = height
    for _ in range(6):
      before = numpy.sqrt(numpy.maximum(outline(met) ** 2 - aside ** 2,
                                        0.0))
      met = numpy.clip(height - before * sinking, 0.0, pin.height())
    wide = numpy.maximum(outline(met), 0.5)
    outX = (along - before) * sideways[:, :, 0] - dx
    outY = (along - before) * sideways[:, :, 1] - dy
    size = numpy.maximum(numpy.hypot(outX, outY), 0.05)
    lean = -(outline(met + 1.5) - outline(met - 1.5)) / 3.0
    lean = numpy.clip(lean, -3.0, 6.0)
    normals = numpy.stack((outX / size, outY / size, lean), 2)
    normals = normals / numpy.linalg.norm(normals, None, 2)[:, :, None]
    flat = normals.reshape((-1, 3))
    lit = lightOn(flat).reshape(cover.shape)
    open_ = numpy.clip(met / 14.0, 0.0, 1.0)
    lit = numpy.minimum(lit / _SIDE, 1.0) * (0.6 + 0.4 * open_)
    glow = _BOUNCE * (0.5 - 0.5 * normals[:, :, 2]) * (
      0.35 + 0.65 * open_) * numpy.exp(-met / 90.0)
    fine = view.pixelsAt((x, y, _RINGS[1]))
    ringed = numpy.zeros(cover.shape, numpy.float32)
    for ring in _RINGS:
      ringed += numpy.clip(0.5 + (_RING_HALF - numpy.abs(met - ring))
                           * fine, 0.0, min(1.0, 2.0 * _RING_HALF * fine))
    ringed = numpy.minimum(ringed, 1.0)
    back = mirrored((rays / numpy.linalg.norm(rays, None, 2)[:, :, None])
                     .reshape((-1, 3)), flat)
    sheen = 0.10 * lampsSeen(back, 0.30).reshape(cover.shape)
    self._put(cover, window, 'pins')
    for second, part in ((False, 1.0 - ringed), (True, ringed)):
      self._share('pins', second, 'lamps')[window] += cover * lit * part
      self._share('pins', second, 'bounce')[window] += cover * glow * part
    self._send(window, cover * sheen * (1.0 - 0.7 * ringed))
    self._share('pins', True, 'glow')[window] += _RING_SHINE * cover * ringed
    self._glow((x, y, _RINGS[1]))
    shape = self._own(self.__life_shapes__, 'pins')
    shape[window] = numpy.maximum(shape[window], cover)

  def _glow(self, waist: tuple) -> None:
    """Lays the glow round the rings at 'waist', shown where they glow:
    light added to what is behind, the stronger the nearer the rings the
    look goes by."""
    view, farthest = self.__life_view__, max(far for _, far in _GLOWS)
    window = self._about(numpy.array(waist, numpy.float32), farthest)
    rays = view.rays()[window]
    if not rays.size:
      return
    way = numpy.array(waist, numpy.float32) - numpy.array(
      view.place(), numpy.float32)
    rays = rays / numpy.linalg.norm(rays, None, 2)[:, :, None]
    past = numpy.linalg.norm(numpy.cross(way, rays), None, 2)
    share = self._share('pins', True, 'glow')
    for strong, far in _GLOWS:
      share[window] += strong * numpy.maximum(
        1.0 - (past / far) ** 2, 0.0) ** 1.5

  def _layLens(self, right: float, over: float, reach: float,
               shown: float) -> None:
    """Lays the lens over the picture, a part of the pins: the waist of
    the pin farthest left with its rings, seen from the same place
    through a narrower view, 'shown' mm of it from the lens' middle to
    its rim. The lens is 'right' of the picture's middle and 'over' it
    and 'reach' to its rim, mm where the picture looks."""
    view, (wide, tall) = self.__life_view__, self.__life_size__
    waist = min(((x, y, _RINGS[1])
                 for x, y in _pinPlaces(self.__life_game__)),
                key=lambda spot: view.seen(spot)[0])
    _, target, across = _LAID[self.__life_game__]['view']
    fine = view.pixelsAt(target)
    scale = fine * across / SHAPE[0]
    lens = StillLens(
      (wide, tall), (0.5 * wide + fine * right, 0.5 * tall - fine * over),
      fine * reach, view.seen(waist), view.pixelsAt(waist) * shown,
      scale * _RIM_WIDE, scale * _LINE_WIDE)
    window, glassed, glass = lens.window(), lens.glassWindow(), lens.glass()
    for cover, tone in ((0.7 * lens.leads(scale), _RIM_DARK),
                        (lens.leads(), _RIM)):
      self._put(cover, window, '')
      self._send(window, cover, linearOf(tone))
    size = glass.shape[0]
    near = StillLife(self.__life_game__, self.__life_design__, size, size,
                     (tuple(view.place()), waist,
                      shown * size / (fine * reach))).lit()
    self._put(glass, glassed, 'pins')
    for part, seen in zip(self.__life_fixed__, near.__life_fixed__):
      part[glassed] += glass * seen
    for role, (place, share) in near.__life_windows__.items():
      whole = numpy.zeros((size, size), numpy.float32)
      whole[place] = share
      self._share(*role)[glassed] += glass * whole
    for cover, tone in ((0.7 * lens.rim(scale), _RIM_DARK),
                        (lens.rim(), _RIM)):
      self._put(cover, window, 'pins')
      self._send(window, cover, linearOf(tone))
    shape = self._own(self.__life_shapes__, 'pins')
    shape[window] = numpy.maximum(shape[window], lens.rim(scale))
    shape[glassed] = numpy.maximum(shape[glassed], glass)

  def _about(self, middle: numpy.ndarray, high: float,
             wide: float = None) -> tuple[slice, slice]:
    """Returns the rows and the columns of the picture that something
    round 'middle' may show in: 'high' mm up and down, and as far to the
    sides unless 'wide' says less."""
    view = self.__life_view__
    x, y = view.seen(tuple(middle))
    fine = 1.12 * view.pixelsAt(tuple(middle))
    tall, broad = fine * high + 2.0, fine * (wide or high) + 2.0
    across, down = self.__life_size__
    return tuple(slice(*(min(max(edge, 0), size) for edge in (
      int(at - reach), int(at + reach) + 1)))
      for at, reach, size in ((y, tall, down), (x, broad, across)))


def _pinPlaces(game: str) -> tuple[tuple[float, float], ...]:
  """Returns where the pins of 'game' stand in the picture, in their
  cross; none in three-cushion."""
  laid = _LAID[game]['pins']
  if laid is None:
    return ()
  x, y, turn = laid
  apart, turn = KegleTable(CaromTable()).pinApart, math.radians(turn)
  return ((x, y), *((x + apart * math.cos(turn + 0.5 * math.pi * k),
                     y + apart * math.sin(turn + 0.5 * math.pi * k))
                    for k in range(4)))


def _windowed(cover: numpy.ndarray) -> tuple[numpy.ndarray, tuple]:
  """Returns the part of 'cover' that is not nought, and its rows and
  columns."""
  rows = numpy.flatnonzero(cover.any(1))
  columns = numpy.flatnonzero(cover.any(0))
  if not rows.size:
    return cover[:0, :0], (slice(0, 0), slice(0, 0))
  window = (slice(int(rows[0]), int(rows[-1]) + 1),
            slice(int(columns[0]), int(columns[-1]) + 1))
  return cover[window], window


def _cropped(share: numpy.ndarray) -> tuple[tuple, numpy.ndarray]:
  """Returns the rows and columns 'share' is not nought in, and that
  part of it."""
  part, window = _windowed(share)
  return window, part.copy()


def _pixels(window: tuple[slice, slice]) -> tuple:
  """Returns the rows and the columns of the pixels of 'window', one
  after another."""
  down, across = window
  rows, columns = numpy.mgrid[down, across]
  return rows.ravel(), columns.ravel()


def _spread(sparse: numpy.ndarray, rows: numpy.ndarray,
            columns: numpy.ndarray, shape: tuple) -> numpy.ndarray:
  """Returns a picture of 'shape' of which 'sparse' tells the pixels in
  'rows' and 'columns', the first and the last among them, those between
  in a straight line from one to the next."""
  for axis, (told, size) in enumerate(((rows, shape[0]),
                                       (columns, shape[1]))):
    every = numpy.arange(size)
    after = numpy.clip(numpy.searchsorted(told, every), 1,
                       max(told.size - 1, 1))
    after = numpy.minimum(after, told.size - 1)
    before = numpy.maximum(after - 1, 0)
    gap = numpy.maximum(told[after] - told[before], 1)
    share = ((every - told[before]) / gap).astype(numpy.float32)
    share = share[:, None] if axis == 0 else share[None, :]
    first, second = (sparse.take(which, axis) for which in (before, after))
    sparse = first + (second - first) * share
  return sparse


def _grown(shape: numpy.ndarray, reach: float) -> numpy.ndarray:
  """Returns 'shape', how much of each pixel something covers, grown
  'reach' pixels all round."""
  if reach <= 0.0:
    return shape
  tall, wide = shape.shape
  out = shape.copy()
  for part in ((reach,) if reach < 2.0 else (0.5 * reach, reach)):
    for turn in numpy.linspace(0.0, 2.0 * math.pi, 25)[:-1]:
      down = int(round(part * math.sin(turn)))
      over = int(round(part * math.cos(turn)))
      to = (slice(max(down, 0), tall + min(down, 0)),
            slice(max(over, 0), wide + min(over, 0)))
      source = (slice(max(-down, 0), tall + min(-down, 0)),
                slice(max(-over, 0), wide + min(-over, 0)))
      out[to] = numpy.maximum(out[to], shape[source])
  return out


def _turnedBack(ways: numpy.ndarray, turn: tuple) -> numpy.ndarray:
  """Returns 'ways' as a ball turned by 'turn', a quaternion scalar
  first, has them in its own axes, as the scene has a ball's: y the way
  up, z towards the viewer."""
  w, x, y, z = turn
  size = math.sqrt(w * w + x * x + y * y + z * z)
  w, x, y, z = w / size, -x / size, -y / size, -z / size
  own = numpy.stack((ways[:, 0], ways[:, 2], ways[:, 1]), 1)
  axis = numpy.array((x, y, z), numpy.float32)
  twice = 2.0 * numpy.cross(axis, own)
  return (own + w * twice + numpy.cross(axis, twice)).astype(numpy.float32)


def _marksOn(ways: numpy.ndarray, design: BallDesign, radius: float,
             fine: float) -> numpy.ndarray:
  """Returns how much of each point 'ways' out from a ball's middle, in
  its own axes, a mark of 'design' covers, its edges as soft as one of
  the 'fine' pixels a radius takes: by the sums of 'ball.frag'."""
  half, wide, corner = (part / radius for part in design.halves())
  outside = numpy.full(ways.shape[0], 10.0, numpy.float32)
  for middle, along in design.placesOf():
    middle = numpy.array(middle, numpy.float32)
    along = numpy.array(along, numpy.float32)
    facing = ways @ middle
    seen = numpy.flatnonzero(facing > 0.0)
    ahead = facing[seen]
    points = ways[seen]
    first = numpy.abs(numpy.arctan2(points @ along, ahead))
    second = numpy.abs(numpy.arctan2(points @ numpy.cross(middle, along),
                                     ahead))
    first, second = first - (half - corner), second - (wide - corner)
    away = numpy.hypot(numpy.maximum(first, 0.0), numpy.maximum(second, 0.0))
    away = away + numpy.minimum(numpy.maximum(first, second), 0.0) - corner
    outside[seen] = numpy.minimum(outside[seen], away)
  return numpy.clip(0.5 - outside * fine, 0.0, 1.0)


def _grainOf(along: numpy.ndarray, across: numpy.ndarray, high: float,
             fine: float) -> numpy.ndarray:
  """Returns how light wood is at points 'along' a rail and 'across' it,
  'high' mm up, nought its dark tone and one its light: by the sums of
  'wood.frag', the growth rings fading where a mm takes less than 'fine'
  pixels would show."""
  bend = 9.0 * numpy.sin(along * 0.0041) + 15.0 * numpy.sin(
    along * 0.0013 + 1.7)
  rings = numpy.hypot(0.8 * across + 41.0, high + 230.0 + bend) / 6.5
  ring = rings - numpy.floor(rings)
  line = eased((ring - 0.55) / 0.3) * (1.0 - eased((ring - 0.85) / 0.15))
  fade = min(max(1.0 - 2.0 * (0.8 / 6.5) / fine, 0.0), 1.0)
  swell = 0.5 + 0.5 * numpy.sin(along * 0.0023 + 0.011 * across
                                + 0.7 * numpy.sin(along * 0.0009))
  return numpy.clip(0.72 + 0.28 * swell - 0.45 * line * fade, 0.0, 1.0)
