"""
TestReferee covers 'Referee', judging three-cushion shots as the FFB's
Code sportif carambole has it: a point is both object balls with three
cushions at least before the second, the same cushion counting again,
those after or by other balls not counting, said in a word up to five
and by the number from six; missing a ball, or too few cushions, is no
point; fouls void the point: struck early, over the clock, with the
opponent's ball, into a ball or cushion frozen to the cue ball, however
little into it, a ball off the table (to be respotted, whichever foul is
called), a break not hitting the red first; the lag is won nearest the
head cushion, lost touching anything but the short cushions, or never
reaching the far one, said so in every language; a call is known at the
touch deciding it, or once all rest, and over many random shots the
call on the touches up to there is the call on them all; the user's
first break, played through the engine, is a point; and the lag as the
window's tests play it names a winner.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import random

from worQt.gaming.billiards import Ball, CaromTable, Cue, Motion
from worQt.gaming.billiards import Phrasebook, Referee, Rules, Shot, Touch

from . import BilliardsTest, breakAim, firstBreak

TABLE = CaromTable()
REFEREE = Referee()
OPENING = TABLE.opening()


def cushion(ball: str, side: str) -> Touch:
  """'ball' touching the cushion 'side'."""
  return Touch('cushion', ball, side)


def meets(first: str, second: str) -> Touch:
  """Balls 'first' and 'second' meeting."""
  return Touch('ball', first, second)


def shot(touches: tuple, opening: bool) -> Shot:
  """White struck from the opening position, the touches so, aimed down
  the table, on time, by its owner."""
  return Shot('white', 'white', OPENING, touches, OPENING, opening, 0.0,
              -1.0, False, False)


class TestReferee(BilliardsTest):
  """Tests for 'Referee'."""

  def test_point(self) -> None:
    """Red, three cushions, yellow: a point, in words with the
    article."""
    touches = (meets('white', 'red'), cushion('white', 'foot'),
               cushion('white', 'left'), cushion('red', 'right'),
               cushion('white', 'head'), meets('yellow', 'white'))
    call = REFEREE.call(shot(touches, False))
    self.assertTrue(call.point)
    self.assertFalse(call.foul)
    self.assertEqual(call.article, '2.2.05')
    self.assertIn('three cushions before the yellow', call.words)

  def test_many_cushions(self) -> None:
    """Any number of cushions before the second ball is a point from
    three on, and said: up to five in a word of its own, from six on by
    the number."""
    book = REFEREE.book
    for count in (3, 4, 5, 6, 7, 11):
      touches = (meets('white', 'red'),) + count * (
        cushion('white', 'foot'),) + (meets('white', 'yellow'),)
      call = REFEREE.call(shot(touches, False))
      self.assertEqual((call.point, call.foul), (True, False), count)
      said = (book.said('cushions.%d' % count) if count < 6
              else book.said('cushions.n', count))
      self.assertIn(said, call.words, count)
    self.assertNotEqual(book.said('cushions.5'), book.said('cushions.n', 5))

  def test_same_cushion_counts(self) -> None:
    """The same cushion touched again counts again."""
    touches = (cushion('white', 'foot'), cushion('white', 'foot'),
               meets('white', 'red'), cushion('white', 'foot'),
               meets('white', 'yellow'))
    self.assertTrue(REFEREE.call(shot(touches, False)).point)

  def test_no_point(self) -> None:
    """Two cushions before the second ball is no point; cushions after
    it, or touched by other balls, do not help; missing a ball is no
    point."""
    touches = (meets('white', 'red'), cushion('white', 'foot'),
               cushion('red', 'left'), cushion('white', 'left'),
               meets('white', 'yellow'), cushion('white', 'head'))
    call = REFEREE.call(shot(touches, False))
    self.assertFalse(call.point)
    self.assertFalse(call.foul)
    self.assertIn('two cushions before the yellow', call.words)
    missed = REFEREE.call(shot((meets('white', 'red'),), False))
    self.assertFalse(missed.point)
    self.assertIn('missed the yellow', missed.words)
    nothing = REFEREE.call(shot((), False))
    self.assertIn('missed the yellow and the red', nothing.words)
    fewer = Referee(Rules(1)).call(shot(touches, False))
    self.assertTrue(fewer.point)

  def test_fouls(self) -> None:
    """Struck early, late or with the opponent's ball, a carom is a
    foul and no point."""
    touches = (meets('white', 'red'), cushion('white', 'foot'),
               cushion('white', 'left'), cushion('white', 'head'),
               meets('white', 'yellow'))
    for early, late, owner, article in ((True, False, 'white', '2.1.17-1'),
                                        (False, True, 'white', '2.1.17-6'),
                                        (False, False, 'yellow',
                                         '2.1.17-5')):
      call = REFEREE.call(Shot('white', owner, OPENING, touches, OPENING,
                               False, 0.0, -1.0, early, late))
      self.assertTrue(call.foul)
      self.assertFalse(call.point)
      self.assertEqual(call.article, article)

  def test_frozen(self) -> None:
    """Frozen to the red, white played into it is a foul, played away
    is not; frozen to a cushion, played into it is a foul, played off
    it is not; and it is the side of the line the aim is on that
    decides, however little into the ball or the cushion, or away."""
    reach = Motion().reach()
    white = Ball('white', 400.0, 1000.0)
    red = Ball('red', 400.0 - 2.0 * TABLE.radius, 1000.0)
    yellow = Ball('yellow', 1000.0, 2000.0)
    balls = (white, yellow, red)
    self.assertEqual(REFEREE.frozenTo(balls, 'white'), (('red',), ()))
    into = Shot('white', '', balls, (), balls, False, -1.0, 0.2, False,
                False)
    call = REFEREE.call(into)
    self.assertTrue(call.foul)
    self.assertEqual(call.article, '2.1.12')
    away = Shot('white', '', balls, (), balls, False, 1.0, 0.2, False,
                False)
    self.assertFalse(REFEREE.call(away).foul)
    for aimX, foul in ((-0.005, True), (0.005, False)):
      graze = Shot('white', '', balls, (), balls, False, aimX, 1.0, False,
                   False)
      self.assertEqual(REFEREE.call(graze).foul, foul, aimX)
    walled = (Ball('white', 700.0, reach), yellow, Ball('red', 710.0,
                                                         710.0))
    self.assertEqual(REFEREE.frozenTo(walled, 'white'), ((), ('foot',)))
    call = REFEREE.call(Shot('white', '', walled, (), walled, False, 0.3,
                             -1.0, False, False))
    self.assertTrue(call.foul)
    self.assertIn('foot cushion', call.words)
    for aimX, aimY, foul in ((1.0, -0.005, True), (1.0, 0.005, False),
                             (0.3, 1.0, False)):
      off = Shot('white', '', walled, (), walled, False, aimX, aimY, False,
                 False)
      self.assertEqual(REFEREE.call(off).foul, foul, (aimX, aimY))

  def test_off_the_table(self) -> None:
    """A ball leaving the table is a foul, the ball to be respotted;
    another foul called first, early, late, the opponent's ball or a
    frozen ball played into, keeps its article and still has the ball
    respotted; balls that left are named once each, as they left."""
    touches = (meets('white', 'red'), Touch('off', 'red', ''))
    call = REFEREE.call(shot(touches, False))
    self.assertTrue(call.foul)
    self.assertFalse(call.point)
    self.assertEqual(call.article, '2.1.14')
    self.assertEqual(call.respot, ('red',))
    self.assertIn('the red', call.words)
    self.assertIn('(2.1.14)', call.words)
    for early, late, owner, article in ((True, False, 'white', '2.1.17-1'),
                                        (False, True, 'white', '2.1.17-6'),
                                        (False, False, 'yellow',
                                         '2.1.17-5')):
      call = REFEREE.call(Shot('white', owner, OPENING, touches, OPENING,
                               False, 0.0, -1.0, early, late))
      self.assertEqual((call.point, call.foul, call.article),
                       (False, True, article))
      self.assertEqual(call.respot, ('red',), article)
      self.assertIn('(%s)' % article, call.words)
    white = Ball('white', 400.0, 1000.0)
    red = Ball('red', 400.0 - 2.0 * TABLE.radius, 1000.0)
    balls = (white, Ball('yellow', 1000.0, 2000.0), red)
    into = REFEREE.call(Shot('white', 'white', balls, touches, balls,
                             False, -1.0, 0.0, False, False))
    self.assertEqual((into.article, into.respot), ('2.1.12', ('red',)))
    both = (Touch('off', 'red', ''), Touch('off', 'white', ''),
            Touch('off', 'red', ''))
    call = REFEREE.call(shot(both, True))
    self.assertEqual((call.article, call.respot),
                     ('2.1.14', ('red', 'white')))
    self.assertEqual((call.point, call.foul), (False, True))
    self.assertIn('the red and the white', call.words)
    self.assertEqual(REFEREE.call(shot((), True)).respot, ())

  def test_break(self) -> None:
    """The break must hit the red first, directly; a break touching
    nothing is that foul too, known once all rest."""
    for touches in ((), (cushion('red', 'left'),)):
      nothing = REFEREE.call(shot(touches, True))
      self.assertEqual((nothing.foul, nothing.article), (True, '2.2.03'))
      self.assertEqual(REFEREE.decidedAt(shot(touches, True)), -1)
    yellowFirst = (meets('white', 'yellow'), meets('white', 'red'))
    call = REFEREE.call(shot(yellowFirst, True))
    self.assertTrue(call.foul)
    self.assertEqual(call.article, '2.2.03')
    cushionFirst = (cushion('white', 'foot'), meets('white', 'red'))
    self.assertTrue(REFEREE.call(shot(cushionFirst, True)).foul)
    redFirst = (meets('red', 'white'), cushion('white', 'foot'))
    self.assertFalse(REFEREE.call(shot(redFirst, True)).foul)

  def test_danish_rules(self) -> None:
    """Judged by DDBU's rules (the user: "Have the French rules be the
    default with Danish as an option"), the opening shot may reach red
    by a cushion first (§ 3, 2: "direkte eller ved forbandestød"), the
    first ball met being what counts, where the FFB's has that a foul;
    the other ball first, or no ball, is the foul by both. The calls
    are the same but for what they cite, DDBU's paragraphs; the default
    is the FFB's; a rule book that is neither raises."""
    self.assertEqual(Rules().code, 'ffb')
    self.assertEqual(REFEREE.rules.code, 'ffb')
    danish = Referee(Rules(3, 40, 0, True, 0, 0.0, True, 'ddbu'))
    cushionFirst = (cushion('white', 'foot'), cushion('white', 'left'),
                    meets('white', 'red'), cushion('white', 'right'))
    self.assertTrue(REFEREE.call(shot(cushionFirst, True)).foul)
    self.assertEqual(REFEREE.decidedAt(shot(cushionFirst, True)), 1)
    call = danish.call(shot(cushionFirst, True))
    self.assertFalse(call.foul)
    self.assertEqual(call.article, '§ 10.1.1')
    self.assertEqual(danish.decidedAt(shot(cushionFirst, True)), -1)
    yellowFirst = (cushion('white', 'foot'), meets('white', 'yellow'),
                   meets('white', 'red'))
    call = danish.call(shot(yellowFirst, True))
    self.assertEqual((call.foul, call.article), (True, '§ 3.2'))
    self.assertIn('§ 3.2', call.words)
    self.assertEqual(danish.decidedAt(shot(yellowFirst, True)), 2)
    nothing = danish.call(shot((cushion('white', 'foot'),), True))
    self.assertEqual((nothing.foul, nothing.article), (True, '§ 3.2'))
    self.assertEqual(danish.decidedAt(shot((cushion('white', 'foot'),),
                                           True)), -1)
    scored = (cushion('white', 'foot'), meets('white', 'red'),
              cushion('white', 'left'), cushion('white', 'head'),
              meets('yellow', 'white'))
    for opening in (True, False):
      call = danish.call(shot(scored, opening))
      self.assertEqual((call.point, call.article), (True, '§ 4.1'))
    self.assertEqual(REFEREE.call(shot(scored, False)).article, '2.2.05')
    off = (meets('white', 'red'), Touch('off', 'red', ''))
    self.assertEqual(danish.call(shot(off, False)).article, '§ 10.1.2')
    self.assertEqual(REFEREE.call(shot(off, False)).article, '2.1.14')
    early = Shot('white', 'white', OPENING, (), OPENING, False, 0.0, -1.0,
                 True, False)
    self.assertEqual(danish.call(early).article, '§ 10.1.3')
    wrong = Shot('yellow', 'white', OPENING, (), OPENING, False, 0.0,
                 -1.0, False, False)
    self.assertEqual(danish.call(wrong).article, '§ 10.1.10')
    self.assertEqual(danish.cited('2.1.02'), '§ 2')
    self.assertEqual(REFEREE.cited('2.1.02'), '2.1.02')
    with self.assertRaises(ValueError):
      Referee(Rules(3, 40, 0, True, 0, 0.0, True, 'umb')).call(
        shot(scored, False))

  def test_lag(self) -> None:
    """The lag is won nearest the head cushion, the near one; touching
    anything but the short cushions, the near one before the far one, or
    the far one twice, loses it, as does a ball never reaching the far
    one, said so and not as touching it nought times, in every
    language; both faulty or a tie, it is played again."""
    lag = TABLE.lagPosition()
    white = Ball('white', 1220.0, TABLE.length - 100.0)
    yellow = Ball('yellow', 200.0, TABLE.length - 300.0)
    after = (white, yellow, lag[2])
    fair = (cushion('white', 'foot'), cushion('yellow', 'foot'))
    self.assertEqual(REFEREE.lagCall(fair, after)[0], 'white')
    touched = fair + (cushion('white', 'right'),)
    self.assertEqual(REFEREE.lagCall(touched, after)[0], 'yellow')
    twice = fair + (cushion('yellow', 'foot'),)
    self.assertEqual(REFEREE.lagCall(twice, after)[0], 'white')
    self.assertIn('the yellow touched the far cushion 2 times',
                  REFEREE.lagCall(twice, after)[1])
    short = (cushion('yellow', 'foot'),)
    winner, words = REFEREE.lagCall(short, after)
    self.assertEqual(winner, 'yellow')
    self.assertEqual(words, 'Yellow wins the lag: the white did not '
                            'reach the far cushion (2.1.02)')
    self.assertEqual(REFEREE.lagCall((), after)[0], '')
    for language in Phrasebook.languages():
      book = Phrasebook(language)
      referee = Referee(Rules(), Motion(), book)
      winner, words = referee.lagCall(short, after)
      self.assertEqual(winner, 'yellow', language)
      self.assertIn(book.said('lag.short'), words, language)
      self.assertNotIn('0', words.replace('(2.1.02)', ''), language)
      self.assertIn(book.said('lag.far', 2),
                    referee.lagCall(twice, after)[1], language)
    backwards = (cushion('white', 'head'), cushion('white', 'foot'),
                 cushion('yellow', 'foot'))
    winner, words = REFEREE.lagCall(backwards, after)
    self.assertEqual(winner, 'yellow')
    self.assertIn('near cushion before the far one', words)
    back = fair + (cushion('white', 'head'),)
    self.assertEqual(REFEREE.lagCall(back, after)[0], 'white')
    self.assertIn('from the near cushion', REFEREE.lagCall(fair, after)[1])
    both = (meets('white', 'yellow'), cushion('white', 'foot'))
    self.assertEqual(REFEREE.lagCall(both, after)[0], '')
    level = (Ball('white', 1220.0, 2500.0), Ball('yellow', 200.0, 2500.0),
             lag[2])
    self.assertEqual(REFEREE.lagCall(fair, level)[0], '')

  def test_lag_cited(self) -> None:
    """A lag's call cites the FFB's article 2.1.02 unless told what to
    cite: then the first for a lag won on the distance, the second for
    one level and played again, the third for a fault, one's or
    both's."""
    lag = TABLE.lagPosition()
    after = (Ball('white', 1220.0, TABLE.length - 100.0),
             Ball('yellow', 200.0, TABLE.length - 300.0), lag[2])
    level = (after[0], Ball('yellow', 200.0, TABLE.length - 100.0), lag[2])
    fair = (cushion('white', 'foot'), cushion('yellow', 'foot'))
    touched = fair + (cushion('white', 'right'),)
    cited = ('won', 'level', 'fault')
    for touches, lie, article in ((fair, after, 'won'),
                                  (fair, level, 'level'),
                                  (touched, after, 'fault'),
                                  ((), after, 'fault')):
      plain = REFEREE.lagCall(touches, lie)
      told = REFEREE.lagCall(touches, lie, cited)
      self.assertEqual(plain[0], told[0])
      self.assertTrue(plain[1].endswith('(2.1.02)'), plain[1])
      self.assertTrue(told[1].endswith('(%s)' % article), told[1])
      self.assertEqual(plain[1].replace('2.1.02', article), told[1])

  def test_decided_at(self) -> None:
    """A call is known: a point, or too few cushions, at the touch with
    the second object ball; a foul before the cue ball moves at once; a
    ball off the table at the touch it leaves by; a break not hitting
    the red first at the cue ball's first touch; a miss once all
    rest. Struck early, with the opponent's ball or into a ball frozen
    to the cue ball is known at once too."""
    point = (meets('white', 'red'), cushion('white', 'foot'),
             cushion('white', 'left'), cushion('white', 'head'),
             meets('yellow', 'white'), cushion('white', 'right'))
    self.assertEqual(REFEREE.decidedAt(shot(point, False)), 5)
    short = (meets('white', 'red'), cushion('white', 'foot'),
             meets('white', 'yellow'), cushion('white', 'left'))
    self.assertEqual(REFEREE.decidedAt(shot(short, False)), 3)
    late = Shot('white', 'white', OPENING, point, OPENING, False, 0.0,
                -1.0, False, True)
    self.assertEqual(REFEREE.decidedAt(late), 0)
    early = Shot('white', 'white', OPENING, point, OPENING, False, 0.0,
                 -1.0, True, False)
    self.assertEqual(REFEREE.decidedAt(early), 0)
    wrong = Shot('white', 'yellow', OPENING, point, OPENING, False, 0.0,
                 -1.0, False, False)
    self.assertEqual(REFEREE.decidedAt(wrong), 0)
    white = Ball('white', 400.0, 1000.0)
    red = Ball('red', 400.0 - 2.0 * TABLE.radius, 1000.0)
    balls = (white, Ball('yellow', 1000.0, 2000.0), red)
    into = Shot('white', 'white', balls, point, balls, False, -1.0, 0.2,
                False, False)
    self.assertEqual(REFEREE.decidedAt(into), 0)
    away = Shot('white', 'white', balls, point, balls, False, 1.0, 0.2,
                False, False)
    self.assertEqual(REFEREE.decidedAt(away), 5)
    off = (meets('white', 'red'), Touch('off', 'red', ''),
           cushion('white', 'foot'))
    self.assertEqual(REFEREE.decidedAt(shot(off, False)), 2)
    cushionFirst = (cushion('white', 'foot'), meets('white', 'red'))
    self.assertEqual(REFEREE.decidedAt(shot(cushionFirst, True)), 1)
    yellowFirst = (cushion('red', 'left'), meets('yellow', 'white'),
                   meets('white', 'red'), cushion('white', 'foot'))
    self.assertEqual(REFEREE.decidedAt(shot(yellowFirst, True)), 2)
    redFirst = (meets('red', 'white'), cushion('white', 'foot'))
    self.assertEqual(REFEREE.decidedAt(shot(redFirst, True)), -1)
    missed = (meets('white', 'red'), cushion('white', 'foot'),
              meets('red', 'yellow'))
    self.assertEqual(REFEREE.decidedAt(shot(missed, False)), -1)

  def test_decided_agrees(self) -> None:
    """Over many random runs of touches, breaks and fouls among them:
    the call on the touches up to where 'decidedAt' says it is known,
    and on any more of them, is the call on them all, point, foul and
    article; and a call said to wait until all rest is never a point."""
    dice = random.Random(20261224)
    names = ('white', 'yellow', 'red')
    known = waited = 0
    for _ in range(3000):
      touches = []
      share = dice.choice((0.0, 0.0, 0.08))
      for _ in range(dice.randint(0, 9)):
        kind = dice.random()
        if kind < share:
          touches.append(Touch('off', dice.choice(names), ''))
        elif kind < 0.55:
          touches.append(cushion(dice.choice(names), dice.choice(
            ('left', 'right', 'foot', 'head'))))
        else:
          touches.append(meets(*dice.sample(names, 2)))
      cue = dice.choice(('white', 'yellow'))
      owner = dice.choice((cue, cue, cue, '', 'white'))
      opening = True if dice.random() < 0.3 else False
      early = True if dice.random() < 0.03 else False
      late = True if dice.random() < 0.03 else False
      whole = Shot(cue, owner, OPENING, tuple(touches), OPENING, opening,
                   0.0, -1.0, early, late)
      final = REFEREE.call(whole)
      count = REFEREE.decidedAt(whole)
      self.assertLessEqual(count, len(touches))
      if count < 0:
        waited += 1
        self.assertFalse(final.point, whole)
        continue
      known += 1
      for most in range(count, len(touches) + 1):
        part = Shot(cue, owner, OPENING, tuple(touches[:most]), OPENING,
                    opening, 0.0, -1.0, early, late)
        self.assertEqual(REFEREE.call(part)[:3], final[:3], (whole, most))
        self.assertEqual(REFEREE.decidedAt(part), count, (whole, most))
    self.assertGreater(known, 500)
    self.assertGreater(waited, 500)

  def test_first_break(self) -> None:
    """The user's first break, 4.0 m/s, 0.38 R up, 0.26 R left, past
    the red's right ('breakAim'), sent as the window sends it, played
    through the engine: three cushions before the yellow, a point."""
    white, yellow, red = OPENING
    aimX, aimY = breakAim(white, red, TABLE.radius)
    after, touches = Motion().played(firstBreak(), 30.0)
    call = REFEREE.call(Shot('white', 'white', OPENING, touches, after,
                             True, aimX, aimY, False, False))
    self.assertTrue(call.point)
    self.assertIn('before the yellow', call.words)

  def test_lag_played(self) -> None:
    """The lag as 'run_billiards_window.run_game' plays it in the
    window (white 0.4 R up at 1.6 m/s, yellow plain at 1.5 m/s, both
    straight down the table) names a winner, so that the window's
    choice of who breaks is played there and not skipped."""
    motion, cue, radius = Motion(), Cue(), TABLE.radius
    white, yellow, red = TABLE.lagPosition()
    struck = (cue.sent(white, 0.0, -1.0, 1600.0, 0.4, 0.0, radius),
              cue.sent(yellow, 0.0, -1.0, 1500.0, 0.0, 0.0, radius), red)
    after, touches = motion.played(struck, 60.0)
    winner, words = Referee(Rules(), motion).lagCall(touches, after)
    self.assertIn(winner, ('white', 'yellow'), words)
