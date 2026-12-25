"""
TestBallDesign covers 'BallDesign', how the balls look: the default the
user asked for, six long black bars with round ends on ivory, yellow
and red, as the Korean tours' ball; the six round dots the balls had;
no marks at all; where the marks lie, on the ball's axes when six and
spread evenly otherwise, each bar lying its own way; a design changed
value by value, the others kept; the colour a ball is drawn flat with;
a design written as plain values and read back, also as a settings file
hands them back, anything else being the default; the same for the same
values, also in another process; and what is no design raising.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import pickle

from worQt.gaming.billiards import BODIES, MARKS, MOST, BallDesign

from . import BilliardsTest


def dot(first: tuple, second: tuple) -> float:
  """The dot product of 'first' and 'second'."""
  return sum(a * b for a, b in zip(first, second))


class TestBallDesign(BilliardsTest):
  """
  TestBallDesign covers 'BallDesign': the balls' colours and the marks
  that show how they turn.
  """

  def test_default(self) -> None:
    """With nothing said the balls are the Korean tours': six black
    bars, long, narrow and round at the ends, on ivory, yellow and
    red."""
    design = BallDesign()
    self.assertEqual(MARKS, ('none', 'circles', 'rectangles'))
    self.assertEqual(design.marks(), 'rectangles')
    self.assertEqual((design.count(), design.shown()), (6, 6))
    self.assertEqual(design.color(), '#0e0e0e')
    self.assertGreaterEqual(design.length(), 4.0 * design.width())
    self.assertGreater(design.length(), 20.0)
    self.assertEqual(design.corners(), 1.0)
    self.assertEqual(design.bodies(), BODIES)
    self.assertEqual(design.bodies(), {'white': '#f2ecd9',
                                       'yellow': '#f5b21b',
                                       'red': '#c4141b'})
    half, wide, corner = design.halves()
    self.assertEqual((half, wide, corner),
                     (0.5 * design.length(), 0.5 * design.width(),
                      0.5 * design.width()))

  def test_dotted_and_plain(self) -> None:
    """The dots the balls had are six circles 7.5 mm across; a plain
    ball shows none."""
    dotted = BallDesign.dotted()
    self.assertEqual((dotted.marks(), dotted.shown()), ('circles', 6))
    self.assertEqual(dotted.halves(), (3.75, 3.75, 3.75))
    self.assertEqual(dotted.bodies(), BODIES)
    plain = BallDesign.plain()
    self.assertEqual((plain.marks(), plain.shown()), ('none', 0))
    self.assertEqual(plain.count(), 6)
    self.assertEqual(plain.placesOf(), ())
    sharp = BallDesign().withCorners(0.0)
    self.assertEqual(sharp.halves()[2], 0.0)

  def test_places(self) -> None:
    """Six marks lie on the ball's own axes; any other count is spread
    round the whole ball, no two in one place; each mark's long side
    lies along the surface, and of six bars two run along each axis, on
    faces not opposite."""
    six = BallDesign().placesOf()
    self.assertEqual({out for out, _ in six},
                     {(1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0),
                      (0.0, -1.0, 0.0), (0.0, 0.0, 1.0),
                      (0.0, 0.0, -1.0)})
    for axis in range(3):
      faces = [out for out, along in six if along[axis] == 1.0]
      self.assertEqual(len(faces), 2, axis)
      self.assertEqual(dot(faces[0], faces[1]), 0.0, axis)
    for count in range(1, MOST + 1):
      places = BallDesign().withCount(count).placesOf()
      self.assertEqual(len(places), count)
      for out, along in places:
        self.assertAlmostEqual(dot(out, out), 1.0, 12)
        self.assertAlmostEqual(dot(along, along), 1.0, 12)
        self.assertAlmostEqual(dot(out, along), 0.0, 12)
      nearest = min((math.acos(max(-1.0, min(1.0, dot(a, b))))
                     for k, (a, _) in enumerate(places)
                     for b, _ in places[k + 1:]), default=math.pi)
      self.assertGreater(nearest, 0.8 * math.sqrt(4.0 * math.pi / count)
                         if count > 1 else 0.0, count)
      if count > 3:
        middle = [sum(out[k] for out, _ in places) / count
                  for k in range(3)]
        self.assertLess(math.sqrt(dot(middle, middle)), 0.25, count)

  def test_changed(self) -> None:
    """Each value is changed by itself, the others kept, the design it
    was changed from left as it was."""
    design = BallDesign()
    circles = design.withMarks('circles')
    self.assertEqual(circles.marks(), 'circles')
    self.assertEqual(circles.halves(), (13.0, 13.0, 13.0))
    self.assertEqual(design.marks(), 'rectangles')
    self.assertEqual(design.withCount(12).count(), 12)
    self.assertEqual(design.withCount(0).shown(), 0)
    self.assertEqual(design.withColor('#FF0000').color(), '#ff0000')
    self.assertEqual(design.withCorners(0.25).corners(), 0.25)
    longer = design.withLength(40.0)
    self.assertEqual((longer.length(), longer.width()), (40.0, 5.0))
    short = design.withLength(3.0)
    self.assertEqual((short.length(), short.width()), (3.0, 3.0))
    wide = design.withWidth(30.0)
    self.assertEqual((wide.length(), wide.width()), (30.0, 30.0))
    blue = design.withBody('red', '#1b4fc4')
    self.assertEqual(blue.bodyOf('red'), '#1b4fc4')
    self.assertEqual(blue.bodyOf('white'), BODIES['white'])
    self.assertEqual(design.bodyOf('red'), BODIES['red'])
    for other in (circles, longer, blue):
      self.assertNotEqual(other, design)
    self.assertEqual(blue.withBody('red', BODIES['red']), design)

  def test_tints(self) -> None:
    """Drawn flat a ball has its own colour; red, while it is the red
    it was made, the brighter red such drawings always had."""
    design = BallDesign()
    self.assertEqual(design.tintOf('white'), '#f2ecd9')
    self.assertEqual(design.tintOf('yellow'), '#f5b21b')
    self.assertEqual(design.tintOf('red'), '#e0262d')
    blue = design.withBody('red', '#1b4fc4')
    self.assertEqual(blue.tintOf('red'), '#1b4fc4')
    self.assertEqual(blue.tintOf('white'), '#f2ecd9')

  def test_saved(self) -> None:
    """A design is written as plain values and read back, also when a
    settings file hands every value back as text; what is no design
    reads as the default."""
    design = BallDesign('circles', 12, '#224466', 9.0, 9.0, 1.0,
                        {'red': '#1b4fc4'})
    saved = design.saved()
    self.assertEqual(saved, ['circles', 12, '#224466', 9.0, 9.0, 1.0,
                             ['#f2ecd9', '#f5b21b', '#1b4fc4']])
    self.assertEqual(BallDesign.fromSaved(saved), design)
    texts = [str(value) for value in saved[:6]] + [saved[6]]
    self.assertEqual(BallDesign.fromSaved(texts), design)
    for broken in (None, '', 'circles', [], ['stars', 6, '#000000', 5.0,
                                             5.0, 1.0, ['#ffffff'] * 3],
                   ['circles', 'many', '#000000', 5.0, 5.0, 1.0, []]):
      self.assertEqual(BallDesign.fromSaved(broken), BallDesign())

  def test_same(self) -> None:
    """Designs of the same values are the same, here and in another
    process."""
    one = BallDesign().withBody('red', '#1b4fc4')
    other = BallDesign().withBody('red', '#1B4FC4')
    self.assertEqual(one, other)
    self.assertEqual(hash(one), hash(other))
    self.assertNotEqual(one, BallDesign())
    self.assertNotEqual(one, 'a design')
    self.assertEqual(pickle.loads(pickle.dumps(one)), one)
    self.assertIn("'rectangles', 6", repr(one))

  def test_raises(self) -> None:
    """What is no design raises."""
    with self.assertRaises(ValueError):
      BallDesign('stars')
    for count in (-1, MOST + 1, 2.5):
      with self.assertRaises(ValueError):
        BallDesign('circles', count)
    for colour in ('black', '#12345', '#12345g', 7):
      with self.assertRaises(ValueError):
        BallDesign('circles', 6, colour)
    for length, width in ((0.0, 0.0), (5.0, 6.0), (61.0, 5.0),
                          (10.0, 0.0)):
      with self.assertRaises(ValueError):
        BallDesign('rectangles', 6, '#000000', length, width)
    for corners in (-0.1, 1.1):
      with self.assertRaises(ValueError):
        BallDesign('rectangles', 6, '#000000', 20.0, 5.0, corners)
    with self.assertRaises(ValueError):
      BallDesign('rectangles', 6, '#000000', 20.0, 5.0, 1.0,
                 {'blue': '#0000ff'})
    with self.assertRaises(ValueError):
      BallDesign().withBody('red', 'blue')
