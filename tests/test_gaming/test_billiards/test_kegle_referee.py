"""
TestKegleReferee covers 'KegleReferee', calling keglebillard shots as
DDBU's rules have them: a pin a white topples scores 2, red meeting
both whites 4, at most 14 together; a shot scoring nothing ends the
series without a foul; fouls score nought: a ball off the table, red
in a pocket, a pin credited to red, red from in hand striking a white
on its own half before crossing the middle line, pins twice running
without a cushion (red alone counting as one), and red three times
running without pins; each call on its paragraph, in its own words; a
fallen pin credited to no ball refused, never counted as a white's; and
the lag judged as three-cushion's, on the referee's own table, the
yellow spoken of as the marked white, a ball never reaching the far
cushion said so, the call citing DDBU's section 2, never the FFB's
article: a white touching red is its fault (2.4), not the whites
meeting (2.3).
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from worQt.gaming.billiards import Ball, CaromTable, KegleReferee
from worQt.gaming.billiards import KegleShot, KegleTable, Phrasebook
from worQt.gaming.billiards import Streak, Touch

from . import BilliardsTest

REFEREE = KegleReferee()
RED = (Touch('ball', 'red', 'white'), Touch('ball', 'red', 'yellow'))
CUSHION = (Touch('cushion', 'white', 'foot'),)


def shot(touches: tuple = (), fallen: tuple = ()) -> KegleShot:
  """A shot: its contacts, and the pins down and whom they are
  credited to."""
  return KegleShot(tuple(touches), tuple(fallen))


def fromHand(redY: float, first: tuple | None) -> KegleShot:
  """Red made from in hand, put down at 'redY' along the table, its
  first strike on a white 'first', ('crossed', the white's 'y')."""
  return KegleShot(RED, (), True, (700.0, redY), first)


class TestKegleReferee(BilliardsTest):
  """Tests for 'KegleReferee'."""

  def test_points(self) -> None:
    """A pin a white topples scores 2, red meeting both whites 4,
    both together at most 14; red meeting one white scores nothing,
    whatever cushions it and the whites meet besides, the whites
    meeting each other too, whichever is named first. Pins are called
    on 3.4, with red or without, red alone on 3.5, nothing on 7.1, each
    in its own words: the pins, red, or red and the pins."""
    book = REFEREE.book
    pins = shot(CUSHION + (Touch('ball', 'red', 'white'),),
                ((1, 'white'), (3, 'white')))
    call = REFEREE.call(pins, Streak())
    self.assertEqual((call.points, call.foul, call.pins), (4, False, 2))
    self.assertEqual((call.rule, call.red), ('3.4', False))
    self.assertEqual(call.words, book.said(
      'kegle.pins', book.counted('count.pin', 2), 4))
    call = REFEREE.call(shot(RED), Streak())
    self.assertEqual((call.points, call.red), (4, True))
    self.assertEqual((call.rule, call.pins), ('3.5', 0))
    self.assertEqual(call.words, book.said('kegle.red', 4))
    full = shot(RED + CUSHION, tuple((k, 'yellow') for k in range(5)))
    call = REFEREE.call(full, Streak())
    self.assertEqual((call.points, call.rule), (14, '3.4'))
    self.assertEqual((call.red, call.pins), (True, 5))
    self.assertEqual(call.words, book.said(
      'kegle.both', book.counted('count.pin', 5), 14))
    self.assertEqual(len({book.said('kegle.pins', 'x', 4),
                          book.said('kegle.red', 4),
                          book.said('kegle.both', 'x', 4)}), 3)
    single = REFEREE.call(shot(RED[:1]), Streak())
    self.assertEqual((single.points, single.foul), (0, False))
    self.assertEqual((single.rule, single.red, single.pins),
                     ('7.1', False, 0))
    self.assertEqual(single.streak, Streak())
    for kiss in (Touch('ball', 'white', 'yellow'),
                 Touch('ball', 'yellow', 'white')):
      cushions = (Touch('cushion', 'red', 'foot'),
                  Touch('cushion', 'yellow', 'head'), kiss)
      self.assertFalse(REFEREE.madeRed(shot(RED[:1] + cushions)), kiss)
      self.assertEqual(REFEREE.call(shot(RED[:1] + cushions),
                                    Streak()).points, 0)

  def test_fouls(self) -> None:
    """Off the table, red pocketed, a pin credited to red: fouls,
    scoring nought, whatever else the shot made."""
    for touches, fallen, rule in (
        ((Touch('off', 'yellow', ''),) + RED, (), '11'),
        (RED + (Touch('pocket', 'red', 'corner'),), (), '5.7'),
        (RED + CUSHION, ((0, 'white'), (2, 'red')), '5.8')):
      call = REFEREE.call(shot(touches, fallen), Streak())
      self.assertEqual((call.points, call.foul, call.rule), (0, True, rule))
      self.assertEqual(call.streak, Streak())
    pocketed = REFEREE.call(shot(RED + (Touch('pocket', 'white',
                                              'corner'),)), Streak())
    self.assertFalse(pocketed.foul)

  def test_in_hand(self) -> None:
    """From in hand, red must cross the middle line before it strikes
    a white, or strike one on the line or past it; from either end.
    Not from in hand, the balls as they lie, red may strike a white on
    its own half first."""
    for redY, ownHalf, line, past in ((2500.0, 1600.0, 1420.0, 1300.0),
                                      (300.0, 1000.0, 1420.0, 1600.0)):
      near = REFEREE.call(fromHand(redY, (False, ownHalf)), Streak())
      self.assertEqual((near.foul, near.rule), (True, '9.4'))
      self.assertEqual((near.points, near.streak), (0, Streak()))
      for first in ((True, ownHalf), (False, line), (False, past)):
        call = REFEREE.call(fromHand(redY, first), Streak())
        self.assertFalse(call.foul)
      lying = KegleShot(RED, (), False, (700.0, redY), (False, ownHalf))
      call = REFEREE.call(lying, Streak())
      self.assertEqual((call.foul, call.points), (False, 4), redY)
    self.assertFalse(REFEREE.call(fromHand(2500.0, None), Streak()).foul)

  def test_cushion_every_other(self) -> None:
    """Pins without a ball in a cushion are due one the next time pins
    fall; then a foul; with a cushion, or red alone between, not: red
    alone, no ball in a cushion, scores its 4 while the cushion is due,
    and a shot scoring nothing then is no foul either."""
    bare = shot((Touch('ball', 'red', 'white'),), ((0, 'white'),))
    first = REFEREE.call(bare, Streak())
    self.assertFalse(first.foul)
    self.assertTrue(first.streak.cushionDue)
    second = REFEREE.call(bare, first.streak)
    self.assertEqual((second.foul, second.rule), (True, '5.11'))
    cushioned = shot(CUSHION + (Touch('ball', 'red', 'white'),),
                     ((0, 'white'),))
    self.assertFalse(REFEREE.call(cushioned, first.streak).foul)
    between = REFEREE.call(shot(RED), first.streak)
    self.assertEqual((between.foul, between.points, between.rule),
                     (False, 4, '3.5'))
    self.assertFalse(between.streak.cushionDue)
    self.assertFalse(REFEREE.call(bare, between.streak).foul)
    nothing = REFEREE.call(shot(RED[:1]), first.streak)
    self.assertEqual((nothing.foul, nothing.rule), (False, '7.1'))

  def test_third_red(self) -> None:
    """Red a third time running without pins is a foul; pins between
    begin the count again (the user: every third shot must get pin
    points); a shot scoring nothing after two reds is no foul, only the
    series' end."""
    streak = Streak()
    for _ in range(2):
      call = REFEREE.call(shot(RED), streak)
      self.assertFalse(call.foul)
      streak = call.streak
    self.assertEqual(streak.reds, 2)
    third = REFEREE.call(shot(RED), streak)
    self.assertEqual((third.foul, third.rule, third.points),
                     (True, '5.12', 0))
    nothing = REFEREE.call(shot(RED[:1]), streak)
    self.assertEqual((nothing.foul, nothing.rule), (False, '7.1'))
    pins = REFEREE.call(shot(RED + CUSHION, ((0, 'white'),)), streak)
    self.assertFalse(pins.foul)
    self.assertEqual(pins.streak.reds, 0)

  def test_uncredited_pin(self) -> None:
    """A fallen pin credited to no ball, or to anything but the three
    balls, is refused loudly, never scored as a white's pin; a pin
    credited to red is red's foul still."""
    for credit in ('?', '', 'pin'):
      with self.assertRaises(ValueError):
        REFEREE.call(shot(CUSHION, ((0, credit),)), Streak())
      with self.assertRaises(ValueError):
        REFEREE.call(shot(CUSHION, ((1, 'white'), (0, credit))), Streak())
    both = REFEREE.call(shot(CUSHION, ((0, 'white'), (1, 'yellow'))),
                        Streak())
    self.assertEqual((both.points, both.pins), (4, 2))
    foul = REFEREE.call(shot(CUSHION, ((0, 'red'),)), Streak())
    self.assertEqual((foul.rule, foul.pins), ('5.8', 0))

  def test_lag(self) -> None:
    """The lag is three-cushion's: nearest the near cushion wins; a
    ball that never reaches the far cushion loses, said so and not as
    touching it nought times; the yellow is the marked white."""
    length = REFEREE.table.table.length
    after = (Ball('white', 1220.0, length - 100.0),
             Ball('yellow', 200.0, length - 300.0),
             Ball('red', 710.0, 710.0))
    fair = (Touch('cushion', 'white', 'foot'),
            Touch('cushion', 'yellow', 'foot'))
    self.assertEqual(REFEREE.lagCall(fair, after)[0], 'white')
    winner, words = REFEREE.lagCall(fair[:1], after)
    self.assertEqual(winner, 'white')
    self.assertEqual(words, 'White wins the lag: the marked white did '
                            'not reach the far cushion (2.4)')
    pin = fair + (Touch('pin', 'white', '0'),)
    winner, words = REFEREE.lagCall(pin, after)
    self.assertEqual(winner, 'yellow')
    self.assertEqual(words, 'The marked white wins the lag: the white '
                            'touched a pin (2.4)')
    red = fair + (Touch('ball', 'red', 'white'),)
    winner, words = REFEREE.lagCall(red, after)
    self.assertEqual(winner, 'yellow')
    self.assertEqual(words, 'The marked white wins the lag: the white '
                            'touched the red (2.4)')

  def test_lag_paragraphs(self) -> None:
    """A kegler lag cites DDBU's section 2 in every language, never the
    FFB's article: 2.1 the nearest winning, 2.3 the whites level or
    meeting on the way, whichever of them the touch names first, played
    again, 2.4 a fault, of one or of both. A white touching red is that
    white's fault (2.4), whichever of the two the touch names first,
    and not the whites meeting (2.3): the other white wins, or, faulty
    too, both lose on 2.4; the whites having met as well, in either
    naming order, it is 2.3."""
    length = REFEREE.table.table.length
    after = (Ball('white', 1220.0, length - 100.0),
             Ball('yellow', 200.0, length - 300.0),
             Ball('red', 710.0, 710.0))
    level = (after[0], Ball('yellow', 200.0, length - 100.0), after[2])
    fair = (Touch('cushion', 'white', 'foot'),
            Touch('cushion', 'yellow', 'foot'))
    pin = fair + (Touch('pin', 'white', '0'),)
    faults = pin + (Touch('cushion', 'yellow', 'left'),)
    met = fair + (Touch('ball', 'white', 'yellow'),)
    kissed = fair + (Touch('ball', 'yellow', 'white'),)
    red = fair + (Touch('ball', 'white', 'red'),)
    marked = fair + (Touch('ball', 'red', 'yellow'),)
    cases = ((fair, after, 'white', '(2.1)'), (fair, level, '', '(2.3)'),
             (pin, after, 'yellow', '(2.4)'), (faults, after, '', '(2.4)'),
             (met, after, '', '(2.3)'),
             (kissed, after, '', '(2.3)'),
             (met + pin[-1:], after, '', '(2.3)'),
             (red, after, 'yellow', '(2.4)'),
             (marked, after, 'white', '(2.4)'),
             (red + faults[-1:], after, '', '(2.4)'),
             (marked + pin[-1:], after, '', '(2.4)'),
             (red + marked[-1:], after, '', '(2.4)'),
             (met + red[-1:], after, '', '(2.3)'),
             (marked + met[-1:], after, '', '(2.3)'),
             (marked + kissed[-1:], after, '', '(2.3)'))
    for language in Phrasebook.languages():
      referee = KegleReferee(REFEREE.table, Phrasebook(language))
      for touches, lie, winner, paragraph in cases:
        won, words = referee.lagCall(touches, lie)
        self.assertEqual(won, winner, (language, paragraph))
        self.assertIn(paragraph, words, language)
        self.assertNotIn('2.1.02', words, language)
        for other in ('(2.1)', '(2.3)', '(2.4)'):
          if other != paragraph:
            self.assertNotIn(other, words, (language, touches))

  def test_lag_own_table(self) -> None:
    """The lag is measured on the referee's own table: on a shorter
    one, the winner's distance is from that table's near cushion."""
    short = KegleTable(CaromTable(2540.0))
    after = (Ball('white', 1220.0, 2440.0), Ball('yellow', 200.0, 2240.0),
             Ball('red', 710.0, 635.0))
    fair = (Touch('cushion', 'white', 'foot'),
            Touch('cushion', 'yellow', 'foot'))
    winner, words = KegleReferee(short).lagCall(fair, after)
    self.assertEqual(winner, 'white')
    self.assertEqual(words, 'White wins the lag, 70 mm from the near '
                            'cushion (2.1)')
