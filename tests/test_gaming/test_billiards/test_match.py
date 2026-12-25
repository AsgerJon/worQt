"""
TestMatch covers 'Match', a three-cushion match kept as the FFB's Code
sportif carambole has it: the lag and the choice of who breaks, made
once, the breaker starting the set and playing white; the players
named anew; points continuing the inning, a miss passing the turn;
runs from nought, best runs and averages; the equalizing inning from the
start; a draw; the innings limit; sets, broken in turn, a drawn set a
set point each, a match drawn on set points, sets under an innings
limit; with no equalizing inning the match ending the moment the
distance is reached, the innings limit still giving the other his last
inning; a lag won by a ball that is neither player's raising; nothing
counting while there is no shot to judge; and, over many random matches
under every kind of rules, the books kept and the match ended as the
articles have it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import random

from worQt.gaming.billiards import Call, Match, Rules

from . import BilliardsTest

POINT = Call(True, False, '2.2.05', 'Point', ())
MISS = Call(False, False, '2.2.01', 'No point', ())
FOUL = Call(False, True, '2.1.12', 'Foul', ())


def played(match: Match, calls: tuple) -> Match:
  """'match' after each of 'calls' in turn."""
  for call in calls:
    match = match.judged(call)
  return match


def plain(distance: int) -> Match:
  """A match to 'distance' with no lag, the first player breaking."""
  return Match(Rules(3, distance, 0, True, 0, 0.0, False)).begun()


class TestMatch(BilliardsTest):
  """Tests for 'Match'."""

  def test_lag(self) -> None:
    """The players lag, nothing scored, played or won yet; a lag with no
    winner is played again; the winner chooses, and whoever breaks
    starts the set, playing white, his first inning begun with no run.
    There is a choice only once the lag is won, and only once; the
    players named anew, the match stands as it stood."""
    match = Match().begun()
    self.assertEqual(match.phase, 'lag')
    self.assertEqual(match.cueBall(), '')
    self.assertEqual((match.scores, match.totals, match.best, match.run),
                     ((0, 0), (0, 0), (0, 0), 0))
    self.assertEqual((match.winner, match.lagWinner, match.final),
                     (-1, -1, False))
    self.assertEqual((match.average(0), match.average(1)), (0.0, 0.0))
    self.assertIs(match.lagged(''), match)
    self.assertIs(match.chosen(True), match)
    for name in ('red', 'White', 'nobody'):
      with self.assertRaises(ValueError):
        match.lagged(name)
    self.assertEqual(match.lagged('white').lagWinner, 0)
    chose = match.lagged('yellow')
    self.assertEqual((chose.phase, chose.current), ('choose', 1))
    self.assertIs(chose.lagged('white'), chose)
    with self.assertRaises(ValueError):
      chose.lagged('red')
    let = chose.chosen(False)
    self.assertEqual((let.phase, let.current, let.balls),
                     ('break', 0, ('white', 'yellow')))
    self.assertEqual((let.starter, let.lagWinner, let.run), (0, 1, 0))
    broke = chose.chosen(True)
    self.assertEqual((broke.current, broke.balls), (1, ('yellow', 'white')))
    self.assertEqual((broke.starter, broke.run, broke.final), (1, 0, False))
    self.assertEqual(broke.cueBall(), 'white')
    self.assertTrue(broke.needsOpening())
    self.assertEqual(broke.innings, (0, 1))
    self.assertIs(broke.chosen(False), broke)
    self.assertIs(broke.lagged('white'), broke)
    named = broke.named(['Ann', 'Bo'])
    self.assertEqual(named.names, ('Ann', 'Bo'))
    self.assertEqual((named[0], named[2:]), (broke[0], broke[2:]))

  def test_ruled(self) -> None:
    """A match is judged by other rules from when it is told, all
    else as it stands."""
    match = Match(Rules(), ('A', 'B')).begun().lagged('white')
    danish = Rules(3, 40, 0, True, 0, 0.0, True, 'ddbu')
    other = match.ruled(danish)
    self.assertEqual(match.rules.code, 'ffb')
    self.assertEqual(other.rules, danish)
    self.assertEqual(other.ruled(Rules()), match)
    self.assertEqual((other.phase, other.names, other.lagWinner),
                     (match.phase, match.names, match.lagWinner))

  def test_innings(self) -> None:
    """Points continue the inning, a miss or a foul passes the turn; the
    run, counted from nought in the breaker's first inning too, the best
    run and the averages are kept."""
    first = plain(10).judged(POINT)
    self.assertEqual((first.current, first.run, first.best, first.phase),
                     (0, 1, (1, 0), 'play'))
    self.assertEqual((first.scores, first.totals), ((1, 0), (1, 0)))
    match = played(plain(10), (POINT, POINT, MISS))
    self.assertEqual((match.current, match.scores, match.run),
                     (1, (2, 0), 0))
    self.assertEqual(match.innings, (1, 1))
    self.assertFalse(match.needsOpening())
    match = played(match, (POINT, FOUL, POINT, POINT, POINT, MISS))
    self.assertEqual(match.scores, (5, 1))
    self.assertEqual(match.best, (3, 1))
    self.assertEqual(match.innings, (2, 2))
    self.assertAlmostEqual(match.average(0), 2.5, 12)
    self.assertAlmostEqual(match.average(1), 0.5, 12)

  def test_equalizing(self) -> None:
    """The breaker reaching the distance, the other plays an equalizing
    last inning from the start; the match ends after it."""
    match = played(plain(2), (POINT, POINT))
    self.assertEqual((match.phase, match.current, match.final),
                     ('equalizing', 1, True))
    self.assertTrue(match.needsOpening())
    self.assertEqual(match.cueBall(), 'yellow')
    won = match.judged(MISS)
    self.assertEqual((won.phase, won.winner), ('over', 0))
    self.assertFalse(won.final)
    drawn = played(match, (POINT, POINT))
    self.assertEqual((drawn.phase, drawn.winner), ('over', 2))
    self.assertFalse(drawn.final)
    self.assertIn('draw', drawn.said())
    self.assertIs(won.judged(POINT), won)

  def test_second_finishes(self) -> None:
    """The second player reaching the distance in a regular inning ends
    the match at once, the innings being equal."""
    match = played(plain(2), (MISS, POINT, POINT))
    self.assertEqual((match.phase, match.winner), ('over', 1))

  def test_innings_limit(self) -> None:
    """With a limit of two innings, the match ends once both have played
    two, the second's last from the start; level, it is a draw."""
    match = Match(Rules(3, 40, 2, True, 0, 0.0, False)).begun()
    match = played(match, (POINT, MISS, MISS, POINT, MISS))
    self.assertEqual((match.phase, match.current), ('equalizing', 1))
    self.assertEqual(match.scores, (2, 0))
    match = played(match, (POINT, POINT, MISS))
    self.assertEqual((match.phase, match.winner), ('over', 2))

  def test_sets(self) -> None:
    """In sets, a set's winner gets two set points; the next set is
    broken by the other player, who keeps his ball; the match ends at
    twice the sets to win."""
    match = Match(Rules(3, 1, 0, True, 2, 0.0, False)).begun()
    match = played(match, (POINT, MISS))
    self.assertEqual((match.setPoints, match.setNumber), ((2, 0), 2))
    self.assertEqual((match.phase, match.current, match.cueBall()),
                     ('break', 1, 'yellow'))
    self.assertEqual(match.scores, (0, 0))
    match = played(match, (POINT, MISS))
    self.assertEqual((match.setPoints, match.phase), ((2, 2), 'break'))
    self.assertEqual((match.current, match.cueBall()), (0, 'white'))
    match = played(match, (POINT, MISS))
    self.assertEqual((match.phase, match.winner), ('over', 0))
    self.assertEqual(match.setPoints, (4, 2))
    self.assertEqual(match.totals, (2, 1))

  def test_no_equalizing(self) -> None:
    """With no equalizing inning the match ends the moment a player
    reaches the distance (article 2.1.10), the other an inning short or
    not; a set likewise. The innings limit reached short of the
    distance, the other still plays his last inning, the balls as they
    lie."""
    match = Match(Rules(3, 2, 0, False, 0, 0.0, False)).begun()
    won = played(match, (POINT, POINT))
    self.assertEqual((won.phase, won.winner, won.final), ('over', 0, False))
    self.assertEqual((won.scores, won.innings), ((2, 0), (1, 0)))
    self.assertIn('Player 1', won.said())
    later = played(match, (MISS, MISS, POINT, POINT))
    self.assertEqual((later.phase, later.winner), ('over', 0))
    self.assertEqual(later.innings, (2, 1))
    second = played(match, (MISS, POINT, POINT))
    self.assertEqual((second.phase, second.winner), ('over', 1))
    lagged = Match(Rules(3, 1, 0, False, 0, 0.0, True)).begun()
    lagged = lagged.lagged('yellow').chosen(True).judged(POINT)
    self.assertEqual((lagged.phase, lagged.winner), ('over', 1))
    limited = Match(Rules(3, 40, 1, False, 0, 0.0, False)).begun()
    last = played(limited, (POINT, MISS))
    self.assertEqual((last.phase, last.current, last.final),
                     ('play', 1, True))
    self.assertFalse(last.needsOpening())
    self.assertIn('last inning', last.said())
    lost = last.judged(MISS)
    self.assertEqual((lost.phase, lost.winner), ('over', 0))
    overtaken = played(last, (POINT, POINT, MISS))
    self.assertEqual((overtaken.phase, overtaken.winner), ('over', 1))
    both = Match(Rules(3, 1, 1, False, 0, 0.0, False)).begun()
    both = both.judged(POINT)
    self.assertEqual((both.phase, both.winner), ('over', 0))
    sets = Match(Rules(3, 1, 0, False, 2, 0.0, False)).begun()
    sets = sets.judged(POINT)
    self.assertEqual((sets.phase, sets.current, sets.setPoints),
                     ('break', 1, (2, 0)))
    self.assertEqual((sets.setNumber, sets.final), (2, False))
    sets = played(sets, (POINT, POINT))
    self.assertEqual((sets.phase, sets.winner, sets.setPoints),
                     ('over', 0, (4, 2)))

  def test_drawn_set(self) -> None:
    """A drawn set gives each player one set point (article 2.1.10);
    the next set is broken by the other player, from nought."""
    match = Match(Rules(3, 1, 0, True, 1, 0.0, False)).begun()
    match = played(match, (POINT, POINT))
    self.assertEqual((match.setPoints, match.setNumber), ((1, 1), 2))
    self.assertEqual((match.phase, match.current, match.starter),
                     ('break', 1, 1))
    self.assertEqual((match.scores, match.totals), ((0, 0), (1, 1)))
    self.assertEqual((match.innings, match.inningsTotal), ((0, 1), (1, 2)))
    self.assertEqual((match.winner, match.final), (-1, False))
    self.assertEqual(match.cueBall(), 'yellow')

  def test_match_drawn_on_sets(self) -> None:
    """Both players reaching the set points to win together, on drawn
    sets, the match is a draw."""
    match = Match(Rules(3, 1, 0, True, 1, 0.0, False)).begun()
    match = played(match, (POINT, POINT, POINT, POINT))
    self.assertEqual((match.phase, match.winner), ('over', 2))
    self.assertEqual((match.setPoints, match.setNumber), ((2, 2), 2))
    self.assertEqual(match.totals, (2, 2))
    self.assertIn('draw', match.said())
    self.assertIs(match.judged(POINT), match)

  def test_sets_with_limit(self) -> None:
    """Sets under an innings limit, with the equalizing inning: a set
    ends once both have played the limit, the second's last from the
    start, or at the distance; drawn sets give a point each, the sets
    broken in turn; the totals, innings and best runs run on over the
    sets."""
    match = Match(Rules(3, 3, 2, True, 2, 0.0, False)).begun()
    match = played(match, (POINT, MISS, MISS, POINT, MISS))
    self.assertEqual((match.phase, match.current, match.final),
                     ('equalizing', 1, True))
    self.assertEqual((match.scores, match.innings), ((2, 0), (2, 2)))
    match = played(match, (POINT, POINT, MISS))
    self.assertEqual((match.setPoints, match.setNumber), ((1, 1), 2))
    self.assertEqual((match.phase, match.current, match.starter),
                     ('break', 1, 1))
    self.assertEqual((match.scores, match.innings), ((0, 0), (0, 1)))
    self.assertEqual((match.totals, match.inningsTotal), ((2, 2), (2, 3)))
    match = played(match, (MISS, MISS, MISS))
    self.assertEqual((match.phase, match.current, match.final),
                     ('equalizing', 0, True))
    self.assertEqual(match.innings, (2, 2))
    match = match.judged(MISS)
    self.assertEqual((match.setPoints, match.setNumber), ((2, 2), 3))
    self.assertEqual((match.phase, match.current), ('break', 0))
    match = played(match, (POINT, POINT, POINT))
    self.assertEqual((match.phase, match.current, match.scores),
                     ('equalizing', 1, (3, 0)))
    match = played(match, (POINT, POINT, POINT))
    self.assertEqual((match.setPoints, match.setNumber), ((3, 3), 4))
    self.assertEqual((match.phase, match.current, match.winner),
                     ('break', 1, -1))
    self.assertEqual((match.totals, match.best), ((5, 5), (3, 3)))
    self.assertEqual(match.inningsTotal, (5, 6))
    match = played(match, (POINT, POINT, POINT))
    self.assertEqual((match.phase, match.current), ('equalizing', 0))
    match = match.judged(MISS)
    self.assertEqual((match.phase, match.winner), ('over', 1))
    self.assertEqual(match.setPoints, (3, 5))
    self.assertAlmostEqual(match.average(1), 8.0 / 6.0, 12)
    self.assertAlmostEqual(match.average(0), 5.0 / 6.0, 12)

  def test_random_matches(self) -> None:
    """Over many random matches, to short distances, with and without
    an innings limit, an equalizing inning and sets: a score never
    passes the distance, the innings never lie more than one apart, the
    breaker never behind, nor pass the limit; the last inning is the
    second player's; with no equalizing inning a set ends the moment
    the distance is reached; every match ends, at the distance or the
    limit, won by the points or the set points, a draw when level, and
    with an equalizing inning both have played as many innings."""
    dice = random.Random(2110)
    for _ in range(1500):
      rules = Rules(3, dice.choice((1, 2, 3, 5)),
                    dice.choice((0, 0, 1, 2, 3)),
                    True if dice.random() < 0.6 else False,
                    dice.choice((0, 0, 1, 2, 3)), 0.0, False)
      share = dice.choice((0.2, 0.5, 0.8))
      match, points, calls = Match(rules).begun(), 0, ''
      self.assertEqual((match.phase, match.current, match.run, match.best),
                       ('break', 0, 0, (0, 0)))
      while match.phase != 'over' and len(calls) < 2000:
        before = match
        scored = True if dice.random() < share else False
        calls += 'P' if scored else 'M'
        points += 1 if scored else 0
        match = match.judged(POINT if scored else MISS)
        told = (tuple(rules), calls)
        self.assertEqual(sum(match.totals), points, told)
        self.assertLessEqual(max(match.scores), rules.distance, told)
        ended = match.phase == 'over' or match.setNumber > before.setNumber
        reached = scored and (before.scores[before.current] + 1
                              == rules.distance)
        if reached and not rules.equalizing:
          self.assertTrue(ended, told)
        if match.phase == 'over':
          break
        self.assertEqual(match.winner, -1, told)
        first, second = match.starter, 1 - match.starter
        self.assertIn(match.innings[first] - match.innings[second],
                      (0, 1), told)
        self.assertGreaterEqual(match.best[match.current], match.run, told)
        going = scored and not ended and match.current == before.current
        self.assertEqual(match.run, before.run + 1 if going else 0, told)
        if going:
          self.assertEqual(match.innings, before.innings, told)
        elif not ended:
          self.assertEqual(match.current, 1 - before.current, told)
        if rules.innings:
          self.assertLessEqual(max(match.innings), rules.innings, told)
        if match.final:
          self.assertEqual(match.current, second, told)
        if match.needsOpening():
          self.assertEqual(match.run, 0, told)
        if match.phase == 'equalizing':
          self.assertTrue(rules.equalizing and match.final, told)
      told = (tuple(rules), calls)
      self.assertEqual(match.phase, 'over', told)
      self.assertFalse(match.final, told)
      self.assertIs(match.judged(POINT), match)
      first, second = match.setPoints if rules.sets else match.scores
      winner = 0 if first > second else 1 if second > first else 2
      self.assertEqual(match.winner, winner, told)
      atLimit = rules.innings and match.innings == (rules.innings,
                                                    rules.innings)
      self.assertTrue(max(match.scores) == rules.distance or atLimit,
                      told)
      if rules.equalizing:
        self.assertEqual(match.innings[0], match.innings[1], told)
        self.assertEqual(match.inningsTotal[0], match.inningsTotal[1],
                         told)
      if rules.sets:
        self.assertGreaterEqual(max(match.setPoints), 2 * rules.sets,
                                told)
        self.assertEqual(sum(match.setPoints), 2 * match.setNumber, told)
