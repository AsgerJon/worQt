"""
The billiards' runs for the user's 'yolo' (user, 2026-11-16: "when you
want me to run something they must be functions. Just give me a tuple
of the functions and i will put them in yolo myself"): each is called
with nothing and returns an exit code, nought when all went well.
'billiardsShow' is also the one place the room is opened: 'python -m
worQt.gaming.billiards' and the Mac pack come through it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Callable

  from worQt.gaming.billiards.gui import BilliardsApp

#  The tests the billiards stand on, every test module there is
#  ('test_boot' holds the list to the folder): those opening windows,
#  'run_*', last.
BILLIARDS_TESTS = ('tests.test_gaming.test_billiards.test_carom_table',
                   'tests.test_gaming.test_billiards.test_cloth',
                   'tests.test_gaming.test_billiards.test_cushion',
                   'tests.test_gaming.test_billiards.test_carom',
                   'tests.test_gaming.test_billiards.test_kernel_loading',
                   'tests.test_gaming.test_billiards.test_stroke_lanes',
                   'tests.test_gaming.test_billiards.test_lies',
                   'tests.test_gaming.test_billiards.test_cue',
                   'tests.test_gaming.test_billiards.test_recorder',
                   'tests.test_gaming.test_billiards.test_stepped_kernels',
                   'tests.test_gaming.test_billiards.test_stepped_recorder',
                   'tests.test_gaming.test_billiards.test_stepped_trenches',
                   'tests.test_gaming.test_billiards.test_literature',
                   'tests.test_gaming.test_billiards.test_referee',
                   'tests.test_gaming.test_billiards.test_match',
                   'tests.test_gaming.test_billiards.test_shot_worker',
                   'tests.test_gaming.test_billiards.test_trails',
                   'tests.test_gaming.test_billiards.test_trenches',
                   'tests.test_gaming.test_billiards.test_unfolded',
                   'tests.test_gaming.test_billiards.test_table_shapes',
                   'tests.test_gaming.test_billiards.test_room',
                   'tests.test_gaming.test_billiards.test_descent',
                   'tests.test_gaming.test_billiards.test_table_turn',
                   'tests.test_gaming.test_billiards.test_adversary',
                   'tests.test_gaming.test_billiards.test_route_choice',
                   'tests.test_gaming.test_billiards.test_waiting',
                   'tests.test_gaming.test_billiards.test_ball_footage',
                   'tests.test_gaming.test_billiards.test_club_chair',
                   'tests.test_gaming.test_billiards.test_manikin',
                   'tests.test_gaming.test_billiards.test_neck_bones',
                   'tests.test_gaming.test_billiards.test_finger_bones',
                   'tests.test_gaming.test_billiards.test_onlooker',
                   'tests.test_gaming.test_billiards.test_room_light',
                   'tests.test_gaming.test_billiards.test_hand_picture',
                   'tests.test_gaming.test_billiards.test_dot_line',
                   'tests.test_gaming.test_billiards.test_sounds',
                   'tests.test_gaming.test_billiards.test_billiards_sounds',
                   'tests.test_gaming.test_billiards.test_kegle_table',
                   'tests.test_gaming.test_billiards.test_kegle_pin',
                   'tests.test_gaming.test_billiards.test_kegle_pins',
                   'tests.test_gaming.test_billiards.test_kegle_motion',
                   'tests.test_gaming.test_billiards.test_kegle_lane',
                   'tests.test_gaming.test_billiards.test_kegle_endings',
                   'tests.test_gaming.test_billiards.test_kegle_play',
                   'tests.test_gaming.test_billiards.test_stepped_kegle',
                   'tests.test_gaming.test_billiards.test_stepped_rehearsal',
                   'tests.test_gaming.test_billiards.test_kegle_referee',
                   'tests.test_gaming.test_billiards.test_kegle_match',
                   'tests.test_gaming.test_billiards.test_kegle_game',
                   'tests.test_gaming.test_billiards.test_outcome',
                   'tests.test_gaming.test_billiards.test_stance',
                   'tests.test_gaming.test_billiards.test_clearance',
                   'tests.test_gaming.test_billiards.test_stance_library',
                   'tests.test_gaming.test_billiards.test_formation',
                   'tests.test_gaming.test_billiards.test_ball_design',
                   'tests.test_gaming.test_billiards.test_colour_sums',
                   'tests.test_gaming.test_billiards.test_livery',
                   'tests.test_gaming.test_billiards.test_livery_history',
                   'tests.test_gaming.test_billiards.test_still_life',
                   'tests.test_gaming.test_billiards.test_itinerary',
                   'tests.test_gaming.test_billiards.test_slip_ledger',
                   'tests.test_gaming.test_billiards.test_tournament',
                   'tests.test_gaming.test_billiards.test_carom_ideas',
                   'tests.test_gaming.test_billiards.test_opponent',
                   'tests.test_gaming.test_billiards.test_kegle_opponent',
                   'tests.test_gaming.test_billiards.test_phrasebook',
                   'tests.test_gaming.test_billiards.test_boot',
                   'tests.test_gaming.test_billiards.test_pack',
                   'tests.test_gaming.test_billiards.test_pack_smoke',
                   'tests.test_gaming.test_billiards.run_billiards_map',
                   'tests.test_gaming.test_billiards.run_billiards_panel',
                   'tests.test_gaming.test_billiards.run_billiards_previews',
                   'tests.test_gaming.test_billiards.run_billiards_scene',
                   'tests.test_gaming.test_billiards.run_billiards_walk',
                   'tests.test_gaming.test_billiards.run_billiards_window',
                   'tests.test_gaming.test_billiards.run_opponent_seen',
                   'tests.test_gaming.test_billiards.run_colour_window')


def billiardsTests() -> int:
  """The 'billiardsTests' function runs the billiards' tests, each class
  in its own child process ('latest.log' has the record), those of the
  windows last, windows opening for them; nought when all passed."""
  from worQt.qtest import AppTestSuite
  return AppTestSuite().runNames(*BILLIARDS_TESTS)


def billiardsShow(filling: bool = False,
                  opened: Callable[[BilliardsApp], None] = None) -> int:
  """The 'billiardsShow' function opens the billiard room, walked first
  person (W A S D, the mouse looking), both tables in it: near one, E
  opens its menu, a game or the sandbox; at the table a right-button
  drag back strikes; in the language last chosen ('Language' in the
  menu bar). Returns the window's exit code once it closes.

  It is the one place the room is opened, whoever opens it: the window
  shown (which builds it), 'filling' the screen if asked, speaking the
  language, the room entered, and then 'opened', if handed one, called
  with the application, its event loop not yet running (the Mac pack
  asks for both: its window fills the screen, its smoke run arms
  itself)."""
  from worQt.gaming.billiards import GAMES
  from worQt.gaming.billiards.gui import BilliardsApp, savedLanguage
  from worQt.gaming.billiards.gui import savedBallDesign, savedOpening
  from worQt.gaming.billiards.gui import savedLiveries
  from worQt.gaming.billiards.gui import savedOpponent, savedPhysics
  from worQt.gaming.billiards.gui import savedRules
  with BilliardsApp(*sys.argv) as app:
    app.window.show()
    if filling:
      app.window.showMaximized()
    app.window.setLanguage(savedLanguage())
    app.window.setOpponent(savedOpponent())
    app.window.setRules(savedRules())
    app.window.resumePhysics(savedPhysics())
    app.window.setOpening(savedOpening())
    for game in GAMES:
      app.window.setBallDesign(savedBallDesign(game), game)
    for livery in savedLiveries():
      app.window.setLivery(livery)
    app.window.enterRoom()
    if opened is not None:
      opened(app)
  return app.returnCode


def mainBilliards() -> int:
  """The 'mainBilliards' function opens the billiard room, no tests
  first ('billiardsTests' runs them), as 'mainSpace' does the space.
  Returns the window's exit code."""
  return billiardsShow()
