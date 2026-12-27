"""
TestKegleLane covers keglebillard strokes as the computer opponent plays
them in its head, 'KegleRehearsal' in its 'KegleLane', held to the
game's own recorder to the last digit: every contact in its order, the
pins down and whom they are credited to, the balls at rest but for their
dots, over strokes as the balls lie and with red put down in hand, from
the opponent's own lists, slipped, and wild ones, each kind of series
under way, balls flush to cushions and fewer than five pins standing. A
stroke that is a foul of red's is ended early, its contacts those of the
whole stroke till there. Whether red in hand had come over the middle
line before it struck a white is told where it turns round just past it
as just short of it. A lane serves one stroke after another; what it
cannot hold, and a glide that misses a contact, raise.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

from worQt.gaming.billiards import Ball, CaromTable, Cue, Imagination
from worQt.gaming.billiards import KegleIdeas, KegleLane, KegleMotion
from worQt.gaming.billiards import KegleOpponent, KegleRecorder
from worQt.gaming.billiards import KegleReferee, KegleRehearsal, KegleShot
from worQt.gaming.billiards import KegleTable, Motion, Neighbourhood
from worQt.gaming.billiards import Skill, Streak, _kegle_lane

from . import BilliardsTest, ballAt, throughThePins

TABLE = CaromTable()
MOTION, CUE = Motion(), Cue()
KEGLE = KegleTable(TABLE)
KEGLE_MOTION = KegleMotion(KEGLE, MOTION)
RADIUS, REACH = TABLE.radius, MOTION.reach()
MIDDLE = 0.5 * TABLE.length
#  How a series may stand: fresh, a cushion owed, two reds running.
STREAKS = (Streak(), Streak(True, 0), Streak(False, 2))
#  The fouls a stroke in the head is ended at.
CERTAIN = ('5.7', '5.8')
#  Samples a second of the recorder it is held to: a coarse one is as
#  exact in all but where red was as it struck a white.
RATE = 100.0


def lieOf(rng: random.Random) -> tuple:
  """Three balls anywhere on the cloth, one time in three red or white
  flush to a cushion."""
  flush = rng.choice(('red', 'white', '', '', '', ''))
  laid = []
  for name in ('white', 'yellow', 'red'):
    while True:
      x = rng.uniform(REACH, TABLE.width - REACH)
      y = rng.uniform(REACH, TABLE.length - REACH)
      if name == flush:
        x = REACH
      if all(math.hypot(x - ball.x, y - ball.y) > 2.0 * RADIUS + 1.0
             for ball in laid):
        break
    laid.append(Ball(name, x, y))
  return tuple(laid)


def strokesDrawn(count: int, seed: int, inHand: bool) -> list:
  """'count' strokes, (balls, stroke, streak): of the opponent's lists,
  every other slipped by a hand, one in ten wild; 'inHand', red put down
  where the opponent might, and strokes against 9.4 among them."""
  rng, mind = random.Random(seed), Imagination(MOTION, CUE, KEGLE)
  grid, head = KegleIdeas(KEGLE, REACH), KegleOpponent(mind)
  offsets = Neighbourhood().offsetsOf(Skill.named('beginner'))
  out = []
  while len(out) < count:
    balls = lieOf(rng)
    if inHand:
      place = rng.choice(head.placesOf(balls))
      balls = mind.kegleGame.redPlaced(balls, *place)
    listed = grid.candidates(balls, inHand and rng.random() < 0.5)
    if not listed:
      continue
    for _ in range(3):
      one = rng.choice(listed)
      stroke = one.stroke()
      if rng.random() < 0.5:
        stroke = one.moved(*rng.choice(offsets))
      if rng.random() < 0.1:
        stroke = (rng.uniform(-math.pi, math.pi),
                  rng.uniform(300.0, 7000.0), rng.uniform(-0.5, 0.5),
                  rng.uniform(-0.5, 0.5))
      out.append((balls, stroke, rng.choice(STREAKS)))
  return out[:count]


def recorded(struck: tuple, inHand: bool, rate: float) -> tuple:
  """The shot of 'struck' as the game records and reads it, and the
  balls at rest."""
  mind = Imagination(MOTION, CUE, KEGLE)
  recorder = KegleRecorder(KEGLE_MOTION, rate, 50, 60.0,
                           KEGLE.pinsPlaced(struck))
  recording = recorder.recorded(struck)
  if inHand:
    shot = mind.kegleGame.shotOf(recording, recorder, True)
  else:
    shot = KegleShot(recording.touchesOf(), recorder.fallenOf(recording))
  return shot, recording.last()


def undotted(balls: tuple) -> list:
  """What 'balls' are but for how they are turned."""
  return [(*ball[:3], *ball[4:]) for ball in balls]


class TestKegleLane(BilliardsTest):
  """Tests for keglebillard strokes played in the head."""

  #  The kernels may have to be compiled first.
  __time_out__ = 300.0

  def _heldTo(self, strokes: list, inHand: bool) -> dict:
    """Holds 'strokes', played in the head, to the game's recorder;
    returns how many scored, were fouls, were ended early and felled a
    pin, and how many pins stood at the fewest."""
    mind = Imagination(MOTION, CUE, KEGLE)
    told = {'scored': 0, 'fouls': 0, 'ended': 0, 'felled': 0, 'least': 5}
    for balls, stroke, streak in strokes:
      struck = mind.struckOf(balls, 'red', *stroke)
      shot, rest = recorded(struck, inHand, RATE)
      wanted = KegleReferee(KEGLE).call(shot, streak)
      call, touches, after = mind.kegler(balls, *stroke, streak, inHand)
      tag = (balls, stroke, streak)
      self.assertEqual((call.points, call.foul),
                       (wanted.points, wanted.foul), tag)
      if wanted.rule in CERTAIN:
        self.assertIn(call.rule, CERTAIN, tag)
        self.assertEqual(touches, shot.touches[:len(touches)], tag)
        told['ended'] += 1 if len(touches) < len(shot.touches) else 0
      else:
        self.assertEqual(call, wanted, tag)
        self.assertEqual(touches, shot.touches, tag)
        self.assertEqual(undotted(after), undotted(rest), tag)
        self.assertEqual([ball.turn for ball in after],
                         [ball.turn for ball in balls], tag)
      told['scored'] += 1 if call.points else 0
      told['fouls'] += 1 if call.foul else 0
      told['felled'] += 1 if shot.fallen else 0
      told['least'] = min(told['least'], len(KEGLE.pinsPlaced(struck)))
    self.assertEqual(mind.count, len(strokes))
    return told

  def test_as_they_lie(self) -> None:
    """Sixty strokes as the balls lie are the recorder's, to the last
    digit: some score, some are fouls ended early, many fell a pin."""
    told = self._heldTo(strokesDrawn(60, 41, False), False)
    self.assertGreater(told['scored'], 5)
    self.assertGreater(told['ended'], 3)
    self.assertGreater(told['felled'], 10)

  def test_in_hand(self) -> None:
    """A hundred strokes with red put down in hand are too, the fouls of
    9.4 among them."""
    told = self._heldTo(strokesDrawn(100, 42, True), True)
    self.assertGreater(told['scored'], 10)
    self.assertGreater(told['fouls'], 15)

  def test_a_pin_waiting(self) -> None:
    """With a ball lying where a pin stands, that pin is not set up, and
    the stroke is the recorder's with four."""
    x, y = KEGLE.pinSpots()[2]
    balls = (Ball('white', x + 20.0, y), Ball('yellow', 300.0, 900.0),
             Ball('red', x + 25.0, y - 700.0))
    strokes = [(balls, (0.5 * math.pi + 0.01 * k, 2500.0, 0.2, 0.0),
                Streak()) for k in range(4)]
    self.assertEqual(self._heldTo(strokes, False)['least'], 4)

  def test_over_the_line(self) -> None:
    """Red in hand, drawn, rolls towards the middle line, turns round and
    strikes a white behind it: a foul (9.4) if it turned 5 mm short of
    the line, none if it turned 5 mm past it, for where it was between
    two moments counts; as the game's own recording has it, sampled a
    thousand times a second."""
    speed = 1000.0
    turns = 0.5 * speed * speed / (MOTION.cloth.sliding
                                   * MOTION.cloth.gravity)
    for past, foul in ((-5.0, True), (5.0, False)):
      red = ballAt('red', 300.0, MIDDLE + turns - past, 0.0, -speed,
                   -10.0 * speed / RADIUS, 0.0, 0.0)
      balls = (Ball('white', 300.0, red.y + 200.0),
               Ball('yellow', 1100.0, 300.0), red)
      shot, _ = KegleRehearsal(KEGLE_MOTION).played(balls, True)
      wanted, _ = recorded(balls, True, 1000.0)
      self.assertEqual(shot.touches[0], ('ball', 'white', 'red'))
      self.assertEqual(shot.touches, wanted.touches)
      self.assertEqual(shot.firstWhite[0], not foul)
      self.assertEqual(wanted.firstWhite[0], not foul)
      self.assertAlmostEqual(shot.firstWhite[1], red.y + 200.0, 0)
      call = KegleReferee(KEGLE).call(shot, Streak())
      self.assertEqual(call.foul, foul)

  def test_ended_at_a_foul(self) -> None:
    """Red struck into a pocket, or through the cross, is a foul, and the
    stroke is played no further than till that is certain: red in its
    hole, a pin of its own past standing again."""
    rehearsal = KegleRehearsal(KEGLE_MOTION)
    still = (Ball('white', 300.0, 600.0), Ball('yellow', 1200.0, 2400.0))
    away = math.sqrt(0.5)
    potted = ballAt('red', 300.0, 300.0, -2000.0 * away, -2000.0 * away,
                    2000.0 * away / RADIUS, -2000.0 * away / RADIUS, 0.0)
    shot, after = rehearsal.played((*still, potted), False)
    self.assertEqual(shot.touches[-1][:2], ('pocket', 'red'))
    self.assertGreaterEqual(KEGLE.pocketOf(after[2]), 0)
    self.assertEqual(KegleReferee(KEGLE).call(shot, Streak()).rule, '5.7')
    through = throughThePins()
    shot, after = rehearsal.played(through, False)
    whole, rest = recorded(through, False, RATE)
    self.assertIn('red', {ball for _, ball in shot.fallen})
    self.assertEqual(KegleReferee(KEGLE).call(shot, Streak()).rule, '5.8')
    self.assertEqual(shot.touches, whole.touches[:len(shot.touches)])
    self.assertGreater(math.hypot(after[2].vx, after[2].vy), 0.0)
    self.assertEqual((rest[2].vx, rest[2].vy), (0.0, 0.0))

  def test_one_after_another(self) -> None:
    """A stroke is the same whatever was played in the lane before it,
    pins thrown about and another number of them among it."""
    mind = Imagination(MOTION, CUE, KEGLE)
    strokes = strokesDrawn(12, 43, False)
    first = [mind.kegler(balls, *stroke, streak, False)
             for balls, stroke, streak in strokes]
    again = [mind.kegler(balls, *stroke, streak, False)
             for balls, stroke, streak in strokes[::-1]]
    alone = [Imagination(MOTION, CUE, KEGLE).kegler(
      balls, *stroke, streak, False) for balls, stroke, streak in strokes]
    self.assertEqual(first, again[::-1])
    self.assertEqual(first, alone)

  def test_refused(self) -> None:
    """A lane holds as many balls and pins as it was made for and no
    others, and five pins at the most."""
    field, balls = KEGLE_MOTION.fieldOf(), KEGLE.opening()
    lane = KegleLane(KEGLE_MOTION, field, 3, False)
    with self.assertRaises(ValueError):
      lane.laid(balls[:2], field, (0, 0))
    with self.assertRaises(ValueError):
      lane.laid(balls, KEGLE_MOTION.fieldOf((0, 1)), (0, 0, 0))
    with self.assertRaises(ValueError):
      KegleLane(KEGLE_MOTION, KEGLE_MOTION.fieldOf((0, 1, 2, 3, 4, 0)), 3,
                False)

  def test_a_contact_missed(self) -> None:
    """A glide that leaves a ball sunk into another, a contact missed,
    raises, as in the plain engine: shown on a lane made blind to roots,
    where red's roll ends 20 mm on, 19 of them in the white."""
    speed = math.sqrt(2.0 * MOTION.cloth.rollingDecay() * 20.0)
    balls = (Ball('white', 300.0, 900.0), Ball('yellow', 1100.0, 300.0),
             ballAt('red', 300.0, 901.0 + 2.0 * RADIUS, 0.0, -speed,
                    speed / RADIUS, 0.0, 0.0))
    KegleRehearsal(KEGLE_MOTION).played(balls, False)
    self.addCleanup(setattr, _kegle_lane, '_firstQuarticRoot',
                    _kegle_lane._firstQuarticRoot)
    _kegle_lane._firstQuarticRoot = lambda quartic, span: None
    with self.assertRaises(RuntimeError) as caught:
      KegleRehearsal(KEGLE_MOTION).played(balls, False)
    self.assertIn('a contact was missed', str(caught.exception))
