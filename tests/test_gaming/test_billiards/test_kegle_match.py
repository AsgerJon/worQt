"""
TestKegleMatch covers 'KegleMatch', a keglebillard match as DDBU's
rules have it: played to 200 to 800 in hundreds; the lag's winner
chooses who lays out, the first shot from the layout, red in hand, a
lag won by a ball that is neither player's raising; a
series goes on while it scores and ends on a shot scoring nothing or a
foul; red pocketed, the other plays red from in hand, a ball off the
table, from a new layout; both have as many series: the one who laid
out reaching the distance, the other plays a last series from a new
layout, a draw if he reaches it too, else a loss, a foul there ending
the match as any other shot of his that ends the series; the other
reaching it first wins at once; a series ended, at the distance too,
the next begins with a streak of its own; a shot called outside play,
at the lag, while choosing or once over, changes nothing; the average
is the points a series begun, the one under way counted, as
three-cushion's counts the inning under way; the player at the table
asking for a new layout plays from it, red in hand, his series going
on; and over many random matches, new layouts taken and declined at
random among their shots, the turn, the series, the layout, red in
hand, the last series and the winner are as the rules have them.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import random

from worQt.gaming.billiards import DISTANCES, Call, KegleCall, KegleMatch
from worQt.gaming.billiards import Match, Rules, Streak

from . import BilliardsTest


def scored(points: int) -> KegleCall:
  """A shot scoring 'points'."""
  return KegleCall(points, False, '3.4', '', False, points // 2, Streak())


def foul(rule: str) -> KegleCall:
  """A foul on 'rule'."""
  return KegleCall(0, True, rule, '', False, 0, Streak())


MISS = KegleCall(0, False, '7.1', '', False, 0, Streak())


def started(distance: int = 200) -> KegleMatch:
  """A match to 'distance', the first player laying out."""
  match = KegleMatch(('Ann', 'Bo'), distance).begun()
  return match.lagged('white').chosen(True)


def standing(match: KegleMatch) -> tuple:
  """All a match keeps but where its next shot is played from: the
  players and the distance, the phase, who plays, who laid out and who
  won the lag, the points, the series, the best ones, the series under
  way and how it stands, whether it is the last, and the winner."""
  return (match.names, match.distance, match.phase, match.current,
          match.starter, match.lagWinner, match.scores, match.series,
          match.best, match.run, match.streak, match.final, match.winner)


class TestKegleMatch(BilliardsTest):
  """Tests for 'KegleMatch'."""

  def test_distances(self) -> None:
    """Played to 200 to 800 in hundreds, nothing else."""
    self.assertEqual(DISTANCES, tuple(range(200, 900, 100)))
    with self.assertRaises(ValueError):
      KegleMatch(('Ann', 'Bo'), 250).begun()

  def test_lag_and_layout(self) -> None:
    """The lag's winner chooses; whoever lays out starts from the
    layout, red in hand; letting the other lay out, he does. A lag is
    won by the white or the marked white, 'yellow', or by neither and
    played again; any other ball raises."""
    match = KegleMatch(('Ann', 'Bo'), 300).begun()
    self.assertEqual(match.phase, 'lag')
    self.assertEqual(match.cueBall(), '')
    self.assertEqual((match.scores, match.series, match.best, match.run),
                     ((0, 0), (0, 0), (0, 0), 0))
    self.assertEqual((match.winner, match.lagWinner, match.final),
                     (-1, -1, False))
    self.assertFalse(match.layout or match.inHand)
    self.assertIs(match.lagged(''), match)
    for name in ('red', 'marked', 'nobody'):
      with self.assertRaises(ValueError):
        match.lagged(name)
    won = match.lagged('white')
    self.assertEqual((won.phase, won.lagWinner, won.current),
                     ('choose', 0, 0))
    match = match.lagged('yellow')
    self.assertEqual((match.phase, match.lagWinner, match.current),
                     ('choose', 1, 1))
    self.assertFalse(match.layout or match.inHand)
    laid = match.chosen(False)
    self.assertEqual((laid.phase, laid.starter, laid.current),
                     ('play', 0, 0))
    self.assertTrue(laid.layout and laid.inHand)
    self.assertEqual(laid.cueBall(), 'red')
    self.assertEqual((laid.lagWinner, laid.winner, laid.run), (1, -1, 0))
    own = match.chosen(True)
    self.assertEqual((own.phase, own.starter, own.current), ('play', 1, 1))
    self.assertTrue(own.layout and own.inHand)
    named = laid.named(['Cy', 'Di'])
    self.assertEqual(named.names, ('Cy', 'Di'))
    self.assertEqual(named[1:], laid[1:])

  def test_series(self) -> None:
    """A series goes on while it scores, the layout gone; a shot
    scoring nothing passes the turn, as does a foul, the foul's points
    nought; red pocketed, the other plays red from in hand; a ball off
    the table, from a new layout."""
    match = started().judged(scored(6)).judged(scored(4))
    self.assertEqual((match.current, match.run, match.scores),
                     (0, 10, (10, 0)))
    self.assertFalse(match.layout or match.inHand)
    passed = match.judged(MISS)
    self.assertEqual((passed.current, passed.run, passed.series),
                     (1, 0, (1, 0)))
    self.assertEqual(passed.best, (10, 0))
    red = match.judged(foul('5.7'))
    self.assertEqual((red.current, red.scores), (1, (10, 0)))
    self.assertTrue(red.inHand)
    self.assertFalse(red.layout)
    off = match.judged(foul('11'))
    self.assertTrue(off.layout and off.inHand)

  def test_last_series(self) -> None:
    """The one who laid out reaches the distance: the other plays his
    last series from a new layout, a draw if he reaches it too, a loss
    if not."""
    match = started(200).judged(scored(200))
    self.assertEqual((match.phase, match.current, match.final),
                     ('play', 1, True))
    self.assertTrue(match.layout)
    lost = match.judged(scored(14)).judged(MISS)
    self.assertEqual((lost.phase, lost.winner), ('over', 0))
    self.assertEqual(lost.series, (1, 1))
    drawn = match.judged(scored(150)).judged(scored(50))
    self.assertEqual((drawn.phase, drawn.winner), ('over', 2))

  def test_other_reaches_first(self) -> None:
    """The other player reaching the distance first, with as many
    series, wins at once."""
    match = started(200).judged(MISS).judged(scored(200))
    self.assertEqual((match.phase, match.winner), ('over', 1))
    self.assertEqual(match.series, (1, 1))
    self.assertIn('Bo wins', match.said())

  def test_foul_last_series(self) -> None:
    """A foul in the last series ends the match, lost short of the
    distance whatever the foul, its points nought; the scores stay."""
    last = started(200).judged(scored(200)).judged(scored(14))
    self.assertEqual((last.phase, last.final, last.current),
                     ('play', True, 1))
    for rule in ('5.7', '5.8', '9.4', '5.11', '5.12', '11'):
      over = last.judged(foul(rule))
      self.assertEqual((over.phase, over.winner), ('over', 0), rule)
      self.assertEqual((over.scores, over.series), ((200, 14), (1, 1)))
      self.assertEqual((over.run, over.final), (0, False))
      self.assertEqual(over.best, (200, 14))

  def test_streak_after_distance(self) -> None:
    """A series carries its streak from shot to shot; ended, on a miss,
    a foul or the distance, the next series begins with its own."""
    due = KegleCall(6, False, '3.4', '', False, 3, Streak(True, 2))
    match = started(200).judged(due)
    self.assertEqual((match.current, match.streak), (0, Streak(True, 2)))
    self.assertEqual(match.judged(MISS).streak, Streak())
    self.assertEqual(match.judged(foul('5.8')).streak, Streak())
    reached = KegleCall(194, False, '3.4', '', False, 97, Streak(True, 2))
    last = match.judged(reached)
    self.assertEqual((last.current, last.final, last.run),
                     (1, True, 0))
    self.assertEqual(last.streak, Streak())
    self.assertEqual(last.best, (200, 0))

  def test_outside_play(self) -> None:
    """A shot called at the lag, while the winner chooses, or once the
    match is over changes nothing; nor does the lag once it is won, nor
    the choice once it is made."""
    match = KegleMatch(('Ann', 'Bo'), 200).begun()
    self.assertIs(match.judged(scored(8)), match)
    choosing = match.lagged('yellow')
    self.assertIs(choosing.judged(scored(8)), choosing)
    self.assertIs(choosing.lagged('white'), choosing)
    self.assertIs(match.chosen(True), match)
    playing = choosing.chosen(True)
    self.assertIs(playing.chosen(False), playing)
    self.assertIs(playing.lagged('white'), playing)
    over = started(200).judged(MISS).judged(scored(200))
    self.assertEqual(over.phase, 'over')
    self.assertIs(over.judged(scored(8)), over)
    self.assertIs(over.judged(foul('11')), over)

  def test_average(self) -> None:
    """The average is the points a series begun, the series under way
    counted, as three-cushion's average counts the inning under way:
    8 points in a first series read 8 while it runs, not nought, and 24
    points in a second read 12 while it runs and once it has ended."""
    match = started()
    self.assertEqual((match.average(0), match.average(1)), (0.0, 0.0))
    match = match.judged(scored(8))
    self.assertEqual((match.series, match.current), ((0, 0), 0))
    self.assertEqual((match.average(0), match.average(1)), (8.0, 0.0))
    match = match.judged(MISS)
    self.assertEqual((match.series, match.current), ((1, 0), 1))
    self.assertEqual((match.average(0), match.average(1)), (8.0, 0.0))
    match = match.judged(scored(6))
    self.assertEqual((match.average(0), match.average(1)), (8.0, 6.0))
    match = match.judged(MISS)
    self.assertEqual((match.series, match.current), ((1, 1), 0))
    self.assertEqual((match.average(0), match.average(1)), (4.0, 6.0))
    match = match.judged(scored(8)).judged(scored(8))
    self.assertEqual((match.series, match.scores), ((1, 1), (24, 6)))
    self.assertEqual(match.average(0), 12.0)
    match = match.judged(MISS)
    self.assertEqual((match.series, match.current), ((2, 1), 1))
    self.assertEqual((match.average(0), match.average(1)), (12.0, 3.0))
    over = started(200).judged(MISS).judged(scored(200))
    self.assertEqual((over.phase, over.series), ('over', (1, 1)))
    self.assertEqual((over.average(0), over.average(1)), (0.0, 200.0))
    self.assertEqual(KegleMatch().begun().average(0), 0.0)
    carom = Match(Rules(), ('Ann', 'Bo')).begun().lagged('white')
    carom = carom.chosen(True).judged(Call(True, False, '2.2.05', '', ()))
    carom = carom.judged(Call(True, False, '2.2.05', '', ()))
    self.assertEqual((carom.current, carom.average(0)), (0, 2.0))
    kegler = started().judged(scored(2))
    self.assertEqual((kegler.current, kegler.average(0)), (0, 2.0))

  def test_new_layout(self) -> None:
    """The player at the table asking for a new layout, as red frozen
    to a ball (7.3) or lying on a pocketed white's spot (9.1) lets him,
    plays his next shot from the layout, red in hand, his series, its
    points and its streak going on; the shot after it is as any other;
    outside play, nothing changes."""
    due = KegleCall(6, False, '3.4', '', False, 3, Streak(True, 1))
    match = started().judged(due)
    self.assertFalse(match.layout or match.inHand)
    anew = match.laidAnew()
    self.assertTrue(anew.layout and anew.inHand)
    self.assertEqual(standing(anew), standing(match))
    self.assertEqual((anew.current, anew.run, anew.scores, anew.series),
                     (0, 6, (6, 0), (0, 0)))
    self.assertEqual((anew.streak, anew.phase, anew.final),
                     (Streak(True, 1), 'play', False))
    after = anew.judged(scored(4))
    self.assertFalse(after.layout or after.inHand)
    self.assertEqual((after.current, after.run), (0, 10))
    last = started(200).judged(scored(200)).judged(scored(14))
    self.assertTrue(last.laidAnew().final and last.laidAnew().layout)
    lag = KegleMatch(('Ann', 'Bo'), 200).begun()
    self.assertIs(lag.laidAnew(), lag)
    choosing = lag.lagged('white')
    self.assertIs(choosing.laidAnew(), choosing)
    over = started(200).judged(MISS).judged(scored(200))
    self.assertIs(over.laidAnew(), over)

  def test_random_matches(self) -> None:
    """Over many random matches, seeded, the match keeps what the rules
    have: a scoring shot short of the distance goes on, the layout and
    red in hand gone; any other ends the series, the next beginning
    with no points and its own streak, from a new layout after a ball
    off the table or to start the other's last series, red in hand
    after red was pocketed; the players never more than a series apart;
    over, both have as many series and the winner is whoever reached
    the distance, a draw if both did; and nothing changes after. Now
    and then the player at the table has the right to a new layout, as
    the game may give him, and takes it or plays on, at random: taken,
    the next shot is from the layout, red in hand, and nothing else of
    the match changes, asked twice as once; and all of the above holds
    of the shots after it as of any other, in a last series too."""
    dice = random.Random(7)
    rules = ('5.7', '5.8', '9.4', '5.11', '5.12', '11')
    ends = {0: 0, 1: 0, 2: 0}
    taken = declined = lastTaken = 0
    for _ in range(1500):
      lays = dice.random() < 0.5
      ball = dice.choice(('white', 'yellow'))
      match = KegleMatch(('Ann', 'Bo'), 200).begun().lagged(ball)
      match = match.chosen(lays)
      winner = 0 if ball == 'white' else 1
      starter = winner if lays else 1 - winner
      self.assertEqual((match.starter, match.current), (starter, starter))
      self.assertTrue(match.layout and match.inHand)
      shots = 0
      while match.phase == 'play':
        shots += 1
        self.assertLess(shots, 5000)
        self.assertEqual((match.winner, match.starter), (-1, starter))
        if dice.random() < 0.25:
          anew = match.laidAnew()
          self.assertTrue(anew.layout and anew.inHand)
          self.assertEqual(standing(anew), standing(match))
          self.assertEqual(anew.laidAnew(), anew)
          if dice.random() < 0.5:
            match = anew
            taken += 1
            lastTaken += 1 if match.final else 0
          else:
            declined += 1
        roll = dice.random()
        if roll < 0.55:
          points = dice.choice((2, 4, 6, 8, 10, 12, 14))
          call = KegleCall(points, False, '3.4', '', False, points // 2,
                           Streak(dice.random() < 0.5, dice.randrange(3)))
        elif roll < 0.8:
          call = MISS
        else:
          call = foul(dice.choice(rules))
        before, match = match, match.judged(call)
        player = before.current
        self.assertLessEqual(abs(match.series[0] - match.series[1]), 1)
        if match.phase != 'play':
          first, second = (score >= 200 for score in match.scores)
          self.assertTrue(first or second)
          self.assertEqual(match.winner,
                           2 if first and second else 0 if first else 1)
          self.assertEqual(match.series[0], match.series[1])
          self.assertIs(match.judged(call), match)
          ends[match.winner] += 1
        elif match.current == player:
          self.assertTrue(call.points and not call.foul)
          self.assertFalse(match.layout or match.inHand)
          self.assertEqual((match.run, match.streak, match.series),
                           (before.run + call.points, call.streak,
                            before.series))
        else:
          reached = match.scores[player] >= 200
          self.assertEqual((match.run, match.streak), (0, Streak()))
          self.assertEqual(match.series[player], before.series[player] + 1)
          self.assertEqual(match.layout, call.rule == '11' or reached)
          self.assertEqual(match.inHand,
                           match.layout or call.rule == '5.7')
          self.assertEqual(match.final, reached)
          self.assertTrue(player == starter or not reached)
    self.assertTrue(all(ends.values()), ends)
    self.assertGreater(min(taken, declined), 1000)
    self.assertGreater(lastTaken, 20)
