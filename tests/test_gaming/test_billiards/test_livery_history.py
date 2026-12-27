"""
TestLiveryHistory covers 'LiveryHistory', the liveries a game had one
after another: back through them and forth again; a new change forgetting
those taken back from; each game by itself; nothing to go to raising;
and no more remembered than it says.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from worQt.gaming.billiards import BallDesign, Livery, LiveryHistory

from . import BilliardsTest

MADE = Livery()
GREEN = MADE.withPrimary('table', '#1e7a3c')
GREY = GREEN.withPrimary('table', '#808080')
BARS, DOTS = BallDesign(), BallDesign.dotted()
WALNUT = Livery('kegler').withPrimary('pins', '#5f3d26')


class TestLiveryHistory(BilliardsTest):
  """
  TestLiveryHistory covers 'LiveryHistory'.
  """

  def test_back_and_forth(self) -> None:
    """Two changes are undone one by one and redone; a change made after
    one was undone forgets it."""
    history = LiveryHistory()
    self.assertFalse(history.canUndo('carom') or history.canRedo('carom'))
    history.changed('carom', MADE)
    history.changed('carom', GREEN)
    self.assertTrue(history.canUndo('carom'))
    self.assertEqual(history.undone(GREY, BARS), GREEN)
    self.assertEqual(history.undone(GREEN, BARS), MADE)
    self.assertFalse(history.canUndo('carom'))
    self.assertEqual(history.redone(MADE, BARS), GREEN)
    self.assertEqual(history.redone(GREEN, BARS), GREY)
    self.assertFalse(history.canRedo('carom'))
    self.assertEqual(history.undone(GREY, BARS), GREEN)
    history.changed('carom', GREEN)
    self.assertFalse(history.canRedo('carom'))
    self.assertEqual(history.undone(MADE, BARS), GREEN)

  def test_marks_between(self) -> None:
    """A change of the marks between two of the colours is undone and
    redone in its turn, and leaves the colours alone."""
    history = LiveryHistory()
    history.changed('carom', MADE)
    history.changed('carom', BARS)
    history.changed('carom', GREEN)
    self.assertEqual(history.undone(GREY, DOTS), GREEN)
    self.assertEqual(history.undone(GREEN, DOTS), BARS)
    self.assertEqual(history.undone(GREEN, BARS), MADE)
    self.assertFalse(history.canUndo('carom'))
    self.assertEqual(history.redone(MADE, BARS), GREEN)
    self.assertEqual(history.redone(GREEN, BARS), DOTS)
    self.assertEqual(history.redone(GREEN, DOTS), GREY)

  def test_each_game(self) -> None:
    """The games' changes are apart."""
    history = LiveryHistory()
    history.changed('carom', MADE)
    self.assertFalse(history.canUndo('kegler'))
    history.changed('kegler', Livery('kegler'))
    self.assertEqual(history.undone(WALNUT, BARS), Livery('kegler'))
    self.assertTrue(history.canUndo('carom') and history.canRedo('kegler'))
    self.assertFalse(history.canRedo('carom'))

  def test_nothing_there(self) -> None:
    """Undoing or redoing what never was raises."""
    history = LiveryHistory()
    for go in (history.undone, history.redone):
      with self.assertRaises(IndexError):
        go(MADE, BARS)

  def test_no_more(self) -> None:
    """It remembers the last changes, two hundred, and not without
    end."""
    history = LiveryHistory()
    for step in range(260):
      history.changed('carom', MADE.withPrimary('red', '#%06x' % step))
    now, count = MADE, 0
    while history.canUndo('carom'):
      now, count = history.undone(now, BARS), count + 1
    self.assertEqual((count, now.primaryOf('red')), (200, '#00003c'))
