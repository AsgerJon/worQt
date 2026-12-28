"""
TestAdversary covers 'Adversary', the opponent in the room: he sits in his
chair from the start, his eyes on the balls; told it is his turn he gets
up, goes to the table and thinks, is told his stroke and strikes, the tip
at the ball at the moment he said; his clock stands while balls still roll
where his hand would lie, and with the tip at the ball while the game does
not let him strike; told how long they roll he stands by the ball till he
may bend; he goes on into the next turn from where he is; a stroke called
off he never plays, but gets up from it and stays; sent to rest he goes
back to his chair and sits down, all of it without a jump; called half way
down into it he gets up no faster than from the seat, and called in
mid-stride his hips do not hop; and at a lag he comes up beside the table,
the player still at it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from worQt.gaming.billiards._person import Adversary
from worQt.gaming.billiards._person._adversary import LAID

from . import BilliardsTest

FRAME = 1.0 / 60.0
EYE = (0.0, 850.0, 2900.0)
WHITE = (300.0, 30.75, -300.0)
BALLS = {'white': WHITE, 'yellow': (0.0, 30.75, 420.0),
         'red': (-400.0, 30.75, -900.0)}
AIM = (-0.6, 0.0, 0.8)
#  mm a joint goes in a frame at the most: the hands and feet of one who
#  walks, bends and strokes.
STRIDE = 140.0


def lying(seconds: float) -> dict:
  """The balls, lying."""
  return BALLS


class TestAdversary(BilliardsTest):
  """Tests for 'Adversary'."""

  def told(self) -> Adversary:
    """An opponent up from his chair, four seconds into his turn, told his
    stroke."""
    adversary = Adversary('carom')
    self.assertTrue(adversary.ready())
    adversary.begins('white', BALLS, (), EYE)
    self.assertEqual(adversary.phase(), 'getting up')
    self.assertFalse(adversary.ready())
    adversary.advance(4.0, True)
    self.assertEqual(adversary.phase(), 'thinking')
    adversary.decided(WHITE, AIM, 3000.0, 0.2, 0.1, 1.5)
    return adversary

  def goesOn(self, adversary: Adversary, seconds: float,
             last: dict = None) -> dict:
    """Has 'adversary' go on so long, a frame at a time from his joints
    'last', none of them jumping; returns those at the end."""
    last = adversary.joints() if last is None else last
    for _ in range(round(seconds / FRAME)):
      joints = adversary.joints()
      for name, place in joints.items():
        self.assertLess(math.dist(place, last[name]), STRIDE,
                        (name, adversary.phase(), adversary.clock))
      last = joints
      adversary.advance(FRAME, True)
    return last

  def heldAt(self, adversary: Adversary, before: dict) -> None:
    """His joints are where they were 'before', but for a hair."""
    after = adversary.joints()
    self.assertLess(max(math.dist(before[name], after[name])
                        for name in before), 1.0)

  def test_seated_first(self) -> None:
    """Before any turn of his he sits in the chair of his table, at either
    one; and his face is turned to the ball that rolls."""
    for kind in ('carom', 'kegler'):
      adversary = Adversary(kind)
      self.assertEqual((adversary.kind, adversary.phase()), (kind, 'seated'))
      self.assertIsNone(adversary.turn)
      chair = adversary.geometry.chair
      pelvis = adversary.joints()['pelvis']
      self.assertLess(math.dist((pelvis[0], pelvis[2]),
                                (chair.x, chair.z)), 150.0)
      self.assertEqual(len(adversary.places()), 2)

      def rolling(seconds: float) -> dict:
        """White rolling down the table."""
        gone = 700.0 * (adversary.clock + seconds)
        return {**BALLS, 'white': (300.0, 30.75, -1200.0 + gone)}

      adversary.watches(rolling)
      for _ in range(3):
        self.goesOn(adversary, 0.8)
        joints = adversary.joints()
        face = [a - b for a, b in zip(joints['eyes'], joints['head'])]
        way = [a - b for a, b in zip(rolling(-0.2)['white'],
                                     joints['head'])]
        long = math.hypot(*face) * math.hypot(*way)
        self.assertGreater(sum(a * b for a, b in zip(face, way)) / long,
                           0.99)

  def test_strikes(self) -> None:
    """Told, he strikes in two to six seconds, the tip a ball's radius
    from the ball's middle at that moment and not before."""
    adversary = self.told()
    takes = adversary.meets - adversary.clock
    self.assertTrue(2.0 < takes < 6.0, takes)
    while adversary.clock + FRAME < adversary.meets:
      adversary.advance(FRAME, True)
      self.assertIsNone(adversary.over())
      self.assertGreater(math.dist(adversary.joints()['tip'], WHITE), 30.0)
    adversary.advance(adversary.meets - adversary.clock, True)
    self.assertEqual(adversary.over(), 0.0)
    self.assertAlmostEqual(math.dist(adversary.joints()['tip'], WHITE),
                           30.75, 1)
    #  The game does not let him strike: he waits there.
    adversary.advance(FRAME, True)
    self.assertAlmostEqual(adversary.over(), FRAME)
    adversary.held()
    self.assertEqual(adversary.over(), 0.0)

  def test_told_from_the_chair(self) -> None:
    """Told his stroke while he still gets up, he goes straight to it, in
    some seconds; told beforehand how long he takes, 'leadFor' is right to
    a second, his hand not on the cloth too soon."""
    for waits in (0.0, 0.4, 1.0, 2.0, 5.0):
      adversary = Adversary('carom')
      adversary.begins('white', BALLS, (), EYE)
      last = self.goesOn(adversary, waits)
      lead = adversary.leadFor(WHITE, AIM)
      adversary.decided(WHITE, AIM, 3000.0, 0.2, 0.1, 1.5)
      left = adversary.meets - adversary.clock
      self.assertTrue(2.0 < left < 8.0, left)
      self.assertTrue(-0.7 < left - 1.85 - lead < 1.3, left - 1.85 - lead)
      self.goesOn(adversary, left, last)

  def test_waits_for_the_balls(self) -> None:
    """While balls still roll he walks and bends, but his hand comes no
    nearer the cloth than his clock lets it; once they lie he goes on."""
    adversary = self.told()
    for _ in range(600):
      adversary.advance(FRAME, False)
    left = adversary.meets - adversary.clock
    self.assertGreater(left, 1.6)
    hand = adversary.joints()['leftHand']
    self.assertGreater(hand[1], 20.0)
    adversary.advance(1.0, True)
    self.assertAlmostEqual(adversary.meets - adversary.clock, left - 1.0)

  def test_stands_by_the_ball(self) -> None:
    """Told how long the balls roll on he strikes no sooner than his hand
    may lie, stands by the ball till then, and never stands still on his
    way down."""
    adversary = Adversary('carom')
    adversary.begins('white', BALLS, (), EYE)
    adversary.advance(4.0, True)
    rolls = 5.0
    adversary.decided(WHITE, AIM, 3000.0, 0.2, 0.1, 1.5, rolls)
    self.assertAlmostEqual(adversary.meets - adversary.clock, rolls + LAID)
    gone, waited, still = 0.0, 0.0, 0
    while adversary.over() is None:
      before = adversary.clock
      adversary.advance(FRAME, gone >= rolls)
      gone += FRAME
      still += adversary.clock <= before
      if adversary.phase() == 'walking':
        waited = gone
    self.assertAlmostEqual(gone, rolls + LAID, delta=2.0 * FRAME)
    self.assertGreater(waited, 3.0)
    self.assertLess(still, 2)

  def test_called_sitting_down(self) -> None:
    """Called at any moment of sitting down he gets up, his neck no faster
    than as he gets up from the seat, and nothing jumps."""
    def quickest(waits: float) -> float:
      """How fast his neck goes at the most, mm/s, called so long after he
      began to sit down."""
      adversary = self.struck()
      self.goesOn(adversary, 2.5)
      adversary.rests()
      while adversary.phase() != 'sitting down':
        adversary.advance(FRAME, True)
      last = self.goesOn(adversary, waits)
      adversary.begins('white', BALLS, (), EYE)
      fast, neck = 0.0, adversary.joints()['neck']
      while adversary.phase() == 'getting up':
        last = self.goesOn(adversary, FRAME, last)
        now = adversary.joints()['neck']
        fast = max(fast, math.dist(now, neck) / FRAME)
        neck = now
      return fast

    plain = quickest(4.0)
    self.assertGreater(plain, 1000.0)
    for waits in (0.2, 0.5, 0.8, 1.1, 1.4, 1.7):
      with self.subTest(waits):
        self.assertLess(quickest(waits), 1.15 * plain)

  def test_no_hop(self) -> None:
    """Told in mid-stride to come back, or to go to his chair again, or his
    stroke, his hips stay as high as they were at that moment."""
    for waits in (0.4, 0.9, 1.3, 1.6, 2.1, 2.6):
      adversary = self.struck()
      self.goesOn(adversary, 2.5)
      adversary.rests()
      self.goesOn(adversary, waits)
      for told in (
          lambda: adversary.begins('white', BALLS, (), EYE), adversary.rests,
          lambda: adversary.begins('white', BALLS, (), EYE),
          lambda: adversary.decided(WHITE, AIM, 3000.0, 0.2, 0.1, 1.5)):
        before = adversary.joints()
        told()
        self.heldAt(adversary, before)
        self.goesOn(adversary, 0.55, before)

  def test_beside_the_player(self) -> None:
    """At a lag, the player still aiming, he comes up beside the long rail
    on his chair's side, abreast of his ball, at both tables, and on from
    there to his stroke in some five seconds, thinking told."""
    ball = -355.0, 30.75, -710.0
    balls = {**BALLS, 'yellow': ball}
    for kind in ('carom', 'kegler'):
      adversary = Adversary(kind)
      adversary.begins('yellow', balls, (), None, True)
      last = self.goesOn(adversary, 8.0)
      x, _, z = last['pelvis']
      geometry = adversary.geometry
      self.assertLess(abs(z - ball[2]), 60.0)
      self.assertAlmostEqual(geometry.outOf(x, z), 330.0, delta=60.0)
      self.assertGreater(x * geometry.chair.x, 0.0)
      adversary.watchedFrom(EYE)
      adversary.decided(ball, (0.0, 0.0, 1.0), 2500.0, 0.0, 0.0, 1.0)
      left = adversary.meets - adversary.clock
      self.assertLess(left, 5.0)
      self.goesOn(adversary, left, last)

  def struck(self) -> Adversary:
    """An opponent who has just struck, white rolling off."""
    adversary = self.told()
    while adversary.over() is None:
      adversary.advance(FRAME, True)
    began = [0.0]

    def shown(seconds: float) -> dict:
      """White rolling off, the others lying, a while since he struck."""
      far = min(1200.0 * max(began[0] + seconds, 0.0), 700.0)
      return {**BALLS, 'white': (WHITE[0] + far * AIM[0], WHITE[1],
                                 WHITE[2] + far * AIM[2])}

    adversary.struck(shown)
    adversary.watches(shown)
    return adversary

  def test_goes_on(self) -> None:
    """After his stroke he gets up, and begins the next turn from where
    he is: no joint jumps from the one into the other."""
    adversary = self.struck()
    self.assertEqual(adversary.meets, math.inf)
    self.assertIsNone(adversary.over())
    self.assertFalse(adversary.ready())
    while not adversary.ready():
      adversary.advance(FRAME, True)
    self.assertGreater(adversary.joints()['head'][1], 700.0)
    before = adversary.joints()
    adversary.begins('white', BALLS, (), EYE)
    self.heldAt(adversary, before)
    self.assertNotEqual(adversary.phase(), 'getting up')
    self.goesOn(adversary, 1.5, before)

  def test_rests(self) -> None:
    """His run over he gets up, goes to his chair and sits down, whenever
    he is told; told again it changes nothing. That his tip met the ball
    is so much longer ago. All the while he is where he says he is, and as
    far from an eye."""
    for waits in (0.0, 0.5, 1.3, 2.7, 4.0):
      adversary = self.struck()
      last = self.goesOn(adversary, waits)
      before, since = adversary.joints(), adversary.clock
      ago = since - adversary.struckAt
      adversary.rests()
      self.heldAt(adversary, before)
      self.assertAlmostEqual(adversary.clock - adversary.struckAt, ago)
      self.assertIsNone(adversary.turn)
      self.assertTrue(adversary.ready())
      words = [adversary.phase()]
      while words[-1] != 'seated':
        last = self.goesOn(adversary, 0.1, last)
        x, _, z = last['pelvis']
        self.assertLess(math.dist(adversary.placeIn(-FRAME), (x, z)), 150.0)
        eye = x + 900.0, 500.0, z
        #  By the stick in his hand he is up to 350 mm nearer.
        apart = adversary.apartFrom(eye, -FRAME)
        self.assertTrue(430.0 < apart < 1020.0, apart)
        adversary.rests()
        if adversary.phase() != words[-1]:
          words.append(adversary.phase())
        self.assertLess(adversary.clock, 20.0)
      self.assertEqual(words[-3:], ['returning', 'sitting down', 'seated'])
      self.assertTrue(set(words[:-3]) <= {'following', 'rising'}, words)

  def test_dropped(self) -> None:
    """A stroke called off is never played, whenever that comes, also with
    the tip at the ball: he gets up and stands at the table, no tip in a
    ball, and may be told to begin anew."""
    for share in (0.0, 0.3, 0.55, 0.7, 0.9, 0.98, 1.0):
      adversary = self.told()
      last = self.goesOn(adversary, share * (
        adversary.meets - adversary.clock))
      before = adversary.joints()
      adversary.dropped()
      self.heldAt(adversary, before)
      self.assertEqual(adversary.meets, math.inf)
      self.assertTrue(adversary.ready())
      self.assertFalse(adversary.told)
      for _ in range(25):
        last = self.goesOn(adversary, 0.1, last)
        self.assertIsNone(adversary.over())
        self.assertGreater(math.dist(last['tip'], WHITE), 30.7)
      self.assertEqual(adversary.phase(), 'watching')
      self.assertGreater(last['head'][1], 700.0)
      before = adversary.joints()
      adversary.begins('white', BALLS, (), EYE)
      self.heldAt(adversary, before)
      self.assertEqual(adversary.phase(), 'thinking')
      self.goesOn(adversary, 1.0, last)

  def test_not_from_a_stroke(self) -> None:
    """At a stroke neither struck nor dropped he does not begin another
    turn."""
    with self.assertRaises(RuntimeError):
      self.told().begins('white', BALLS, (), EYE)

  def test_places(self) -> None:
    """He tells where he will be: from his chair all the way to where he
    thinks, then to where he strikes; and on his way back to the chair."""
    adversary = Adversary('carom')
    chair = adversary.geometry.chair
    adversary.begins('white', BALLS, (), None)
    places = adversary.places()
    self.assertLess(math.dist(places[0], (chair.x, chair.z)), 200.0)
    self.assertLess(adversary.geometry.outOf(*places[-1]), 400.0)
    for one, other in zip(places[1:], places[2:]):
      self.assertLess(math.dist(one, other), 1100.0)
    adversary.watchedFrom(EYE)
    adversary.advance(6.0, True)
    pelvis = adversary.joints()['pelvis']
    self.assertLess(math.dist(places[-1], (pelvis[0], pelvis[2])), 60.0)
    adversary.decided(WHITE, AIM, 3000.0, 0.2, 0.1, 1.5)
    head = adversary.places()[-1]
    adversary.advance(adversary.meets - adversary.clock, True)
    down = adversary.joints()['head']
    self.assertLess(math.dist(head, (down[0], down[2])), 1.0)
