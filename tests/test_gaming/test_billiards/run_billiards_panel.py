"""
RunBilliardsPanel covers the 'ShotPanel' and the 'BilliardsToolBar' as
they are laid out in each language the billiards speak, English,
Danish, French, Korean and Flemish, measured, never looked at, so it
runs with no display, and in whatever font the system gives it: in the
panel no part shown passes its margins or lies on another, whatever the
rules have it show; its last row, 'Mark', '▸▸ Fast' and 'Skip lag',
keeps to one row where the three fit and begins another where they do
not, to the pixel; with the full map on, the point struck in words has
the room its longest words need, nothing below moving as the point
does, its numbers written with the language's own decimal mark; the
panel is never allowed smaller than what it shows needs; the lag
winner's choice is worded for the game played in the language set. The
toolbar's buttons, sliders and boxes follow one another left to right,
each as wide as its words, none on another. And in the window itself,
at a lag with 'Mark' showing and with the full map on, the panel holds
all it shows in every language, also in a window made as short as it
lets itself be made; and the window grows as the panel comes to need
more than it has.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import tempfile
from pathlib import Path

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QWidget

from worQt.gaming.billiards import Phrasebook
from worQt.gaming.billiards.gui import BilliardsToolBar, BilliardsWindow
from worQt.gaming.billiards.gui import ShotPanel

from . import BilliardsWidgetTest

#  The names the window keeps its settings under.
SETTINGS = ('worQt', 'billiards')
LANGUAGES = Phrasebook.languages()
#  The languages writing a comma before a number's decimals.
COMMA = ('da', 'fr', 'nl-BE')
MARGIN = 20  # pixels the panel keeps clear at its sides
WIDTH = 320  # pixels across the panel is in the window
WRAP = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | (
  Qt.TextFlag.TextWordWrap)
#  The panel's parts that take room of their own, top to bottom.
PARTS = ('breakButton', 'passButton', 'spotFourButton', 'spotFiveButton',
         'respotButton', 'distanceButton', 'redButton', 'whiteButton',
         'yellowButton', 'lookWhiteButton', 'lookYellowButton',
         'lookRedButton', 'lookGhostButton', 'picker', 'centreButton',
         'powerSlider', 'markButton', 'fastButton', 'skipButton')
#  What the rules may have the panel show at once: keglebillard or not,
#  the choices, and whether 'Skip lag' is there.
CASES = ((False, (), True), (False, ('choose',), False),
         (False, ('spot',), False), (False, ('respot',), False),
         (True, ('distance',), True), (True, ('choose',), False),
         (True, ('red',), False))
FLOOR = 700  # pixels down the panel is at the least, whatever it shows
USUAL = 800  # pixels down the panel asks for, needing no more


def panelOf(language: str, kegler: bool) -> ShotPanel:
  """A panel as wide as the window has it, worded in 'language', for
  keglebillard if 'kegler'; never shown."""
  panel = ShotPanel()
  panel.resize(WIDTH, 848)
  panel.setKegler(kegler)
  panel.setWords(Phrasebook(language))
  return panel


def shownParts(panel: ShotPanel) -> list[QWidget]:
  """The parts of 'panel' not hidden, top to bottom."""
  parts = [getattr(panel, name) for name in PARTS]
  return [part for part in parts if not part.isHidden()]


def statusOf(language: str, times: int) -> str:
  """A status in 'language', the sandbox's said 'times' times over."""
  return ' '.join((Phrasebook(language).said('sandbox.status'),) * times)


def tallTimes(panel: ShotPanel, language: str, over: int) -> int:
  """How many times over the sandbox's status is said before 'panel',
  showing it, needs more than 'over' pixels down, in whatever font it
  has: found by saying it once more at a time, so that it needs only a
  little more. The panel is left showing that status."""
  for times in range(1, 1000):
    panel.status = statusOf(language, times)
    if panel.neededHeight() > over:
      return times
  raise AssertionError('no status makes the panel need over %d' % over)


class RunBilliardsPanel(BilliardsWidgetTest):
  """Tests for the layout of 'ShotPanel' and 'BilliardsToolBar'."""

  #  One window, spoken to in every language, and widgets never shown:
  #  offscreen some twenty seconds together on a busy machine
  #  (2026-12-24); the real display, drawing the window's scene, has
  #  not been timed.
  __time_out__ = 240.0

  #  The windows a test opened ('openWindow'), closed again by
  #  'tearDown'.
  __opened_windows__ = ()

  def setUp(self) -> None:
    """Keeps the settings the window may write in a folder of the
    test's own, put back after it, so no test here reads or writes the
    user's."""
    super().setUp()
    native, user = QSettings.Format.NativeFormat, QSettings.Scope.UserScope
    usual = Path(QSettings(*SETTINGS).fileName()).parent.parent
    folder = tempfile.TemporaryDirectory()
    self.addCleanup(folder.cleanup)
    self.addCleanup(QSettings.setPath, native, user, str(usual))
    QSettings.setPath(native, user, folder.name)
    kept = Path(QSettings(*SETTINGS).fileName())
    self.assertIn(Path(folder.name), kept.parents)

  def tearDown(self) -> None:
    """Closes the windows the test opened, a failed test's too, so
    their workers and sounds end with them."""
    opened, self.__opened_windows__ = self.__opened_windows__, ()
    try:
      for window in opened:
        window.close()
    finally:
      super().tearDown()

  def openWindow(self) -> BilliardsWindow:
    """The window, shown live, its scene loaded."""
    window = BilliardsWindow()
    self.__opened_windows__ = (*self.__opened_windows__, window)
    self.showLive(window)
    view = window.view
    self.assertTrue(self.waitUntil(lambda: view.loaded, 10000))
    return window

  def assertHeld(self, panel: ShotPanel, case: object) -> None:
    """Every part 'panel' shows lies inside its margins, above its
    bottom, and on no other part."""
    parts = shownParts(panel)
    for part in parts:
      box = part.geometry()
      told = (case, part.text if hasattr(part, 'text') else part, box)
      self.assertGreaterEqual(box.left(), MARGIN, told)
      self.assertLessEqual(box.right(), panel.width() - MARGIN, told)
      self.assertGreaterEqual(box.top(), 0, told)
      self.assertLess(box.bottom(), panel.height(), told)
    for index, part in enumerate(parts):
      for other in parts[index + 1:]:
        self.assertFalse(part.geometry().intersects(other.geometry()),
                         (case, part.geometry(), other.geometry()))

  def assertFlowed(self, panel: ShotPanel, buttons: tuple,
                   case: object) -> int:
    """'buttons' follow one another from the margin of 'panel', 8
    pixels apart, each as wide and high as its words need, one
    beginning another row at the margin only where it would pass the
    other margin; how many rows they take is returned."""
    edge = panel.width() - MARGIN
    left, top, rows = MARGIN, buttons[0].geometry().top(), 1
    for index, button in enumerate(buttons):
      box = button.geometry()
      self.assertEqual(box.size(), button.sizeHint(), (case, button.text))
      if index and left + box.width() > edge:
        self.assertGreater(box.top(), top, (case, button.text))
        left, top, rows = MARGIN, box.top(), rows + 1
      self.assertEqual((box.left(), box.top()), (left, top),
                       (case, button.text))
      left = box.right() + 9
    return rows

  def run_last_row(self) -> None:
    """The last row's buttons, '▸▸ Fast', 'Skip lag' after it at a lag
    and 'Mark' before it while another ball than the cue ball is looked
    from, share a row where they fit and begin another where the next
    would pass the panel's margin, to the pixel: in a panel made just
    wide enough for the three they share one row, and in one a pixel
    narrower 'Skip lag' begins another, in every language, whatever
    the font. At the width the window gives the panel no part passes
    the margin either way."""
    for language in LANGUAGES:
      panel = panelOf(language, False)
      fast, skip, mark = (panel.fastButton, panel.skipButton,
                          panel.markButton)
      self.assertTrue(skip.isHidden())
      self.assertFlowed(panel, (fast,), language)
      panel.setSkipAvailable(True)
      self.assertTrue(mark.isHidden())
      self.assertFlowed(panel, (fast, skip), language)
      self.assertHeld(panel, language)
      panel.chooseLook('red')
      self.assertFalse(mark.isHidden())
      self.assertFlowed(panel, (mark, fast, skip), language)
      self.assertHeld(panel, language)
      self.assertEqual(mark.geometry().top(), fast.geometry().top())
      #  The three, 8 pixels apart, between the two margins. A panel
      #  never shown hears of no resize: it is laid out again as it is
      #  told once more what it shows.
      fits = 2 * MARGIN + 2 * 8 + sum(
        button.sizeHint().width() for button in (mark, fast, skip))
      for across, rows in ((fits, 1), (fits - 1, 2)):
        panel.resize(across, 848)
        panel.setSkipAvailable(True)
        told = (language, across)
        self.assertEqual(self.assertFlowed(panel, (mark, fast, skip),
                                           told), rows, told)
      panel.resize(WIDTH, 848)
      panel.chooseLook('white')
      self.assertTrue(mark.isHidden())
      self.assertFlowed(panel, (fast, skip), language)
      panel.setSkipAvailable(False)
      self.assertFlowed(panel, (fast,), language)

  def run_hit_words(self) -> None:
    """With the full map on, the point struck in words has the room it
    needs, wrapped across the panel, in the middle and off it; nothing
    below moves as the point does (the power is clicked more often than
    read); and its numbers are written as the language writes them, a
    comma before the decimals in Danish, French and Flemish. Where a
    cushion holds the stick's butt up the words say so, to a tenth of a
    degree, in the room they have; lifted further by the player they
    say the rise alone; and the picker fills in the angle the cushion
    takes up, in its corner."""
    for language in LANGUAGES:
      panel = panelOf(language, False)
      panel.setControlsLive(True)
      places = panel.places()
      room = places['power'] - places['hitWords'] - 6
      across = panel.width() - 2 * MARGIN
      for top, side in ((0.0, 0.0), (0.25, -0.5), (-0.5, 0.25)):
        panel.picker.setHit(top, side)
        box = panel.font.metrics.boundingRect(0, 0, across, 100000, WRAP,
                                              panel.hitWords())
        self.assertLessEqual(box.height(), room, (language, top, side))
        self.assertLessEqual(box.width(), across, (language, top, side))
        self.assertEqual(panel.places(), places, (language, top, side))
      words = panel.hitWords()
      mark = ',' if language in COMMA else '.'
      self.assertIn('0%s50' % mark, words)
      self.assertIn('0%s25' % mark, words)
      self.assertEqual(words.count(mark), 3 if mark == ',' else 2, words)
      self.assertEqual(panel.phrasebook().number(0.25, 2), '0%s25' % mark)
      picker, book = panel.picker, panel.phrasebook()
      self.assertEqual(panel.riseWords(), '')
      picker.setLeast(25.8)
      self.assertTrue(picker.forced)
      self.assertEqual((panel.rise, picker.lifted), (25.8, 0.0))
      self.assertEqual(panel.riseWords(),
                       book.said('hit.cushion', '25%s8' % mark))
      forced = panel.hitWords()
      self.assertTrue(forced.endswith(panel.riseWords()), forced)
      box = panel.font.metrics.boundingRect(0, 0, across, 100000, WRAP,
                                            forced)
      self.assertLessEqual(box.height(), room, language)
      self.assertLessEqual(box.width(), across, language)
      self.assertEqual(panel.places(), places, language)
      picker.setRise(30.0)
      self.assertFalse(picker.forced)
      self.assertEqual((panel.rise, picker.least), (30.0, 25.8))
      self.assertEqual(panel.riseWords(), book.said('hit.rise', '30'))
      picker.level()
      self.assertEqual(panel.rise, 25.8)
    picker = panelOf('en', False).picker
    picker.resize(180, 180)
    arm = 0.3 * picker.faceRadius()
    lean = math.radians(10.0)
    x = int(4.0 + arm - 0.6 * arm * math.cos(lean))
    y = int(picker.height() - 5.0 - 0.6 * arm * math.sin(lean))
    ground = QWidget.grab(picker).toImage().pixelColor(x, y).name()
    self.assertNotEqual(ground, picker.ringColor.Q.name())
    picker.setLeast(25.8)
    filled = QWidget.grab(picker).toImage().pixelColor(x, y).name()
    self.assertEqual(filled, picker.ringColor.Q.name())
    spied = []
    picker.riseChanged.connect(spied.append)
    picker.setRise(10.0)
    self.assertEqual(spied, [])
    picker.setRise(40.0)
    picker.setLeast(0.0)
    picker.setRise(0.0)
    self.assertEqual(spied, [40.0, 0.0])
    with self.assertRaises(ValueError):
      picker.setLeast(-1.0)
    with self.assertRaises(ValueError):
      picker.setLeast(91.0)

  def run_least_height(self) -> None:
    """The panel is never allowed smaller than what it shows needs:
    made as small as it lets itself be made, with the full map on or
    not, every part it shows is inside it, in every language, whatever
    the rules have it show and however long the status; so too at the
    size it asks for, which is what a layout takes for its least: 700
    and 800 pixels down while that holds all, and with a status long
    enough to need more, found for the font there is, just what it
    needs."""
    taller, asking = set(), set()
    for language in LANGUAGES:
      panel = panelOf(language, False)
      for times in (2, 8, tallTimes(panel, language, USUAL)):
        panel.status = statusOf(language, times)
        for kegler, choices, skip in CASES:
          for live in (True, False):
            for look in ('white', 'red'):
              told = (language, times, kegler, choices, live, look)
              panel.setKegler(kegler)
              panel.setControlsLive(live)
              panel.showChoices(choices)
              panel.setSkipAvailable(skip)
              panel.chooseLook(look)
              needed = panel.neededHeight()
              least, asked = panel.minimumSizeHint(), panel.sizeHint()
              self.assertEqual((least.width(), asked.width()),
                               (WIDTH, WIDTH))
              self.assertEqual(least.height(), max(FLOOR, needed), told)
              self.assertEqual(asked.height(), max(USUAL, needed), told)
              for size in (least, asked):
                panel.resize(size)
                self.assertHeld(panel, told)
              if least.height() > FLOOR:
                taller.add(language)
              if asked.height() > USUAL:
                asking.add(language)
    self.assertEqual(taller, set(LANGUAGES))
    self.assertEqual(asking, set(LANGUAGES))

  def run_choice_words(self) -> None:
    """The lag winner's choice is worded for the game played, who
    breaks in three-cushion, who lays out in keglebillard, in the
    language set, whichever is set last, the game or the language."""
    for language in LANGUAGES:
      book = Phrasebook(language)
      carom = book.said('choose.break'), book.said('choose.pass')
      kegler = book.said('choose.layout'), book.said('choose.give')
      panel = panelOf(language, False)
      said = lambda: (panel.breakButton.text, panel.passButton.text)
      self.assertEqual(said(), carom)
      panel.setKegler(True)
      self.assertEqual(said(), kegler)
      panel.setWords(Phrasebook('ko' if language == 'en' else 'en'))
      panel.setWords(book)
      self.assertEqual(said(), kegler)
      panel.setKegler(False)
      self.assertEqual(said(), carom)
      panel.setChooseWords('Take', 'Give')
      self.assertEqual(said(), ('Take', 'Give'))

  def run_tool_bar(self) -> None:
    """The toolbar's buttons, then its two sliders, then its three
    boxes follow one another left to right in one row, each button and
    box as wide as its words need, none on another, in every language,
    in a game and in the sandbox; the row's words are the
    language's."""
    for language in LANGUAGES:
      book = Phrasebook(language)
      bar = BilliardsToolBar()
      bar.setWords(book)
      for mode in ('game', 'sandbox'):
        bar.showMode(mode)
        bar.resize(1920, bar.sizeHint().height())
        told = (language, mode)
        self.assertEqual(bar.resetButton.text, book.said(
          'tool.reset' if mode == 'sandbox' else 'tool.new'))
        self.assertEqual(bar.mulliganButton.isEnabled(), mode == 'sandbox')
        row = [*bar.buttons(), bar.viewSlider, bar.stepSlider,
               bar.handBox, bar.soundBox, bar.shadowBox]
        self.assertGreaterEqual(row[0].geometry().left(), 0)
        for part in row:
          box = part.geometry()
          self.assertGreaterEqual(box.top(), 0, told)
          self.assertLess(box.bottom(), bar.height(), told)
          self.assertTrue(part.text, told)
          needed = part.font.metrics.horizontalAdvance(part.text)
          self.assertGreater(box.width(), needed, (told, part.text))
        for part, after in zip(row, row[1:]):
          self.assertGreater(after.geometry().left(),
                             part.geometry().right(), told)
      self.assertEqual(bar.soundBox.text, book.said('tool.sound'))
      self.assertEqual(bar.viewSlider.text, book.said('tool.view'))

  def run_window(self) -> None:
    """In the window, a game at its lag, the panel holds all it shows
    in every language: with 'Mark' showing beside '▸▸ Fast' and 'Skip
    lag', and with the full map on, the point struck and the power
    there too; three-cushion and keglebillard; also in a window made
    as short as it lets itself be made."""
    window = self.openWindow()
    window.frameTimer.stop()
    panel = window.panel
    for kind in ('carom', 'kegler'):
      window.setKind(kind)
      window.setMode('game')
      self.assertEqual(window.match().phase, 'lag')
      for language in LANGUAGES:
        told = (kind, language)
        window.setLanguage(language)
        self.assertEqual(panel.width(), WIDTH)
        self.assertFalse(panel.skipButton.isHidden(), told)
        self.click(panel.lookRedButton)
        self.assertFalse(panel.markButton.isHidden(), told)
        self.assertHeld(panel, told)
        window.toggleFullMap()
        self.wait(20)
        self.assertTrue(panel.controlsLive())
        self.assertFalse(panel.picker.isHidden())
        self.assertHeld(panel, told)
        window.resize(window.width(), 200)
        self.wait(20)
        self.assertGreaterEqual(panel.height(),
                                panel.minimumSizeHint().height(), told)
        self.assertHeld(panel, told)
        window.toggleFullMap()
        window.resize(1560, 940)
        self.wait(20)
        self.assertHeld(panel, told)
        self.click(panel.lookWhiteButton)
    window.setLanguage('en')
    window.close()

  def run_window_grows(self) -> None:
    """The window grows as the panel comes to need more than the window
    is high: given a status long enough for that, the panel tells the
    layout, and is soon as high as all it shows needs, every part
    inside it."""
    window = self.openWindow()
    window.frameTimer.stop()
    panel = window.panel
    before = window.height()
    tallTimes(panel, 'en', before)
    needed = panel.neededHeight()
    self.assertGreater(needed, before)
    grown = lambda: panel.height() >= needed
    self.assertTrue(self.waitUntil(grown, 5000), (panel.height(), needed))
    self.assertGreater(window.height(), before)
    self.assertHeld(panel, needed)
    window.close()
