"""
RunBilliardsMap covers 'UnfoldedMap' alone, the table unfolded as a
widget, painted into a picture and never shown: the words under it say
what the map shows, in the language set, its numbers with that
language's decimal mark, and wrap where a line does not hold them,
inside the widget and clear of the map, the map staying
where it is while there is room under it; the shot as the engine played
it is kept only while the shot stays the one it was played for, and
what the map draws of it is reckoned once, anew only for another run
shown for the same shot; the copies and the diamonds
are painted once for a size and a cloth, the balls over them anew as
they move or are coloured; a shot of one ball alone is drawn as
any other; in keglebillard a ball's way ends at the pocket that takes
it, on the map, numbering no cushion; a cue ball lying on a cushion's
line and aimed away has no cushion numbered where it lies; a press on
the map leaves the aim, a drag turns it about the cue ball, onto a
ball's image in any copy; places and points turn into one another; and
a map of next to no size neither raises nor divides by nought.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QFontMetricsF, QImage
from PySide6.QtWidgets import QWidget

from worQt.gaming.billiards import Ball, CaromTable, Cue, KegleMotion
from worQt.gaming.billiards import KegleRecorder, Motion, Recorder
from worQt.gaming.billiards import Recording, Run, Unfolded
from worQt.gaming.billiards._phrasebook import ENGLISH, Phrasebook
from worQt.gaming.billiards.gui import UnfoldedMap
from worQt.utils import Color

from . import BilliardsWidgetTest

TABLE = CaromTable()
RADIUS = TABLE.radius
#  The words under the map, as it draws them.
WRAPPED = Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap
#  The map's ground, its cloth, and its three-cushion yellow.
GROUND = (25, 26, 29)
CLOTH = (21, 147, 210)
YELLOW = (245, 178, 27)
MARKED = (207, 207, 207)


def mapOf(across: int, along: int, wide: int, tall: int,
          fanned: bool) -> UnfoldedMap:
  """A map of 'across' by 'along' copies either side of the table,
  'wide' by 'tall' pixels, 'fanned' or not; never shown."""
  widget = UnfoldedMap()
  widget.unfolded = Unfolded(TABLE, across, along)
  widget.resize(wide, tall)
  widget.fanned = fanned
  return widget


def pixelsOf(widget: UnfoldedMap) -> numpy.ndarray:
  """The map as it paints itself: rows by columns by red, green and
  blue, a pixel of the widget each."""
  image = QWidget.grab(widget).toImage()
  image = image.scaled(widget.width(), widget.height())
  image = image.convertToFormat(QImage.Format.Format_RGB32)
  rows = numpy.frombuffer(image.constBits(), numpy.uint8)
  rows = rows.reshape(image.height(), image.bytesPerLine())
  rows = rows[:, :4 * image.width()].reshape(image.height(),
                                             image.width(), 4)
  return rows[:, :, 2::-1].astype(int)


def colourAt(pixels: numpy.ndarray, point: QPointF) -> tuple:
  """The colour of the pixel at 'point' on the widget."""
  return tuple(pixels[int(point.y()), int(point.x())].tolist())


def aimedAt(start: Ball, x: float, y: float) -> tuple[float, float]:
  """The way from 'start' to the place 'x', 'y', of length one."""
  length = math.hypot(x - start.x, y - start.y)
  return (x - start.x) / length, (y - start.y) / length


def playedOn(recorder: Recorder, lying: tuple, name: str, aim: tuple,
             speed: float, top: float, side: float) -> Recording:
  """The shot of the ball 'name' of 'lying' sent along 'aim' at
  'speed', struck 'top' and 'side', as 'recorder' plays it."""
  ball = next(one for one in lying if one.name == name)
  struck = Cue().sent(ball, aim[0], aim[1], speed, top, side, RADIUS)
  return recorder.recorded(tuple(struck if one.name == name else one
                                 for one in lying))


class RunBilliardsMap(BilliardsWidgetTest):
  """Tests for 'UnfoldedMap', never shown."""

  #  Keglebillard's kernels may have to be compiled first.
  __time_out__ = 180.0

  def redShot(self, widget: UnfoldedMap) -> tuple[tuple, Run]:
    """Shows 'widget' the opening with the white aimed to cut the red,
    and returns the shot's key and the shot as the engine plays it."""
    balls = TABLE.opening()
    white, _, red = balls
    apart = math.hypot(red.x - white.x, red.y - white.y)
    angle = math.atan2(red.y - white.y, red.x - white.x) + math.asin(
      1.2 * RADIUS / apart)
    aim = (math.cos(angle), math.sin(angle))
    widget.showShot(balls, 'white', aim, 0.2, 0.3, 4000.0)
    return widget.shotKey(), self.redRun(widget, 0.0)

  def redRun(self, widget: UnfoldedMap, turned: float) -> Run:
    """The shot 'redShot' shows 'widget' as the engine plays it with the
    aim turned 'turned' degrees: as aimed at nought, another shot of the
    same balls else."""
    (x, y), turn = widget.aim, math.radians(turned)
    aim = (x * math.cos(turn) - y * math.sin(turn),
           x * math.sin(turn) + y * math.cos(turn))
    recording = playedOn(Recorder(Motion(), 250.0), widget.balls, 'white',
                         aim, 4000.0, 0.2, 0.3)
    return widget.unfolded.runOf(recording)

  def assertWordsFit(self, widget: UnfoldedMap) -> None:
    """The words under 'widget's map are not drawn out to its sides,
    cut there; wrapped as it draws them, they lie inside the widget, in
    the room it gives them, clear of the map."""
    pixels = pixelsOf(widget)
    under = int(widget.rectOf(*widget.unfolded.bounds()).bottom()) + 3
    for edge in (pixels[under:, :6], pixels[under:, -6:]):
      self.assertTrue((edge == numpy.array(GROUND)).all())
    rect = widget.captionRect()
    self.assertGreaterEqual(rect.left(), 0.0)
    self.assertLessEqual(rect.right(), float(widget.width()))
    self.assertLessEqual(rect.bottom(), float(widget.height()))
    self.assertEqual(rect.height(), widget.captionRoom())
    drawn = QFontMetricsF(widget.font).boundingRect(rect, WRAPPED,
                                                    widget.caption())
    self.assertGreaterEqual(drawn.left(), 0.0)
    self.assertLessEqual(drawn.right(), float(widget.width()))
    self.assertGreaterEqual(drawn.top(), rect.top() - 1.0)
    self.assertLessEqual(drawn.bottom(), rect.bottom() + 1.0)
    below = widget.rectOf(*widget.unfolded.bounds()).bottom()
    self.assertGreaterEqual(rect.top(), below)

  def run_words_fit(self) -> None:
    """In every language, of three-cushion and of keglebillard, the
    words under the side map fit it wrapped: with no aim, and with
    keglebillard's longest call, the foul from in hand, as the shot
    previewed; none drawn out to the widget's sides."""
    balls = TABLE.opening()
    for language in Phrasebook.languages():
      for marked in (False, True):
        book = Phrasebook(language, marked)
        widget = mapOf(2, 1, 480, 900, False)
        widget.setKegler(marked)
        widget.setWords(book)
        widget.showShot(balls, 'white', None, 0.0, 0.0, 3000.0)
        self.assertEqual(widget.caption(), book.said('map.empty'))
        self.assertWordsFit(widget)
        key, run = self.redShot(widget)
        foul = book.said('kegle.foul', book.said('kegle.hand'), '9.4')
        widget.showRuns(key, (run,), foul)
        self.assertEqual(widget.caption(), foul)
        self.assertWordsFit(widget)

  def run_words_wrap(self) -> None:
    """Words a line holds take a line's room, where they were; longer
    ones wrap upwards from the bottom, the map staying where it is
    while there is room under it, and making room where there is none,
    for as long as the words are that long."""
    french = Phrasebook('fr', True)
    long = french.said('kegle.foul', french.said('kegle.hand'), '9.4')
    tall = mapOf(2, 1, 480, 900, False)
    key, run = self.redShot(tall)
    tall.showRuns(key, (run,), 'No point.')
    self.assertEqual(tall.captionRoom(), 22.0)
    self.assertEqual(tall.captionRect(), QRectF(14.0, 874.0, 452.0, 22.0))
    lies = tall.rectOf(*tall.unfolded.bounds())
    tall.showRuns(key, (run,), long)
    self.assertGreater(tall.captionRoom(), 30.0)
    self.assertEqual(tall.captionRect().bottom(), 896.0)
    self.assertEqual(tall.rectOf(*tall.unfolded.bounds()), lies)
    self.assertWordsFit(tall)
    short = mapOf(2, 1, 480, 440, False)
    key, run = self.redShot(short)
    short.showRuns(key, (run,), 'No point.')
    lies = short.rectOf(*short.unfolded.bounds())
    short.showRuns(key, (run,), long)
    self.assertLess(short.rectOf(*short.unfolded.bounds()).bottom(),
                    lies.bottom())
    self.assertWordsFit(short)
    short.showRuns(key, (run,), 'No point.')
    self.assertEqual(short.rectOf(*short.unfolded.bounds()), lies)
    narrow = mapOf(2, 1, 280, 260, False)
    key, run = self.redShot(narrow)
    narrow.showRuns(key, (run,), long)
    self.assertWordsFit(narrow)

  def run_captions(self) -> None:
    """The words say what the map shows: how to aim with no aim; that
    it is an estimate; that the shot is being worked out once the
    engine is asked; the referee's call once it is played; without a
    call, the ball met, the cushions and the spread on a fanned map,
    the English and the cushions on the other; in the language set,
    its numbers written with the language's decimal mark, the yellow
    keglebillard's marked white."""
    full = mapOf(3, 3, 1240, 680, True)
    balls = TABLE.opening()
    full.showShot(balls, 'white', None, 0.0, 0.0, 3000.0)
    self.assertEqual(full.caption(), ENGLISH.said('map.empty'))
    key, run = self.redShot(full)
    self.assertEqual(full.caption(), ENGLISH.said('map.estimate'))
    self.assertFalse(full.working())
    full.showWorking(key)
    self.assertTrue(full.working())
    self.assertEqual(full.caption(), ENGLISH.said('map.working'))
    full.showRuns(key, (run,), 'No point.')
    self.assertFalse(full.working())
    self.assertEqual(full.caption(), 'No point.')
    full.showRuns(key, (run,), '')
    self.assertEqual(run.meets[0][1], 'red')
    cushions = len(full.crossings())
    english = ENGLISH.said('map.meets', 'the red', ENGLISH.counted(
      'count.cushion', cushions), '0.25')
    self.assertEqual(full.caption(), english)
    danish = Phrasebook('da', False)
    full.setWords(danish)
    self.assertNotEqual(full.caption(), english)
    self.assertIn(danish.theBall('red'), full.caption())
    self.assertIn(danish.counted('count.cushion', cushions),
                  full.caption())
    self.assertIn('0,25', full.caption())
    self.assertNotIn('0.25', full.caption())
    side = mapOf(2, 1, 480, 900, False)
    key, run = self.redShot(side)
    side.showRuns(key, (run,), '')
    self.assertEqual(side.caption(), ENGLISH.said(
      'map.guide', ENGLISH.said('map.right', '0.30'),
      ENGLISH.counted('count.cushion', len(side.crossings()))))
    side.setWords(danish)
    self.assertEqual(side.caption(), danish.said(
      'map.guide', danish.said('map.right', '0,30'),
      danish.counted('count.cushion', len(side.crossings()))))
    kegler = mapOf(3, 3, 1240, 680, True)
    kegler.setKegler(True)
    white, yellow, red = balls
    aim = aimedAt(white, yellow.x, yellow.y)
    kegler.showShot(balls, 'white', aim, 0.0, 0.0, 1500.0)
    recording = playedOn(Recorder(Motion(), 250.0), balls, 'white', aim,
                         1500.0, 0.0, 0.0)
    kegler.showRuns(kegler.shotKey(),
                    (kegler.unfolded.runOf(recording),), '')
    self.assertIn('the marked white', kegler.caption())

  def run_runs_kept(self) -> None:
    """The shot as the engine played it shows only while the shot stays
    the one it was played for, and is back at once when it is that
    again; what the map draws is reckoned once for a shot and the run
    shown of it: the same run shown again, with other words or with the
    runs off to either side come, is not reckoned anew; another run
    shown for the same shot is, and what is drawn is that run's."""
    full = mapOf(3, 3, 1240, 680, True)
    key, run = self.redShot(full)
    balls, aim = full.balls, full.aim
    estimate = full.figure()
    self.assertIs(full.figure(), estimate)
    self.assertIsNone(full.engineWay())
    self.assertEqual(estimate[0][0], (balls[0].x, balls[0].y))
    self.assertEqual(estimate[1].name, 'red')
    self.assertIsNotNone(estimate[2])
    full.showRuns(key, (run,), '')
    self.assertEqual(full.runs(), (run,))
    self.assertIs(full.engineWay(), run.wayOf('white'))
    played = full.figure()
    self.assertIsNot(played, estimate)
    self.assertIs(full.figure(), played)
    self.assertEqual(played[0][0], run.wayOf('white')[0][:2])
    self.assertEqual(played[1].name, 'red')
    self.assertIsNone(played[2])
    other = self.redRun(full, 1.0)
    self.assertNotEqual(other.wayOf('white'), run.wayOf('white'))
    full.showRuns(key, (run,), 'No point.')
    self.assertIs(full.figure(), played)
    full.showRuns(key, (run, other, other), 'No point.')
    self.assertIs(full.figure(), played)
    for shown in (other, run):
      full.showRuns(key, (shown,), '')
      figure = full.figure()
      self.assertIs(full.figure(), figure)
      places = tuple(sample[:2] for sample in shown.wayOf('white'))
      self.assertGreater(len(figure[0]), 100)
      self.assertEqual(figure[0], places[:len(figure[0])])
      pixelsOf(full)
    self.assertEqual(full.figure(), played)
    full.showShot(balls, 'white', aim, 0.2, 0.3, 3900.0)
    self.assertEqual(full.runs(), ())
    self.assertIsNone(full.engineWay())
    self.assertIsNotNone(full.fan())
    full.showShot(balls, 'white', aim, 0.2, 0.3, 4000.0)
    self.assertEqual(full.runs(), (run,))
    self.assertEqual(full.figure()[0], played[0])
    full.showShot(balls, 'white', None, 0.2, 0.3, 4000.0)
    self.assertEqual(full.runs(), ())
    self.assertEqual(full.figure(), ((), None, None, ()))

  def run_backdrop_kept(self) -> None:
    """The copies and the diamonds are painted once for a map and a
    size; a ball moving has only the balls painted over them anew, at
    its new place and gone from the old; nothing changed, nothing is
    painted anew; a new size paints all of it."""
    side = mapOf(2, 1, 480, 900, False)
    white, yellow, red = TABLE.opening()
    side.showShot((white, yellow, red), 'white', None, 0.0, 0.0, 3000.0)
    pixels = pixelsOf(side)
    still, lying = side.__map_still__[1], side.__map_backdrop__[2]
    self.assertEqual(colourAt(pixels, side.pointOf(yellow.x, yellow.y)),
                     YELLOW)
    pixelsOf(side)
    self.assertIs(side.__map_still__[1], still)
    self.assertIs(side.__map_backdrop__[2], lying)
    moved = Ball('yellow', yellow.x - 300.0, yellow.y - 500.0)
    side.showShot((white, moved, red), 'white', None, 0.0, 0.0, 3000.0)
    pixels = pixelsOf(side)
    self.assertIs(side.__map_still__[1], still)
    self.assertIsNot(side.__map_backdrop__[2], lying)
    self.assertEqual(colourAt(pixels, side.pointOf(moved.x, moved.y)),
                     YELLOW)
    self.assertEqual(colourAt(pixels, side.pointOf(yellow.x, yellow.y)),
                     CLOTH)
    side.resize(500, 900)
    pixels = pixelsOf(side)
    self.assertIsNot(side.__map_still__[1], still)
    self.assertEqual(colourAt(pixels, side.pointOf(moved.x, moved.y)),
                     YELLOW)

  def run_coloured_backdrop(self) -> None:
    """Told the balls' colours, the map paints them so at once,
    keglebillard's marked white pale grey and yellow again, the copies
    and the diamonds staying as painted; told the cloth's, it paints
    the table and, darker, its copies in it."""
    side = mapOf(2, 1, 480, 900, False)
    balls = TABLE.opening()
    yellow = balls[1]
    side.showShot(balls, 'white', None, 0.0, 0.0, 3000.0)
    place = side.pointOf(yellow.x, yellow.y)
    self.assertEqual(colourAt(pixelsOf(side), place), YELLOW)
    still = side.__map_still__[1]
    side.setBallColors({'yellow': Color(*MARKED)})
    self.assertEqual(colourAt(pixelsOf(side), place), MARKED)
    side.setBallColors({'yellow': Color(*YELLOW)})
    self.assertEqual(colourAt(pixelsOf(side), place), YELLOW)
    self.assertIs(side.__map_still__[1], still)
    bare = side.pointOf(0.31 * TABLE.width, 0.37 * TABLE.length)
    copy = side.pointOf(-0.31 * TABLE.width, 0.37 * TABLE.length)
    self.assertEqual(colourAt(pixelsOf(side), bare), CLOTH)
    side.setClothColor(Color(30, 122, 60))
    pixels = pixelsOf(side)
    self.assertEqual(colourAt(pixels, bare), (30, 122, 60))
    self.assertEqual(colourAt(pixels, copy), (16, 63, 31))
    side.setClothColor(Color(*CLOTH))
    self.assertEqual(colourAt(pixelsOf(side), bare), CLOTH)

  def run_one_ball(self) -> None:
    """A shot of the cue ball alone, played by the engine, is drawn as
    any other, fanned or not: its way the arc, as far as the map holds
    it, the cushions it meets numbered, and, as the engine met no ball
    where the map shows one lying, none met, no fan, and no words of
    one."""
    balls = TABLE.opening()
    white, _, red = balls
    apart = math.hypot(red.x - white.x, red.y - white.y)
    angle = math.atan2(red.y - white.y, red.x - white.x) + math.asin(
      1.2 * RADIUS / apart)
    aim = (math.cos(angle), math.sin(angle))
    recording = playedOn(Recorder(Motion(), 250.0), (white,), 'white',
                         aim, 3000.0, -0.3, 0.3)
    met = sum(1 for _, touch in recording.touches
              if touch.kind == 'cushion')
    self.assertGreater(met, 1)
    for fanned in (False, True):
      full = mapOf(3, 3, 1240, 680, fanned)
      full.showShot(balls, 'white', aim, -0.3, 0.3, 3000.0)
      self.assertEqual(full.hit() is not None, fanned)
      estimate = full.figure()
      run = full.unfolded.runOf(recording)
      self.assertEqual([name for name, _ in run.ways], ['white'])
      full.showRuns(full.shotKey(), (run,), '')
      points, hit, fan, crossings = full.figure()
      self.assertIsNot(full.figure(), estimate)
      self.assertEqual(points, tuple(sample[:2]
                                     for sample in run.wayOf('white')))
      self.assertEqual((hit, fan), (None, None))
      self.assertEqual(len(crossings), met)
      self.assertEqual(full.caption(), ENGLISH.said(
        'map.guide', ENGLISH.said('map.right', '0.30'),
        ENGLISH.counted('count.cushion', met)))
      pixelsOf(full)

  def run_pocket(self) -> None:
    """In keglebillard the white rolled into a middle pocket is drawn
    to the pocket and no further: the arc stays on the table itself,
    numbers no cushion, and nothing of it is painted outside the map."""
    full = mapOf(3, 3, 1240, 680, True)
    full.setKegler(True)
    lying = (Ball('white', 400.0, 1420.0), Ball('yellow', 710.0, 2130.0),
             Ball('red', 1000.0, 2400.0))
    aim = (-1.0, 0.0)
    recorder = KegleRecorder(KegleMotion(), 250.0)
    for speed in (600.0, 1500.0):
      full.showShot(lying, 'white', aim, 0.0, 0.0, speed)
      recording = playedOn(recorder, lying, 'white', aim, speed, 0.0, 0.0)
      self.assertEqual([tuple(touch) for _, touch in recording.touches],
                       [('pocket', 'white', 'left middle')])
      run = full.unfolded.runOf(recording)
      full.showRuns(full.shotKey(), (run, run, run), '')
      points, _, _, crossings = full.figure()
      self.assertEqual(len(points), recording.count())
      low = full.unfolded.corners(0, 0)
      for x, y in points:
        self.assertTrue(low[0] <= x <= low[2] and low[1] <= y <= low[3])
      self.assertEqual(crossings, ())
      self.assertIn(ENGLISH.counted('count.cushion', 0), full.caption())
      pixels = pixelsOf(full)
      lies = full.rectOf(*full.unfolded.bounds())
      arc = full.arcColor
      near = (abs(pixels - numpy.array((arc.red, arc.green, arc.blue)))
              < 12).all(2)
      near[int(lies.top()) - 2:int(lies.bottom()) + 3,
           int(lies.left()) - 2:int(lies.right()) + 3] = False
      self.assertEqual(int(near.sum()), 0)

  def run_on_a_line(self) -> None:
    """A cue ball lying on the right long cushion's line, as a drag
    against the cushion leaves it, and aimed away has no cushion
    numbered where it lies: the first is a table's width on."""
    side = mapOf(2, 1, 480, 900, False)
    reach = side.unfolded.reach()
    white = Ball('white', TABLE.width - reach, 1400.0)
    lying = (white, Ball('yellow', 300.0, 300.0), Ball('red', 1100.0, 300.0))
    aim = aimedAt(white, white.x - 1000.0, white.y + 300.0)
    side.showShot(lying, 'white', aim, 0.0, 0.0, 2000.0)
    first = side.crossings()[0]
    self.assertAlmostEqual(first.x, reach, 6)
    recording = playedOn(Recorder(Motion(), 250.0), lying, 'white', aim,
                         2000.0, 0.0, 0.0)
    side.showRuns(side.shotKey(), (side.unfolded.runOf(recording),), '')
    self.assertIsNotNone(side.engineWay())
    first = side.crossings()[0]
    self.assertAlmostEqual(first.x, reach, 6)

  def run_drag(self) -> None:
    """A press on the map leaves the aim as it is; a drag from the aim
    line onto a ball's image in another copy aims at that image; with
    no aim there is nothing to take hold of. A place's point on the
    widget is that place again, one at a time or many at once."""
    full = mapOf(3, 3, 1240, 680, True)
    self.redShot(full)
    told = []
    full.aimDragged.connect(lambda x, y: told.append((x, y)))
    cue, aim = full.cueBall(), full.aim
    press = full.pointOf(cue.x + 300.0 * aim[0], cue.y + 300.0 * aim[1])
    full.grabAt(press)
    self.assertEqual(told, [])
    red = full.balls[2]
    image = full.unfolded.imageOf(red.x, red.y, 1, -1)
    full.dragTo(full.pointOf(*image))
    wanted = aimedAt(cue, *image)
    self.assertEqual(len(told), 1)
    self.assertAlmostEqual(told[0][0], wanted[0], 6)
    self.assertAlmostEqual(told[0][1], wanted[1], 6)
    full.showShot(full.balls, 'white', None, 0.2, 0.3, 4000.0)
    full.grabAt(press)
    full.dragTo(full.pointOf(*image))
    self.assertEqual(len(told), 1)
    x, y = full.placeAt(full.pointOf(123.0, 456.0))
    self.assertAlmostEqual(x, 123.0, 6)
    self.assertAlmostEqual(y, 456.0, 6)
    places = numpy.array(((123.0, 456.0), (-2000.0, 5000.0), image))
    for place, point in zip(places.tolist(), full.pointsOf(places).tolist()):
      self.assertEqual(tuple(point), full.pointOf(*place).toTuple())

  def run_tiny(self) -> None:
    """A map of next to no size paints, is pressed and dragged on
    without raising, its scale a number above nought."""
    full = mapOf(3, 3, 1240, 680, True)
    key, run = self.redShot(full)
    for wide, tall in ((0, 0), (1, 1), (5, 5), (28, 50), (40, 40)):
      for runs in ((), (run, run, run)):
        full.showRuns(key, runs, '')
        full.resize(wide, tall)
        QWidget.grab(full)
        full.grabAt(QPointF(1.0, 1.0))
        full.dragTo(QPointF(3.0, 2.0))
        self.assertGreater(full.scale(), 0.0)
        self.assertTrue(math.isfinite(full.scale()))
        self.assertTrue(math.isfinite(full.captionRoom()))
