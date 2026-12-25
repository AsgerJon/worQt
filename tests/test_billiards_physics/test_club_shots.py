"""
TestClubShots covers the shots a player can lay out at a table (the
user: "ask some really good questions that I can settle by dipping
down to the local billards club"): a shot is told in diamonds and in a
player's words, with its side named running or reverse; struck, the
cue ball leaves along its aim with the spin of the tip's place, right
side turning it against the clock; what cannot be laid out raises; a
table lands a ball where a mirror nearly would, a draw shot short of
it and a follow shot past it; a ball too slow to get there is told so;
tables that are the same leave no shot worth laying out, and one that
has learned something else is told apart, the worthiest shot first.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from worQt.billiards_physics import CUSHIONS, DIAMOND, RADIUS, TOUCHES
from worQt.billiards_physics import ClubShot, Physics, clubShots, landings
from worQt.billiards_physics import shotQuestions

from . import PhysicsTest, nonsense

AS_TOLD = ((1.0, 0.0, 0.0, 0.0),)


class TestClubShots(PhysicsTest):
  """
  TestClubShots covers 'ClubShot', 'clubShots', 'landings' and
  'shotQuestions'.
  """

  __time_out__ = 300.0

  def test_words(self) -> None:
    """A shot says where the balls lie, where the cue ball is sent,
    how hard and where the tip meets it, the side named for what it
    is at the first cushion."""
    shot = ClubShot('a', ((1.0, 1.0),), (0.0, 2.0), 3.0, -0.3, -0.3)
    self.assertEqual(shot.name(), 'a')
    self.assertEqual(shot.places(), ((1.0, 1.0),))
    self.assertEqual(shot.speed(), 3.0)
    self.assertEqual(shot.tip(), (-0.3, -0.3))
    words = shot.words()
    for part in ('Cue ball at 1 across, 1 along',
                 'aimed at the point 0 across, 2 along', '3.0 m/s',
                 'below its middle (draw)', 'to the left (reverse side)'):
      self.assertIn(part, words)
    self.assertEqual(shot.spinWord(), 'reverse')
    other = ClubShot('b', ((1.0, 1.0),), (0.0, 2.0), 3.0, 0.3, 0.3)
    self.assertEqual(other.spinWord(), 'running')
    self.assertIn('above its middle (follow)', other.words())
    self.assertIn('to the right (running side)', other.words())
    #  Sent down the table instead, the same tip is the other side.
    down = ClubShot('c', ((1.0, 3.0),), (0.0, 2.0), 3.0, 0.0, 0.3)
    self.assertEqual(down.spinWord(), 'reverse')
    plain = ClubShot('d', ((1.0, 1.0),), (0.0, 2.0), 3.0)
    self.assertEqual(plain.spinWord(), '')
    self.assertIn('at the height of its middle, no side', plain.words())
    two = ClubShot('e', ((2.0, 1.0), (2.0, 3.0)), (1.0, 0.5, 1.0), 2.0,
                   0.0, 0.3)
    self.assertIn('ball 2 at 2 across, 3 along', two.words())
    self.assertIn('aimed to hit ball 2 half full on its right side',
                  two.words())
    self.assertEqual(two.spinWord(), '')

  def test_struck(self) -> None:
    """The cue ball leaves the tip along its aim at its speed; a tip
    two fifths of the radius high sets it rolling; a tip to the right
    turns it against the clock; the other balls lie still. A stroke a
    little off is faster, and turned to the player's left."""
    shot = ClubShot('a', ((1.0, 1.0),), (0.0, 2.0), 3.0, 0.4, 0.2)
    balls = shot.balls()
    self.assertEqual(balls.shape, (1, 7))
    x, y, vx, vy, wx, wy, wz = (float(value) for value in balls[0])
    self.assertAlmostEqual(x, DIAMOND, 6)
    self.assertAlmostEqual(y, DIAMOND, 6)
    self.assertAlmostEqual(math.hypot(vx, vy), 3.0, 5)
    self.assertAlmostEqual(vx, -vy, 5)
    self.assertLess(vx, 0.0)
    #  Rolling: the lowest point of the ball is at rest on the cloth.
    self.assertAlmostEqual(vx - RADIUS * wy, 0.0, 4)
    self.assertAlmostEqual(vy + RADIUS * wx, 0.0, 4)
    self.assertAlmostEqual(wz, 2.5 * 0.2 * 3.0 / RADIUS, 3)
    self.assertAlmostEqual(shot.heading(), 0.75 * math.pi, 6)
    off = shot.balls(1.1, -0.4, -0.2, 0.1)
    self.assertAlmostEqual(float(off[0, 2:4].norm()), 3.3, 5)
    self.assertAlmostEqual(float(off[0, 4:7].abs().max()), 0.0, 4)
    self.assertAlmostEqual(math.atan2(float(off[0, 3]), float(off[0, 2])),
                           0.75 * math.pi + 0.1, 5)
    two = ClubShot('e', ((2.0, 1.0), (2.0, 3.0)), (1.0, 0.5, 1.0), 2.0)
    balls = two.balls()
    self.assertEqual(balls.shape, (2, 7))
    self.assertEqual(float(balls[1, 2:7].abs().max()), 0.0)
    #  Half full on its right: the cue ball's middle runs a radius to
    #  the right of the other ball's.
    self.assertAlmostEqual(
      math.sin(0.5 * math.pi - two.heading()) * 2.0 * DIAMOND, RADIUS, 6)
    left = ClubShot('f', ((2.0, 1.0), (2.0, 3.0)), (1.0, 0.5, -1.0), 2.0)
    self.assertGreater(left.heading(), 0.5 * math.pi)

  def test_raises(self) -> None:
    """What cannot be laid out or struck raises."""
    for places, aim, speed, high, side in (
        ((), (0.0, 2.0), 3.0, 0.0, 0.0),
        (((0.0, 1.0),), (0.0, 2.0), 3.0, 0.0, 0.0),
        (((1.0, 9.0),), (0.0, 2.0), 3.0, 0.0, 0.0),
        (((1.0, 1.0), (1.0, 1.1)), (0.0, 2.0), 3.0, 0.0, 0.0),
        (((1.0, 1.0),), (1.0, 1.0), 3.0, 0.0, 0.0),
        (((1.0, 1.0),), (0.0,), 3.0, 0.0, 0.0),
        (((1.0, 1.0),), (1.0, 0.5, 1.0), 3.0, 0.0, 0.0),
        (((1.0, 1.0), (2.0, 2.0)), (0.0, 0.5, 1.0), 3.0, 0.0, 0.0),
        (((1.0, 1.0), (2.0, 2.0)), (1.0, 0.0, 1.0), 3.0, 0.0, 0.0),
        (((1.0, 1.0), (2.0, 2.0)), (1.0, 0.5, 0.5), 3.0, 0.0, 0.0),
        (((1.0, 1.0),), (0.0, 2.0), 0.0, 0.0, 0.0),
        (((1.0, 1.0),), (0.0, 2.0), 3.0, 0.5, 0.5)):
      with self.assertRaises(ValueError):
        ClubShot('bad', places, aim, speed, high, side)

  def test_listed(self) -> None:
    """The shots asked are many, each with a name of its own and its
    words, alone and onto a second ball."""
    shots = clubShots()
    self.assertGreater(len(shots), 50)
    self.assertEqual(len({shot.name() for shot in shots}), len(shots))
    self.assertEqual({len(shot.places()) for shot in shots}, {1, 2})
    for shot in shots:
      self.assertIsInstance(shot, ClubShot)
      self.assertIn('Cue ball at', shot.words())

  def test_landings(self) -> None:
    """A ball struck at the middle into a long cushion at 45 degrees
    touches it a little short of where it is aimed, then the far long
    cushion about where a mirror would send it; with draw it lands
    short of that, with follow past it; a second ball hit half full
    on its right goes off to the left; a ball struck too softly never
    gets to a cushion, and is told so."""
    physics = Physics()
    shots = tuple(ClubShot(name, ((1.0, 1.0),), (0.0, 2.0), 3.0, high)
                  for name, high in (('centre', 0.0), ('draw', -0.3),
                                     ('follow', 0.3)))
    slow = ClubShot('slow', ((2.0, 4.0),), (0.0, 4.0), 0.05)
    two = ClubShot('two', ((2.0, 1.0), (2.0, 3.0)), (1.0, 0.5, 1.0), 2.0)
    told = landings(physics, shots + (slow, two), AS_TOLD, 2.5)
    self.assertEqual(len(told), 5)
    names = [name for name, _, _ in CUSHIONS]
    for each in told[0:3]:
      self.assertEqual(each.shape, (1, 1, TOUCHES, 2))
      self.assertEqual(names[int(each[0, 0, 0, 0])], 'left')
      self.assertEqual(names[int(each[0, 0, 1, 0])], 'right')
      self.assertAlmostEqual(float(each[0, 0, 0, 1]), 1.92, 1)
    centre, draw, follow = (float(each[0, 0, 1, 1]) for each in told[0:3])
    self.assertLess(abs(centre - 5.8), 0.8)
    self.assertLess(draw, centre - 0.3)
    self.assertGreater(follow, centre + 0.3)
    self.assertEqual(float(told[3][0, 0, 0, 0]), -1.0)
    self.assertTrue(math.isnan(float(told[3][0, 0, 0, 1])))
    self.assertEqual(told[4].shape, (1, 2, TOUCHES, 2))
    self.assertEqual(names[int(told[4][0, 1, 0, 0])], 'left')
    self.assertEqual(names[int(told[4][0, 0, 0, 0])], 'right')
    #  A stroke a little harder is another row, and another landing.
    both = landings(physics, shots[0:1], AS_TOLD + ((1.15, 0.0, 0.0, 0.0),),
                    2.5)
    self.assertEqual(both[0].shape, (2, 1, TOUCHES, 2))
    self.assertAlmostEqual(float(both[0][0, 0, 1, 1]), centre, 3)
    self.assertGreater(abs(float(both[0][1, 0, 1, 1]) - centre), 0.01)

  def test_shot_questions(self) -> None:
    """Tables that are the same leave no shot worth laying out; one
    that has learned something else is told apart, the worthiest shot
    first, each told in words with what to watch, where each table
    lands it, and what a stroke a little off does."""
    shots = (ClubShot('draw', ((1.0, 1.0),), (0.0, 2.0), 3.0, -0.3),
             ClubShot('follow', ((1.0, 1.0),), (0.0, 2.0), 3.0, 0.3),
             ClubShot('slow', ((2.0, 4.0),), (0.0, 4.0), 0.05))
    same = shotQuestions((Physics(), Physics()), shots, 1, 2.5)
    self.assertEqual(len(same), 1)
    self.assertEqual(same[0]['worth'], 0.0)
    apart = shotQuestions((Physics(), nonsense(7, 1.0)), shots, 5, 2.5)
    self.assertEqual(len(apart), 2)
    worth = [question['worth'] for question in apart]
    self.assertEqual(worth, sorted(worth, reverse=True))
    self.assertGreater(worth[0], 0.0)
    for question in apart:
      self.assertIn(question['name'], ('draw', 'follow'))
      self.assertEqual(len(question['places']), 2)
      self.assertAlmostEqual(
        question['gap'], abs(question['places'][0] - question['places'][1]),
        5)
      self.assertGreaterEqual(question['scatter'], 0.0)
      self.assertEqual(len(question['moves']), 4)
      self.assertIn('struck harder', question['moves'])
      self.assertIn('Watch where the cue ball touches its',
                    question['words'])
      self.assertIn(question['cushion'], ('left', 'right', 'foot', 'head'))
      self.assertIn(question['touch'], (1, 2, 3))
