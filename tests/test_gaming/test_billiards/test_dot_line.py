"""
TestDotLine covers the club board's line of dots, 'dotsOf', sampled
from a font for the letters the board's own glyphs cannot draw, which
needs an application but no window: no words are no columns, spaces
dark columns, Korean words lit ones within the rows asked; fewer rows
than it can draw in are refused; the font is the first there is of
those known to draw Korean well, else any Korean one; and with no
Korean font on the system it says so, once however often it is asked,
instead of drawing boxes in silence.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warnings

from worQt.gaming.billiards.gui._dot_line import DOT_ROWS, KOREAN_FONTS
from worQt.gaming.billiards.gui._dot_line import _familyAmong, dotsOf

from . import BilliardsWidgetTest


class TestDotLine(BilliardsWidgetTest):
  """Tests for 'dotsOf'."""

  def test_dot_line(self) -> None:
    """No words are no columns; spaces are dark columns; a Korean word
    is columns with dots lit, none below the rows asked, in the board's
    thirteen rows and in fewer; a longer line is more columns."""
    self.assertEqual(dotsOf(''), [])
    blank = dotsOf('   ')
    self.assertTrue(blank)
    self.assertEqual(set(blank), {0})
    for rows in (DOT_ROWS, 9, 3):
      word = dotsOf('뱅킹', rows)
      self.assertTrue(any(word))
      self.assertTrue(all(0 <= column < 2 ** rows for column in word))
    self.assertEqual(dotsOf('뱅킹'), dotsOf('뱅킹', DOT_ROWS))
    self.assertGreater(len(dotsOf('뱅킹 생략')), len(dotsOf('뱅킹')))

  def test_dot_rows(self) -> None:
    """Fewer rows than a letter can be drawn in are refused, loudly,
    whatever the words."""
    for rows in (2, 1, 0, -1):
      for text in ('뱅킹', ''):
        with self.assertRaises(ValueError) as caught:
          dotsOf(text, rows)
        self.assertIn(str(rows), str(caught.exception))

  def test_dot_font(self) -> None:
    """The line is drawn in the first of the fonts known to draw Korean
    well, else in any Korean font, the first by name; with none on the
    system it says so, a warning, and leaves the font to Qt."""
    with warnings.catch_warnings():
      warnings.simplefilter('error')
      self.assertEqual(_familyAmong(['Zzz', KOREAN_FONTS[2], 'Aaa']),
                       KOREAN_FONTS[2])
      self.assertEqual(_familyAmong(['Zzz', KOREAN_FONTS[3],
                                     KOREAN_FONTS[1]]), KOREAN_FONTS[1])
      self.assertEqual(_familyAmong(['Zzz', 'Aaa']), 'Aaa')
    with self.assertWarns(RuntimeWarning) as caught:
      self.assertIsNone(_familyAmong([]))
    self.assertIn('Korean', str(caught.warning))

  def test_dot_font_once(self) -> None:
    """With no Korean font the warning is shown once, as Python shows
    a warning by default, however often the font is asked for from one
    place, as the line asks for it at every size it tries and for
    every line drawn."""
    shown = []
    with warnings.catch_warnings():
      warnings.simplefilter('default')
      warnings.showwarning = lambda *told: shown.append(told)
      for _ in range(5):
        self.assertIsNone(_familyAmong([]))
    self.assertEqual(len(shown), 1, shown)
    self.assertIs(shown[0][1], RuntimeWarning)
    self.assertIn('Korean', str(shown[0][0]))
