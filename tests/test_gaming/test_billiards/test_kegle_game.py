"""
TestKegleGame covers 'KegleGame', keglebillard's game loop: the lag laid
out as three-cushion's; the winner lays out or lets the other, red in
hand; the distance stepped through 200 to 800; red put down by hand
only within a quarter of either short cushion, clear of the whites;
whether red crossed the middle line before it first struck a white, as
the engine played it; a shot from in hand striking a white on red's own
half first called a foul; the balls laid for the next shot as the call
has it: as they lie, laid out anew after a ball off the table, red in
hand again after it went into a pocket, a white gone into one back on
the spot opposite the other. A white whose spot is taken waits in its
pocket till a shot has freed the spot (9.2), both whites pocketed too;
red in hand comes down at the nearest free place when a white lies on
the layout's, never left in its pocket; so no two balls ever lie on
one another, over random lies and over a game played through the
engine, a stun shot potting a white off its spot among them. The
player at the table may ask for a new layout when red lies on a
pocketed white's spot (9.1) or frozen to a ball (7.3), and gets it,
his series going on. The match over, the balls are laid as after any
other shot: a white potted by the winning shot back on its spot, red
potted by the last foul on the cloth.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

from worQt.gaming.billiards import DISTANCES, FROZEN, Ball, Cue, KegleCall
from worQt.gaming.billiards import KegleGame, KegleMotion, KegleRecorder
from worQt.gaming.billiards import KegleTable, Motion, Streak

from . import BilliardsTest

TABLE = KegleTable()
RADIUS = TABLE.table.radius
REACH = 2.0 * RADIUS
FOOT, HEAD = TABLE.spots()
SCORED = KegleCall(2, False, '3.4', '1 pin: 2 points.', False, 1,
                   Streak(True, 0))
MISS = KegleCall(0, False, '7.1', 'No score.', False, 0, Streak())
POCKETED = KegleCall(0, True, '5.7', 'Foul.', False, 0, Streak())
OFF = KegleCall(0, True, '11', 'Foul.', False, 0, Streak())


def laidOut() -> KegleGame:
  """A game lagged, white winning, and laid out by its first player."""
  return KegleGame(TABLE).begun().lagged('white').chosen(True)


def redAt(game: KegleGame, x: float, y: float, aim: str,
          speed: float) -> tuple:
  """The shot of red put down at 'x', 'y' from the layout and struck at
  'speed' at the middle of ball 'aim': its recording and recorder."""
  balls = game.redPlaced(game.layoutBalls(), x, y)
  named = {ball.name: ball for ball in balls}
  red, target = named['red'], named[aim]
  dx, dy = target.x - red.x, target.y - red.y
  size = math.hypot(dx, dy)
  struck = Cue().sent(red, dx / size, dy / size, speed, 0.0, 0.0, RADIUS)
  shot = tuple(struck if ball.name == 'red' else ball for ball in balls)
  recorder = KegleRecorder(KegleMotion(TABLE), 1000.0, 50, 60.0,
                           TABLE.pinsPlaced(balls))
  return recorder.recorded(shot), recorder


def struckAt(game: KegleGame, balls: tuple, aimX: float, aimY: float,
             speed: float, top: float, side: float, rate: float) -> tuple:
  """The shot of red struck from 'balls' along the aim 'aimX', 'aimY' at
  'speed', 'top' and 'side' off its middle, recorded at 'rate' samples
  a second: its call, and the game and the balls after it is judged."""
  red = {ball.name: ball for ball in balls}['red']
  size = math.hypot(aimX, aimY)
  struck = Cue().sent(red, aimX / size, aimY / size, speed, top, side,
                      RADIUS)
  shot = tuple(struck if ball.name == 'red' else ball for ball in balls)
  recorder = KegleRecorder(KegleMotion(TABLE), rate, 50, 60.0,
                           TABLE.pinsPlaced(balls))
  recording = recorder.recorded(shot)
  call = game.called(recording, recorder)
  after, laid = game.judged(call, recording.last())
  return call, after, laid, recording.last()


def onTable(balls: tuple) -> tuple:
  """Those of 'balls' on the table, in no pocket."""
  return tuple(ball for ball in balls if TABLE.pocketOf(ball) < 0)


def nearestOf(balls: tuple) -> float:
  """The least distance between the middles of two of 'balls' on the
  table; infinite with fewer than two there."""
  lying = onTable(balls)
  gaps = [math.hypot(one.x - other.x, one.y - other.y)
          for k, one in enumerate(lying) for other in lying[k + 1:]]
  return min(gaps) if gaps else math.inf


def randomLie(dice: random.Random) -> tuple:
  """A random lie at rest, the balls in the layout's order: each white in
  a pocket one time in three, red one in four; the others on the cloth,
  often on or by a layout spot or the layout's place for red in hand, no
  two on one another."""
  red0 = TABLE.opening()[2]
  marks = (FOOT, HEAD, (red0.x, red0.y))
  width, length = TABLE.table.width, TABLE.table.length
  shares = {'white': 0.33, 'yellow': 0.33, 'red': 0.25}
  while True:
    balls = []
    for name in ('white', 'yellow', 'red'):
      if dice.random() < shares[name]:
        balls.append(Ball(name, *TABLE.parkedAt(dice.randrange(6))))
      elif dice.random() < 0.6:
        x, y = dice.choice(marks)
        balls.append(Ball(name, x + dice.uniform(-90.0, 90.0),
                          y + dice.uniform(-90.0, 90.0)))
      else:
        balls.append(Ball(name, dice.uniform(RADIUS, width - RADIUS),
                          dice.uniform(RADIUS, length - RADIUS)))
    if nearestOf(tuple(balls)) >= REACH:
      return tuple(balls)


class TestKegleGame(BilliardsTest):
  """Tests for 'KegleGame'."""

  __time_out__ = 120.0

  def assertLaid(self, game: KegleGame, balls: tuple,
                 note: object) -> None:
    """Holds what 'game' may hand back as the 'balls' for a shot: the
    three balls, red on the cloth, a white on the cloth or waiting in a
    pocket, then only while a ball lies on the spot it goes back on, no
    two on one another, and nothing left to put back."""
    width, length = TABLE.table.width, TABLE.table.length
    named = {ball.name: ball for ball in balls}
    self.assertEqual(sorted(named), ['red', 'white', 'yellow'], note)
    self.assertEqual(TABLE.pocketOf(named['red']), -1, note)
    for ball in onTable(balls):
      self.assertTrue(0.0 < ball.x < width and 0.0 < ball.y < length, note)
    self.assertGreaterEqual(nearestOf(balls), REACH - 1e-3, note)
    waiting = [ball for ball in balls if TABLE.pocketOf(ball) >= 0]
    lying = onTable(balls)
    for ball in waiting:
      other = named['yellow' if ball.name == 'white' else 'white']
      if TABLE.pocketOf(other) >= 0:
        spot = HEAD if ball.name == 'white' else FOOT
      else:
        spot = {one.name: one for one in TABLE.respotted(
          balls, ball.name)}[ball.name][1:3]
      self.assertLess(min(math.hypot(one.x - spot[0], one.y - spot[1])
                          for one in lying), REACH, note)
    self.assertEqual(game.unparked(balls), balls, note)

  def test_lag_and_layout(self) -> None:
    """The players lag from three-cushion's lag position; the winner
    lays out or lets the other; the layout has the whites on their
    spots, red in hand; a lag won by a ball neither player lags
    raises."""
    game = KegleGame(TABLE).begun()
    self.assertEqual(game.match.phase, 'lag')
    self.assertEqual(game.lagBalls(), TABLE.table.lagPosition())
    with self.assertRaises(ValueError):
      game.lagged('red')
    chosen = game.lagged('yellow').chosen(False)
    self.assertEqual(chosen.match.phase, 'play')
    self.assertEqual(chosen.match.starter, 0)
    self.assertTrue(chosen.match.inHand and chosen.match.layout)
    self.assertEqual(chosen.layoutBalls(), TABLE.opening())
    self.assertEqual(chosen.match.cueBall(), 'red')

  def test_distances(self) -> None:
    """The distance steps through 200 to 800 in hundreds, after the
    last the first, the game begun anew at its lag."""
    game = KegleGame(TABLE).begun()
    seen = []
    for _ in DISTANCES:
      game = game.nextDistance()
      seen.append(game.match.distance)
      self.assertEqual(game.match.phase, 'lag')
    self.assertEqual(sorted(seen), list(DISTANCES))
    self.assertEqual(KegleGame(TABLE).withDistance(800).nextDistance()
                     .match.distance, 200)

  def test_red_placed(self) -> None:
    """Red in hand goes down within a quarter of either short cushion,
    clear of the whites; not in the middle of the table, nor on a
    white. It is clear of the whites it must be, not of where it lies
    itself: moved a little, it goes down there, the whites left."""
    game = laidOut()
    balls = game.layoutBalls()
    for x, y in ((400.0, 2600.0), (1000.0, 300.0)):
      placed = game.redPlaced(balls, x, y)
      self.assertEqual({ball.name: ball for ball in placed}['red'][1:3],
                       (x, y))
    self.assertIsNone(game.redPlaced(balls, 400.0, 1500.0))
    white = balls[0]
    self.assertIsNone(game.redPlaced(balls, white.x + 30.0, white.y))
    red = balls[2]
    nudged = game.redPlaced(balls, red.x + 20.0, red.y + 10.0)
    self.assertEqual(nudged[2], Ball('red', red.x + 20.0, red.y + 10.0,
                                     red.turn))
    self.assertEqual(nudged[:2], balls[:2])

  def test_crossed(self) -> None:
    """Red from the head end struck at yellow on the foot spot crosses
    the middle line before it strikes it: no foul. Struck at white on
    its own half, from in hand, it is a foul (9.4). The shot is read
    from where red was put down, and the white's place is the struck
    white's own, on its spot, not red's, most of a ball's width short
    of it."""
    game = laidOut()
    recording, recorder = redAt(game, 300.0, 2600.0, 'yellow', 3000.0)
    shot = game.shotOf(recording, recorder, True)
    self.assertEqual((shot.inHand, shot.redFrom), (True, (300.0, 2600.0)))
    crossed, whiteY = shot.firstWhite
    self.assertTrue(crossed)
    self.assertLess(whiteY, 0.5 * TABLE.table.length)
    self.assertLess(abs(whiteY - FOOT[1]), 0.5 * RADIUS)
    self.assertFalse(game.called(recording, recorder).foul)
    recording, recorder = redAt(game, 300.0, 2600.0, 'white', 1500.0)
    shot = game.shotOf(recording, recorder, True)
    self.assertFalse(shot.firstWhite[0])
    self.assertLess(abs(shot.firstWhite[1] - HEAD[1]), 0.5 * RADIUS)
    self.assertEqual(shot.redFrom, (300.0, 2600.0))
    self.assertFalse(game.shotOf(recording, recorder, False).inHand)
    call = game.called(recording, recorder)
    self.assertEqual((call.foul, call.rule), (True, '9.4'))

  def test_unparked(self) -> None:
    """After the shot a white gone into a pocket is back on the layout
    spot opposite the other white (9.1); red gone into one is in hand,
    where the layout has it. Keglebillard has two whites: a white in a
    pocket with no other white beside it, or with two, is refused
    loudly."""
    game = laidOut()
    lying = (Ball('white', *TABLE.parkedAt(4)),
             Ball('yellow', 1000.0, 1800.0), Ball('red', 700.0, 1200.0))
    balls = game.unparked(lying)
    self.assertEqual(balls[0][1:3], TABLE.spots()[0])
    self.assertEqual(balls[1:], lying[1:])
    for lie in ((lying[0], lying[2]),
                (lying[0], lying[1], Ball('blue', 300.0, 500.0), lying[2])):
      with self.assertRaises(ValueError):
        game.unparked(lie)
    lying = (Ball('white', 300.0, 900.0), Ball('yellow', 1000.0, 1800.0),
             Ball('red', *TABLE.parkedAt(0)))
    balls = game.unparked(lying)
    self.assertEqual(balls[2][1:3], TABLE.opening()[2][1:3])
    self.assertEqual(balls[:2], lying[:2])

  def test_off_the_rail(self) -> None:
    """A ball gone off the table over a cushion, as the new simulation has
    them go, comes back as one gone into a pocket: a white on the spot
    opposite the other, both whites as the layout has them, red in hand;
    and a white gone so waits while its spot is taken."""
    game, gone = laidOut(), (-19000.0, -20000.0)
    white, yellow = Ball('white', 300.0, 900.0), Ball('yellow', 1000.0,
                                                      1800.0)
    red = Ball('red', 700.0, 1200.0)
    self.assertEqual(TABLE.pocketOf(Ball('white', *gone)), -1)
    balls = game.unparked((Ball('white', *gone), yellow, red))
    self.assertEqual((balls[0][1:3], balls[1:]), (FOOT, (yellow, red)))
    balls = game.unparked((Ball('white', *gone),
                           Ball('yellow', -17000.0, -20000.0), red))
    self.assertEqual((balls[0][1:3], balls[1][1:3]), (HEAD, FOOT))
    balls = game.unparked((white, yellow, Ball('red', *gone)))
    self.assertEqual(balls[2][1:3], TABLE.opening()[2][1:3])
    self.assertEqual(balls[:2], (white, yellow))
    taken = (Ball('white', *gone), yellow, Ball('red', FOOT[0] + 5.0,
                                                FOOT[1]))
    self.assertEqual(game.unparked(taken), taken)

  def test_judged(self) -> None:
    """After a scoring shot the series goes on, the balls as they lie;
    after a ball off the table the other plays from the layout; after
    red went into a pocket the other has red in hand, put down at the
    head end, the whites as they lie."""
    game = laidOut()
    lying = (Ball('white', 300.0, 900.0), Ball('yellow', 1000.0, 1800.0),
             Ball('red', 700.0, 1200.0))
    scored = KegleCall(4, False, '3.5', 'Red: 4 points.', True, 0,
                       Streak(False, 1))
    after, balls = game.judged(scored, lying)
    self.assertEqual((after.match.current, after.match.run), (0, 4))
    self.assertEqual(balls, lying)
    off = KegleCall(0, True, '11', 'Foul.', False, 0, Streak())
    after, balls = game.judged(off, lying)
    self.assertEqual(after.match.current, 1)
    self.assertEqual(balls, TABLE.opening())
    pocketed = KegleCall(0, True, '5.7', 'Foul.', False, 0, Streak())
    after, balls = game.judged(pocketed, lying)
    self.assertTrue(after.match.inHand)
    self.assertEqual(balls[:2], lying[:2])
    self.assertEqual(balls[2][1:3], TABLE.opening()[2][1:3])

  def test_spot_taken(self) -> None:
    """A white gone into a pocket is not put back on its spot while red
    lies there, within a ball's width (9.1): it waits in its pocket, the
    others as they lie, and goes back once a shot has freed the spot
    (9.2); red a ball's width off, it goes back at once, and touching
    red there gives the right of 7.3, not of 9.1; red in hand, lifted,
    takes no spot."""
    game = laidOut()
    for dx, dy in ((20.0, 0.0), (-38.2, 5.6), (0.0, 0.0), (43.0, -43.0),
                   (REACH - 0.5, 0.0)):
      lying = (Ball('white', *TABLE.parkedAt(4)),
               Ball('yellow', 400.0, 700.0),
               Ball('red', HEAD[0] + dx, HEAD[1] + dy))
      after, judged = game.judged(SCORED, lying)
      for balls in (game.unparked(lying), judged):
        self.assertEqual(balls, lying, (dx, dy))
        self.assertEqual(TABLE.pocketOf(balls[0]), 4)
        self.assertFalse(Motion().inContact(onTable(balls)), (dx, dy))
        self.assertLaid(after, balls, (dx, dy))
      freed = (lying[0], lying[1], Ball('red', 700.0, 1200.0))
      for balls in (game.unparked(freed), after.judged(SCORED, freed)[1]):
        self.assertEqual(balls[0][1:3], HEAD)
        self.assertEqual(balls[1:], freed[1:])
    playing = game.judged(SCORED, TABLE.opening())[0]
    for gap in (0.5, 0.0):
      clear = (Ball('white', *TABLE.parkedAt(4)),
               Ball('yellow', 400.0, 700.0),
               Ball('red', HEAD[0] + REACH + gap, HEAD[1]))
      self.assertEqual(playing.layoutRight(clear), '', gap)
      after, balls = playing.judged(SCORED, clear)
      self.assertEqual(balls, game.unparked(clear))
      self.assertEqual(balls[0][1:3], HEAD)
      self.assertFalse(Motion().inContact(balls), gap)
      self.assertLaid(after, balls, gap)
      self.assertEqual(after.layoutRight(balls), '' if gap else '7.3')
    foot = (Ball('white', 1000.0, 1800.0),
            Ball('yellow', *TABLE.parkedAt(1)),
            Ball('red', FOOT[0] - 25.0, FOOT[1] + 15.0))
    self.assertEqual(game.unparked(foot), foot)
    self.assertEqual(game.judged(MISS, foot)[1], foot)
    lifted = (Ball('white', *TABLE.parkedAt(4)),
              Ball('yellow', 400.0, 700.0),
              Ball('red', HEAD[0] + 20.0, HEAD[1]))
    after, balls = game.judged(POCKETED, lifted)
    self.assertTrue(after.match.inHand)
    self.assertEqual(balls[0][1:3], HEAD)
    self.assertEqual(balls[2][1:3], TABLE.opening()[2][1:3])
    self.assertLaid(after, balls, 'red in hand takes no spot')

  def test_both_whites_pocketed(self) -> None:
    """Both whites gone into pockets, into one or into two, go back as
    the layout has them, the white on the head's spot, the marked one on
    the foot's; red lying on one of the spots, that white waits and the
    other goes back, whichever order the balls come in."""
    game = laidOut()
    for holes in ((0, 1), (5, 5)):
      white = Ball('white', *TABLE.parkedAt(holes[0]))
      yellow = Ball('yellow', *TABLE.parkedAt(holes[1]))
      red = Ball('red', 400.0, 1100.0)
      for lying in ((white, yellow, red), (red, yellow, white)):
        named = {ball.name: ball for ball in game.unparked(lying)}
        self.assertEqual(named['white'][1:3], HEAD)
        self.assertEqual(named['yellow'][1:3], FOOT)
        self.assertEqual(named['red'], red)
      red = Ball('red', HEAD[0] + 5.0, HEAD[1])
      for lying in ((white, yellow, red), (yellow, red, white)):
        for balls in (game.unparked(lying), game.judged(SCORED, lying)[1]):
          named = {ball.name: ball for ball in balls}
          self.assertEqual(named['white'], white)
          self.assertEqual(named['yellow'][1:3], FOOT)
          self.assertEqual(named['red'], red)
          self.assertLaid(game, balls, holes)
      red = Ball('red', FOOT[0], FOOT[1] - 40.0)
      for lying in ((white, yellow, red), (yellow, white, red)):
        for balls in (game.unparked(lying), game.judged(MISS, lying)[1]):
          named = {ball.name: ball for ball in balls}
          self.assertEqual(named['white'][1:3], HEAD)
          self.assertEqual(named['yellow'], yellow)
          self.assertLaid(game, balls, holes)

  def test_in_hand_place_taken(self) -> None:
    """Red gone into a pocket while a white lies on the layout's place
    for it comes down in hand at the nearest free place along the head
    string, clear of both whites, never left in its pocket to be
    struck: after the foul's call and in the sandbox alike; a ball's
    width and a little air to the side, the further side or the second
    place out only when the nearer is taken too; a head string with no
    room at all is refused loudly."""
    game = laidOut()
    red0 = TABLE.opening()[2]
    lies = ((Ball('white', red0.x + 30.0, red0.y - 20.0),
             Ball('yellow', 500.0, 900.0), -1.0),
            (Ball('white', red0.x + 30.0, red0.y),
             Ball('yellow', 400.0, 700.0), -1.0),
            (Ball('white', red0.x - 20.0, red0.y),
             Ball('yellow', red0.x + 45.0, red0.y + 5.0), 2.0),
            (Ball('white', red0.x - 61.0, red0.y),
             Ball('yellow', red0.x + 61.0, red0.y), 2.0),
            (Ball('white', red0.x, red0.y + 61.0),
             Ball('yellow', red0.x - 70.0, red0.y - 30.0), 1.0),
            (Ball('white', red0.x, red0.y),
             Ball('yellow', red0.x + 2.0 * REACH, red0.y), -1.0))
    for white, yellow, steps in lies:
      whites = (white, yellow)
      lying = whites + (Ball('red', *TABLE.parkedAt(2)),)
      self.assertIsNone(game.redPlaced(lying, red0.x, red0.y))
      after, judged = game.judged(POCKETED, lying)
      self.assertTrue(after.match.inHand)
      for balls in (judged, game.unparked(lying)):
        red = balls[2]
        self.assertEqual(TABLE.pocketOf(red), -1)
        self.assertTrue(TABLE.inHand(red.x, red.y))
        self.assertEqual(red.y, red0.y)
        air = (red.x - red0.x) / steps - REACH
        self.assertTrue(0.0 < air < 5.0, (whites, red.x - red0.x))
        self.assertEqual(balls[:2], whites)
        for white in whites:
          self.assertGreater(math.hypot(red.x - white.x, red.y - white.y),
                             REACH)
        self.assertEqual(game.redPlaced(lying, red.x, red.y), balls)
        self.assertFalse(Motion().inContact(balls), whites)
        self.assertLaid(after, balls, whites)
    free = (Ball('white', red0.x + 30.0, red0.y - REACH),
            Ball('yellow', 500.0, 900.0), Ball('red', *TABLE.parkedAt(2)))
    self.assertEqual(game.judged(POCKETED, free)[1][2][1:3], red0[1:3])
    full = tuple(Ball('white', 31.0 + 60.0 * k, red0.y) for k in range(24))
    with self.assertRaises(ValueError):
      game.unparked(full + (Ball('red', *TABLE.parkedAt(2)),))

  def test_potted_off_its_spot(self) -> None:
    """Played through the engine from the layout: red, in hand at the
    head end, struck with stun full at the white on the head spot
    towards the left middle pocket pots it and stays about the spot; the
    white then waits in its pocket, never laid on red, a new layout may
    be asked for (9.1), and, red played away instead, the white is back
    on a spot once that shot is over (9.2)."""
    game = laidOut()
    hole = TABLE.holes()[4]
    aimX, aimY = hole[0] - HEAD[0], hole[1] - HEAD[1]
    size = math.hypot(aimX, aimY)
    waited = returned = 0
    for back in (400.0, 550.0):
      balls = game.redPlaced(game.layoutBalls(),
                             HEAD[0] - aimX / size * back,
                             HEAD[1] - aimY / size * back)
      for top in (-0.15, -0.05, 0.0):
        call, after, laid, last = struckAt(game, balls, aimX, aimY, 4500.0,
                                           top, 0.0, 1000.0)
        self.assertLaid(after, laid, (back, top))
        named = {ball.name: ball for ball in last}
        red = named['red']
        near = math.hypot(red.x - HEAD[0], red.y - HEAD[1])
        if TABLE.pocketOf(named['white']) < 0 or near >= REACH:
          continue
        waited += 1
        self.assertEqual(laid, last)
        self.assertEqual(after.layoutRight(laid), '9.1')
        self.assertEqual(after.laidAnew(laid)[1], TABLE.opening())
        if returned:
          continue
        yellow = named['yellow']
        call, later, relaid, _ = struckAt(
          after, laid, yellow.x - red.x, yellow.y - red.y, 2500.0, 0.0,
          0.0, 1000.0)
        self.assertLaid(later, relaid, (back, top, call.words))
        white = {ball.name: ball for ball in relaid}['white']
        if TABLE.pocketOf(white) < 0:
          self.assertIn(white[1:3], (HEAD, FOOT))
          returned += 1
    self.assertGreater(waited, 0, 'no shot left red on the spot of the '
                                  'white it potted: aim the test anew')
    self.assertGreater(returned, 0, 'the white never came back')

  def test_layout_right(self) -> None:
    """The player at the table may ask for a new layout when red lies
    on the spot of a white gone into a pocket (9.1) or frozen to a ball
    (7.3), whoever he is after the shot; not with red in hand, at the
    layout, or outside play. Asking, he plays from the layout, red in
    hand, his series going on; without the right, asking raises."""
    game = laidOut()
    self.assertEqual(game.layoutRight(game.layoutBalls()), '')
    taken = (Ball('white', *TABLE.parkedAt(4)), Ball('yellow', 400.0, 700.0),
             Ball('red', HEAD[0] + 20.0, HEAD[1]))
    after, balls = game.judged(SCORED, taken)
    self.assertEqual(after.layoutRight(balls), '9.1')
    anew, laid = after.laidAnew(balls)
    self.assertEqual(laid, TABLE.opening())
    self.assertTrue(anew.match.layout and anew.match.inHand)
    self.assertEqual((anew.match.current, anew.match.run, anew.match.streak),
                     (0, 2, Streak(True, 0)))
    self.assertEqual(anew.layoutRight(laid), '')
    with self.assertRaises(ValueError):
      anew.laidAnew(laid)
    freed = (balls[0], balls[1], Ball('red', 700.0, 1200.0))
    played, lying = after.judged(SCORED, freed)
    self.assertEqual(lying[0][1:3], HEAD)
    self.assertEqual(played.layoutRight(lying), '')
    with self.assertRaises(ValueError):
      played.laidAnew(lying)
    self.assertTrue(0.05 < FROZEN < 0.2)
    whites = {'white': (300.0, 900.0), 'yellow': (1000.0, 1800.0)}
    for name, gap, right in (('white', 0.05, '7.3'), ('yellow', 0.05, '7.3'),
                             ('white', 0.0, '7.3'), ('white', 0.2, ''),
                             ('yellow', 5.0, '')):
      x, y = whites[name]
      frozen = (Ball('white', *whites['white']),
                Ball('yellow', *whites['yellow']),
                Ball('red', x + REACH + gap, y))
      for call, player in ((SCORED, 0), (MISS, 1)):
        after, balls = game.judged(call, frozen)
        self.assertEqual(balls, frozen)
        self.assertEqual(after.match.current, player)
        self.assertEqual(after.layoutRight(balls), right, (name, gap))
        if not right:
          continue
        anew, laid = after.laidAnew(balls)
        self.assertEqual(laid, TABLE.opening())
        self.assertEqual(anew.match.current, player)
        self.assertTrue(anew.match.layout and anew.match.inHand)
    hand = (Ball('white', 300.0, 2500.0), Ball('yellow', 1000.0, 1800.0),
            Ball('red', 300.0 + REACH + 0.05, 2500.0))
    after, balls = game.judged(POCKETED, hand)
    self.assertTrue(after.match.inHand)
    self.assertEqual(after.layoutRight(hand), '')
    self.assertEqual(KegleGame(TABLE).begun().layoutRight(taken), '')
    last = KegleGame(TABLE).withDistance(200).lagged('white').chosen(True)
    last = last.judged(MISS, TABLE.opening())[0]
    over, balls = last.judged(KegleCall(200, False, '3.4', '', False, 5,
                                        Streak()), taken)
    self.assertEqual(TABLE.pocketOf(balls[0]), 4)
    self.assertEqual((over.match.phase, over.layoutRight(balls)),
                     ('over', ''))
    with self.assertRaises(ValueError):
      over.laidAnew(balls)

  def test_over(self) -> None:
    """The match over, the balls are laid as after any other shot, none
    left in a pocket that has a place on the cloth: a white potted by
    the winning shot is back on its free spot, the others as they lie;
    red potted by the foul that ends the last series comes down in
    hand, on the cloth, the white potted with it back on its spot; a
    white whose spot red has waits still."""
    begun = KegleGame(TABLE).withDistance(200).lagged('white').chosen(True)
    winning = KegleCall(200, False, '3.4', '', False, 5, Streak())
    second = begun.judged(MISS, TABLE.opening())[0]
    potted = (Ball('white', *TABLE.parkedAt(4)),
              Ball('yellow', 400.0, 700.0), Ball('red', 700.0, 1200.0))
    over, balls = second.judged(winning, potted)
    self.assertEqual((over.match.phase, over.match.winner), ('over', 1))
    self.assertEqual(balls[0][1:3], HEAD)
    self.assertEqual(balls[1:], potted[1:])
    self.assertLaid(over, balls, 'a white potted by the winning shot')
    last = begun.judged(winning, TABLE.opening())[0]
    match = last.match
    self.assertEqual((match.phase, match.final, match.current),
                     ('play', True, 1))
    gone = (Ball('white', 300.0, 900.0), Ball('yellow', *TABLE.parkedAt(1)),
            Ball('red', *TABLE.parkedAt(0)))
    over, balls = last.judged(POCKETED, gone)
    self.assertEqual((over.match.phase, over.match.winner), ('over', 0))
    self.assertEqual(TABLE.pocketOf(balls[2]), -1)
    self.assertEqual(balls[2][1:3], TABLE.opening()[2][1:3])
    self.assertEqual(balls[1][1:3], HEAD)
    self.assertEqual(balls[0], gone[0])
    self.assertLaid(over, balls, 'red potted by the last foul')
    taken = (potted[0], potted[1], Ball('red', HEAD[0] + 20.0, HEAD[1]))
    over, balls = second.judged(winning, taken)
    self.assertEqual(over.match.phase, 'over')
    self.assertEqual(balls, taken)
    self.assertLaid(over, balls, 'a white waiting at the end')

  def test_never_on_one_another(self) -> None:
    """Over many random lies, seeded, balls in pockets and balls on and
    by the spots among them, whatever the call: the balls handed back
    for the next shot never lie on one another, red is never left in a
    pocket, a white only while its spot is taken, and a new layout is
    offered exactly when a white waits or red lies frozen to a ball."""
    dice = random.Random(11)
    playing = laidOut().judged(SCORED, TABLE.opening())[0]
    waits = hands = 0
    for count in range(3000):
      lying = randomLie(dice)
      redGone = TABLE.pocketOf(lying[2]) >= 0
      call = POCKETED if redGone else dice.choice((SCORED, MISS, OFF))
      after, balls = playing.judged(call, lying)
      note = (count, call.rule, lying)
      self.assertLaid(after, balls, note)
      self.assertFalse(Motion().inContact(onTable(balls)), note)
      self.assertLaid(playing, playing.unparked(lying), note)
      waiting = any(TABLE.pocketOf(ball) >= 0 for ball in balls)
      waits += 1 if waiting else 0
      hands += 1 if redGone else 0
      right = after.layoutRight(balls)
      red = balls[2]
      frozen = any(math.hypot(ball.x - red.x, ball.y - red.y)
                   < REACH + FROZEN for ball in onTable(balls[:2]))
      if after.match.inHand:
        self.assertEqual(right, '', note)
        self.assertFalse(waiting, note)
      else:
        self.assertEqual(right, '7.3' if frozen else
                         '9.1' if waiting else '', note)
      if right:
        anew, laid = after.laidAnew(balls)
        self.assertEqual(laid, TABLE.opening())
        self.assertEqual(anew.match.current, after.match.current)
    self.assertGreater(waits, 20)
    self.assertGreater(hands, 200)

  def test_played_through(self) -> None:
    """A game played shot after shot through the engine, seeded, red
    struck at a white at random speeds and spins: after every shot
    judged the balls for the next lie on the cloth, no two on one
    another, red never left in a pocket, and the game is in play or
    over."""
    dice = random.Random(3)
    game = laidOut()
    balls = game.layoutBalls()
    for count in range(10):
      named = {ball.name: ball for ball in balls}
      whites = onTable((named['white'], named['yellow']))
      target = dice.choice(whites or (Ball('pins', *TABLE.middle()),))
      angle = math.atan2(target.y - named['red'].y,
                         target.x - named['red'].x) + dice.gauss(0.0, 0.08)
      call, game, balls, _ = struckAt(
        game, balls, math.cos(angle), math.sin(angle),
        dice.uniform(600.0, 5000.0), dice.uniform(-0.4, 0.4),
        dice.uniform(-0.4, 0.4), 250.0)
      self.assertLaid(game, balls, (count, call.words))
      self.assertIn(game.match.phase, ('play', 'over'))
      if game.match.phase == 'over':
        break
      if game.match.layout:
        self.assertEqual(balls, TABLE.opening())
