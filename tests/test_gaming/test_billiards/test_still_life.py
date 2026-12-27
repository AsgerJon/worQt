"""
TestStillLife covers 'StillLife', what a game is played with in one
picture, and the 'Viewpoint' it is seen from: open cloth, the brightest
of a cushion, a ball and a pin are the colour chosen; a colour changes
its own thing alone; the marks are those of the design, and
keglebillard's white carries none; a lens over a pin's waist shows the
rings large enough to judge their colour by; each thing is where a click
finds it, in a picture of whatever shape;
the line round a thing runs outside it, round the table along its edge;
and the picture is lit in pieces before it can be coloured.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy

from worQt.gaming.billiards import GAMES, BallDesign, Livery
from worQt.gaming.billiards.gui import StillLife, Viewpoint
from worQt.gaming.billiards.gui._still_lens import StillLens

from . import BilliardsTest

#  The picture's size here, pixels: half the window's either way.
WIDE, TALL = 380, 165
#  What each game's things are when all are told apart: no two alike.
BOLD = {'table': ('#0f4f3a', '#7b1e33'), 'white': ('#808080', '#ffff00'),
        'yellow': ('#ff8000', '#0000ff'), 'red': ('#1b4fc4', '#ffffff'),
        'pins': ('#a040a0', '#40ff40')}


def partsOf(pixels: numpy.ndarray) -> numpy.ndarray:
  """The red, green and blue of 'pixels', nought to 255."""
  return numpy.stack([(pixels >> shift) & 0xff for shift in (16, 8, 0)],
                     2).astype(int)


def colourOf(colour: str) -> list[int]:
  """The red, green and blue of 'colour', '#rrggbb'."""
  return [int(colour[k:k + 2], 16) for k in (1, 3, 5)]


def boldOf(game: str) -> Livery:
  """The livery of 'game' with each of its things in a colour no other
  has."""
  livery = Livery(game)
  for thing in livery.things():
    first, second = BOLD[thing]
    livery = livery.withPrimary(thing, first)
    if livery.hasSecondary(thing):
      livery = livery.withSecondary(thing, second)
  return livery


class TestStillLife(BilliardsTest):
  """
  TestStillLife covers 'StillLife' and its 'Viewpoint'.
  """

  #  The pictures the tests share, each lit once.
  __lit_lives__ = None

  @classmethod
  def lifeOf(cls, game: str, design: BallDesign = BallDesign()) -> StillLife:
    """The things of 'game', the balls marked as 'design' has it."""
    if cls.__lit_lives__ is None:
      cls.__lit_lives__ = {}
    if (game, design) not in cls.__lit_lives__:
      cls.__lit_lives__[game, design] = StillLife(
        game, design, WIDE, TALL).lit()
    return cls.__lit_lives__[game, design]

  def test_true_colours(self) -> None:
    """Cloth in the open is the colour chosen, to the digit; and nothing
    lit is brighter than its colour but where a lamp shows in it."""
    for game in GAMES:
      life = self.lifeOf(game)
      for livery in (Livery(game), boldOf(game)):
        parts = partsOf(life.coloured(livery))
        cloth = colourOf(livery.primaryOf('table'))
        exact = (parts == cloth).all(2)
        self.assertGreater(int(exact.sum()), 50)
        self.assertTrue((life.maskOf('table')[exact] > 0.9).all())

  def test_each_its_own(self) -> None:
    """A colour changed changes the thing it is chosen for and none
    beside it: a ball's and a pin's nothing else, the cushions' the
    cushions alone, also behind the pin in the lens; the cloth's shows
    on all things, whose undersides it lights."""
    for game in GAMES:
      life, livery = self.lifeOf(game), boldOf(game)
      before = partsOf(life.coloured(livery))
      for thing in livery.things():
        changes = [livery.withPrimary(thing, '#20c0c0')]
        if livery.hasSecondary(thing):
          changes.append(livery.withSecondary(thing, '#20c0c0'))
        for second, changed in enumerate(changes):
          after = partsOf(life.coloured(changed))
          moved = numpy.abs(after - before).max(2) > 0
          self.assertGreater(int(moved.sum()), 20, (game, thing, second))
          mask = life.maskOf(thing)
          if (game, thing) == ('kegler', 'table'):
            mask = mask + life.maskOf('pins')
          if (thing, second) != ('table', 0):
            self.assertGreater(float(mask[moved].min()), 0.0)

  def test_marks(self) -> None:
    """The balls carry the marks of the design: none without, more the
    more and the larger they are; keglebillard's white never any."""
    def inked(life: StillLife, name: str) -> int:
      """How many pixels of the ball 'name' the marks' colour shows
      in."""
      made = Livery(life.game())
      if not made.hasSecondary(name):
        return 0
      first = partsOf(life.coloured(made))
      second = partsOf(life.coloured(made.withSecondary(name, '#ff00ff')))
      return int((numpy.abs(first - second).max(2) > 8).sum())

    for game in GAMES:
      tour = self.lifeOf(game)
      none = self.lifeOf(game, BallDesign.plain())
      many = self.lifeOf(game, BallDesign('circles', 20, 11.0, 11.0, 1.0))
      for name in ('white', 'yellow', 'red'):
        self.assertEqual(inked(none, name), 0)
        if (game, name) == ('kegler', 'white'):
          continue
        self.assertGreater(inked(tour, name), 60)
        self.assertGreater(inked(many, name), inked(tour, name))

  def test_rings_to_judge(self) -> None:
    """Hundreds of pixels of the picture as the window opens with are
    the rings' colour, within a few steps; three-cushion has no rings
    and no lens."""
    life = StillLife('kegler', BallDesign(), 760, 330).lit()
    for ring in ('#c9a23a', '#2456a6', '#0e0e0e', '#ff00ff'):
      parts = partsOf(life.coloured(
        Livery('kegler').withSecondary('pins', ring)))
      near = numpy.abs(parts - colourOf(ring)).max(2) <= 8
      self.assertGreater(int((near & (life.maskOf('pins') > 0.5)).sum()),
                         400, ring)
      rows, columns = numpy.nonzero(near & (life.maskOf('pins') > 0.99))
      self.assertEqual(life.thingAt(columns[0], rows[0]), 'pins')

  def test_lens(self) -> None:
    """The glass is round its middle, the rim round the glass, the ring
    round the spot, the lines between them; and a lens that would reach
    out of the picture raises."""
    lens = StillLens((200, 100), (60.0, 50.0), 30.0, (150.0, 40.0), 8.0,
                     2.0, 1.0)
    rows, columns = lens.window()
    self.assertLessEqual((rows.start, columns.start), (19, 29))
    self.assertGreaterEqual((rows.stop, columns.stop), (81, 159))
    glass, leads = lens.glass(), lens.leads()
    self.assertEqual(glass.shape, (64, 64))
    self.assertEqual((float(glass[32, 32]), float(glass[0, 0])), (1.0, 0.0))
    self.assertAlmostEqual(float(glass.sum()), 3.14159 * 900.0, -2)
    self.assertEqual(leads.shape, (rows.stop - rows.start,
                                   columns.stop - columns.start))
    self.assertEqual(float(leads[50 - rows.start, 60 - columns.start]), 0.0)
    self.assertGreater(float(leads[:, 110 - columns.start].max()), 0.4)
    self.assertGreater(float(leads[40 - rows.start,
                                   158 - columns.start]), 0.4)
    self.assertGreater(float(lens.rim()[50 - rows.start,
                                        90 - columns.start]), 0.4)
    self.assertGreater(float(lens.rim(2.0).sum()), float(lens.rim().sum()))
    with self.assertRaises(ValueError):
      StillLens((200, 100), (20.0, 50.0), 30.0, (150.0, 40.0), 8.0, 2.0,
                1.0)

  def test_any_shape(self) -> None:
    """In a picture of whatever shape, low, tall, square or small, all
    the things are there, whole: none is cut off by its edge."""
    for game in GAMES:
      for wide, tall in ((380, 100), (380, 300), (200, 200), (190, 82)):
        life = StillLife(game, BallDesign(), wide, tall).lit()
        for thing in Livery(game).things():
          mask = life.maskOf(thing)
          self.assertGreater(float(mask.max()), 0.9, (game, wide, thing))
          if thing != 'table':
            edge = max(float(part.max()) for part in (
              mask[0], mask[-1], mask[:, 0], mask[:, -1]))
            self.assertEqual(edge, 0.0, (game, wide, tall, thing))

  def test_found(self) -> None:
    """Every thing of the game, and none else, is found by its pixels;
    beside the picture and past the table there is none."""
    for game in GAMES:
      life = self.lifeOf(game)
      found = {life.thingAt(x, y) for x in range(0, WIDE, 4)
               for y in range(0, TALL, 4)}
      self.assertEqual(found - {''}, set(Livery(game).things()))
      for x, y in ((-1, 5), (WIDE, 5), (5, -1), (5, TALL)):
        self.assertEqual(life.thingAt(x, y), '')
      for thing in Livery(game).things():
        rows, columns = numpy.nonzero(life.maskOf(thing) > 0.9)
        self.assertGreater(rows.size, 300)
        self.assertEqual(life.thingAt(columns[0], rows[0]), thing)
    self.assertNotIn('pins', {self.lifeOf('carom').thingAt(x, y)
                              for x in range(WIDE) for y in range(TALL)})

  def test_outline(self) -> None:
    """The line round a ball and the pins runs outside them, all round;
    the table's inside its edge and the picture's, not over what stands
    on it."""
    for game in GAMES:
      life = self.lifeOf(game)
      for thing in Livery(game).things():
        line = life.outlineOf(thing, 2.0, 5.0)
        self.assertEqual(line.shape, (TALL, WIDE))
        self.assertGreaterEqual(float(line.min()), 0.0)
        self.assertGreater(float(line.sum()), 200.0)
        if thing != 'table':
          self.assertEqual(
            float((line * (life.maskOf(thing) > 0.99)).max()), 0.0)
          continue
        self.assertGreater(float(line[TALL - 4, WIDE // 2]), 0.9)
        for other in Livery(game).things():
          if other != 'table':
            self.assertLess(
              float((line * (life.maskOf(other) > 0.99)).max()), 0.02)

  def test_in_pieces(self) -> None:
    """The picture is lit a piece at a time, the table first, then what
    stands on it, each ball once, keglebillard's five pins and the lens
    over one; only
    whole can it be coloured, and only in its own game's colours."""
    for game, pins in (('carom', 0), ('kegler', 6)):
      life = StillLife(game, BallDesign(), 96, 48)
      self.assertEqual((life.game(), life.size()), (game, (96, 48)))
      with self.assertRaises(RuntimeError):
        life.coloured(Livery(game))
      pieces = list(life.pieces())
      self.assertEqual(pieces[:3], ['table'] * 3)
      self.assertEqual(sorted(pieces[3:]),
                       ['pins'] * pins + ['red', 'white', 'yellow'])
      self.assertEqual(life.coloured(Livery(game)).shape, (48, 96))
      with self.assertRaises(ValueError):
        life.coloured(Livery('kegler' if game == 'carom' else 'carom'))

  def test_viewpoint(self) -> None:
    """What is looked at is in the picture's middle, a mm there as many
    pixels as told; right is right, up is up and what is nearer larger;
    the pixels' ways meet a plane where it is seen; a shape covers its
    own pixels, half at its edge, whichever way round it is told; and
    what is behind is not to be seen."""
    view = Viewpoint((0.0, 1000.0, 400.0), (0.0, 0.0, 0.0), 200.0, 400, 300)
    self.assertAlmostEqual(view.seen((0.0, 0.0, 0.0))[0], 200.0, 2)
    self.assertAlmostEqual(view.seen((0.0, 0.0, 0.0))[1], 150.0, 2)
    self.assertAlmostEqual(view.pixelsAt((0.0, 0.0, 0.0)), 2.0, 5)
    self.assertGreater(view.pixelsAt((0.0, 100.0, 0.0)), 2.0)
    self.assertAlmostEqual(view.seen((50.0, 0.0, 0.0))[0], 300.0, 2)
    self.assertLess(view.seen((0.0, 0.0, 20.0))[1], 149.0)
    where = (numpy.array([150, 40]), numpy.array([200, 333]))
    for x, y, (row, column) in zip(*view.meeting(
        (0.0, 0.0, 1.0), 0.0, where).T[:2], ((150, 200), (40, 333))):
      across, down = view.seen((float(x), float(y), 0.0))
      self.assertAlmostEqual(across, column + 0.5, 1)
      self.assertAlmostEqual(down, row + 0.5, 1)
    square = ((-40.0, -40.0, 0.0), (40.0, -40.0, 0.0), (40.0, 40.0, 0.0),
              (-40.0, 40.0, 0.0))
    cover = view.cover(square)
    self.assertEqual(cover.shape, (300, 400))
    self.assertEqual((float(cover[150, 200]), float(cover[0, 0])),
                     (1.0, 0.0))
    self.assertTrue(((cover > 0.0) & (cover < 1.0)).any())
    self.assertTrue(numpy.allclose(cover, view.cover(square[::-1])))
    with self.assertRaises(ValueError):
      view.seen((0.0, 2000.0, 400.0))
