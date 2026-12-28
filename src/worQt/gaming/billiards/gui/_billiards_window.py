"""
BilliardsWindow subclasses 'MainWindow' and is three-cushion in 3D: a
game kept and refereed by the FFB's rules, or a sandbox to try shots in.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import json
import math
import random
import time
import traceback
from contextlib import suppress
from typing import TYPE_CHECKING

import numpy
from PySide6.QtCore import QDir, QLocale, QPoint, QSettings, Qt, QTimer
from PySide6.QtGui import QActionGroup, QColor, QKeySequence, QShortcut
from PySide6.QtGui import QVector3D
from PySide6.QtWidgets import QMenu
from worktoy.core.sentinels import THIS
from worktoy.desc import AttriBox

from ....windows import MainWindow
from .. import Ball, Cue, Match, Motion, Recorder, Recording, Referee
from .. import KegleCall, KegleGame, KegleMatch, KegleMotion
from .. import KegleRecorder, KegleReferee
from .. import KegleShot, KegleTable, PinField, Rules, Shot, ShotWorker
from .. import BallDesign, Clearance, Descent, Formation, Outcome
from .. import Stance
from .. import GAMES, MARK_COUNTS, Livery
from .. import CODES
from .. import LEVELS, Deliberation, Skill
from .._kegle_motion import flingOf
from .._phrasebook import ENGLISH, Phrasebook
from .. import Room, Streak, Trails, Trenches, Unfolded
from .. import SteppedKegleMotion, SteppedKegleRecorder
from .. import SteppedMotion, SteppedRecorder, SteppedTrenches
from .._carom_table import isParked
from . import BilliardsSounds, BilliardsToolBar, ColourWindow
from . import ShotPanel, TableView
from ._opponent_presence import OpponentPresence
from ._mark_panel import MARK_WORDS, SHAPE_WORDS, SIZE_WORDS
from . import FOLLOW_SECONDS, STROKE_MOST, UnfoldedMap, cueBackAt
from ....utils import Color
from .._colour_sums import contrastOf, readableOf
from ._dot_line import DOT_ROWS, dotsOf

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from typing import Callable

  from PySide6.QtGui import QCloseEvent

  from .. import Call


#  How near, in mm, a ball's middle stays to where it comes to rest for it
#  to lie still, if spinning in place.
_STILL_WITHIN = 0.01
#  How many times at most balls stopped by a cut shot are moved clear of
#  the cushions and of each other ('BilliardsWindow._laidStill'): each
#  time halves what a ball held against a cushion is still pressed by.
_FREEING = 64
#  s of his own before the opponent's tip meets the ball that the worker
#  is asked for the shot ('BilliardsWindow._foretell'); and before a ball
#  is off the table that the player steps back to see it fall. CHOICES.
_FORETOLD = 1.0
_FALL_SEEN = 0.7
#  Where the language chosen is kept between runs ('savedLanguage').
_SETTINGS = ('worQt', 'billiards')
#  The property under which each of worQt's menus and actions carries
#  the English title it was made with ('BilliardsWindow._wordMenus').
_ENGLISH_TITLE = 'englishTitle'
#  What the club board shows beside a player for the ball he plays, in
#  each game, while the ball has the colour it was made in: the ball's
#  colour and the colour of his figures. The ground both boards are dark
#  with, the lighter of the two; how plainly figures must show on it at
#  least ('contrastOf'), and a ball's disc without a rim; the colours the
#  points are written in on a ball, dark or pale; and the dot the marked
#  white wears.
_BOARD_COLOURS = {'carom': {'white': ('#f2ecd9', '#f6f0e4'),
                            'yellow': ('#f5b21b', '#ffad2a')},
                  'kegler': {'white': ('#f2ecd9', '#f6f0e4'),
                             'yellow': ('#e9e6df', '#ffad2a')}}
_BOARD_GROUND = '#15181c'
_FIGURES_SHOW, _BALLS_SHOW = 4.5, 1.8
_INKS = ('#15181c', '#f6f0e4')
_MARKED_DOT = '#101010'
#  The phrase that names each game's colours in the menu 'Colours'.
_COLOURS_WORDS = {'carom': 'colours.carom', 'kegler': 'colours.kegler'}
#  How the status tells the player at the table of a keglebillard game
#  of his right to a new layout, by the paragraph of DDBU's rules that
#  gives it ('KegleGame.layoutRight'): red frozen to a ball, or a white
#  waiting in its pocket while red lies on its spot.
_LAYOUT_STATUS = {'7.3': 'status.frozen', '9.1': 'status.waiting'}


class BilliardsWindow(MainWindow):
  """
  BilliardsWindow subclasses 'MainWindow' and is three-cushion in 3D:
  the table, 'view'; the 'toolBar' above; the 'panel' beside, where shots
  are set up and the game kept.

  In a 'game' the players lag for the break, both shooting at once,
  white's shot set first; the winner chooses who breaks, from spot 4 or
  5; each shot is called by the 'referee', the FFB's Code sportif
  carambole, and kept by the 'match': a point plays on, a miss or a foul
  passes the turn, a ball off the table is respotted, the equalizing
  inning and the next set start from the starting position. While the
  balls lie as a game opens, 'Left spot' and 'Right spot' lay the cue
  ball on spot 4 or 5, left or right of the head spot as the player
  breaking sees it; the side chosen is kept for the openings to come,
  and in the sandbox 'Reset' lays the opening for the cue ball chosen.
  In the
  'sandbox' any ball may be struck from anywhere, each shot still
  called; 'Mulligan' takes the last shot back, the balls as they were
  before it and its mark as it was; 'Move balls' lets a drag on the
  cloth put them anywhere. When the cue
  ball rests frozen to another, 'Respot' puts the two back on their
  spots (2.2.07-E).

  The game played is three-cushion or keglebillard ('setKind', the
  toolbar's 'Three-cushion' and 'Kegler'), each with a game loop of its
  own. Keglebillard's ('kegleGame', 'KegleGame') lags as three-cushion
  does, the lag called by its own referee, citing DDBU's section 2; the
  winner lays out or lets the other ('Lay out'); red is the
  cue ball, in hand at the layout and after it went into a pocket, put
  down by a drag within a quarter of either short cushion ('Place
  red'); the pins are set up on their spots again as soon as a shot's
  balls rest (the user: they respawn before each shot); each shot is
  called by keglebillard's referee, the series going on while it
  scores, to the distance chosen before the lag ('To 400': 200 to 800).
  A white gone into a pocket while red lies on its spot waits there,
  off the table, shown sunk in its hole, until a shot has freed the
  spot (DDBU 9.2): meanwhile it is neither looked from nor marked
  against, nor struck where the sandbox has it the cue ball, and in the
  sandbox a drag taking red off the spot brings it back. While red
  lies so (9.1), or rests frozen to a ball (7.3), the player at the
  table of a game may ask for a new layout ('layoutRight'): the lag
  winner's two buttons then say 'New layout' ('layAnew': the whites on
  their spots, red in hand, his series going on) and 'Play on'
  ('playOn': the choice put away while the balls lie so), the status
  saying why; a stroke plays on as well.
  A debug, the menu 'Debug', 'Fling pins', or F8 (the user: to see a pin
  go over a cushion at will): on, a click on a pin sends it flying over
  the nearest cushion, where it evaporates ('flingPin'), the game
  untouched.

  The stroke (the user) is a spring: pressing the right button on the
  view and pulling the mouse back towards the player draws the cue back,
  the further the harder, the speedometer over the ball showing how
  hard; letting the button go strikes the cue ball at once that hard
  ('pullPressed', 'pullMoved', 'pullReleased', 'springSpeed',
  'strikeAt'); pushed back to where it was pressed first, nothing is
  struck; a left click or Escape meanwhile calls it off ('cancelStroke').
  It is the only way a shot is made (the user); pressed while no shot
  may be struck, a barrier shows over the ball ('TableView.
  flashBarrier'). The panel's point struck and power may be set there
  only while the full map shows (the user: in the regular view they show
  what is set, by the keys and the pull, output only).
  Each shot starts from the middle of the ball, the point struck
  centred again as the last one's balls rest.

  The next shot may be set up before all rest (the user): once the
  ball it is played with lies where it stays, still or only spinning in
  place, the shot's outcome is settled as a player at the table sees it
  (the user: no ball moving towards a goal, a carom or the pins;
  'Outcome': no ball meeting a ball or a pin, nor going into a pocket,
  any more, the pins counted as they end, and no ball heading at a
  ball, a standing pin or a pocket from then on), and the balls are to
  be played as they will lie, the game is kept, the view comes back
  from watching the shot to turn round that ball, and the aim, the
  point struck, the power and the stroke's pull may be set while the
  others roll on ('settingUp'); a stroke begun before every ball rests
  is refused, a barrier shown over the ball. A shot whose outcome is
  open to its end is kept as all rest.

  As the view comes back to the cue ball after a shot, so early or as
  all rest, in a game and in the sandbox, the camera is turned to a
  first aim (the user), only its heading, from the balls as they will
  lie: at the nearest other ball no pin is in the way of, or, every
  ball barred, past the pins ('Stance', '_aimFirst'). Where the rules
  turn the camera to the foot, at a lag, an opening or a new layout,
  that holds; red in hand, a pin flung, a mulligan and a replay leave
  the player his own heading.

  While the balls rest, the camera turns round the ball looked from,
  the cue ball unless another is chosen or tapped, and a faint line
  shows the aim; the stroke strikes the cue ball with the 'cue', held
  level, the way the camera faces, at the point the panel says, the line
  the longer and warmer the harder the shot. Looking from
  another ball is a dry run on it: 'Mark' leaves a ghost of the cue ball
  where it must meet that ball to send it along the line, there until
  the next shot or the balls are laid anew.
  Looking from the ghost, the camera stands at it facing the way the cue
  ball leaves the marked ball after the hit, square to the line of
  their middles, without spin: turning the view chooses that way and
  moves the ghost round the ball to the hit that gives it; it stays
  where it is left. 'Top view' shows the view from above instead of
  the camera's, the corner hidden; 'Unfolded' shows, beside the table,
  the map of it unfolded, every cushion a mirror into a copy of it, the
  balls in every copy, and, while a shot is aimed from the cue ball, the
  arc of its English across them, a guide for choosing enough; 'Full
  map' shows the same, 7 by 7 tables centred on the table, instead of
  the table, the arc ending where it first meets a ball and fanning out
  there into the ways the two may go, crowded where likely; 'Field of
  view' sets how much the camera takes in. The keys A and D turn the aim
  left and right, W and S tilt the camera up over the ball and down to
  the cloth (Q, D, Z and S in French and Flemish, AZERTY's places:
  'aimKeys'), 'Aim step' degrees a press, held to keep on; the arrow keys
  move the point struck, up and down for follow and draw, left and
  right for English, '__spin_step__' of the radius a press, held to keep
  on; End takes the middle again. Page Up and Page Down, or R and F,
  lift and lower the butt of the cue (the user: cue inclination),
  '__rise_step__' degrees a press, from level to '__rise_most__'; Home
  lays it level ('raiseBy', 'levelCue'). Struck off the middle with the
  butt up the ball spins about its own way and the cloth bends it: the
  trench shows the bend, the panel says the rise with the point struck,
  and the cue drawn during a pull leans as far. Each new shot begins
  neutral, the point the middle and the cue level ('_neutral').

  THE CUE RESPECTS THE CUSHIONS (the user: "if the cue ball is near
  the cushion and a shot happens perpendicularly from the cushion, the
  horizontal cue can impact only at the top of the cue ball. To make a
  'center' shot in this position, the cue would have to be inclined").
  The stick must pass over the cushion and rail behind the cue ball,
  so its butt is lifted at least as far as that takes for the point
  struck and the aim ('leastRise', 'Clearance'): the point stays the
  player's, the rise is what gives. 'Level' is as level as the rail
  lets the stick lie, a degree or two in the open, some twenty-five
  for the middle of a ball frozen to the cushion behind it, next to
  nothing for its top. Every stroke shown or struck is lifted so
  ('_laidRise'): the stick drawn, the trench, the maps and their
  previews, the hand, the shot itself, the computer's too. The view
  and the panel say 'over the cushion' where the cushion is what holds
  the butt up; R lifts from where the stick lies.

  A shot is made only by the stroke (the user). One struck otherwise,
  by 'shoot' (tests), is watched from above, the last shot's trails gone
  and the hand behind the cue ball, its cue following through as it
  meets the ball ('cueBackAt', drawn back the further the harder,
  'backswingOf'); once all rest the view is as it was, unless the
  player chose one meanwhile.
  TWO ENGINES play both games (the user: "a selector between physics
  engine"; "let's expand the simulation to cover the kegler game as
  well!"), chosen for both at once in the menu 'Physics' ('setPhysics',
  one of 'PHYSICS'): the one there was before, 'Motion', and the new
  simulation, the research's table stepped through time
  ('SteppedMotion'), with keglebillard's pins and pockets
  ('SteppedKegleMotion'). 'engine' returns the one chosen, and all that
  plays or foretells a stroke is asked of it: the stroke, the trenches,
  the maps' ways, the strokes the computer imagines. How things lie,
  what touches what, is the same for both. A stroke under way plays out
  by the engine it was struck in. The new one is compiled and played in
  the workers' processes, here only should one be gone: one of the maps'
  makes it ready, for each game by itself, the status saying so till it
  is ('_readyPhysics'), so no stroke of the other waits for it; its
  trenches come from the 'worker', a frame after the aim
  ('_steppedTrenches'). Should it not be there to be had, its data file
  gone, the engine as before plays on and the status says so.

  THE COMPUTER, chosen in the menu 'Opponent', plays the second player's
  ball ('setOpponent'). Its process is started and made ready while it
  has nothing to think out ('_readyOpponent'), and it begins to think
  from the moment the player could set up his own next shot, the balls
  it does not play rolling on still ('_computerTurn', '_nextLie'): of the
  balls as they will come to lie, so its stroke is the one it would have
  come to with all at rest; not where red comes in hand or the balls are
  laid anew. It strikes only once all rest, its aim shown a beat first.
  Another opponent or engine meanwhile has it think anew, a new game or
  leaving the game drops it. No frame waits for any of it.

  A BALL OFF THE TABLE, as the new simulation has it go at the hardest
  strokes, falls to the room's floor, is heard striking it and lies there
  till it is put back ('Descent'): for the eye and the ear alone, all else
  here having it laid aside as soon as it left; only the shot shown lasts
  till it lies. The referee has it put back in a game, and the sandbox
  likewise, so that none is lost.

  A shot struck is played at once by the 'worker', in a process of its
  own, and streams back sampled as 'Recorder' has it; the window shows
  it as it comes, every 16 ms by as long as has passed, at most 50 ms,
  five times as far while the panel's '▸▸ Fast' is held ('playRate'),
  winding up and whirring meanwhile,
  waiting where it has not come yet. 'advance' shows it so much further
  at once; 'finish' shows it played out. The call is shown the moment
  it is known, a point at the touch making it ('Referee.decidedAt'),
  and the game kept once all rest. 'Replay' shows the last shot again,
  then the balls as they lie, until the game, the mode or the kind it
  was played in is left. A shot stopped before it is played out, by a
  new game, another mode or kind, a mulligan or the room, is let go, the
  balls at rest as before it unless laid anew. One the engine cuts at
  its limit, the balls still moving, ends with them stopped where they
  lie ('_laidStill'); one it cannot play at all, or one played that
  the referee cannot call, is let go, the board saying so, what was
  raised raised once ('_shotFailed'). What stops a shot, a new game,
  another mode or kind, a mulligan or the room, also lets go of a ball
  held in a drag ('Move balls', 'Place red'), as switching the drag
  off does: the button let go later lets go of nothing. So do E's menu
  as it comes up, taking that button's release ('useAsked'), and a
  click on 'Replay', which tells the button is up ('replay').

  Seen from above, in the corner or filling the view, the shot is drawn
  on the cloth as it goes, as a broadcast draws it: each ball's way in
  its colour, ball 1's boldest, faint balls where those that moved set
  off, and, while the toolbar's 'Hand' is ticked, a gloved hand holding
  the cue behind ball 1. It stays until the next shot, or until the balls
  are laid anew; a replay draws it again.

  The club boards over the tables ('boards', the user) show the game as
  it stands, each player beside the ball he plays, and on their line
  what was last said ('_say'): a shot's call, a lag skipped, a shot not
  played, until the game, the mode or the kind it was said in is left;
  at a lag, one to be played again or not played says so there until
  white's shot is set for the new one, the line then, as while nothing
  was said, the status telling who sets his shot.
  Walking in, before any table is sat down to, both boards are free.

  Each game has all its colours to itself ('Livery', the user: "*one*
  menu for all colours for each game"), chosen in a window of their own
  beside this one, 'colours', the menu 'Colours' opens it: he plays on
  meanwhile. A colour dragged there shows wherever it is used at once
  ('setLivery') and is kept as it is let go ('chooseLivery'); changing
  the game changes the window's to that game's. Walking the room, where
  both tables stand, the menu has the colours of either
  ('coloursGame').

  The window speaks the language set ('setLanguage', the user) and says
  again in it what it said in the one before and still shows.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Class Variables
  __app_name__ = 'Three-cushion'
  __start_size__ = 1560, 940
  __frame_ms__ = 16  # between two frames
  __stroke_lead__ = 1.0  # s the drawn cue swings before it meets the ball
  __pull_least__ = 20.0  # px the mouse is pulled back before it counts
  __pull_reach__ = 400.0  # px pulled back for the panel's most power
  __spin_step__ = 0.05  # share of the radius an arrow key moves the hit
  __rise_step__ = 1.0  # degrees a key lifts or lowers the cue's butt
  __rise_most__ = 80.0  # degrees the butt may be lifted at the most
  __fast_rate__ = 5.0  # times as fast a shot is shown, played fast
  __fast_heard__: bool = False
  __preview_key__: tuple | None = None
  __preview_fault__: tuple | None = None
  __preview_recordings__: list | None = None
  __preview_runs__: list | None = None
  __preview_rate__ = 250.0  # samples a second of a map's engine way
  __longest_frame__ = 0.05  # s a frame moves the balls on at most

  #  Private Variables
  __frame_clock__: float | None = None
  __window_mode__: str = 'game'
  __window_match__: Match | None = None
  __shot_record__: dict | None = None
  __shot_recording__: Recording | None = None
  __struck_balls__: tuple | None = None
  __before_balls__: tuple | None = None
  __play_recorder__: object = None
  __stay_put__: bool = False
  __flinging__: bool = False
  __fling_action__: object = None
  __fling_rise__ = 2000.0  # mm/s a flung pin is sent up (debug)
  __fling_tumble__ = 12.0  # rad/s a flung pin is set tumbling (debug)
  __shot_verdict__: tuple | None = None
  __play_time__: float = 0.0
  __play_kind__: str = ''
  __replay_balls__: tuple | None = None
  __mark_place__: tuple | None = None
  __mark_ball__: str = ''
  __mulligan_mark__: tuple | None = None
  __lag_first__: tuple | None = None
  __mulligan_balls__: tuple | None = None
  __grabbed_ball__: str = ''
  __rest_clock__: float | None = None
  __shot_trails__: Trails | None = None
  __opening_spot__: int = 4
  __overhead_before__: bool | None = None
  __stroke_start__: float | None = None
  __game_kind__: str = 'carom'
  __kegle_game__: KegleGame | None = None
  __layout_declined__: tuple | None = None
  __placing_red__: bool = False
  __stroke_most__: float = 0.0
  __pull_press__: tuple | None = None
  __pull_back__: float = 0.0
  __pull_power__: float = 2.0
  __pull_armed__: bool = False
  __stay_down__: bool = False
  __pull_drawn__: float = 0.0
  __whole_before__: tuple | None = None
  __early_setup__: bool = False
  #  The balls that went off the table in the shot shown, by name, each
  #  the way it falls to the room's floor ('Descent').
  __shot_descents__: dict | None = None
  __early_at__: tuple | None = None
  __glide_back__: tuple | None = None
  __shot_history__: list | None = None
  __aimed_early__: bool = False
  __minimap_menu__: QMenu | None = None
  __use_menu__: QMenu | None = None
  __board_said__: object = None
  __held_item__: str = 'cue'
  __inventory_open__: bool = False
  __board_tone__: str = 'neutral'
  __language_book__: Phrasebook = ENGLISH
  __language_actions__: dict | None = None
  __language_menu__: QMenu | None = None
  __opponent_menu__: QMenu | None = None
  __opponent_actions__: dict | None = None
  #  How a three-cushion game opens (the user: the Korean broadcasts'
  #  opening as the default): 'fixed', the FFB's spots, red first, as a
  #  window opened by itself has it; 'told', a formation of the nine
  #  spots told beforehand, as the entries set it ('savedOpening'); or
  #  'drawn' from the nine spots for each match. The formation told,
  #  the one the user showed unless another is; and the one in use.
  __opening_kind__: str = 'fixed'
  __opening_told__: Formation | None = None
  __opening_formation__: Formation | None = None
  __opening_menu__: QMenu | None = None
  __opening_actions__: dict | None = None
  #  The rule book three-cushion is judged by (the user: "Have the
  #  French rules be the default with Danish as an option"), one of
  #  'CODES', and the menu 'Rules'.
  __rules_code__: str = 'ffb'
  __rules_menu__: QMenu | None = None
  __rules_actions__: dict | None = None
  #  The engine both games are played by (the user: "a selector
  #  between physics engine"), one of 'PHYSICS', and the menu 'Physics';
  #  the new engine once it is asked for; the games it is ready for,
  #  compiled, the one a worker is asked to make it ready for, empty for
  #  none, and whether it was asked for and is not to be had;
  #  whether the status is said to say so of it ('_physicsWords'); the
  #  trenches asked of the worker and not come yet, the shot and the
  #  balls, and those that came last, with what they were asked for.
  __physics_code__: str = 'classic'
  __physics_menu__: QMenu | None = None
  __physics_actions__: dict | None = None
  __stepped_motion__: SteppedMotion | None = None
  __physics_ready__: frozenset = frozenset()
  __physics_asked__: str = ''
  __physics_lacking__: bool = False
  __physics_said__: bool = False
  __trench_asked__: tuple | None = None
  __trench_shown__: tuple | None = None
  #  The menu 'Balls' (the user: marks to choose), its actions by
  #  phrase, and the menu 'Colours', what it opens and what it undoes.
  __balls_menu__: QMenu | None = None
  __balls_actions__: dict | None = None
  __colours_menu__: QMenu | None = None
  __colours_actions__: dict | None = None
  __defaults_action__: object = None
  __colours_game__: str = ''  # the one chosen in the room, if any
  #  The computer opponent (the user: "An AI opponent"): its level, a
  #  name in 'LEVELS', empty while the second player is a person; the
  #  hand it plays with, if another than its level's (tests); what it
  #  is thinking out (the balls asked for, done, planned); its answer,
  #  the balls it is for and from when it is to be struck, 'None' while
  #  it has not been shown yet; the seed of its next deliberation, drawn
  #  at random the first time if not given; and what its process was last
  #  made ready for: the game, the engine and the level.
  __computer_level__: str = ''
  __computer_skill__: Skill | None = None
  __computer_asked__: tuple | None = None
  __computer_answer__: tuple | None = None
  __computer_seed__: int | None = None
  __computer_ready__: tuple | None = None
  __computer_striking__: bool = False
  __aim_locked__: bool = False
  #  Whether the shot shown is the computer's own stroke; the balls as it
  #  strikes them and what has come of the shot, played by the worker
  #  beforehand ('_foretell'); the
  #  opponent seen at the table ('OpponentPresence'); how many times as
  #  fast as a person he goes while 'Fast' is held (MINE); and always
  #  (tests: quick, or not at all).
  __computer_shot__: bool = False
  __foretold__: tuple | None = None
  __opponent_presence__: OpponentPresence | None = None
  __hurry_rate__ = 3.0
  __turn_rate__: float = 1.0
  __debug_menu__: QMenu | None = None

  #  Public Variables
  toolBar = AttriBox[BilliardsToolBar](THIS)
  view = AttriBox[TableView](THIS)
  unfoldedMap = AttriBox[UnfoldedMap](THIS)
  fullMap = AttriBox[UnfoldedMap](THIS)
  panel = AttriBox[ShotPanel](THIS)
  colours = AttriBox[ColourWindow](THIS)
  frameTimer = AttriBox[QTimer](THIS)
  motion = AttriBox[Motion]()
  cue = AttriBox[Cue]()
  worker = AttriBox[ShotWorker]()
  opponentWorker = AttriBox[ShotWorker]()
  previewer = AttriBox[ShotWorker]()
  previewerLow = AttriBox[ShotWorker]()
  previewerHigh = AttriBox[ShotWorker]()
  sounds = AttriBox[BilliardsSounds]()
  moving = AttriBox[bool](False)
  playing = AttriBox[bool](False)
  overhead = AttriBox[bool](False)
  unfolded = AttriBox[bool](False)
  fullShown = AttriBox[bool](False)
  callShown = AttriBox[bool](False)
  ghosting = AttriBox[bool](False)
  turnLeftKey = AttriBox[QShortcut](THIS)
  turnRightKey = AttriBox[QShortcut](THIS)
  tiltUpKey = AttriBox[QShortcut](THIS)
  tiltDownKey = AttriBox[QShortcut](THIS)
  spinUpKey = AttriBox[QShortcut](THIS)
  spinDownKey = AttriBox[QShortcut](THIS)
  spinLeftKey = AttriBox[QShortcut](THIS)
  spinRightKey = AttriBox[QShortcut](THIS)
  centreKey = AttriBox[QShortcut](THIS)
  raiseKey = AttriBox[QShortcut](THIS)
  lowerKey = AttriBox[QShortcut](THIS)
  levelKey = AttriBox[QShortcut](THIS)
  cancelKey = AttriBox[QShortcut](THIS)
  useKey = AttriBox[QShortcut](THIS)
  room = AttriBox[Room]()
  walking = AttriBox[bool](False)
  satDown = AttriBox[bool](False)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PARENT METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def initUI(self, ) -> None:
    """The 'initUI' method lays the window out, sizes it, begins a game
    and starts the frames."""
    layout = self.baseLayout
    layout.addWidget(self.toolBar, 0, 0, 1, 3)
    layout.addWidget(self.view, 1, 0)
    layout.addWidget(self.fullMap, 1, 0)
    layout.addWidget(self.unfoldedMap, 1, 1)
    layout.addWidget(self.panel, 1, 2)
    layout.setRowStretch(1, 1)
    layout.setColumnStretch(0, 1)
    layout.setColumnStretch(1, 0)
    layout.setColumnStretch(2, 0)
    self.unfoldedMap.hide()
    self.fullMap.unfolded = Unfolded(self.view.table, 3, 3)
    self.fullMap.fanned = True
    self.fullMap.hide()
    layout.setHorizontalSpacing(0)
    layout.setVerticalSpacing(0)
    layout.setContentsMargins(0, 0, 0, 0)
    MainWindow.initUI(self)
    self.setWindowTitle(self.__app_name__)
    self.resize(*self.__start_size__)
    self.setMode('game')
    self.__frame_clock__ = None
    self.frameTimer.start(self.__frame_ms__)
    self._warmWorker()
    self.sounds.start(QDir.tempPath())

  def initLogic(self, ) -> None:
    """The 'initLogic' method wires the buttons, the panel, the cloth,
    the frames and the menu."""
    bar, panel, view = self.toolBar, self.panel, self.view
    bar.caromButton.clicked.connect(lambda: self.setKind('carom'))
    bar.kegleButton.clicked.connect(lambda: self.setKind('kegler'))
    bar.gameButton.clicked.connect(lambda: self.setMode('game'))
    bar.sandboxButton.clicked.connect(lambda: self.setMode('sandbox'))
    bar.resetButton.clicked.connect(self.newGame)
    bar.mulliganButton.clicked.connect(self.mulligan)
    bar.replayButton.clicked.connect(self.replay)
    bar.topButton.clicked.connect(self.toggleOverhead)
    bar.mapButton.clicked.connect(self.toggleUnfolded)
    bar.fullButton.clicked.connect(self.toggleFullMap)
    bar.soundBox.toggled.connect(self._soundToggled)
    self.unfoldedMap.aimDragged.connect(self.aimFromMap)
    self.fullMap.aimDragged.connect(self.aimFromMap)
    bar.viewSlider.quantityChanged.connect(view.setFieldOfView)
    panel.powerSlider.quantityChanged.connect(
      lambda *_: view.setAimSpeed(panel.speed))
    bar.moveButton.clicked.connect(self.toggleMoving)
    bar.handBox.toggled.connect(view.setHandShown)
    bar.shadowBox.toggled.connect(view.setShadowShown)
    view.pinTapped.connect(self.flingPin)
    panel.markAsked.connect(self.markAlongCamera)
    panel.cueChanged.connect(self._cueChanged)
    panel.lookChanged.connect(self._lookChanged)
    panel.picker.riseChanged.connect(self._showRise)
    keys = ((self.turnLeftKey, 1.0, 0.0), (self.turnRightKey, -1.0, 0.0),
            (self.tiltUpKey, 0.0, -1.0), (self.tiltDownKey, 0.0, 1.0))
    for shortcut, yaw, pitch in keys:
      shortcut.setAutoRepeat(True)
      shortcut.activated.connect(self._stepper(yaw, pitch))
    self._bindAimKeys()
    spins = ((self.spinUpKey, Qt.Key.Key_Up, 1.0, 0.0),
             (self.spinDownKey, Qt.Key.Key_Down, -1.0, 0.0),
             (self.spinLeftKey, Qt.Key.Key_Left, 0.0, -1.0),
             (self.spinRightKey, Qt.Key.Key_Right, 0.0, 1.0))
    for shortcut, key, top, side in spins:
      shortcut.setKey(QKeySequence(key))
      shortcut.setAutoRepeat(True)
      shortcut.activated.connect(self._spinner(top, side))
    self.centreKey.setKey(QKeySequence(Qt.Key.Key_End))
    self.centreKey.setAutoRepeat(False)
    self.centreKey.activated.connect(self.centreHit)
    lifts = ((self.raiseKey, Qt.Key.Key_PageUp, Qt.Key.Key_R, 1.0),
             (self.lowerKey, Qt.Key.Key_PageDown, Qt.Key.Key_F, -1.0))
    for shortcut, key, letter, steps in lifts:
      shortcut.setKeys((QKeySequence(key), QKeySequence(letter)))
      shortcut.setAutoRepeat(True)
      shortcut.activated.connect(self._lifter(steps))
    self.levelKey.setKey(QKeySequence(Qt.Key.Key_Home))
    self.levelKey.setAutoRepeat(False)
    self.levelKey.activated.connect(self.levelCue)
    self.cancelKey.setKey(QKeySequence(Qt.Key.Key_Escape))
    self.cancelKey.setAutoRepeat(False)
    self.cancelKey.setEnabled(False)
    self.cancelKey.activated.connect(self.cancelStroke)
    self.useKey.setKey(QKeySequence(Qt.Key.Key_E))
    self.useKey.setAutoRepeat(False)
    self.useKey.activated.connect(self.useAsked)
    view.escapeAsked.connect(self._escapeAsked)
    view.itemChosen.connect(self.chooseItem)
    view.setRoom(self.room.layout())
    panel.breakChosen.connect(self.chooseBreak)
    panel.spotChosen.connect(self.chooseSpot)
    panel.respotAsked.connect(self.respot)
    panel.skipAsked.connect(self.skipLag)
    panel.distanceAsked.connect(self.nextDistance)
    panel.placeAsked.connect(self.togglePlaceRed)
    view.sceneLoaded.connect(self._sceneLoaded)
    view.clothPressed.connect(self.grab)
    view.clothDragged.connect(self.drag)
    view.clothReleased.connect(self.letGo)
    view.tableTapped.connect(self.tapTable)
    view.strokePressed.connect(self.pullPressed)
    view.strokeMoved.connect(self.pullMoved)
    view.strokeReleased.connect(self.pullReleased)
    view.strokeCancelled.connect(self.cancelStroke)
    view.aimTouched.connect(self._aimBegun)
    view.minimapMenuAsked.connect(self._minimapMenuAt)
    self.colours.liveryDragged.connect(self.setLivery)
    self.colours.liveryTaken.connect(self.chooseLivery)
    self.colours.designTaken.connect(lambda design: self.chooseBallDesign(
      design, self.colours.livery().game()))
    self.frameTimer.timeout.connect(self.tick)
    self.mainMenuBar.fileMenu.exitAction.triggered.connect(self.close)
    debug = self.__debug_menu__ = self.mainMenuBar.addMenu('Debug')
    fling = debug.addAction('Fling pins')
    fling.setCheckable(True)
    fling.setShortcut(QKeySequence(Qt.Key.Key_F8))
    fling.toggled.connect(self.setFlinging)
    self.__fling_action__ = fling
    self._buildOpeningMenu()
    self._buildBallsMenu()
    self._buildColoursMenu()
    self._buildRulesMenu()
    self._buildPhysicsMenu()
    self._buildLanguageMenu()
    self._buildOpponentMenu()
    self._wordMenus()
    self._layoutViews()

  def aimKeys(self, ) -> tuple[str, str, str, str]:
    """The 'aimKeys' method returns the keys that tilt the camera up,
    turn the aim left, tilt it down and turn it right, and during a
    stroke move the point struck: the language's ('Phrasebook.controls'),
    W A S D, or Z Q S D in French and Flemish, where an AZERTY keyboard
    has W A S D's places (the user)."""
    shortcuts = (self.tiltUpKey, self.turnLeftKey, self.tiltDownKey,
                 self.turnRightKey)
    forward, left, back, right = (shortcut.key().toString()
                                  for shortcut in shortcuts)
    return forward, left, back, right

  def _bindAimKeys(self, ) -> None:
    """Binds the aim's keys to the language's: forward tilts up, left
    turns left, back tilts down, right turns right."""
    forward, left, back, right = self.__language_book__.controls()
    for shortcut, letter in ((self.tiltUpKey, forward),
                             (self.turnLeftKey, left),
                             (self.tiltDownKey, back),
                             (self.turnRightKey, right)):
      shortcut.setKey(QKeySequence(letter))

  def _buildLanguageMenu(self, ) -> None:
    """Builds the menu 'Language': each language by its own name, the
    one spoken ticked; choosing one speaks it and keeps it."""
    menu = self.__language_menu__ = self.mainMenuBar.addMenu('Language')
    group = QActionGroup(menu)
    group.setExclusive(True)
    self.__language_actions__ = {}
    for language in Phrasebook.languages():
      action = menu.addAction(Phrasebook(language).name())
      action.setCheckable(True)
      group.addAction(action)
      action.triggered.connect(
        lambda *_, language=language: self.chooseLanguage(language))
      self.__language_actions__[language] = action

  def _buildOpponentMenu(self, ) -> None:
    """Builds the menu 'Opponent' (the user: an AI opponent): another
    player, or the computer as a beginner, a club player or a master,
    the one playing ticked; choosing one takes it and keeps it
    ('chooseOpponent')."""
    menu = self.__opponent_menu__ = self.mainMenuBar.addMenu('Opponent')
    group = QActionGroup(menu)
    group.setExclusive(True)
    self.__opponent_actions__ = {}
    book = self.__language_book__
    for level in ('',) + LEVELS:
      action = menu.addAction(book.said(_OPPONENT_WORDS[level]))
      action.setCheckable(True)
      action.setChecked(level == self.__computer_level__)
      group.addAction(action)
      action.triggered.connect(
        lambda *_, level=level: self.chooseOpponent(level))
      self.__opponent_actions__[level] = action

  def _buildOpeningMenu(self, ) -> None:
    """Builds the menu 'Opening' (the user: the Korean broadcasts'
    opening as the default): the formation told, drawn from nine spots
    for each match, or the fixed spots, the one in use ticked; choosing
    one takes it and keeps it ('chooseOpening')."""
    menu = self.__opening_menu__ = self.mainMenuBar.addMenu('Opening')
    group = QActionGroup(menu)
    group.setExclusive(True)
    self.__opening_actions__ = {}
    for kind in OPENINGS:
      action = menu.addAction(kind)
      action.setCheckable(True)
      group.addAction(action)
      action.triggered.connect(
        lambda *_, kind=kind: self.chooseOpening(kind))
      self.__opening_actions__[kind] = action

  def _buildRulesMenu(self, ) -> None:
    """Builds the menu 'Rules' (the user: "Have the French rules be
    the default with Danish as an option"): the rule book three-cushion
    is judged by, the FFB's or DDBU's, the one in use ticked; choosing
    one takes it and keeps it ('chooseRules')."""
    menu = self.__rules_menu__ = self.mainMenuBar.addMenu('Rules')
    group = QActionGroup(menu)
    group.setExclusive(True)
    self.__rules_actions__ = {}
    for code in CODES:
      action = menu.addAction(code)
      action.setCheckable(True)
      group.addAction(action)
      action.triggered.connect(
        lambda *_, code=code: self.chooseRules(code))
      self.__rules_actions__[code] = action

  def _buildPhysicsMenu(self, ) -> None:
    """Builds the menu 'Physics' (the user: "Give the billards game a
    selector between physics engine"): the engine both games are
    played by, the one there was before or the new simulation, the one
    in use ticked; choosing one takes it and keeps it
    ('choosePhysics')."""
    menu = self.__physics_menu__ = self.mainMenuBar.addMenu('Physics')
    group = QActionGroup(menu)
    group.setExclusive(True)
    self.__physics_actions__ = {}
    for code in PHYSICS:
      action = menu.addAction(code)
      action.setCheckable(True)
      group.addAction(action)
      action.triggered.connect(
        lambda *_, code=code: self.choosePhysics(code))
      self.__physics_actions__[code] = action

  def _buildBallsMenu(self, ) -> None:
    """Builds the menu 'Balls' (the user: "make the rotation
    indicators be customizable"): the Korean tours' marks and the six
    dots as ready ones; the kind of marks, how many a ball, their size
    and shape, each the one in use ticked. Each choice takes the design
    changed so, by way of the window of the colours, which has the same
    choices: there it can be undone ('ColourWindow.takeDesign'), and it
    is kept ('chooseBallDesign'), for the game that window is for: each
    has marks of its own. The actions are kept by their phrase,
    the counts by their number. The colours are that window's
    ('_buildColoursMenu')."""
    menu = self.__balls_menu__ = self.mainMenuBar.addMenu('Balls')
    actions = self.__balls_actions__ = {}

    def added(parent: QMenu, key: object, taken: Callable,
              ticked: bool) -> None:
      """Adds the action 'key' to 'parent', doing 'taken'."""
      action = parent.addAction(str(key))
      action.setCheckable(ticked)
      action.triggered.connect(lambda *_: taken())
      actions[key] = action

    def choices(key: str, entries: tuple) -> QMenu:
      """Adds the submenu 'key' of 'entries', one ticked at a time,
      and returns it."""
      sub = menu.addMenu(key)
      actions[key] = sub.menuAction()
      group = QActionGroup(sub)
      group.setExclusive(True)
      for entry, taken in entries:
        added(sub, entry, taken, True)
        group.addAction(actions[entry])
      return sub

    added(menu, 'balls.tour',
          lambda: self.colours.takeDesign(BallDesign()), False)
    added(menu, 'balls.dotted',
          lambda: self.colours.takeDesign(BallDesign.dotted()), False)
    menu.addSeparator()
    choices('balls.marks', tuple(
      (key, lambda kind=kind: self.colours.takeDesign(
        self.colours.design().withKind(kind)))
      for kind, key in MARK_WORDS.items()))
    choices('balls.count', tuple(
      (count, lambda count=count: self.colours.takeDesign(
        self.colours.design().withCount(count))) for count in MARK_COUNTS))
    choices('balls.size', tuple(
      (key, lambda step=step: self.colours.takeDesign(
        self.colours.design().withSize(step)))
      for step, key in enumerate(SIZE_WORDS)))
    shapes = choices('balls.shape', tuple(
      (key, lambda step=step: self.colours.takeDesign(
        self.colours.design().withShape(step)))
      for step, key in enumerate(SHAPE_WORDS)))
    shapes.addSeparator()
    added(shapes, 'balls.round', lambda: self.colours.takeDesign(
      self.colours.design().withRound(
        not self.colours.design().isRound())), True)

  def _buildColoursMenu(self, ) -> None:
    """Builds the menu 'Colours' (the user: "There should be *one* menu
    for all colours for each game"): the window with all the colours of
    a game ('showColours'), and all of them the default ones."""
    menu = self.__colours_menu__ = self.mainMenuBar.addMenu('Colours')
    self.__colours_actions__ = {}
    for game in GAMES:
      action = self.__colours_actions__[game] = menu.addAction(game)
      action.triggered.connect(lambda *_, game=game: self.showColours(game))
    menu.addSeparator()
    self.__defaults_action__ = menu.addAction('defaults')
    self.__defaults_action__.triggered.connect(
      lambda *_: self.colours.takeDefaults())

  def _wordMenus(self, ) -> None:
    """Words the menu bar in the language spoken: worQt's own menus and
    their actions, as first titled in English ('menu.' and the title),
    'Debug' and its 'Fling pins', and 'Language', the language spoken
    ticked; the languages keep their own names. The English title is
    kept on the action itself, as its property '_ENGLISH_TITLE', the
    first time it is worded: Qt hands an action it made itself to Python
    anew each time it is asked for, so nothing here can tell one by what
    Python sees of it."""
    book = self.__language_book__
    for top in self.mainMenuBar.actions():
      menu = top.menu()
      if menu is None or menu in (self.__debug_menu__,
                                  self.__language_menu__,
                                  self.__opponent_menu__,
                                  self.__opening_menu__,
                                  self.__balls_menu__,
                                  self.__colours_menu__,
                                  self.__rules_menu__,
                                  self.__physics_menu__):
        continue
      for action in [top] + list(menu.actions()):
        if action.isSeparator():
          continue
        key = action.property(_ENGLISH_TITLE)
        if key is None:
          key = action.text()
          action.setProperty(_ENGLISH_TITLE, key)
        action.setText(book.said('menu.%s' % key))
    if self.__debug_menu__ is not None:
      self.__debug_menu__.setTitle(book.said('menu.debug'))
    if self.__fling_action__ is not None:
      self.__fling_action__.setText(book.said('menu.fling'))
    if self.__language_menu__ is not None:
      self.__language_menu__.setTitle(book.said('menu.language'))
    for language, action in (self.__language_actions__ or {}).items():
      action.setChecked(language == book.language())
    if self.__opponent_menu__ is not None:
      self.__opponent_menu__.setTitle(book.said('menu.opponent'))
    for level, action in (self.__opponent_actions__ or {}).items():
      action.setText(book.said(_OPPONENT_WORDS[level]))
      action.setChecked(level == self.__computer_level__)
    if self.__opening_menu__ is not None:
      self.__opening_menu__.setTitle(book.said('menu.opening'))
    told = (self.__opening_told__ or Formation.told()).said()
    for kind, action in (self.__opening_actions__ or {}).items():
      action.setText(book.said('opening.told', told) if kind == 'told'
                     else book.said(_OPENING_WORDS[kind]))
      action.setChecked(kind == self.__opening_kind__)
    if self.__rules_menu__ is not None:
      self.__rules_menu__.setTitle(book.said('menu.rules'))
    for code, action in (self.__rules_actions__ or {}).items():
      action.setText(book.said(_RULES_WORDS[code]))
      action.setChecked(code == self.__rules_code__)
    self._wordPhysics()
    self._wordColours()

  def _wordPhysics(self, ) -> None:
    """Words the menu 'Physics' in the language spoken and ticks the
    engine chosen ('engine')."""
    actions, book = self.__physics_actions__, self.__language_book__
    if not actions:
      return
    self.__physics_menu__.setTitle(book.said('menu.physics'))
    for code, action in actions.items():
      action.setText(book.said(_PHYSICS_WORDS[code]))
      action.setChecked(code == self.__physics_code__)

  def _wordColours(self, ) -> None:
    """Words the menu 'Colours' in the language spoken: at a table the
    colours of the game played, and the way to its default ones, greyed
    out while it has them; in the room, where both tables stand and
    neither is played at, the colours of either. And shows its window
    the game it is for ('coloursGame'), its colours, its balls' marks and
    the words; the menu 'Balls' goes with it."""
    self._wordBalls()
    if self.__colours_menu__ is None:
      return
    book, game = self.__language_book__, self.coloursGame()
    livery = self.livery(game)
    self.colours.showGame(livery, self.ballDesign(game),
                          book.kegler() if game == 'kegler' else book)
    self.__colours_menu__.setTitle(book.said('menu.colours'))
    for name, action in self.__colours_actions__.items():
      action.setText(book.said(_COLOURS_WORDS[name]))
      action.setVisible(self.walking or name == game)
    self.__defaults_action__.setText(book.said('colours.defaults'))
    self.__defaults_action__.setVisible(not self.walking)
    self.__defaults_action__.setEnabled(livery != Livery(game))

  def _wordBalls(self, ) -> None:
    """Words the menu 'Balls' in the language spoken and ticks what
    the design of the balls has in the game the window of the colours is
    for ('coloursGame'): the kind of marks, their number, the size and the
    shape nearest to theirs, round corners. In the room, where neither
    game is played, the menu's title says whose balls they are. Number,
    size and shape are for marks that show, the shape and the corners for
    rectangles."""
    actions = self.__balls_actions__
    if not actions:
      return
    book, game = self.__language_book__, self.coloursGame()
    design, title = self.ballDesign(game), book.said('menu.balls')
    if self.walking:
      title = '%s (%s)' % (title, book.said('tool.%s' % game))
    self.__balls_menu__.setTitle(title)
    for key, action in actions.items():
      action.setText('%d' % key if isinstance(key, int)
                     else book.said(key))
    for kind, key in MARK_WORDS.items():
      actions[key].setChecked(kind == design.marks())
    for count in MARK_COUNTS:
      actions[count].setChecked(count == design.count())
    for step, key in enumerate(SIZE_WORDS):
      actions[key].setChecked(step == design.sizeStep())
    for step, key in enumerate(SHAPE_WORDS):
      actions[key].setChecked(step == design.shapeStep())
    actions['balls.round'].setChecked(design.isRound())
    marked = design.marks() != 'none'
    for key in ('balls.count', 'balls.size'):
      actions[key].setEnabled(marked)
    actions['balls.shape'].setEnabled(design.marks() == 'rectangles')

  def closeEvent(self, event: QCloseEvent) -> None:
    """Closing the window stops the frames and the worker."""
    MainWindow.closeEvent(self, event)
    if event.isAccepted():
      self.frameTimer.stop()
      self.colours.close()
      self.worker.close()
      self.opponentWorker.close()
      for previewer in self.previewers():
        previewer.close()
      self.sounds.close()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def mode(self, ) -> str:
    """The 'mode' method returns 'game' or 'sandbox'."""
    return self.__window_mode__

  def isKegler(self, ) -> bool:
    """The 'isKegler' method tells whether keglebillard is played, not
    three-cushion."""
    return self.__game_kind__ == 'kegler'

  def kegleGame(self, ) -> KegleGame:
    """The 'kegleGame' method returns keglebillard's game kept, its
    game loop, a new one lagging if none."""
    if self.__kegle_game__ is None:
      players = self._seatNames(self.__language_book__)
      self.__kegle_game__ = KegleGame(KegleTable(self.view.table),
                                      KegleMatch(players)).begun()
    return self.__kegle_game__

  def match(self, ) -> Match | KegleMatch:
    """The 'match' method returns the match kept, keglebillard's when it
    is played ('kegleGame'); else three-cushion's, a new one if none was
    begun."""
    if self.isKegler():
      return self.kegleGame().match
    if self.__window_match__ is None:
      players = self._seatNames(self.__language_book__)
      self.__window_match__ = Match(self._rules(), players).begun()
    return self.__window_match__

  def referee(self, ) -> Referee:
    """The 'referee' method returns three-cushion's referee, judging by
    the match's rules on the table of the motion, calling in the language
    chosen: by the touches a shot made and how the balls lie, whichever
    engine played it. In keglebillard, whose shots and lag its own
    referee calls ('_callerOf'), it goes by the default rules, the
    yellow the marked white, and only tells what the cue ball rests
    frozen to."""
    if self.isKegler():
      return Referee(Rules(), self.motion, self.phrasebook())
    return Referee(self.match().rules, self.motion, self.phrasebook())

  def phrasebook(self, ) -> Phrasebook:
    """The 'phrasebook' method returns the words of the language chosen
    ('setLanguage'), for the game played: in keglebillard the yellow is
    the marked white."""
    book = self.__language_book__
    return book.kegler() if self.isKegler() else book

  def language(self, ) -> str:
    """The 'language' method returns the language the window speaks,
    as 'Phrasebook.languages' has it."""
    return self.__language_book__.language()

  def setLanguage(self, language: str) -> None:
    """The 'setLanguage' method has the window speak 'language' (the
    user: English, Danish, French, Korean, Flemish): the menus, the
    toolbar, the panel, the maps, the scene's own words, the club
    boards, the referee; players still called as the old language calls
    them are called as the new one does. What was said in the old
    language and still shows is said again in the new ('_saidAgain'):
    the last call, the counter, the 'History', the call under the maps.
    It does not keep the choice ('chooseLanguage' does)."""
    old, book = self.__language_book__, Phrasebook(language)
    self.__language_book__ = book
    self._renamed(self._seatNames(old), self._seatNames(book))
    self.setWindowTitle(book.said('app.title'))
    self._bindAimKeys()
    self.toolBar.setWords(book)
    self.panel.setWords(book)
    self.unfoldedMap.setWords(book)
    self.fullMap.setWords(book)
    self.view.setWords(book)
    self._showRise()
    self._wordMenus()
    self._saidAgain()
    self.refresh()

  def _seatNames(self, book: Phrasebook) -> tuple[str, str]:
    """Returns what the two players are called in the language of
    'book' before they are given names: 'Player 1' and 'Player 2', the
    second 'Computer' while the computer plays."""
    first, second = book.players()
    if self.__computer_level__:
      second = book.said('player.computer')
    return first, second

  def _renamed(self, old: tuple, new: tuple) -> None:
    """Calls the players of the games kept 'new' where they are still
    called 'old', the names they were given by default."""
    if self.__window_match__ is not None:
      if self.__window_match__.names == old:
        self.__window_match__ = self.__window_match__.named(new)
    if self.__kegle_game__ is not None:
      if self.__kegle_game__.match.names == old:
        self.__kegle_game__ = self.__kegle_game__.named(new)

  def opponent(self, ) -> str:
    """The 'opponent' method returns the computer opponent's level, a
    name in 'LEVELS', or nothing while the second player is a person."""
    return self.__computer_level__

  def setOpponent(self, level: str) -> None:
    """The 'setOpponent' method has the second player be the computer,
    a hand of 'level', one of 'LEVELS' (the user: "An AI opponent"), or
    a person again, 'level' empty; another level raises. The computer
    plays the second player's ball in games of either kind: it lags,
    chooses, puts red down and strikes by itself, through the same cue,
    engine and referee as the player ('Deliberation'), thinking in a
    process of its own while the window goes on. What it was thinking
    out is dropped. It does not keep the choice ('chooseOpponent'
    does)."""
    if level and level not in LEVELS:
      raise ValueError("an opponent is one of %r or nobody, not %r" % (
        LEVELS, level))
    book = self.__language_book__
    old = self._seatNames(book)
    self.__computer_level__ = level
    self._dropThinking()
    self._renamed(old, self._seatNames(book))
    self._wordMenus()
    self.refresh()

  def rulesCode(self, ) -> str:
    """The 'rulesCode' method returns the rule book three-cushion is
    judged by, one of 'CODES': 'ffb', the French federation's Code
    sportif, or 'ddbu', the Danish union's Spilleregler."""
    return self.__rules_code__

  def setRules(self, code: str) -> None:
    """The 'setRules' method has three-cushion judged by the rule
    book 'code', one of 'CODES' (the user: "Have the French rules be
    the default with Danish as an option"); another raises. The match
    under way is judged by it from now on, and matches to come. The
    Danish rules differ from the French, in what the referee here
    sees, in the opening shot from the fixed spots: red may be reached
    by a cushion first (DDBU § 3, 2), where the French have it attacked
    directly (2.2.03); and the calls cite DDBU's paragraphs. A call
    already made stays as made. Keglebillard has its own rules. It does
    not keep the choice ('chooseRules' does)."""
    if code not in CODES:
      raise ValueError('three-cushion is judged by one of %r, not %r'
                       % (CODES, code))
    self.__rules_code__ = code
    match = self.__window_match__
    if match is not None:
      self.__window_match__ = match.ruled(self._rules())
    self._wordMenus()
    self.refresh()

  def chooseRules(self, code: str) -> None:
    """The 'chooseRules' method takes the rule book 'code' as the
    menu 'Rules' chooses, and keeps the choice for the next run
    ('savedRules')."""
    settings = QSettings(*_SETTINGS)
    settings.setValue('rules', code)
    settings.sync()
    self.setRules(code)

  def physicsCode(self, ) -> str:
    """The 'physicsCode' method returns the engine chosen for both
    games, one of 'PHYSICS': 'classic', the one there was before, or
    'stepped', the new simulation."""
    return self.__physics_code__

  def engine(self, ) -> Motion | SteppedMotion:
    """The 'engine' method returns what moves the balls of a stroke
    struck now, and of every stroke foretold: the engine chosen
    ('setPhysics'), its three-cushion table; keglebillard's pockets and
    pins are laid out on it where a stroke is played ('recorderFor')."""
    if self.__physics_code__ == 'classic':
      return self.motion
    return self.__stepped_motion__

  def setPhysics(self, code: str) -> None:
    """The 'setPhysics' method has both games played by the engine
    'code', one of 'PHYSICS' (the user: "a selector between physics
    engine. We have new simulation thing we have been working on and
    the thing we had before"); another raises. The balls stay as they
    lie. It holds from the next stroke on: one under way plays out as
    it was struck. The trenches and the maps show the engine set at
    once, and what the computer was thinking out by the other is
    dropped. The new simulation is made ready by a worker, never here
    ('_readyPhysics'); not to be had, its data file missing or wrong, it
    raises, the engine as it was, the menu and the status saying so. It
    does not keep the choice ('choosePhysics' does)."""
    if code not in PHYSICS:
      raise ValueError('billiards are played by one of %r, not %r'
                       % (PHYSICS, code))
    if code == 'stepped' and self.__stepped_motion__ is None:
      try:
        self.__stepped_motion__ = SteppedMotion(self.motion)
      except (OSError, ValueError):
        self.__physics_lacking__ = True
        self._wordPhysics()
        raise
    self.__physics_lacking__ = False
    if code != self.__physics_code__:
      self.__physics_code__ = code
      self._forgetTrenches()
      self._dropThinking()
      self._dropPreview()
    self._wordMenus()
    self.refresh()

  def choosePhysics(self, code: str) -> None:
    """The 'choosePhysics' method takes the engine 'code' as the menu
    'Physics' chooses, and keeps the choice for the next run
    ('savedPhysics'); an engine that cannot be had, its data file gone,
    raises, and is not kept."""
    self.setPhysics(code)
    settings = QSettings(*_SETTINGS)
    settings.setValue('physics', code)
    settings.sync()

  def resumePhysics(self, code: str) -> None:
    """The 'resumePhysics' method takes the engine 'code' kept from the
    run before ('savedPhysics'), as the room is opened. Where the new
    simulation is not to be had any longer the room opens all the same,
    the games played by the engine as before: with no room there
    would be no menu to change the engine in. What was raised is
    printed, and the status says it at the table until a stroke is
    struck ('_physicsWords'). The choice stays kept: with its data file
    back it is played by again."""
    try:
      self.setPhysics(code)
    except (OSError, ValueError):
      if code not in PHYSICS:
        raise
      traceback.print_exc()

  def _rules(self, ) -> Rules:
    """Returns the rules a three-cushion match is played by: the
    usual ones, judged by the rule book chosen."""
    return Rules(*Rules()[:7], self.__rules_code__)

  def opening(self, ) -> str:
    """The 'opening' method returns how a three-cushion game opens,
    one of 'OPENINGS': 'told', a formation of the Korean tours' nine
    spots told beforehand; 'drawn' from them for each match; or
    'fixed', the FFB's spots."""
    return self.__opening_kind__

  def setOpening(self, kind: str) -> None:
    """The 'setOpening' method has three-cushion games open as
    'kind', one of 'OPENINGS' (the user: "from Korean broadcasts, I
    have seen a frankly more compelling initial shot ... make that be
    the default"); another raises. 'told': the balls are laid as a
    formation of the Korean tours' nine spots told beforehand
    ('Formation'): the one the user showed from a broadcast, 2-4-8,
    the breaker's ball on the head spot, the other player's across the
    middle on his left, red on the foot spot, unless another is told
    ('setFormation'); the breaker may strike either ball first.
    'drawn': one spot of each three is drawn before a match, that
    formation opening every set of it, and the sandbox draws anew at
    each 'New game'. 'fixed': the FFB's opening, the cue ball on the
    side chosen, red to be struck first (2.2.03). Balls lying as an
    opening not yet played are laid anew, the other way. It does not
    keep the choice ('chooseOpening' does)."""
    if kind not in OPENINGS:
      raise ValueError('a game opens as one of %r, not %r'
                       % (OPENINGS, kind))
    lies = self._liesAsOpening()
    self.__opening_kind__ = kind
    self.__opening_formation__ = None
    self._wordMenus()
    self._layOpeningAnew(lies)

  def chooseOpening(self, kind: str) -> None:
    """The 'chooseOpening' method takes the opening 'kind' as the
    menu 'Opening' chooses, and keeps the choice for the next run
    ('savedOpening')."""
    settings = QSettings(*_SETTINGS)
    settings.setValue('opening', kind)
    settings.sync()
    self.setOpening(kind)

  def formation(self, ) -> Formation | None:
    """The 'formation' method returns the formation the balls are
    laid as when a three-cushion game opens: the one told, or the one
    drawn for the match or for the sandbox; none under the fixed
    spots, in keglebillard, or before an opening is laid."""
    return self.__opening_formation__

  def setFormation(self, formation: Formation) -> None:
    """The 'setFormation' method has the openings to come be
    'formation', as a tournament's director tells one; balls lying as
    an opening not yet played are laid so at once. Where the opening
    is told it is the formation told from now on; where it is drawn,
    it holds for the match under way, or in the sandbox until its next
    'New game', and a new match draws anew. Under the fixed spots it
    raises: no formation is laid there."""
    if self.__opening_kind__ == 'fixed':
      raise ValueError('a formation is for an opening told or drawn, '
                       'not the fixed spots')
    lies = self._liesAsOpening()
    if self.__opening_kind__ == 'told':
      self.__opening_told__ = formation
    self.__opening_formation__ = formation
    self._wordMenus()
    self._layOpeningAnew(lies)

  def ballDesign(self, game: str = '') -> BallDesign:
    """The 'ballDesign' method returns the marks that show how the balls
    of 'game' turn, one of 'GAMES', or, without one, of the game played
    ('BallDesign')."""
    return self.view.ballDesign(game or self.gameKind())

  def setBallDesign(self, design: BallDesign, game: str = '') -> None:
    """The 'setBallDesign' method has the balls of 'game', or, without
    one, of the game played, carry the marks of 'design' (the user: "make
    the rotation indicators be customizable", and of the two games: "They
    have to be independently editable"), on the table and in the window
    of the colours. It does not keep the choice ('chooseBallDesign'
    does)."""
    self.view.setBallDesign(design, game or self.gameKind())
    self._wordColours()

  def chooseBallDesign(self, design: BallDesign, game: str = '') -> None:
    """The 'chooseBallDesign' method takes the 'design' of the balls of
    'game', or, without one, of the game played, as it is chosen in the
    window of the colours or the menu 'Balls', and keeps both games' for
    the next run ('savedBallDesign')."""
    self.setBallDesign(design, game)
    settings = QSettings(*_SETTINGS)
    settings.setValue('marks', json.dumps(
      {name: self.ballDesign(name).saved() for name in GAMES}))
    settings.sync()

  def gameKind(self, ) -> str:
    """The 'gameKind' method returns the game played, one of 'GAMES':
    'carom' for three-cushion, 'kegler' for keglebillard."""
    return 'kegler' if self.isKegler() else 'carom'

  def livery(self, game: str = '') -> Livery:
    """The 'livery' method returns the colours of 'game', one of
    'GAMES', or, without one, of the game played ('Livery')."""
    return self.view.livery(game or self.gameKind())

  def setLivery(self, livery: Livery) -> None:
    """The 'setLivery' method gives the game of 'livery' its colours
    (the user: "make the colours of the cushions and the felt be
    adjustable", "also make the colours of the balls be customizable",
    "the pin colours should be adjustable as well"): on the tables in
    the room, and, while it is the game played, with the balls' trails,
    halos and ghosts, in the panel, on both maps, on the boards and in
    the window of the colours. The balls keep their names in the rules
    and the words whatever their colours. It does not keep the choice
    ('chooseLivery' does)."""
    self.view.setLivery(livery)
    if livery.game() == self.gameKind():
      self._showLivery()
    else:
      self._wordColours()

  def chooseLivery(self, livery: Livery) -> None:
    """The 'chooseLivery' method gives the game of 'livery' its colours
    as they are chosen in the window of the colours, and keeps them,
    both games', for the next run ('savedLiveries')."""
    self.setLivery(livery)
    settings = QSettings(*_SETTINGS)
    settings.setValue('colours', json.dumps(
      [self.livery(game).saved() for game in GAMES]))
    settings.sync()

  def coloursGame(self, ) -> str:
    """The 'coloursGame' method returns the game the window of the
    colours is for: the one played; walking the room, the one chosen
    there in the menu 'Colours', the one last played till then."""
    if self.walking and self.__colours_game__:
      return self.__colours_game__
    return self.gameKind()

  def showColours(self, game: str = '') -> None:
    """The 'showColours' method opens the window of the colours beside
    this one, or brings it to the front: he plays on while it is open.
    In the room it is for 'game', one of 'GAMES', whose table stands
    there too; at a table for the game played there, whichever is
    asked for."""
    self.__colours_game__ = game
    self._wordColours()
    if not self.colours.isVisible():
      self.colours.standBeside(self)
    self.colours.show()
    self.colours.raise_()
    self.colours.activateWindow()

  def _showLivery(self, ) -> None:
    """Shows the colours of the game played wherever else than in the
    scene they show: the panel, both maps, the boards, and the window
    and the menu of the colours."""
    livery = self.livery()
    balls = ('white', 'yellow', 'red')
    self.panel.setBallColors({name: _colourOf(livery.faceOf(name))
                              for name in balls})
    for shown in (self.unfoldedMap, self.fullMap):
      shown.setBallColors({name: _colourOf(livery.tintOf(name))
                           for name in balls})
      shown.setClothColor(_colourOf(livery.faceOf('table')))
    self._pushBoards()
    self._wordColours()

  def _liesAsOpening(self, ) -> bool:
    """Tells whether the balls lie as a three-cushion opening not yet
    played: in a game before the break or the equalizing inning, in
    the sandbox as the opening in use lays them."""
    if self.isKegler() or self.playing:
      return False
    if self.__window_mode__ == 'game':
      return self.match().needsOpening() and self.__shot_record__ is None
    if self.panel.cueName not in ('white', 'yellow'):
      return False
    if self.__opening_kind__ != 'fixed':
      formation = self.__opening_formation__
      return formation is not None and self.view.balls == (
        formation.ballsOn(self.view.table, self.panel.cueName))
    return True if self.openingSpot() else False

  def _layOpeningAnew(self, lies: bool) -> None:
    """Lays the opening again as it now is, if 'lies' says the balls
    lay as one not yet played, and shows how things stand."""
    if lies:
      game = self.__window_mode__ == 'game'
      cue = self.match().cueBall() if game else self.panel.cueName
      self._clearMark()
      self._clearTrails()
      self.view.balls = self._openingBalls(cue)
    self.refresh()

  def _openingBalls(self, cue: str) -> tuple[Ball, ...]:
    """Returns the balls as a three-cushion game opens for the breaker
    playing 'cue': the formation in use, which is the one told, or one
    drawn now if none is yet; or the fixed spots, the cue ball on the
    side last chosen."""
    table = self.view.table
    if self.__opening_kind__ == 'fixed' or cue not in ('white', 'yellow'):
      return table.openingFor(cue, self.__opening_spot__)
    if self.__opening_formation__ is None and (
        self.__opening_kind__ == 'told'):
      self.__opening_formation__ = (self.__opening_told__
                                    or Formation.told())
    if self.__opening_formation__ is None:
      self.__opening_formation__ = Formation.drawn(random.SystemRandom())
    return self.__opening_formation__.ballsOn(table, cue)

  def _redFirst(self, ) -> bool:
    """Tells whether the next shot is a break that must meet red
    first: a three-cushion game's shot from the fixed opening (FFB
    2.2.03). From a formation, told or drawn, either ball may be
    struck first, as the Korean tours have it."""
    if self.__window_mode__ != 'game' or self.isKegler():
      return False
    return self.match().needsOpening() and (
      self.__opening_kind__ == 'fixed')

  def _formationWords(self, ) -> str:
    """Returns what is said of the formation while the balls lie as
    it has them, not yet played: its numbers, and that either ball may
    be struck first; nothing else."""
    formation = self.__opening_formation__
    if formation is None or not self._liesAsOpening():
      return ''
    return self.__language_book__.said('opening.formation',
                                       formation.said())

  def chooseOpponent(self, level: str) -> None:
    """The 'chooseOpponent' method takes the opponent 'level' as the
    menu 'Opponent' chooses, and keeps the choice for the next run
    ('savedOpponent')."""
    settings = QSettings(*_SETTINGS)
    settings.setValue('opponent', level)
    settings.sync()
    self.setOpponent(level)

  def chooseLanguage(self, language: str) -> None:
    """The 'chooseLanguage' method has the window speak 'language', as
    the menu 'Language' chooses, and keeps the choice for the next run
    ('savedLanguage')."""
    settings = QSettings(*_SETTINGS)
    settings.setValue('language', language)
    settings.sync()
    self.setLanguage(language)

  def cueBall(self, ) -> Ball:
    """The 'cueBall' method returns the ball the panel strikes."""
    name = self.panel.cueName
    return {ball.name: ball for ball in self.view.balls}[name]

  def lookBall(self, ) -> Ball:
    """The 'lookBall' method returns the ball the camera turns round:
    looking from the ghost, the ghost, as the cue ball where it is; a
    ball waiting in a pocket, the cue ball chosen in the sandbox or a
    lag's ball gone in while the lag's winner chooses, the only ones
    looked from there, where it shows, in its hole, never where it is
    kept off the table; one that flew off the table, in no hole and shown
    nowhere, as in the middle of the cloth."""
    if self.ghosting:
      x, y = self.markPlace()
      return Ball(self.panel.cueName, x, y)
    name = self.panel.lookName
    ball = {ball.name: ball for ball in self.view.balls}[name]
    if not isParked(ball.x, ball.y):
      return ball
    kegle = KegleTable(self.view.table)
    hole = kegle.pocketOf(ball)
    x, y = kegle.middle() if hole < 0 else kegle.holes()[hole]
    return Ball(name, x, y, ball.turn)

  def markPlace(self, ) -> tuple[float, float] | None:
    """The 'markPlace' method returns where the ghost ball is on the
    table, 'None' when there is none; looking from the ghost, where it
    has been carried to."""
    if self.ghosting:
      return self.view.ghostPlace()
    return self.__mark_place__

  def markBall(self, ) -> str:
    """The 'markBall' method returns the name of the ball the ghost is
    marked against, empty when there is no mark."""
    return self.__mark_ball__ if self.__mark_place__ else ''

  def recorderFor(self, balls: tuple[Ball, ...], rate: float = 1000.0,
                  game: str = '') -> (Recorder | SteppedRecorder
                                      | KegleRecorder
                                      | SteppedKegleRecorder):
    """The 'recorderFor' method returns the recorder a shot of 'balls',
    as they lie as it is struck, is played by, on the table of the
    motion, 'rate' samples a second, by the engine chosen ('engine'), in
    'game', 'carom' or 'kegler', the one played if not given: in
    keglebillard with the pins, those set up clear of the balls
    ('KegleTable.pinsPlaced')."""
    engine = self.engine()
    stepped = isinstance(engine, SteppedMotion)
    if (game or self.gameKind()) != 'kegler':
      return SteppedRecorder(engine, rate) if stepped else Recorder(
        engine, rate)
    kegle = KegleTable(self.view.table)
    pins = kegle.pinsPlaced(balls)
    if stepped:
      return SteppedKegleRecorder(SteppedKegleMotion(kegle, engine), rate,
                                  50, 60.0, pins)
    return KegleRecorder(KegleMotion(kegle, engine), rate, 50, 60.0, pins)

  def recording(self, ) -> Recording | None:
    """The 'recording' method returns the last shot as it has come so
    far, taking in what has come of it since; 'None' if none was
    struck."""
    if self.playing and self.__play_kind__ == 'shot':
      return self._received()
    return self.__shot_recording__

  def openingSpot(self, ) -> int:
    """The 'openingSpot' method returns the spot the cue ball lies on,
    4 or 5, while the balls lie as a game opens for it; nought when they
    do not. In a game the cue ball is the one the match says, in the
    sandbox the one chosen; a carom opening is white's or yellow's, so
    nought for red, as laid out for keglebillard."""
    if self.__window_mode__ == 'game':
      cue = self.match().cueBall()
    else:
      cue = self.panel.cueName
    if cue not in ('white', 'yellow') or self.isKegler():
      return 0
    table, balls = self.view.table, self.view.balls
    for number in (4, 5):
      if balls == table.openingFor(cue, number):
        return number
    return 0

  def canReplay(self, ) -> bool:
    """The 'canReplay' method tells whether the last shot can be shown
    again: it was played out, and nothing is under way."""
    recording = self.__shot_recording__
    if recording is None or not recording.over or self.playing:
      return False
    return self.__shot_verdict__ is not None

  def settingUp(self, ) -> bool:
    """The 'settingUp' method tells whether the next shot may be set up
    (the user): the balls at rest, or, while a shot is still shown, the
    ball the next is played with lying where it stays, if spinning in
    place, and the shot's outcome settled ('Outcome'), the game already
    kept; struck only once all rest ('resting')."""
    return self.resting() or self.__early_setup__

  def resting(self, ) -> bool:
    """The 'resting' method tells whether no shot is being shown and
    every ball is still and touches nothing it is moving into; in
    keglebillard as its own table has it, the cushions cut away
    over the pockets, so that a ball come to rest in a pocket's mouth
    rests and is not taken for one pressed into a cushion. Asked the
    same way whichever engine is chosen, how balls lie being the same for
    both."""
    if self.playing:
      return False
    motion, radius = self._lyingMotion(), self.view.table.radius
    balls = self.view.balls
    if motion.inContact(balls):
      return False
    return all(motion.cloth.phaseOf(ball, radius) == 'still'
               for ball in balls)

  def layoutRight(self, ) -> str:
    """The 'layoutRight' method returns the paragraph of DDBU's rules
    that gives the player at the table of a keglebillard game the right
    to a new layout now ('KegleGame.layoutRight'): '7.3' while red
    rests frozen to a ball, '9.1' while a white waits in its pocket,
    red lying on its spot. Empty while he has none: outside a
    keglebillard game in play, red in hand, the balls not at rest, or
    he having chosen to play them as they lie ('playOn'), until they
    lie otherwise."""
    if not self.isKegler() or self.__window_mode__ != 'game':
      return ''
    balls = self.view.balls
    if not self.resting() or balls == self.__layout_declined__:
      return ''
    return self.kegleGame().layoutRight(balls)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  DOMAIN SPECIFIC  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def setMode(self, mode: str) -> None:
    """The 'setMode' method plays a 'game', begun anew, or the
    'sandbox', the balls left as they lie, or, a shot under way being
    let go first, as they lay before that shot ('_stopPlaying'); the
    last shot is no longer to be shown again, its call off the club
    board, the call under the maps made anew as the mode has it.
    Coming to the sandbox from a keglebillard game, red is the cue ball,
    as it is in that game from the layout on and as nothing in the panel
    makes it. A ball still held in a drag, which the mode ends, is let
    go of first where it was dragged to, as the button does ('letGo'):
    left to lie in the sandbox, it has keglebillard's pins set up for
    it."""
    was = self.__window_mode__
    self.letGo()
    self._stopPlaying()
    self._forgetShot()
    self._clearMark()
    self._clearTrails()
    self.__shot_record__ = None
    self.__shot_history__ = []
    self.__preview_key__ = None
    self.__window_mode__ = mode
    self.toolBar.showMode(mode)
    self._say(None, 'neutral')
    self._stopMoving()
    self._stopPlacing()
    if mode == 'game':
      self.newGame()
    else:
      self.__mulligan_balls__ = None
      self.view.balls = self._putBack(self.view.balls)
      if was == 'game' and self.isKegler():
        self.panel.chooseCue('red')
      self.refresh()

  def newGame(self, ) -> None:
    """The 'newGame' method begins anew: in a game, a new match from the
    lag; in the sandbox, the balls as a game opens for the cue ball
    chosen, on the side last chosen. The last shot is no longer there
    to be shown again, nor its call on the club board."""
    table = self.view.table
    self._stopPlaying()
    self._forgetShot()
    self._clearMark()
    self._clearTrails()
    self.__shot_record__ = None
    self.__shot_history__ = []
    self.__lag_first__ = None
    self.__mulligan_balls__ = None
    self.__layout_declined__ = None
    self._say(None, 'neutral')
    self._stopPlacing()
    self.__opening_formation__ = None
    if self.__window_mode__ == 'game' and self.isKegler():
      game = self.kegleGame()
      self.__kegle_game__ = game.withDistance(game.match.distance)
      self.view.balls = self.kegleGame().lagBalls()
      self._raisePins(self.view.balls)
      self._faceTheFoot()
    elif self.__window_mode__ == 'game':
      players = self._seatNames(self.__language_book__)
      self.__window_match__ = Match(self._rules(), players).begun()
      match = self.match()
      if match.phase == 'lag':
        self.view.balls = table.lagPosition()
      else:
        self.view.balls = self._openingBalls(match.cueBall())
      self._faceTheFoot()
    elif self.isKegler():
      self.view.balls = KegleTable(table).opening()
      self._raisePins(self.view.balls)
      self.panel.chooseCue('red')
    else:
      self.view.balls = self._openingBalls(self.panel.cueName)
    self.refresh()

  def refresh(self, ) -> None:
    """The 'refresh' method shows how things stand: the score, the
    status, the choices, the cue ball, and the aim from it, the camera
    turning round a ball on the table ('_lookOnTable')."""
    panel = self.panel
    self._lookOnTable()
    if self.__window_mode__ == 'game' and self.isKegler():
      self._showKegleGame()
    elif self.__window_mode__ == 'game':
      self._showGame()
    else:
      book = self.__language_book__
      panel.heading = book.said('tool.sandbox')
      panel.setSkipAvailable(False)
      panel.scoreRows = ()
      panel.status = _sentences(book.said('sandbox.status'),
                                self._formationWords())
      panel.setCueFree(True)
      choices = []
      if self.resting() and self.openingSpot():
        choices.append('spot')
      if self._frozenBalls() and not self.isKegler():
        choices.append('respot')
      panel.showChoices(tuple(choices))
      panel.showSpot(self.openingSpot())
      panel.ready = self.settingUp()
    self.toolBar.replayButton.setEnabled(self.canReplay())
    self._aim()
    self._pushBoards()

  def pullPressed(self, x: float, y: float) -> None:
    """The 'pullPressed' method begins a stroke (the user): the right
    button pressed at 'x', 'y' on the view, the cue then pulled back as
    a spring by pulling the mouse back towards the player ('pullMoved'),
    and let fly as the button is let go ('pullReleased'), the only way a
    shot is made (the user). Pressed while no shot may be struck, the
    balls still rolling, another ball looked from, balls being moved or
    the game not letting it, it is refused, a barrier shown over the
    ball (the user)."""
    if not self._strikes() or self.panel.marking():
      self.view.flashBarrier()
      return
    self.__pull_press__ = (x, y)
    self.__pull_back__ = 0.0
    self.__pull_armed__ = False
    self.__pull_power__ = self.panel.powerSlider.quantity
    self.cancelKey.setEnabled(True)
    self._aimBegun()

  def pullMoved(self, x: float, y: float) -> None:
    """The 'pullMoved' method follows the stroke, the mouse at 'x', 'y':
    pulled back far enough it counts, the hand shown from above, its cue
    and the cue in the scene drawn back the further the harder, the
    speedometer showing how fast the ball would go ('springSpeed');
    pushed back to where it was pressed, it stands down again."""
    press = self.__pull_press__
    if press is None:
      return
    back = max(y - press[1], 0.0)
    self.__pull_back__ = back
    if not self.__pull_armed__ and back >= self.__pull_least__:
      heading = self.view.cameraHeading()
      if heading is None:
        return
      self.__pull_armed__ = True
      panel = self.panel
      self._clearTrails()
      self._showHands(self._struckBalls(
        (*heading, panel.speed, panel.top, panel.side,
         self._laidRise(heading))))
    if self.__pull_armed__:
      self._showSpring()

  def pullReleased(self, ) -> None:
    """The 'pullReleased' method lets the stroke fly, the right button
    let go: pulled back past '__pull_least__', the cue ball is struck at
    once as fast as the spring says ('springSpeed', 'strikeAt'); short of
    it, nothing, the hand taken away, the power as it was."""
    armed = self.__pull_press__ is not None and self.__pull_armed__
    back = self.__pull_back__
    strikes = armed and back >= self.__pull_least__
    self._standDown(not strikes)
    if strikes:
      self.strikeAt(self.springSpeed(back))

  def cancelStroke(self, ) -> None:
    """The 'cancelStroke' method calls off the stroke under way (the
    user: a left click or Escape while pulling back): nothing struck,
    the cue and the speedometer hidden, the hand taken away; letting the
    right button go then strikes nothing."""
    self._standDown(True)

  def springSpeed(self, back: float) -> float:
    """The 'springSpeed' method returns how fast the stroke sends the
    cue ball, m/s, the mouse pulled 'back' px towards the player: the
    panel's least power just past '__pull_least__', its most at
    '__pull_reach__', growing as the square of the pull between, so the
    soft shots, the most played, get the most of the mouse's way."""
    slider = self.panel.powerSlider
    least, reach = self.__pull_least__, self.__pull_reach__
    share = min(max((back - least) / (reach - least), 0.0), 1.0)
    return slider.low + (slider.high - slider.low) * share * share

  def strikeAt(self, speed: float) -> None:
    """The 'strikeAt' method strikes the cue ball at once the way the
    camera faces, sent at 'speed' m/s, the panel's power set to it, the
    point struck as the panel has it; the shot watched from where the
    player stands, not from above (the user)."""
    heading = self.view.cameraHeading()
    if heading is None or not self._strikes():
      return
    panel = self.panel
    panel.powerSlider.quantity = speed
    self.__stay_down__ = True
    try:
      self._strike((*heading, panel.speed, panel.top, panel.side,
                    self._laidRise(heading)))
    finally:
      self.__stay_down__ = False

  def _standDown(self, cleared: bool) -> None:
    """Ends the stroke: forgotten, Escape no longer calling it off, the
    cue and the speedometer hidden if it had counted, and, 'cleared',
    nothing struck, the hand taken away and the power shown as it was
    before the pull."""
    armed = self.__pull_press__ is not None and self.__pull_armed__
    self.__pull_press__ = None
    self.__pull_armed__ = False
    self.__pull_back__ = 0.0
    self.cancelKey.setEnabled(False)
    if not armed:
      return
    self.view.setCueBack(0.0)
    self.view.hideStick()
    self.view.hideGauge()
    if cleared:
      self._clearTrails()
      self.panel.powerSlider.quantity = self.__pull_power__

  def _showSpring(self, ) -> None:
    """Shows the stroke as it is pulled: the cue from above and in the
    scene drawn back by the share of '__pull_reach__' pulled, at most
    'STROKE_MOST', at the point the panel strikes; the speedometer at
    the speed it would send the ball, the panel's power showing it too."""
    back = self.__pull_back__
    least, reach = self.__pull_least__, self.__pull_reach__
    share = min(max((back - least) / (reach - least), 0.0), 1.0)
    drawn = STROKE_MOST * share
    self.__pull_drawn__ = drawn
    self.view.setCueBack(drawn)
    slider = self.panel.powerSlider
    speed = self.springSpeed(back)
    slider.quantity = speed
    self.view.setGauge(speed, slider.high)
    heading = self.view.cameraHeading()
    if heading is not None:
      panel = self.panel
      self.view.setStick(self.cueBall(), heading, drawn, panel.top,
                         panel.side, self._laidRise(heading))

  def shoot(self, aimX: float, aimY: float) -> None:
    """The 'shoot' method strikes the cue ball at once at the point the
    panel says so it leaves along the aim 'aimX', 'aimY' at the power the
    panel says, the stick's butt lifted as the panel says and no less
    than passes over the cushion behind the ball ('_laidRise'), the
    stick laid off the aim by the squirt as a player allows for it, if
    the balls rest and the game lets it; in a lag, the first call sets
    white's shot, the second strikes both at once."""
    panel = self.panel
    self._strike((aimX, aimY, panel.speed, panel.top, panel.side,
                  self._laidRise((aimX, aimY))))

  def setFlinging(self, flinging: bool) -> None:
    """The 'setFlinging' method turns the debug 'Fling pins' on or off
    (menu 'Debug', F8; the user: to see a pin go over a cushion at
    will): on, a click on a keglebillard pin sends it flying
    ('flingPin'), a tag over the table saying so."""
    self.__flinging__ = True if flinging else False
    action = self.__fling_action__
    if action is not None and action.isChecked() != self.__flinging__:
      action.setChecked(self.__flinging__)
    self.view.setFlinging(self.__flinging__)

  def flingPin(self, number: int) -> None:
    """The 'flingPin' method, a debug ('Fling pins', 'setFlinging'; the
    user: to see a pin go over a cushion at will), sends pin 'number'
    flying over the nearest cushion as a shot of its own, the balls at
    rest: given a
    speed and a tumble as the cue gives a ball, at the top of its flight
    as it crosses the cushion, the physics all as it has it from then
    on; the game left as it was, the balls as they lie after. Nothing in
    three-cushion, while anything moves, or for a pin not set up."""
    if not self.isKegler() or not self.resting() or self.moving:
      return
    if self.walking or not self.__flinging__:
      return
    balls = self.view.balls
    kegle = KegleTable(self.view.table)
    if number not in kegle.pinsPlaced(balls):
      return
    plain = self.recorderFor(balls)
    recorder = type(plain)(plain.motion, plain.rate, plain.size,
                           plain.longest, plain.numbers,
                           (flingOf(kegle, self.motion.cloth.gravity,
                                    number, self.__fling_rise__,
                                    self.__fling_tumble__),))
    self._stopPlacing()
    self._clearMark()
    self._clearTrails()
    self.__shot_record__ = {'kind': 'fling', 'pin': number}
    self._playOut(balls, recorder)
    self.__stay_put__ = True
    try:
      self._started()
    finally:
      self.__stay_put__ = False

  def showKegler(self, ) -> None:
    """The 'showKegler' method lays the table out for keglebillard, the
    second game, in the sandbox: the cyan cloth, the six pockets and the
    five pins standing, the whites on their spots and red, the cue ball,
    in hand at the head end. The balls knock the pins over and go into
    the pockets ('recorderFor'), the pins set up again and a ball gone
    in put back once the balls rest."""
    self.setMode('sandbox')
    self.setKind('kegler')
    self._faceTheFoot()
    self.refresh()

  def setKind(self, kind: str) -> None:
    """The 'setKind' method plays 'kind', 'carom' for three-cushion or
    'kegler' for keglebillard, begun anew in the mode it is in: the
    table laid out for it, its game loop kept."""
    self._stopPlaying()
    self._stopPlacing()
    self.__game_kind__ = 'kegler' if kind == 'kegler' else 'carom'
    self.__kegle_game__ = None
    self.toolBar.showKind(self.__game_kind__)
    self.view.setKegler(self.isKegler())
    self.panel.setKegler(self.isKegler())
    for shown in (self.unfoldedMap, self.fullMap):
      shown.setKegler(self.isKegler())
    self._forgetTrenches()
    self._dropPreview()
    if not self.isKegler() and self.panel.cueName == 'red':
      self.panel.chooseCue('white')
    self.newGame()
    self._showLivery()

  def nextDistance(self, ) -> None:
    """The 'nextDistance' method has a keglebillard game, at its lag
    before a shot is set, played to the next distance there is (200 to
    800 in hundreds, the user), begun anew."""
    match = self.match()
    if not self.isKegler() or self.__window_mode__ != 'game':
      return
    if match.phase != 'lag' or self.playing or self.__lag_first__:
      return
    self.__kegle_game__ = self.kegleGame().nextDistance()
    self.refresh()

  def togglePlaceRed(self, ) -> None:
    """The 'togglePlaceRed' method lets a drag on the cloth put red,
    in hand in a keglebillard game, down within a quarter of either
    short cushion; or the camera again, red let go of first if it is
    still held ('letGo')."""
    match = self.match()
    if not self.isKegler() or self.__window_mode__ != 'game':
      return
    if match.phase != 'play' or not match.inHand or self.playing:
      return
    if self.aimLocked():
      return
    self.letGo()
    self.__placing_red__ = not self.__placing_red__
    self.view.setMoving(self.__placing_red__ or self.moving)
    self.refresh()

  def spinBy(self, top: float, side: float) -> None:
    """The 'spinBy' method moves the point struck 'top' steps up and
    'side' steps right, '__spin_step__' of the radius a step, kept where
    the cue would not miscue. Not while the aim is locked."""
    if self.aimLocked():
      return
    picker, step = self.panel.picker, self.__spin_step__
    picker.setHit(picker.top + top * step, picker.side + side * step)

  def centreHit(self, ) -> None:
    """The 'centreHit' method puts the point struck back in the middle.
    Not while the aim is locked."""
    if not self.aimLocked():
      self.panel.picker.centre()

  def raiseBy(self, steps: float) -> None:
    """The 'raiseBy' method lifts the butt of the cue 'steps' steps,
    '__rise_step__' degrees a step, lowers it below nought; kept from
    level to '__rise_most__' (the user: cue inclination; struck off the
    middle with the butt up, the ball spins about its own way and the
    cloth bends it). Where a cushion behind the ball holds the butt up
    ('leastRise'), lifting goes on from there, to the next step above
    it at the least, and lowering stops there: the stick lies no lower.
    A change counts as the aim begun, and a stroke being pulled shows
    the cue at its new rise. Not while the aim is locked."""
    if self.aimLocked():
      return
    picker, step = self.panel.picker, self.__rise_step__
    least = self.leastRise()
    picker.setLeast(least)
    before = picker.rise
    rise = picker.lifted + steps * step
    if steps > 0.0:
      rise = max(rise, (math.floor(least / step + 1e-9) + 1.0) * step)
    picker.setRise(min(max(rise, 0.0), self.__rise_most__))
    if picker.rise == before:
      return
    self._aimBegun()
    self._showStick()

  def levelCue(self, ) -> None:
    """The 'levelCue' method lays the cue level again, as level as a
    cushion behind the ball lets it lie."""
    self.raiseBy(-self.__rise_most__ / self.__rise_step__)

  def clearance(self, ) -> Clearance:
    """The 'clearance' method returns what tells how far the cue's
    butt must be lifted over the cushions of the table played
    ('Clearance')."""
    return Clearance(self.view.table)

  def leastRise(self, aim: tuple[float, float] = None) -> float:
    """The 'leastRise' method returns how far, in degrees, the cue's
    butt must be lifted for the stick to pass over the cushion and rail
    behind the cue ball, struck at the panel's point along 'aim', the
    way the camera faces if not given (the user: near a cushion "the
    horizontal cue can impact only at the top of the cue ball. To make
    a 'center' shot in this position, the cue would have to be
    inclined"): nought where a level stick passes, and with no aim to
    lay it along, or the cue ball in a pocket."""
    if aim is None:
      aim = self.view.cameraHeading()
    panel = self.panel
    named = {ball.name: ball for ball in self.view.balls}
    ball = named.get(panel.cueName)
    if aim is None or ball is None or isParked(ball.x, ball.y):
      return 0.0
    if not math.hypot(aim[0], aim[1]) > 0.0:
      return 0.0
    return self.clearance().leastRise(ball, aim[0], aim[1], panel.top,
                                      panel.side)

  def backswingOf(self, speed: float) -> float:
    """The 'backswingOf' method returns how far back the cue is drawn,
    in mm, to send the cue ball off at 'speed' mm/s: the further the
    harder, its tip never back into the bridge."""
    return min(30.0 + 0.015 * speed, STROKE_MOST)

  def markAlongCamera(self, ) -> None:
    """The 'markAlongCamera' method marks where the cue ball must meet
    the ball looked from to send it the way the camera faces."""
    heading = self.view.cameraHeading()
    if heading is not None:
      self.mark(*heading)

  def mark(self, aimX: float, aimY: float) -> None:
    """The 'mark' method shows a ghost of the cue ball where it must meet
    the ball looked from to send that along 'aimX', 'aimY': two radii
    back along the line from its middle, touching it at the point
    opposite the way it is to go. Only while all rest, and not on the
    cue ball itself, nor on a ball waiting in a pocket. Looking from
    the ghost, it marks where the ghost is now, the hit that sends the
    cue ball the way the camera faces. The mark knows nothing of throw
    or spin, as a cue laid on the ball does not."""
    if not self.resting() or not self.panel.marking():
      return
    if self.ghosting:
      place = self.view.ghostPlace()
      if place is not None:
        self._setMark(*place, self.__mark_ball__)
      return
    length = math.hypot(aimX, aimY)
    name = self.panel.lookName
    if length <= 0.0 or self._waits(name):
      return
    named = {ball.name: ball for ball in self.view.balls}
    ball, apart = named[name], 2.0 * self.view.table.radius
    self._setMark(ball.x - apart * aimX / length,
                  ball.y - apart * aimY / length, name)

  def toggleOverhead(self, ) -> None:
    """The 'toggleOverhead' method shows the view from above instead of
    the camera's, the corner hidden, or the camera's view again, the
    view from above in the corner; chosen during a shot, the view stays so
    once all rest."""
    self.__overhead_before__ = None
    self._setOverhead(not self.overhead)

  def toggleUnfolded(self, ) -> None:
    """The 'toggleUnfolded' method shows or hides the map of the table
    unfolded beside it."""
    self.unfolded = not self.unfolded
    self.toolBar.mapButton.checked = self.unfolded
    self.toolBar.mapButton.update()
    self.unfoldedMap.setVisible(self.unfolded)
    self._showUnfolded()

  def toggleFullMap(self, ) -> None:
    """The 'toggleFullMap' method shows the full map, 7 by 7 tables,
    instead of the table, or the table again."""
    self.fullShown = not self.fullShown
    self.toolBar.fullButton.checked = self.fullShown
    self.toolBar.fullButton.update()
    self._layoutViews()
    self._showUnfolded()

  def aimFromMap(self, aimX: float, aimY: float) -> None:
    """The 'aimFromMap' method turns the camera to aim from the cue ball
    the way 'aimX', 'aimY' on the table, a map's drag having chosen it:
    while the balls rest and the cue ball is looked from. Not while
    the aim is locked."""
    if self.aimLocked():
      return
    panel = self.panel
    if not self.resting() or self.ghosting or self.moving:
      return
    if panel.lookName != panel.cueName:
      return
    self.view.faceCamera(aimX, aimY)
    self._aimBegun()
    self._showUnfolded()

  def tapTable(self, x: float, y: float) -> None:
    """The 'tapTable' method looks from the ball nearest 'x', 'y' on the
    table, if one is within a ball's width of it. Not while the aim is
    locked."""
    if self.moving or not self.view.balls or self.aimLocked():
      return
    radius = self.view.table.radius
    nearest = min(self.view.balls,
                  key=lambda ball: math.hypot(ball.x - x, ball.y - y))
    if math.hypot(nearest.x - x, nearest.y - y) < 2.0 * radius:
      self.panel.chooseLook(nearest.name)

  def tick(self, ) -> None:
    """The 'tick' method shows the shot under way on by as long as has
    passed since the last frame, at most 50 ms."""
    now = time.monotonic()
    passed = now - (self.__frame_clock__ or now)
    self.__frame_clock__ = now
    if self.walking:
      self.view.turnAtEdge(min(max(passed, 0.0), self.__longest_frame__))
    self._stroke(now)
    self.sounds.heard()
    fast = self.playing and self.panel.fast
    if fast != self.__fast_heard__:
      self.__fast_heard__ = fast
      self.sounds.fastForward(fast)
    self.advance(min(max(passed, 0.0), self.__longest_frame__)
                 * self.playRate())
    self._computerTurn(now)
    self._readyOpponent()
    self._lockAim()
    self._showOpponent(min(max(passed, 0.0), self.__longest_frame__))
    self._showTrenches()
    self._readyPhysics()
    if (self.unfolded or self.fullShown) and not self.walking:
      self._showUnfolded()

  def playRate(self, ) -> float:
    """The 'playRate' method returns how many times as fast as it
    happened the shot under way is shown: faster while the panel's '▸▸
    Fast' is held down."""
    return self.__fast_rate__ if self.panel.fast else 1.0

  def advance(self, seconds: float) -> None:
    """The 'advance' method shows the shot under way 'seconds' further,
    as far as it has come; its call once known; and, once all rest, the
    game kept. A ball that went off the table is seen to fall, and heard
    ('_descended'): the shot shown ends no sooner than that ball lies on
    the room's floor."""
    if not self.playing:
      return
    recording = self._received()
    if not recording.count():
      return
    before, known = self.__play_time__, recording.known()
    now = max(before, min(before + seconds, known))
    balls = recording.ballsAt(now)
    falling = self._descended(recording, balls, now, before + seconds)
    if falling and recording.over:
      now = before + seconds
    self.__play_time__ = now
    self._showFallen(before, now)
    self.view.balls = balls
    if recording.pinParts:
      self.view.setPins(recording.pinsAt(now))
    self.sounds.between(recording, before, now)
    self._followTrails(recording)
    self._showCounter(recording)
    self._callIfDue()
    if recording.over and now >= known and not falling:
      self._ended()
      return
    self._setUpEarly(recording)

  def finish(self, ) -> None:
    """The 'finish' method shows the shot under way played out at once,
    waiting for the rest of it to come, a ball that went off the table
    fallen and lying, the call made and the game kept."""
    if not self.playing:
      return
    recording = self._received()
    while not recording.over:
      stretches = self.worker.waited(5.0)
      if not stretches:
        recording = self._playedHere()
        break
      for stretch in stretches:
        recording = recording.joined(stretch)
      self.__shot_recording__ = recording
    self.advance(recording.known() + 1.0)
    while self.playing:
      self.advance(1.0)

  def replay(self, ) -> None:
    """The 'replay' method shows the last shot again, from the moment it
    was struck, the call when it was known; then the balls as they lie
    now. A ball the window still holds in a drag is let go of first,
    where it was dragged to ('letGo'): the click that asks for the
    replay tells that the button which held the ball is up, its release
    taken by something else, a menu come up over the drag; 'Replay' is
    never lit and refused."""
    if not self.canReplay():
      return
    self.letGo()
    self.__replay_balls__ = self.view.balls
    self._clearTrails()
    self.__play_kind__ = 'replay'
    self.__play_time__ = 0.0
    self.panel.callWords = ''
    self.callShown = False
    self.playing = True
    self.view.balls = self.__shot_recording__.ballsAt(0.0)
    self._started()

  def chooseBreak(self, breaks: bool) -> None:
    """The 'chooseBreak' method has the lag's winner break, or let the
    other break; in keglebillard lay out, or let the other. The same
    two buttons, worded anew ('_showKegleGame'), are the right to a new
    layout of the player at the table of a keglebillard game in play
    ('layoutRight'): taken, 'layAnew', or not, 'playOn'. Not while a
    shot or a replay is shown, as the other choices; and nothing where
    the game asks neither, the balls left as they lie."""
    if self.playing or self.__window_mode__ != 'game':
      return
    phase = self.match().phase
    if self.isKegler() and phase == 'play':
      if breaks:
        self.layAnew()
      else:
        self.playOn()
      return
    if phase != 'choose':
      return
    if self.isKegler():
      self.__kegle_game__ = self.kegleGame().chosen(breaks)
      self._clearMark()
      self._clearTrails()
      self.view.balls = self.kegleGame().layoutBalls()
      self._raisePins(self.view.balls)
      self._faceTheFoot()
      self.refresh()
      return
    match = self.match().chosen(breaks)
    self.__window_match__ = match
    self._clearMark()
    self._clearTrails()
    self.view.balls = self._openingBalls(match.cueBall())
    self._faceTheFoot()
    self.refresh()

  def layAnew(self, ) -> None:
    """The 'layAnew' method lays keglebillard's table out anew for the
    player at the table, who asks for it by the right 'layoutRight'
    tells of (DDBU 7.3, 9.1): the whites on their spots, the pins up,
    red in hand, the same player to play, his series, its points and
    its streak going on ('KegleGame.laidAnew'). Nothing without the
    right."""
    if not self.layoutRight():
      return
    game, balls = self.kegleGame().laidAnew(self.view.balls)
    self.__kegle_game__ = game
    self.__layout_declined__ = None
    self._clearMark()
    self._clearTrails()
    self.view.balls = balls
    self._raisePins(balls)
    self._faceTheFoot()
    self.refresh()

  def playOn(self, ) -> None:
    """The 'playOn' method has the player at the table of a
    keglebillard game play the balls as they lie, the new layout
    'layoutRight' gives him not asked for: the choice is put away until
    the balls lie otherwise; a white waiting in its pocket goes back on
    its spot once a shot has freed it (9.2). A stroke plays on without
    it. Nothing without the right."""
    if not self.layoutRight():
      return
    self.__layout_declined__ = self.view.balls
    self.refresh()

  def skipLag(self, ball: str = None) -> None:
    """The 'skipLag' method skips the lag of a game: a coin decides who
    breaks, or 'ball' wins, white the first player's, yellow the
    second's; the winner breaks, playing white from the spot chosen, or
    in keglebillard lays out; the club board's line says so."""
    match = self.match()
    if self.__window_mode__ != 'game' or match.phase != 'lag':
      return
    if self.playing:
      return
    winner = ball or random.choice(('white', 'yellow'))
    if self.isKegler():
      game = self.kegleGame().lagged(winner).chosen(True)
      self.__kegle_game__ = game
      self.__lag_first__ = None
      self.__shot_record__ = None
      self._clearMark()
      self._clearTrails()
      self.view.balls = game.layoutBalls()
      self._raisePins(self.view.balls)
      self._faceTheFoot()
      self._saySkipped('skip.kegler', game.match.starter)
      self.refresh()
      return
    match = match.lagged(winner).chosen(True)
    self.__window_match__ = match
    self.__lag_first__ = None
    self.__shot_record__ = None
    self._clearMark()
    self._clearTrails()
    self.view.balls = self._openingBalls(match.cueBall())
    self._faceTheFoot()
    self._saySkipped('skip.carom', match.starter)
    self.refresh()

  def chooseSpot(self, number: int) -> None:
    """The 'chooseSpot' method lays the cue ball on spot 'number', 4 on
    the left of the head spot or 5 on the right, as the player breaking
    sees it, while the balls lie as a game opens: in a game before the
    break or the equalizing inning, in the sandbox before the first shot
    from there. The side is kept for the openings to come."""
    if self.playing or not self.openingSpot():
      return
    if self.__window_mode__ == 'game':
      cue = self.match().cueBall()
    else:
      cue = self.panel.cueName
    self.__opening_spot__ = number
    self._clearMark()
    self._clearTrails()
    self.view.balls = self.view.table.openingFor(cue, number)
    self.refresh()

  def respot(self, ) -> None:
    """The 'respot' method puts the cue ball and the balls frozen to it
    back on their spots (2.2.07-E)."""
    frozen = self._frozenBalls()
    if not frozen:
      return
    cue = self.panel.cueName
    self._clearMark()
    self._clearTrails()
    self.view.balls = self.view.table.respotted(self.view.balls, cue,
                                                (cue, *frozen))
    self.refresh()

  def mulligan(self, ) -> None:
    """The 'mulligan' method takes the last shot back, in the sandbox:
    the balls as they were before it, and its mark, if it had one, as it
    was; even while the shot is under way. The shot goes from the
    'History', and with it what came after it, a pin flung since (the
    debug 'flingPin')."""
    if self.__window_mode__ != 'sandbox' or self.__mulligan_balls__ is None:
      return
    self._stopPlaying()
    self._clearMark()
    self._clearTrails()
    self.__shot_record__ = None
    history = self.__shot_history__ or []
    for index in reversed(range(len(history))):
      if history[index][4] == self.__mulligan_balls__:
        del history[index:]
        break
    self.view.balls = self.__mulligan_balls__
    self._raisePins(self.view.balls)
    if self.__mulligan_mark__ is not None:
      (x, y), name = self.__mulligan_mark__
      self._setMark(x, y, name)
    self.refresh()

  def turnAim(self, yaw: float, pitch: float) -> None:
    """The 'turnAim' method turns the camera round what it looks at by
    'yaw' and 'pitch' steps of 'Aim step': left and up for one. Not
    while the aim is locked."""
    if self.aimLocked():
      return
    step = self.toolBar.stepSlider.quantity
    self.view.turnCamera(yaw * step, pitch * step)
    self._aimBegun()

  def toggleMoving(self, ) -> None:
    """The 'toggleMoving' method lets a drag on the cloth move balls, in
    the sandbox, or the camera again, a ball still held let go of first
    where it was dragged to ('letGo')."""
    if self.__window_mode__ != 'sandbox':
      return
    self.letGo()
    self.moving = not self.moving
    self.toolBar.moveButton.checked = self.moving
    self.toolBar.moveButton.update()
    self.view.setMoving(self.moving)
    self.refresh()

  def grab(self, x: float, y: float) -> None:
    """The 'grab' method takes hold of the ball nearest 'x', 'y' on the
    table, if one is within a ball's width and all rest; red alone
    while red in hand is put down ('togglePlaceRed')."""
    if self.__placing_red__ and self.resting():
      red = {ball.name: ball for ball in self.view.balls}['red']
      if math.hypot(red.x - x, red.y - y) < 2.0 * self.view.table.radius:
        self.__grabbed_ball__ = 'red'
      return
    if not self.moving or not self.resting():
      return
    radius = self.view.table.radius
    nearest = min(self.view.balls,
                  key=lambda ball: math.hypot(ball.x - x, ball.y - y))
    if math.hypot(nearest.x - x, nearest.y - y) < 2.0 * radius:
      self.__grabbed_ball__ = nearest.name

  def drag(self, x: float, y: float) -> None:
    """The 'drag' method moves the ball held to 'x', 'y', kept on the
    cloth and off the other balls."""
    name = self.__grabbed_ball__
    if not name:
      return
    if self.__placing_red__:
      placed = self.kegleGame().redPlaced(self.view.balls, x, y)
      if placed is not None:
        self.view.balls = placed
      return
    table, motion = self.view.table, self.motion
    reach = motion.reach()
    x = min(max(x, reach), table.width - reach)
    y = min(max(y, reach), table.length - reach)
    for ball in self.view.balls:
      if ball.name != name and math.hypot(ball.x - x, ball.y - y) < (
          2.0 * table.radius):
        return
    self.view.balls = tuple(Ball(name, x, y, ball.turn)
                            if ball.name == name else ball
                            for ball in self.view.balls)

  def letGo(self, ) -> None:
    """The 'letGo' method lets go of the ball held. In keglebillard's
    sandbox a white that waited in its pocket for its spot, which no
    drag reaches, is back on it if the drag has freed it
    ('KegleGame.unparked')."""
    if self.__grabbed_ball__:
      self.__grabbed_ball__ = ''
      self.__mulligan_balls__ = None
      self._clearMark()
      self._clearTrails()
      if self.isKegler() and self.__window_mode__ == 'sandbox':
        self.view.balls = self.kegleGame().unparked(self.view.balls)
      self._raisePins(self.view.balls)
      self.refresh()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _showGame(self, ) -> None:
    """Shows the game: the score, how the match stands, the choices,
    none while a shot or a replay is shown, the cue ball it gives, and
    whether it may be struck."""
    panel, match, book = self.panel, self.match(), self.phrasebook()
    rules = match.rules
    if rules.sets:
      panel.heading = book.said('heading.sets', rules.distance,
                                match.setNumber)
    else:
      panel.heading = book.said('heading.carom', rules.distance)
    rows = []
    for k in (0, 1):
      playing = k == match.current and match.phase not in ('lag', 'over')
      run = match.run if k == match.current else 0
      rows.append((playing, '%s, %s' % (match.names[k], match.balls[k]),
                   '%d' % match.scores[k], '%d' % match.innings[k],
                   '%.3f' % match.average(k), '%d' % match.best[k],
                   match.balls[k], '%d' % run))
    panel.scoreRows = tuple(rows)
    status = match.said(book)
    if match.phase == 'lag':
      lagger = 'yellow' if self.__lag_first__ is not None else 'white'
      status = book.said('status.setting', status, book.ball(lagger))
    panel.status = _sentences(status, self._formationWords())
    panel.setCueFree(False)
    panel.setSkipAvailable(match.phase == 'lag' and not self.playing)
    panel.setChooseWords(book.said('choose.break'),
                         book.said('choose.pass'))
    choices = []
    if match.phase == 'choose':
      choices.append('choose')
    if match.needsOpening() and self.__shot_record__ is None and (
        self.__opening_kind__ == 'fixed'):
      choices.append('spot')
    if match.phase == 'play' and self._frozenBalls():
      choices.append('respot')
    panel.showChoices(() if self.playing else tuple(choices))
    panel.showSpot(self.openingSpot())
    if match.phase == 'lag':
      panel.chooseCue('yellow' if self.__lag_first__ is not None
                      else 'white')
    elif match.phase not in ('choose', 'over'):
      panel.chooseCue(match.cueBall())
    panel.ready = self.settingUp() and match.phase not in ('choose',
                                                           'over')

  def _showKegleGame(self, ) -> None:
    """Shows keglebillard's game: the score, how the match stands, the
    choices (the distance before the lag, who lays out, red put down in
    hand, a new layout or playing on while the player at the table has
    the right, 'layoutRight', the status then saying why and citing the
    paragraph, the lag winner's two buttons worded for it), none while
    a shot or a replay is shown, red the cue ball, and whether it may
    be struck."""
    panel, match, book = self.panel, self.match(), self.phrasebook()
    right = self.layoutRight()
    panel.heading = book.said('heading.kegler', match.distance)
    rows = []
    for k in (0, 1):
      playing = k == match.current and match.phase not in ('lag', 'over')
      run = match.run if k == match.current else 0
      rows.append((playing, match.names[k], '%d' % match.scores[k],
                   '%d' % match.series[k], '%.2f' % match.average(k),
                   '%d' % match.best[k], ('white', 'yellow')[k],
                   '%d' % run))
    panel.scoreRows = tuple(rows)
    status = match.said(book)
    lag = match.phase == 'lag'
    if lag:
      lagger = 'yellow' if self.__lag_first__ is not None else 'white'
      status = book.said('status.setting', status, book.ball(lagger))
    inHand = match.phase == 'play' and match.inHand and not self.playing
    if inHand:
      status = book.said('status.placing', status)
    if right:
      status = book.said(_LAYOUT_STATUS[right], status, right)
    panel.status = status
    panel.setCueFree(False)
    panel.setSkipAvailable(lag and not self.playing)
    if right:
      panel.setChooseWords(book.said('choose.anew'),
                           book.said('choose.lie'))
    else:
      panel.setChooseWords(book.said('choose.layout'),
                           book.said('choose.give'))
    panel.setDistance(match.distance)
    panel.showPlacing(self.__placing_red__)
    choices = []
    if lag and self.__lag_first__ is None and not self.playing:
      choices.append('distance')
    if match.phase == 'choose' or right:
      choices.append('choose')
    if inHand and self.resting():
      choices.append('red')
    panel.showChoices(() if self.playing else tuple(choices))
    panel.showSpot(0)
    if lag:
      panel.chooseCue('yellow' if self.__lag_first__ is not None
                      else 'white')
    elif match.phase not in ('choose', 'over'):
      panel.chooseCue('red')
    panel.ready = self.settingUp() and match.phase not in ('choose',
                                                           'over')

  def _started(self, ) -> None:
    """Shows a shot under way, seen from above, but one struck by the
    stroke ('strikeAt'), seen from where the player stands: the aim, the
    choices and 'Skip lag' hidden, 'Mark' and 'Replay' greyed out."""
    self.view.stopAiming()
    if self.__stay_put__:
      pass
    elif self.__stay_down__:
      self._watchWhole()
    else:
      self._watchFromAbove()
    self._layoutViews()
    self.panel.setFastAvailable(True)
    self.panel.showChoices(())
    self.panel.setSkipAvailable(False)
    self.panel.ready = False
    self.toolBar.replayButton.setEnabled(False)
    self.__rest_clock__ = None

  def _warmWorker(self, ) -> None:
    """Starts the worker's process, so the first shot need not wait for
    it; if it cannot start, shots are played here."""
    for worker in (self.worker, *self.previewers()):
      try:
        worker.warm()
      except OSError:
        pass

  def _sceneLoaded(self, ) -> None:
    """Once the scene is in, shows the view from above where it was
    chosen, and how things stand."""
    self.view.setOverhead(self.overhead)
    self.view.setFieldOfView(self.toolBar.viewSlider.quantity)
    self.view.setAimSpeed(self.panel.speed)
    self.view.setHandShown(self.toolBar.handBox.checked)
    self.view.setShadowShown(self.toolBar.shadowBox.checked)
    if self.walking:
      self.view.setWalking(True)
      x, z = self.room.door
      self.view.walkTo(x, z, 0.0, -8.0)
      self._showInventory()
      self.view.setLooking(not self.__inventory_open__)
    self.refresh()

  def _setMark(self, x: float, y: float, name: str) -> None:
    """Shows the ghost of the cue ball at 'x', 'y', marked against the
    ball 'name', and lets the camera look from it."""
    self.__mark_place__ = (x, y)
    self.__mark_ball__ = name
    self.view.setMark(x, y, self.panel.cueName)
    if self.ghosting:
      self._lookFromGhost()
    self.panel.setGhostAvailable(True)

  def _clearMark(self, ) -> None:
    """Takes the ghost ball away, the camera looking from the cue ball if
    it looked from the ghost."""
    self._leaveGhost()
    self.__mark_place__ = None
    self.__mark_ball__ = ''
    self.view.clearMark()
    self.panel.setGhostAvailable(False)

  def _cueChanged(self, *_) -> None:
    """Takes the mark away as another ball is made the cue ball, a mark
    being a ghost of the cue ball it was made for, and the mark a
    mulligan would bring back with it; then shows how things stand."""
    self._clearMark()
    self.__mulligan_mark__ = None
    self.refresh()

  def _forgetShot(self, ) -> None:
    """Forgets the last shot, as the game, the mode or the kind it was
    played in is left: it is no longer there to be shown again
    ('canReplay')."""
    self.__shot_recording__ = None
    self.__shot_verdict__ = None

  def _say(self, said: Callable[[Phrasebook], str] | None,
           tone: str) -> None:
    """Has the club board's line and the panel's call say what 'said',
    a function of a phrasebook, returns for the one spoken, the board in
    'tone': 'point', 'foul' or 'neutral'. The function is what is kept,
    so the same is said in another language once that is spoken
    ('_saidAgain'). 'None' says nothing: the board then says how things
    stand."""
    self.__board_said__ = said
    self.__board_tone__ = tone
    self.panel.callWords = '' if said is None else said(self.phrasebook())

  def _saySkipped(self, key: str, starter: int) -> None:
    """Says, as '_say' does, that the lag was skipped, the phrase 'key'
    naming the player 'starter' of the match as he is called when it is
    said."""
    self._say(lambda book: book.said(key, self.match().names[starter]),
              'neutral')

  def _saidLine(self, ) -> str:
    """Returns what the club board's line was last told to say
    ('_say'), in the language spoken; empty when nothing."""
    said = self.__board_said__
    return '' if said is None else said(self.phrasebook())

  def _saidAgain(self, ) -> None:
    """Says again, in the language now spoken, what was said in the
    one before and is still shown: the panel's call; each shot of the
    'History'; the counter over the view; and has the call under the
    maps made anew, the shot aimed previewed again. The club board's
    line is said as the boards are shown ('_saidLine'), and a replay
    announces the last shot's call through the caller kept with its
    verdict, in the language spoken then ('_announce'): nothing of
    either is kept in words here."""
    book = self.phrasebook()
    if self.panel.callWords:
      self.panel.callWords = self._saidLine()
    history = self.__shot_history__ or []
    for index, entry in enumerate(history):
      history[index] = (entry[5](book, index + 1), *entry[1:])
    recording = self.__shot_recording__
    if recording is not None and self.view.sceneValue('counterText'):
      self._showCounter(recording)
    self.__preview_key__ = None

  def _followTrails(self, recording: Recording) -> None:
    """Draws the ways the balls have gone in the shot shown, as far as
    it is shown: the balls struck boldest, the hand behind each."""
    seconds = self.__play_time__
    trails = self.__shot_trails__ or Trails()
    self.__shot_trails__ = trails.followed(recording, seconds)
    self.view.setTrails(*self._trailsOf(recording, seconds))

  def _trailsOf(self, recording: Recording, seconds: float) -> tuple:
    """Returns the shot's trails as 'seconds' into 'recording', as
    'TableView.setTrails' takes them: each ball's way, the balls struck,
    the hand behind each."""
    struck = recording.struck()
    hands = tuple((ball.x, ball.y, ball.vx, ball.vy) for ball in struck
                  if math.hypot(ball.vx, ball.vy) > 0.0
                  and not self._hisHand(ball.name))
    trails = self.__shot_trails__ or Trails().followed(recording, seconds)
    paths = dict(zip(recording.names, trails.paths(recording, seconds)))
    return paths, tuple(ball.name for ball in struck), hands

  def _clearTrails(self, ) -> None:
    """Takes the last shot's trails away."""
    self.__shot_trails__ = None
    self.view.clearTrails()
    self.view.setCounter('')

  def _dropStaleTrails(self, ) -> None:
    """Takes the last shot's trails away if the balls no longer lie
    where it left them, laid anew by the rules."""
    recording = self.__shot_recording__
    if recording is None or self.view.balls != recording.last():
      self._clearTrails()

  def _leaveGhost(self, ) -> None:
    """Stops looking from the ghost, leaving it where it was carried."""
    if not self.ghosting:
      return
    place = self.view.ghostPlace()
    self.ghosting = False
    self.view.setGhostLook(False, (0.0, 0.0), (0.0, 0.0))
    if place is not None and self.__mark_place__ is not None:
      self.__mark_place__ = place
      self.view.setMark(*place, self.panel.cueName)

  def _lookChanged(self, name: str) -> None:
    """Has the camera look from the ball 'name', or from the ghost, then
    shows how things stand; a ball waiting in a pocket is not looked
    from ('_lookOnTable')."""
    if name == 'ghost' and self.__mark_place__ is not None:
      self.ghosting = True
      self._lookFromGhost()
    else:
      self._leaveGhost()
    self.refresh()

  def _waits(self, name: str) -> bool:
    """Tells whether the ball 'name' waits off the table, in a pocket:
    in keglebillard a white whose spot red lies on (DDBU 9.2), until a
    shot has freed the spot."""
    named = {ball.name: ball for ball in self.view.balls}
    ball = named.get(name)
    return ball is not None and isParked(ball.x, ball.y)

  def _lookOnTable(self, ) -> None:
    """Has the camera look from the cue ball again where the ball it
    was to look from waits in a pocket, off the table: there is nothing
    there to turn round or to mark against."""
    panel = self.panel
    name = panel.lookName
    if name not in ('ghost', panel.cueName) and self._waits(name):
      panel.chooseLook(panel.cueName)

  def _lookFromGhost(self, ) -> None:
    """Stands the camera at the ghost, facing the way the cue ball leaves
    the marked ball: first the way the mark sends it, coming from where it
    lies; turning the view then chooses the way and moves the ghost."""
    named = {ball.name: ball for ball in self.view.balls}
    ball, cue = named[self.__mark_ball__], named[self.panel.cueName]
    gx, gy = self.__mark_place__
    nx, ny = ball.x - gx, ball.y - gy
    dx, dy = gx - cue.x, gy - cue.y
    along = (dx * nx + dy * ny) / max(nx * nx + ny * ny, 1e-12)
    tx, ty = dx - along * nx, dy - along * ny
    if math.hypot(tx, ty) > 1e-9:
      self.view.faceCamera(tx, ty)
    self.view.setGhostLook(True, (ball.x, ball.y), (cue.x, cue.y))

  def _stepper(self, yaw: float, pitch: float) -> Callable[[], None]:
    """Returns what a key turning the aim by 'yaw' and 'pitch' steps
    does; while the right button is held for a stroke, it moves the
    point struck instead (the user): W up, S down, A left, D right."""
    return lambda: self._aimKey(yaw, pitch)

  def _aimKey(self, yaw: float, pitch: float) -> None:
    """Turns the aim by 'yaw' and 'pitch' steps, or, during a stroke,
    moves the point struck: up for a tilt up, right for a turn right,
    the cue drawn at the new point."""
    if self.__pull_press__ is None:
      self.turnAim(yaw, pitch)
      return
    self.spinBy(-pitch, -yaw)
    self._showStick()

  def _showStick(self, ) -> None:
    """Shows the cue in the scene as a stroke being pulled has it now:
    at the point struck and the rise the panel has, drawn back as far
    as it is pulled; nothing while no stroke is pulled."""
    heading = self.view.cameraHeading()
    if self.__pull_armed__ and heading is not None:
      panel = self.panel
      self.view.setStick(self.cueBall(), heading, self.__pull_drawn__,
                         panel.top, panel.side, self._laidRise(heading))

  def _laidRise(self, aim: tuple[float, float] | None) -> float:
    """Returns how far the cue's butt is lifted, in degrees, for a
    stroke of the cue ball along 'aim' at the panel's point: as far as
    the player lifted it and no less than passes over the cushion
    behind the ball ('leastRise'); the panel's picker told of that
    least, so that it and the view show the stick as it lies. With no
    aim, as the panel has it."""
    picker = self.panel.picker
    if aim is not None:
      picker.setLeast(self.leastRise(aim))
    return picker.rise

  def _showRise(self, *_) -> None:
    """Says over the view how far the cue's butt is lifted, in the
    language spoken, for as long as it is, and that it is lifted over
    the cushion where the cushion holds it up ('ShotPanel.riseWords';
    the panel's own words of it show only with the point struck);
    nothing while the cue is level, and on the computer's turn, whose
    cue is seen."""
    his = self.aimLocked() or self._hisShotShown()
    words = '' if his else self.panel.riseWords()
    self.view.setRiseWords(words[:1].upper() + words[1:])

  def _spinner(self, top: float, side: float) -> Callable[[], None]:
    """Returns what a key moving the point struck by 'top' and 'side'
    steps does."""
    return lambda: self.spinBy(top, side)

  def _lifter(self, steps: float) -> Callable[[], None]:
    """Returns what a key lifting the cue's butt by 'steps' steps
    does."""
    return lambda: self.raiseBy(steps)

  def _neutral(self, ) -> None:
    """Makes the stroke neutral for a new shot (the user: each shot
    starts neutral): the point struck the middle, the cue level, as
    level as the cushion behind the ball lets it lie once the shot is
    aimed ('_laidRise'); what the cushion made of the last shot's
    stick is forgotten."""
    picker = self.panel.picker
    picker.centre()
    picker.level()
    picker.setLeast(0.0)

  def _strikes(self, ) -> bool:
    """Tells whether the cue ball may be struck now: the balls at rest,
    none being moved, the cue ball on the table, not waiting in a
    pocket, and the game letting it."""
    if not self.resting() or self.moving:
      return False
    if self._waits(self.panel.cueName):
      return False
    if self.computerDue() and not self.__computer_striking__:
      return False
    game = self.__window_mode__ == 'game'
    return not (game and self.match().phase in ('choose', 'over'))

  def computerDue(self, ) -> bool:
    """The 'computerDue' method tells whether it is the computer's
    turn to do something in the game played (the user: "An AI
    opponent"): the second player is the computer, a game is on at the
    table, not in the room, and it is his to choose after a lag he
    won, to lag once white's shot is set, or to play, his the turn. A
    player cannot strike for it: a stroke begun then is refused, the
    barrier shown ('_strikes')."""
    if not self.__computer_level__ or self.walking:
      return False
    if self.__window_mode__ != 'game':
      return False
    match = self.match()
    if match.phase == 'lag':
      return self.__lag_first__ is not None
    if match.phase == 'choose':
      return match.lagWinner == 1
    if match.phase in ('over', ''):
      return False
    return match.current == 1

  def aimLocked(self, ) -> bool:
    """The 'aimLocked' method tells whether the aim is not the player's
    to change (the user: "when the computer is thinking, the user can
    still move his aim causing him to miss. It should be locked"): from
    when it is the computer's turn, thinking or showing its stroke,
    until its ball is struck. Watching the balls roll he may look round
    as ever."""
    return self.computerDue() and not self.playing

  def _lockAim(self, ) -> None:
    """Has the view and the panel take no aim, point struck, butt or
    power from the player while the aim is locked, and take them again
    after; asked every frame, done as it changes."""
    locked = self.aimLocked()
    if locked and not self.panel.fastButton.isEnabled():
      self.panel.setFastAvailable(True)
    if locked == self.__aim_locked__:
      return
    self.__aim_locked__ = locked
    if locked:
      self.cancelStroke()
    self.view.setAimLocked(locked)
    self.panel.picker.setEnabled(not locked)
    self.panel.powerSlider.setEnabled(not locked)
    if not self.playing:
      self.panel.setFastAvailable(locked)
    self._layoutViews()
    self._aim()
    self._showRise()

  def computerThinking(self, ) -> tuple[int, int] | None:
    """The 'computerThinking' method returns how far the computer is
    with the stroke it is thinking out: the strokes played in its head
    and how many it may play; 'None' while it thinks nothing out."""
    asked = self.__computer_asked__
    return None if asked is None else (asked[1], asked[2])

  def _computerHand(self, ) -> Skill:
    """Returns the hand the computer plays with: its level's, unless
    another was given it (tests: one that looks only a little way)."""
    if self.__computer_skill__ is not None:
      return self.__computer_skill__
    return Skill.named(self.__computer_level__)

  def _dropThinking(self, ) -> None:
    """Drops what the computer is thinking out and any answer of its
    waiting to be struck: the process thinking it out is told to let go
    of it, never waited for ('ShotWorker.drop'), and is there, ready
    still, for the next."""
    if self.__computer_asked__ is not None:
      self.opponentWorker.drop()
    self.__computer_asked__ = None
    self.__computer_answer__ = None
    if self.__foretold__ is not None:
      self.__foretold__ = None
      self.worker.drop()
    if self._presence().told:
      #  On his way to a stroke he is not to play: he stops, for now.
      self._presence().dropped()

  def _nextLie(self, ) -> tuple[Ball, ...] | None:
    """Returns the balls the next shot is played from, as soon as it may
    be set up ('settingUp'): as they lie, all at rest, or, some of them
    rolling on still, as they will come to lie, the very same; 'None'
    till then, and while a replay is shown."""
    if self.resting():
      return self.view.balls
    if not self.__early_setup__:
      return None
    return self._laidStill(self.__shot_recording__.last())

  def _computerTurn(self, now: float) -> None:
    """Has the computer take its turn, a frame at a time, never
    waiting. It has its stroke thought out by its worker
    ('Deliberation', in a process of its own, set low in the system's
    order), once the engine chosen is ready ('_readying'), from the
    moment the player could set up his own next shot and no sooner: for
    the balls as they will come to lie, while others roll on still
    ('_nextLie'). The panel's status tells how far it is. With all at
    rest it chooses at once where the game asks the lag's winner or
    offers a new layout ('_computerChooses'); else, its stroke thought
    out, the panel shows the point struck and the power, and red in hand
    is put down.

    All of it is seen ('_showOpponent'): from the moment it thinks, the
    opponent gets up from his chair and goes to the table, thinking; its
    stroke thought out, he is told it as soon as the balls will lie by
    the time he is at the ball ('_tellStroke'), walks to it, bends and
    strokes, and the game strikes as his tip meets the ball
    ('_opponentStrikes'). Not its turn, or the balls not as they were
    asked about, what it was thinking out is dropped."""
    self._hearComputer()
    if not self.computerDue():
      if self.__computer_asked__ or self.__computer_answer__:
        self._dropThinking()
      if self._lagsToo():
        self._presence().begins(self.__game_kind__, 'yellow',
                                self.view.balls, False, True)
      return
    balls = None if self.moving else self._nextLie()
    if balls is None:
      if self.playing and self._presence().told:
        #  A replay asked for: he gets up from his stroke, and begins it
        #  anew after.
        self._presence().dropped()
      return
    for thought in (self.__computer_asked__, self.__computer_answer__):
      if thought is not None and thought[0] != balls:
        self._dropThinking()
    resting = self.resting()
    if resting and self._computerChooses():
      return
    begun = self._comesToTable(balls)
    asked, answer = self.__computer_asked__, self.__computer_answer__
    if begun and answer is not None and not self._presence().told:
      if self._tellStroke(answer[1], balls):
        return  # the panel's turn is the next frame's: each has its work
    if asked is None and answer is None:
      if not self._readying():
        self._computerAsks(balls)
    elif answer is None:
      if resting and not self.opponentWorker.running:
        #  Its process is gone: thought out here, the window waiting.
        self.__computer_asked__ = None
        self._computerAnswered(self._deliberation().answered(balls), now)
        return
      self.panel.status = self.__language_book__.said(
        'opponent.thinking', min(100 * asked[1] // max(asked[2], 1), 99))
    elif resting and answer[2] is None:
      #  The table's camera turns to his aim once the eye is off it.
      if self._presence().share >= 1.0:
        self._computerAnswered(answer[1], now)
    elif resting and self._presence().strikesIn() < _FORETOLD:
      self._foretell(answer[1])

  def _hearComputer(self, ) -> None:
    """Takes in how far the computer's worker is with the stroke it is
    thinking out, if any, and the stroke once it has it, whatever is
    shown meanwhile, never waiting. The status, which told how far it
    was, then says how things stand again."""
    asked = self.__computer_asked__
    if asked is None:
      return
    for step in self.opponentWorker.received():
      if step[0] == 'answer':
        self.__computer_asked__ = None
        self.__computer_answer__ = asked[0], step[1], None
        self.refresh()
        return
      self.__computer_asked__ = asked[0], step[1], step[2]

  def _computerChooses(self, ) -> bool:
    """Has the computer choose, all at rest, where the game asks it to:
    it breaks or lays out itself where it won the lag, and plays the
    balls as they lie where it might have them laid out anew. Tells
    whether there was anything to choose."""
    match = self.match()
    if match.phase == 'choose':
      self.chooseBreak(True)
      return True
    if self.isKegler() and match.phase == 'play' and self.layoutRight():
      self.playOn()
      return True
    return False

  def _readyOpponent(self, ) -> None:
    """Has the computer's process started and made ready to think while
    a computer plays the second seat and thinks nothing out: for the
    game played, the engine chosen and its hand's level, and again as
    one of them changes (a 'Deliberation' of kind 'ready'). Its first
    answer then waits neither for the process nor for its kernels, which
    take some seconds to compile the first time on a machine. By the new
    simulation not before a worker has that ready ('_readying'), so that
    one process compiles it and not two; what else two of them may want
    at once is compiled by the first that comes to it
    ('kernelsLoaded'). Never waited for: a stroke asked for meanwhile is
    turned to as soon as the piece in hand is done. A process that cannot
    be started is found out as a stroke is asked of it."""
    if not self.__computer_level__ or self.__computer_asked__ is not None:
      return
    if self._readying():
      return
    kegler, worker = self.isKegler(), self.opponentWorker
    wanted = (self.__game_kind__, self.__physics_code__,
              self.__computer_level__)
    if wanted == self.__computer_ready__:
      worker.received()
      return
    self.__computer_ready__ = wanted
    table = self.view.table
    kegle = KegleTable(table) if kegler else None
    job = Deliberation('ready', self.engine(), self.cue, kegle,
                       'red' if kegler else 'white', False, None, False,
                       self._computerHand(), 0)
    try:
      worker.start(job, kegle.opening() if kegler else table.opening())
    except OSError:
      worker.close()

  def _deliberation(self, ) -> Deliberation:
    """Returns what the computer is to think out now: a lag for its
    ball, or a stroke of the game played, three-cushion's (at a break
    red first) or keglebillard's (the series as it stands, red in hand
    to be put down); by the engine that will play it ('engine'); seeded
    anew each time, the first seed drawn at random unless one was
    given."""
    match, kegler = self.match(), self.isKegler()
    if self.__computer_seed__ is None:
      self.__computer_seed__ = random.SystemRandom().randrange(2 ** 30)
    self.__computer_seed__ += 1
    hand, seed = self._computerHand(), self.__computer_seed__
    kegle = KegleTable(self.view.table) if kegler else None
    if match.phase == 'lag':
      return Deliberation('lag', self.engine(), self.cue, None, 'yellow',
                          False, None, False, hand, seed)
    if kegler:
      return Deliberation('kegler', self.engine(), self.cue, kegle,
                          match.cueBall(), False, match.streak,
                          match.inHand, hand, seed)
    return Deliberation('carom', self.engine(), self.cue, None,
                        match.cueBall(), self._redFirst(), None,
                        False, hand, seed)

  def _computerAsks(self, balls: tuple[Ball, ...]) -> None:
    """Has the computer's worker think out its stroke for 'balls' as
    they lie; a process that cannot be started leaves it thought out in
    the window ('_computerTurn')."""
    job = self._deliberation()
    budget = (job.skill.kegles if job.kind == 'kegler'
              else job.skill.caroms)
    self.__computer_asked__ = (balls, 0, budget)
    try:
      self.opponentWorker.start(job, balls)
    except OSError:
      self.opponentWorker.close()
    self.panel.status = self.__language_book__.said(
      'opponent.thinking', 0)

  def _computerAnswered(self, answer: dict, now: float) -> None:
    """Shows the stroke the computer has decided on: red in hand put down
    where it chose ('_redPutDown'); the table's camera, come back to
    after the shot, turned to its aim, round its ball; the panel's
    point struck and power showing the stroke."""
    laid = self._redPutDown(answer, self.view.balls)
    if laid != self.view.balls:
      self.view.balls = laid
      self._raisePins(laid)
    self._showAnswer(answer)
    self._headTo(*answer['aim'])
    self._laidRise(answer['aim'])
    self.__computer_answer__ = self.view.balls, answer, now
    self.refresh()

  def _redPutDown(self, answer: dict,
                  balls: tuple[Ball, ...]) -> tuple[Ball, ...]:
    """Returns 'balls' with red in hand where the computer's 'answer' puts
    it; as they are where it puts none, or on a place the rules refuse,
    the balls having moved since."""
    place = answer.get('place')
    if place is None or not self.isKegler():
      return balls
    laid = self.kegleGame().redPlaced(balls, *place)
    return balls if laid is None else laid

  def _showAnswer(self, answer: dict) -> None:
    """Has the panel show the point struck and the power of the stroke
    'answer' the computer decided on, the butt not lifted."""
    panel = self.panel
    panel.picker.level()
    panel.picker.setHit(answer['top'], answer['side'])
    slider = panel.powerSlider
    slider.quantity = min(max(0.001 * answer['speed'], slider.low),
                          slider.high)

  def _computerStrikes(self, answer: dict) -> None:
    """Strikes the stroke the computer decided on, whatever the panel
    has come to show since, as a stroke of the player's is struck,
    its stick as level as the cushion behind its ball lets it lie, as it
    thought the stroke out ('Imagination'); at a lag it strikes its ball
    with white's shot as the player set it."""
    self.__computer_answer__ = None
    setting = self._computerSetting(answer)
    self.__computer_striking__ = True
    self.__stay_down__ = True
    try:
      self._strike(setting)
    finally:
      self.__computer_striking__ = False
      self.__stay_down__ = False

  def _computerSetting(self, answer: dict) -> tuple:
    """Returns the stroke 'answer' as '_strike' takes it, the panel
    showing it."""
    self._showAnswer(answer)
    panel = self.panel
    return (*answer['aim'], panel.speed, panel.top, panel.side,
            self._laidRise(answer['aim']))

  def _foretell(self, answer: dict) -> None:
    """Has the worker play the stroke 'answer' already, the opponent's
    tip about to meet the ball, so that the ball is off at that very
    moment and not some hundredths later; asked again, takes in what has
    come of it ('_playOut')."""
    if self.__foretold__ is not None:
      self.__foretold__[1].extend(self.worker.received())
      return
    balls = self._struckBalls(self._computerSetting(answer))
    self.__foretold__ = balls, []
    try:
      self.worker.start(self.recorderFor(balls), balls)
    except OSError:
      self.worker.close()

  def _presence(self, ) -> OpponentPresence:
    """Returns the opponent as he is seen at the table, made when first
    asked for."""
    if self.__opponent_presence__ is None:
      self.__opponent_presence__ = OpponentPresence(self.view)
    return self.__opponent_presence__

  def opponentPhase(self, ) -> str:
    """The 'opponentPhase' method returns the word for what the opponent
    is seen to do at the table or in his chair ('Adversary.phase'): 'away'
    while he is not there."""
    adversary = self._presence().adversary
    return 'away' if adversary is None else adversary.phase()

  def _hisHand(self, name: str) -> bool:
    """Tells whether the ball 'name' of the shot shown was struck by the
    opponent, seen at the table with his own hand and stick: no drawn
    hand is laid behind it. A replay, where he does not strike, and the
    'History' show one."""
    if not (self.playing and self.__computer_shot__):
      return False
    lag = (self.__shot_record__ or {}).get('kind') == 'lag'
    return self.__play_kind__ == 'shot' and (not lag or name == 'yellow')

  def _comesToTable(self, balls: tuple[Ball, ...]) -> bool:
    """Has the opponent begin his turn from 'balls' as they will lie, once
    he has got up from his last stroke, and tells whether he has. He
    knows his stroke once he is told; till then he thinks."""
    presence = self._presence()
    if presence.told:
      return True
    match = self.match()
    lag = match.phase == 'lag'
    inHand = self.isKegler() and not lag and match.inHand
    cue = 'yellow' if lag else match.cueBall()
    return presence.begins(self.__game_kind__, cue, balls, inHand)

  def _lagsToo(self, ) -> bool:
    """Tells whether the opponent is to lag with the player, white's shot
    not set yet: his turn as much as the player's, he gets up and comes to
    the table meanwhile, and is not waited for after."""
    if not self.__computer_level__ or self.walking or self.playing:
      return False
    if self.__window_mode__ != 'game' or self.moving:
      return False
    return self.match().phase == 'lag' and self.__lag_first__ is None

  def _tellStroke(self, answer: dict, balls: tuple[Ball, ...]) -> bool:
    """Tells the opponent the stroke 'answer' from 'balls', as soon as he
    may be on his way to it: the last ball lying before his hand is on
    the cloth. Returns whether it has."""
    presence = self._presence()
    named = {ball.name: ball for ball in self._redPutDown(answer, balls)}
    ball = named[presence.cueName]
    aim = answer['aim']
    length = math.hypot(*aim)
    place = self.view.scenePlace(ball.x, ball.y, self.view.table.radius)
    place = place.x(), place.y(), place.z()
    way = aim[0] / length, 0.0, -aim[1] / length
    rolling = self._restsIn()
    if rolling > presence.leadFor(place, way):
      return False
    slider = self.panel.powerSlider
    speed = 1000.0 * min(max(0.001 * answer['speed'], slider.low),
                         slider.high)
    top, side = answer['top'], answer['side']
    rise = self.clearance().leastRise(ball, *aim, top, side)
    presence.decides(place, way, speed, top, side, rise, rolling)
    return True

  def _restsIn(self, ) -> float:
    """Returns in how many seconds of the opponent's the last ball lies
    still, who goes as fast as the shot is shown; infinite while that is
    not known."""
    if not self.playing:
      return 0.0
    recording = self.__shot_recording__
    if not recording.over:
      return math.inf
    left = recording.known() - self.__play_time__
    return max(left, 0.0) * self.__turn_rate__

  def _showOpponent(self, seconds: float) -> None:
    """Moves the opponent on by a frame of 'seconds' (the user: "it should
    force the user away from the table a bit and then show an 3d model
    of an opponent take a shot"): thinking, walking, stroking, watching
    the balls and stepping back, as fast as the shot is shown, or
    '__hurry_rate__' times while 'Fast' is held; strikes for him as his
    tip meets the ball; and has the player's eye step back from the
    table and to it again ('_watches'). While the turn is not his he sits
    in his chair by the wall (the user: "when it's not his turn, he should
    sit in a chair"), from the start of the game on. While the second
    player is a person, or no game is on at the table, he is not there."""
    presence = self._presence()
    if self.walking or presence.kind not in ('', self.__game_kind__):
      presence.atOnce()
    if self.walking:
      return
    self._tellShown()
    if self.__computer_level__ and self.__window_mode__ == 'game':
      presence.attends(self.__game_kind__)
    else:
      presence.gone()
    rate = self.__turn_rate__
    if self.playing:
      rate *= self.playRate()
    elif self.panel.fast:
      rate *= self.__hurry_rate__
    over = presence.advance(rate * seconds, self.resting())
    if over is not None:
      self._opponentStrikes(over)
    self._fallSeen()
    his = (self.computerDue() or self._hisShotShown() or self._lagsToo())
    presence.seen(seconds, self._watches(), his, self.view.balls)

  def _tellShown(self, ) -> None:
    """Tells the opponent what is shown on the table now, for him to follow
    with his eyes: the balls lying, or the shot or replay under way as far
    as it is known, one that goes off the table down to the floor."""
    if not self.playing:
      self._presence().shows(self.view.balls)
      return
    self._presence().shows(self.view.balls, self.__struck_balls__,
                           self.__shot_recording__, self.__play_time__,
                           self.__shot_descents__)

  def _opponentStrikes(self, over: float) -> None:
    """Strikes for the opponent, his tip having met the ball 'over'
    seconds ago, and shows the shot on by as much. He waits, the tip at
    the ball, where the game does not let him, and while nothing has
    come yet of the shot the worker was asked for beforehand: its first
    on a machine that has it to compile."""
    presence, answer = self._presence(), self.__computer_answer__
    foretold = self.__foretold__
    if foretold is not None and self.worker.running:
      foretold[1].extend(self.worker.received())
      if not foretold[1]:
        presence.held()
        return
    if answer is not None and answer[2] is not None and self.resting():
      self._computerStrikes(answer[1])
    if not (self.playing and self.__computer_shot__):
      presence.held()
      return
    self._tellShown()
    presence.struck()
    self.advance(over)

  def _watches(self, ) -> bool:
    """Tells whether the player's eye is drawn back from the table: on
    the computer's turn, from the moment its shot may be set up until
    that is struck and the next is the player's to set up; and while a
    ball goes off the table."""
    if self.__shot_descents__ and self.playing \
        and self.__play_kind__ == 'shot':
      return True
    if self.computerDue() and self._nextLie() is not None:
      return True
    return self._hisShotShown()

  def _hisShotShown(self, ) -> bool:
    """Tells whether the shot shown is the computer's own stroke, the next
    not to be set up yet."""
    return (self.playing and self.__computer_shot__
            and self.__play_kind__ == 'shot' and not self.__early_setup__)

  def _fallSeen(self, ) -> None:
    """Has the player step back in time to see a ball that is about to go
    off the table fall, and follow it ('OpponentPresence.falls') till it
    lies; then he looks at the table and the opponent again."""
    if not self.playing or self.__play_kind__ == 'replay':
      self._presence().fallen()
      return
    recording, now = self.__shot_recording__, self.__play_time__
    descents, table = self.__shot_descents__ or {}, self.view.table
    for time, touch in recording.touches:
      if touch.kind != 'off' or now < time - _FALL_SEEN:
        continue
      name = touch.first
      if name not in descents:
        solids = Descent.solidsOf(table, self.room, self.__game_kind__)
        descents[name] = Descent.of(recording, name, time, table.radius,
                                    solids)
        self.__shot_descents__ = descents
      way = descents[name]
      if now >= time and way.lies(now):
        self._presence().fallen()
        return
      balls = {ball.name: ball for ball in self.view.balls}
      ball = way.ballAt(now) if now >= time else balls[name]
      ways = [way.ballAt(time + 0.25 * k) for k in range(1, 9)]
      places = [self.view.scenePlace(each.x, each.y, table.radius + each.z)
                for each in (ball, *ways)]
      place = places[0]
      self._presence().falls((place.x(), place.y(), place.z()), tuple(
        (each.x(), each.z()) for each in places[1:]))
      return

  def _strike(self, setting: tuple) -> None:
    """Strikes the cue ball as 'setting' has it, the aim across and
    along, the speed, the point up and to the right and, if it holds a
    sixth, the rise of the cue's butt, level if not, as 'shoot' does.
    White's lag shot being set, what the club board's line last said,
    a lag to be played again or one not played, is said no longer: the
    line tells who sets his shot again."""
    if not self._strikes():
      return
    self._stopPlacing()
    game = self.__window_mode__ == 'game'
    match = self.match()
    if game and match.phase == 'lag':
      if self.__lag_first__ is None:
        self.__lag_first__ = setting
        self._say(None, 'neutral')
        self.panel.chooseCue('yellow')
        self._neutral()
        self.refresh()
        return
      balls = self._struckBalls(setting)
      self.__shot_record__ = {'kind': 'lag'}
      self.__lag_first__ = None
      self._play(balls)
      return
    before = self.view.balls
    self.__shot_record__ = {
      'kind': 'shot', 'cue': self.panel.cueName,
      'owner': match.cueBall() if game else '', 'before': before,
      'aim': tuple(setting[:2]), 'late': self._late(),
      'opening': self._redFirst(),
    }
    if not game:
      self.__mulligan_balls__ = before
      mark = self.markPlace()
      self.__mulligan_mark__ = (mark, self.__mark_ball__) if mark else None
    self._play(self._struckBalls(setting), setting[2])

  def _struckBalls(self, setting: tuple) -> tuple[Ball, ...]:
    """Returns the balls as 'setting' strikes them, as '_strike' plays
    them: in a lag with white's shot set, white so and yellow by
    'setting', both at once; else the cue ball by 'setting'. A setting
    is the aim across and along, the speed, the point struck up and to
    the right, and the rise of the cue's butt; one of five, without the
    rise, is a level stroke."""
    radius = self.view.table.radius
    lag = self.__window_mode__ == 'game' and self.match().phase == 'lag'
    if lag and self.__lag_first__ is not None:
      shots = {'white': self.__lag_first__, 'yellow': setting}
    else:
      shots = {self.panel.cueName: setting}
    return tuple(self.cue.sent(ball, *shots[ball.name][:5], radius,
                               *shots[ball.name][5:])
                 if ball.name in shots else ball
                 for ball in self.view.balls)

  def _raisePins(self, balls: tuple[Ball, ...]) -> None:
    """Sets the pins up on their spots for a shot of 'balls', in
    keglebillard: those clear of every ball, the others off the table
    till a shot frees their spots (8.3)."""
    if self.isKegler():
      names = tuple(ball.name for ball in balls)
      field = self.recorderFor(balls).fieldOf()
      self.view.setPins(field.rows(names))

  def _showHands(self, balls: tuple[Ball, ...]) -> None:
    """Shows, with no ways drawn yet, the hand behind each of 'balls'
    struck, where it sets off, along the way it leaves."""
    struck = tuple(ball for ball in balls
                   if math.hypot(ball.vx, ball.vy) > 0.0)
    hands = tuple((ball.x, ball.y, ball.vx, ball.vy) for ball in struck
                  if not self._hisHand(ball.name))
    self.view.setTrails({}, tuple(ball.name for ball in struck), hands)

  def _beginStroke(self, start: float, speed: float) -> None:
    """Begins the cue's stroke at 'start', on the clock, to meet the
    ball '__stroke_lead__' later, sending it off at 'speed' mm/s, and
    shows the cue as it is now."""
    self.__stroke_start__ = start
    self.__stroke_most__ = self.backswingOf(speed)
    self._stroke(time.monotonic())

  def _stroke(self, now: float) -> None:
    """Shows the cue as its stroke has it 'now', on the clock, drawn
    back or following through; once followed through, the stroke is
    over, the cue left there."""
    start = self.__stroke_start__
    if start is None:
      return
    wait, seconds = self.__stroke_lead__, now - start
    self.view.setCueBack(cueBackAt(seconds, wait, self.__stroke_most__))
    if seconds >= wait + FOLLOW_SECONDS:
      self.__stroke_start__ = None

  def _setOverhead(self, overhead: bool) -> None:
    """Shows the table from above, the corner hidden, or the camera's
    view, the view from above in the corner, the toolbar's 'Top view'
    lit to match."""
    self.overhead = True if overhead else False
    self.toolBar.topButton.checked = self.overhead
    self.toolBar.topButton.update()
    self.view.setOverhead(self.overhead)

  def _watchFromAbove(self, ) -> None:
    """Shows the table from above for a shot, the view before kept to
    come back to."""
    if self.__overhead_before__ is None:
      self.__overhead_before__ = self.overhead
    self._setOverhead(True)

  def _watchWhole(self, ) -> None:
    """Has the camera take in the whole table for a stroke's shot, from
    where the player stands, the view before kept to come back to (the
    user: after the shot, catch the entire table)."""
    if self.__whole_before__ is None:
      self.__whole_before__ = self.view.cameraState()
    self.__glide_back__ = None
    self.view.watchWhole()

  def _backFromWhole(self, ) -> None:
    """Has the camera glide back to how it looked before the shot was
    watched whole, round the cue ball once it rests; how it looked is
    kept for a heading taken while it glides ('_headTo'), nothing when
    there was no such view to come back from."""
    before = self.__whole_before__
    self.__whole_before__ = None
    self.__glide_back__ = before
    if before is not None:
      self.view.glideCamera(*before)

  def _headTo(self, aimX: float, aimY: float) -> None:
    """Turns the camera to head 'aimX', 'aimY' along the cloth, only its
    heading changed, its pitch kept. While it glides back from watching
    a shot whole ('_backFromWhole') it is sent gliding anew, to how it
    looked before the shot, round what it looks at now, headed so, the
    short way round: a turn made on the way ('TableView.faceCamera')
    sets off from the pitch the glide is passing through, and keeps
    it."""
    back, now = self.__glide_back__, self.view.cameraState()
    gliding = self.view.sceneValue('cameraGliding')
    if back is None or now is None or not gliding:
      self.view.faceCamera(aimX, aimY)
      return
    _, turn, distance, view = back
    yaw = math.degrees(math.atan2(-aimX, aimY))
    yaw = turn.y() + (yaw - turn.y() + 180.0) % 360.0 - 180.0
    self.view.glideCamera(now[0], QVector3D(turn.x(), yaw, turn.z()),
                          distance, view)

  def _stance(self, ) -> Stance:
    """Returns how the player first stands at the cue ball as the view
    comes back to it ('Stance'): on the table played, in keglebillard
    among its pins."""
    table = self.view.table
    return Stance(table, KegleTable(table) if self.isKegler() else None)

  def _aimFirst(self, balls: tuple[Ball, ...], cue: str) -> None:
    """Turns the camera to the first aim of the shot played next with
    the ball 'cue' from 'balls' as they will lie (the user): at the
    nearest other ball no pin is in the way of, or, every ball barred,
    past the pins with half a ball's air ('Stance.headingOf'); only its
    heading, its pitch kept ('_headTo'). The heading stays where there
    is no other ball on the table to face, and while another ball than
    the cue ball, or the ghost, is looked from."""
    panel = self.panel
    if self.ghosting or panel.lookName != panel.cueName:
      return
    heading = self._stance().headingOf(balls, cue)
    if heading is not None:
      self._headTo(*heading)

  def _aimAfter(self, record: dict | None) -> None:
    """Turns the camera to the first aim ('_aimFirst') after the shot
    struck as 'record' has it, played out and judged, the balls laid
    for the next. Not after a lag or a pin flung (the debug), nor where
    the game is not played on from the balls as they lie: three-
    cushion's opening and keglebillard's new layout, where the camera
    faces the foot ('_faceTheFoot'), red in hand, to be put down by the
    player first, a game choosing or over; nor for a cue ball waiting
    in a pocket."""
    if record is None or record['kind'] != 'shot':
      return
    if self.__window_mode__ == 'game':
      match = self.match()
      if match.phase != 'play':
        return
      if self.isKegler() and (match.inHand or match.layout):
        return
    cue = self.panel.cueName
    if not self._waits(cue):
      self._aimFirst(self.view.balls, cue)

  def _outcome(self, recording: Recording) -> Outcome:
    """Returns what tells from when the outcome of the shot 'recording'
    is settled ('Outcome'): on the table of the motion, in keglebillard
    with the pins as they were set up for it."""
    if not self.isKegler():
      return Outcome(self.motion)
    recorder = self.recorderFor(recording.ballsAt(0.0))
    return Outcome(self.motion, recorder.fieldOf())

  def _backFromAbove(self, ) -> None:
    """Shows the view as it was before a shot was watched from above,
    unless the player chose one meanwhile."""
    before = self.__overhead_before__
    self.__overhead_before__ = None
    if before is not None:
      self._setOverhead(before)

  def _play(self, balls: tuple[Ball, ...], power: float = None) -> None:
    """Plays 'balls', just struck: the worker asked for the shot, shown
    as it comes, the mark taken away, the hand's cue meeting the ball
    now and following through ('_beginStroke'). The cue swings and
    sounds as hard as it was struck: 'power', the speed the stroke was
    set to, mm/s, the fastest ball's if not given; with the butt up the
    ball leaves slower along the cloth than the arm struck."""
    self._clearMark()
    self._clearTrails()
    self._showHands(balls)
    speed = max(math.hypot(ball.vx, ball.vy) for ball in balls)
    if power is not None:
      speed = max(speed, power)
    self._beginStroke(time.monotonic() - self.__stroke_lead__, speed)
    self._playOut(balls, self.recorderFor(balls))
    self.sounds.struck(speed)
    self._started()

  def _playOut(self, balls: tuple[Ball, ...], recorder: object) -> None:
    """Has the worker play 'balls' as 'recorder' has the shot, the pins
    set up, shown as it comes; the balls as they lay before it are kept
    for a shot let go ('_stopPlaying'). Trenches still asked of the
    worker are dropped for it ('_steppedTrenches'). The computer's own
    stroke the worker is at already ('_foretell')."""
    self._raisePins(balls)
    self._forgetTrenches()
    self.__physics_lacking__ = False
    self.__before_balls__ = self.view.balls
    self.view.balls = balls
    self.__struck_balls__ = balls
    self.__computer_shot__ = self.__computer_striking__
    self.__play_recorder__ = recorder
    self.__shot_recording__ = Recording(tuple(ball.name for ball in balls),
                                        recorder.rate)
    self.__shot_verdict__ = None
    self.__early_at__ = None
    self.__early_setup__ = False
    self.__aimed_early__ = False
    self.__shot_descents__ = None
    self.__play_time__ = 0.0
    self.__play_kind__ = 'shot'
    self.callShown = False
    self.playing = True
    foretold, self.__foretold__ = self.__foretold__, None
    if foretold is not None and foretold[0] == balls:
      for stretch in foretold[1]:
        self.__shot_recording__ = self.__shot_recording__.joined(stretch)
      return
    try:
      self.worker.start(recorder, balls)
    except OSError:
      self.worker.close()

  def _descended(self, recording: Recording, balls: tuple[Ball, ...],
                 now: float, until: float) -> bool:
    """Has every ball that is off the table 'now', 'balls' as they are
    then in 'recording', fall from where it left ('Descent'), and tells
    whether any is still on its way 'until' then. A ball gone into a
    pocket is not off the table, and one laid aside before the shot fell
    in another."""
    descents = self.__shot_descents__ or {}
    aside = {ball.name for ball in balls if isParked(ball.x, ball.y)}
    for time, touch in recording.touches if aside else ():
      name = touch.first
      if touch.kind != 'off' or name in descents or name not in aside:
        continue
      table = self.view.table
      solids = Descent.solidsOf(table, self.room, self.__game_kind__)
      descents[name] = Descent.of(recording, name, time, table.radius,
                                  solids)
    self.__shot_descents__ = descents
    return any(not descents[name].lies(until) for name in aside
               if name in descents)

  def _showFallen(self, before: float, now: float) -> None:
    """Shows the balls that went off the table where they are 'now' in
    the shot, falling or lying, the scene alone placing them so
    ('TableView.setFallen'), and has them heard striking the floor since
    'before'."""
    descents = (self.__shot_descents__ or {}).items()
    self.view.setFallen({name: way.ballAt(now) for name, way in descents})
    for _, way in descents:
      for speed in way.landingsIn(before, now):
        self.sounds.dropped(speed)

  def _received(self, ) -> Recording:
    """Returns the shot shown, with what has come of it since; played
    here if the worker is gone before it is over."""
    recording = self.__shot_recording__
    if self.__play_kind__ != 'shot' or recording.over:
      return recording
    for stretch in self.worker.received():
      recording = recording.joined(stretch)
    self.__shot_recording__ = recording
    if not recording.over and not self.worker.running:
      return self._playedHere()
    return recording

  def _playedHere(self, ) -> Recording:
    """Plays the shot shown here, all of it at once, the worker being
    gone or stuck. A shot the engine cannot play here either is let go
    ('_shotFailed') and what it raised is raised on, once: no frame
    plays it again."""
    balls = self.__struck_balls__
    recorder = self.__play_recorder__ or self.recorderFor(balls)
    try:
      recording = recorder.recorded(balls)
    except Exception:
      self._shotFailed()
      raise
    self.__shot_recording__ = recording
    return recording

  def _shotFailed(self, ) -> None:
    """Lets go of the shot shown, which the engine could not play or
    the referee could not call ('_verdict'): the balls at rest as before
    it, the game as it was, the club board's line saying so, at a lag
    as anywhere, until the next shot is called: struck, that shot rolls
    under the line still. At a lag it goes sooner, as white's shot is
    set for the new lag ('_strike') or the lag is skipped."""
    self._stopPlaying()
    self.__shot_record__ = None
    self._say(lambda book: book.said('call.failed'), 'neutral')
    self.refresh()

  def _stopPlaying(self, ) -> None:
    """Stops showing a shot under way, its trails taken away: one not
    played out is let go, the balls at rest as they lay before it; a
    replay leaves the balls as they lie; in keglebillard the pins are
    set up for them. A stroke pulled back is called off, nothing struck.
    A ball held in a drag is no longer held, without a word: whoever
    stops a shot with a ball still held lays the balls anew (a new
    game, another kind, a mulligan), and the button let go later
    ('letGo') then finds nothing to let go of, nothing of the new lie
    to take away. Where the balls stay as they lie, another mode or the
    table left, the ball was let go of before this, as the button does
    ('setMode', 'enterRoom'). The view is as it was before."""
    self.cancelStroke()
    self._dropThinking()
    self.__grabbed_ball__ = ''
    self.__stroke_start__ = None
    if self.playing:
      self._clearTrails()
    if self.playing and self.__play_kind__ == 'shot':
      self.__shot_recording__ = None
      self.__shot_verdict__ = None
      self.view.balls = self.__before_balls__
      self._raisePins(self.view.balls)
    if self.playing and self.__play_kind__ == 'replay':
      self.view.balls = self.__replay_balls__
      self.__replay_balls__ = None
      self._raisePins(self.view.balls)
    self._backFromAbove()
    self._backFromWhole()
    self.playing = False
    self.__play_kind__ = ''
    self.__early_setup__ = False
    self.__early_at__ = None
    self.panel.setFastAvailable(False)
    self._layoutViews()

  def _verdict(self, ) -> tuple | None:
    """Returns the call on the shot shown, once it is over: the call,
    or for a lag the winning ball; the call in the words of the language
    spoken as it was first made; when in the shot it was known; and how
    the shot is called in a phrasebook's language ('_callerOf'), by
    which it is said, and said again should another be spoken. 'None'
    until it is over. A shot whose call cannot be made, the referee
    raising, is let go as one the engine could not play ('_shotFailed')
    and what was raised is raised on, once: there is then no shot left
    for a later frame to ask the call of."""
    if self.__shot_verdict__ is not None:
      return self.__shot_verdict__
    recording, record = self.__shot_recording__, self.__shot_record__
    if recording is None or not recording.over or record is None:
      return None
    try:
      caller, when = self._callerOf(recording, record)
      called = caller(self.phrasebook())
    except Exception:
      self._shotFailed()
      raise
    self.__shot_verdict__ = (*called, when, caller)
    return self.__shot_verdict__

  def _callerOf(self, recording: Recording,
                record: dict) -> tuple[Callable, float]:
    """Returns how the shot 'recording', over, struck as 'record' has
    it, is called, and when in the shot the call was known. The first is
    a function of a phrasebook returning the call, for a lag the winning
    ball, keglebillard's lag judged by its own referee on its own table,
    citing DDBU's section 2 ('KegleReferee.lagCall'), for a pin flung
    nothing, and the call in that book's words: the referee asked
    again, by what he went by, the touches, the balls before and after,
    the pins down, the series as it stood, and not by the recording, so
    that a call may be said in another language long after, the game
    gone on ('_announce', '_keepHistory')."""
    touches, after = recording.touchesOf(), recording.last()
    known, judge = recording.known(), self.referee()
    rules, motion = judge.rules, judge.motion
    if record['kind'] == 'fling':
      pin = record['pin']
      gone = any(int(row[0]) == pin and row[8] > 1.5
                 for row in recording.lastPins())
      key = 'fling.gone' if gone else 'fling.stayed'
      return (lambda book: (None, book.said(key, pin))), known
    if record['kind'] == 'lag' and self.isKegler():
      table = self.kegleGame().table
      return (lambda book: tuple(KegleReferee(table, book).lagCall(
        touches, after))), known
    if record['kind'] == 'lag':
      return (lambda book: tuple(Referee(rules, motion, book).lagCall(
        touches, after))), known
    if self.isKegler():
      recorder = self.recorderFor(recording.ballsAt(0.0))
      if self.__window_mode__ == 'game':
        game = self.kegleGame()
        shot = game.shotOf(recording, recorder, game.match.inHand)
        table, streak = game.table, game.match.streak
      else:
        shot = KegleShot(touches, recorder.fallenOf(recording))
        table, streak = recorder.motion.table, Streak()
      return (lambda book: _worded(
        KegleReferee(table, book).call(shot, streak))), known
    aimX, aimY = record['aim']
    shot = Shot(record['cue'], record['owner'], record['before'],
                touches, after, record['opening'], aimX, aimY, False,
                record['late'])
    count = judge.decidedAt(shot)
    when = known if count < 0 else recording.timeOf(count)
    return (lambda book: _worded(
      Referee(rules, motion, book).call(shot))), when

  def _callIfDue(self, ) -> None:
    """Shows the call on the shot shown, once the moment it was known is
    shown."""
    if self.callShown:
      return
    verdict = self._verdict()
    if verdict is not None and self.__play_time__ >= verdict[2]:
      self._announce(verdict)

  def _announce(self, verdict: tuple) -> None:
    """Shows the call 'verdict' has, on the panel and the club board,
    a fanfare for a point, and the counter with it."""
    call, caller = verdict[0], verdict[3]
    tone = 'point' if _scored(call) else (
      'foul' if getattr(call, 'foul', False) else 'neutral')
    self._say(lambda book: caller(book)[1], tone)
    self.callShown = True
    if _scored(call):
      self.sounds.fanfare()
    recording = self.__shot_recording__
    if recording is not None:
      self._showCounter(recording)
    self._pushBoards()

  def _ended(self, ) -> None:
    """Ends showing the shot: a replay leaves the balls as they lie; a
    shot leaves them at rest, the game kept, the point struck the middle
    again for the next shot (the user), the camera turned to that
    shot's first aim ('_aimAfter'), unless all of it was done as the
    outcome was settled ('_setUpEarly'). A shot the engine cut at its
    limit, the balls still moving in its last sample, leaves them
    stopped where they lie ('_laidStill'), so the game goes on; it is
    called as far as it went."""
    kind = self.__play_kind__
    self.playing = False
    self.__play_kind__ = ''
    self._backFromAbove()
    self._backFromWhole()
    self.panel.setFastAvailable(self.aimLocked())
    self._layoutViews()
    if kind == 'replay':
      self.view.balls = self.__replay_balls__
      self.__replay_balls__ = None
      self._raisePins(self.view.balls)
      self._dropStaleTrails()
      self.refresh()
      return
    self.view.balls = self._laidStill(self.__shot_recording__.last())
    self._keepHistory()
    if self.__early_setup__:
      #  The game was kept, and the first aim taken, as the next shot's
      #  ball lay still and the outcome was settled.
      self.__early_setup__ = False
      self._dropStaleTrails()
      if self.__aimed_early__:
        self._clearTrails()
      self.refresh()
    else:
      self._neutral()
      record = self.__shot_record__
      self._judge()
      self._aimAfter(record)
    #  The pins respawn on their spots before the next shot (the user).
    self._raisePins(self.view.balls)

  def _laidStill(self, balls: tuple[Ball, ...]) -> tuple[Ball, ...]:
    """Returns 'balls', a shot's last sample, as the shot leaves them:
    as they are, all lying still; else, the engine having cut the shot
    at its limit with some still moving, stopped where they lie: each
    without speed or spin, and those on the table caught pressed into a
    cushion or another ball moved the little that frees them, back to
    the cushion's touch ('_freedOf') and apart to each other's, so that
    they rest and may be struck. A ball off the table in a pocket stays
    there. So are balls all lying still, one of them pressed: the
    new simulation has the cloth hold a ball that crept up to a cushion
    up to 0.0007 mm into it, and the game takes no ball so for one at
    rest ('resting'); it could never be struck. And one come to rest up on
    fallen pins, as the new simulation has it, is laid straight down on
    the cloth, the pins being taken up from under it."""
    motion, table = self._lyingMotion(), self.view.table
    cloth, apart = motion.cloth, 2.0 * table.radius
    if all(cloth.phaseOf(ball, table.radius) == 'still' for ball in balls):
      if not motion.inContact(balls):
        return balls
    lain = [Ball(ball.name, ball.x, ball.y, ball.turn) for ball in balls]
    on = [k for k, ball in enumerate(lain)
          if not isParked(ball.x, ball.y)]
    for _ in range(_FREEING):
      for k in on:
        lain[k] = self._freedOf(lain[k], motion)
      if not motion.inContact(tuple(lain[k] for k in on)):
        break
      for i, j in ((i, j) for i in on for j in on if i < j):
        one, other = lain[i], lain[j]
        dx, dy = other.x - one.x, other.y - one.y
        gap = math.hypot(dx, dy)
        if gap >= apart:
          continue
        ux, uy = (dx / gap, dy / gap) if gap > 0.0 else (1.0, 0.0)
        push = 0.5 * (apart - gap)
        lain[i] = Ball(one.name, one.x - push * ux, one.y - push * uy,
                       one.turn)
        lain[j] = Ball(other.name, other.x + push * ux,
                       other.y + push * uy, other.turn)
    return tuple(lain)

  def _lyingMotion(self, ) -> Motion:
    """Returns the motion that tells how balls lie on the table of the
    game played, what touches what and which are still: the 'motion',
    keglebillard's with the cushions cut away over the pockets."""
    if not self.isKegler():
      return self.motion
    return KegleMotion(KegleTable(self.view.table), self.motion).engine()

  def _freedOf(self, ball: Ball, motion: Motion) -> Ball:
    """Returns 'ball', lying still, no deeper in a cushion of 'motion'
    than touching it: in three-cushion drawn back to the noses' reach; in
    keglebillard pushed out from each nose and each end of a slot it is
    pressed by, straight away from it ('Motion.contactSides'), so that
    one lying in a pocket's mouth lies there still."""
    reach, table = motion.reach(), motion.table
    if not self.isKegler():
      x = min(max(ball.x, reach), table.width - reach)
      y = min(max(ball.y, reach), table.length - reach)
      return Ball(ball.name, x, y, ball.turn)
    x, y = ball.x, ball.y
    for away, ix, iy, _ in motion.contactSides(x, y):
      if away < reach:
        x, y = x + (reach - away) * ix, y + (reach - away) * iy
    return Ball(ball.name, x, y, ball.turn)

  def _setUpEarly(self, recording: Recording) -> None:
    """Lets the next shot be set up before all rest (the user): once the
    shot is played out by the worker and, as shown, the ball the next
    shot is played with lies where it stays, still or spinning in place,
    and the outcome is settled as a player at the table sees it
    ('_earlyAt'), the balls to be played as they will lie, the game is
    kept, the view comes back from watching the shot, the camera turns
    round that ball, heading as the first aim has it from the balls as
    they will lie ('_aimFirst'), the point struck the middle again; the
    others roll on as they went, and a shot asked for before they rest
    is refused ('flashBarrier'). When that is, is reckoned once a shot;
    should the reckoning raise, it raises once: the shot is then kept
    as all rest, no later frame asking again."""
    if self.__early_setup__ or self.__play_kind__ != 'shot':
      return
    if not recording.over:
      return
    if self.__early_at__ is None:
      self.__early_at__ = '', math.inf
      self.__early_at__ = self._earlyAt(recording)
    name, when = self.__early_at__
    if not name or self.__play_time__ < when:
      return
    self.__early_setup__ = True
    self._backFromAbove()
    self._backFromWhole()
    self._layoutViews()
    self._neutral()
    self._judge(False)
    self._aimFirst(self._laidStill(recording.last()), name)

  def _earlyAt(self, recording: Recording) -> tuple[str, float]:
    """Returns the ball the next shot is played with and from when in
    'recording', played out, that shot may be set up, if it may before
    all rest: the later of that ball lying where it stays ('_stillFrom')
    and the shot's outcome being settled as a player at the table sees
    it (the user: no ball moving towards a goal, a carom or the pins;
    'Outcome.settledAt'), so that the view never turns away, nor the
    call is made, before what decides the shot has been shown, or while
    a ball still rolls at a ball, a pin or a pocket; the end of the
    recording if the outcome is open till then. ('', inf) if it may
    not: after a lag, or with a ball to be laid anew, red in hand, the
    game choosing or over."""
    record, verdict = self.__shot_record__, self._verdict()
    if record is None or record['kind'] != 'shot' or verdict is None:
      return '', math.inf
    name = self._nextCue(verdict[0], recording.last())
    if not name:
      return '', math.inf
    settled = self._outcome(recording).settledAt(recording)
    return name, max(_stillFrom(recording, name), settled)

  def _nextCue(self, call: object, last: tuple[Ball, ...]) -> str:
    """Returns the ball the next shot is played with after the shot
    called 'call', the balls coming to rest as 'last', if it is played
    from them as they lie; empty if the balls are laid anew, red is in
    hand, the game is choosing or over, or that ball is off the
    table."""
    game = self.__window_mode__ == 'game'
    if isinstance(call, KegleCall):
      if game:
        after, balls = self.kegleGame().judged(call, last)
        match = after.match
        if match.phase != 'play' or match.inHand or match.layout:
          return ''
        if balls != tuple(last):
          return ''
        name = match.cueBall()
      elif self.kegleGame().unparked(last) != tuple(last):
        return ''
      else:
        name = self.panel.cueName
    elif game:
      after = self.match().judged(call)
      if call.respot or after.needsOpening() or after.phase != 'play':
        return ''
      name = after.cueBall()
    elif call.respot:
      return ''
    else:
      name = self.panel.cueName
    named = {ball.name: ball for ball in last}
    ball = named.get(name)
    if ball is None or isParked(ball.x, ball.y):
      return ''
    return name

  def _judge(self, lay: bool = True) -> None:
    """Calls the shot just played and keeps the game: once all rest, the
    balls laid for the next shot; or, 'lay' False, as soon as the ball
    the next shot is played with lies still and the outcome is settled,
    the balls to be played as they will lie, left to roll on
    ('_setUpEarly')."""
    verdict = self._verdict()
    record = self.__shot_record__
    self.__shot_record__ = None
    if record is None or verdict is None:
      self.refresh()
      return
    table = self.view.table
    after = self.view.balls if lay else self.__shot_recording__.last()
    if not self.callShown:
      self._announce(verdict)
    if record['kind'] == 'lag':
      winner = verdict[0]
      if self.isKegler():
        self.__kegle_game__ = self.kegleGame().lagged(winner)
      else:
        self.__window_match__ = self.match().lagged(winner)
      if not winner:
        self.view.balls = table.lagPosition()
        self._faceTheFoot()
      self._dropStaleTrails()
      self.refresh()
      return
    if record['kind'] == 'fling':
      #  Debug: the game as it was, the balls as they lie.
      self._dropStaleTrails()
      self.refresh()
      return
    call = verdict[0]
    if isinstance(call, KegleCall):
      if self.__window_mode__ == 'game':
        self._judgeKegle(call, after, lay)
      elif lay:
        self.view.balls = self.kegleGame().unparked(after)
    elif self.__window_mode__ == 'game':
      match = self.match().judged(call)
      self.__window_match__ = match
      if call.respot:
        after = table.respotted(after, match.cueBall() or record['cue'],
                                call.respot)
      if match.needsOpening():
        after = self._openingBalls(match.cueBall())
        self._faceTheFoot()
      if lay:
        self.view.balls = after
    elif call.respot and lay:
      self.view.balls = table.respotted(after, record['cue'], call.respot)
    if lay:
      self._dropStaleTrails()
    self.refresh()

  def _putBack(self, balls: tuple[Ball, ...]) -> tuple[Ball, ...]:
    """Returns 'balls' with those off the table put back on it: on
    three-cushion's on their spots, as the referee has a ball put back
    that a shot sent off it (2.2.07-E), on keglebillard's as one gone into
    a pocket is ('KegleGame.unparked'): one a lag sent off, the lag's
    winner not having chosen who breaks, would else be lost to the
    sandbox."""
    off = tuple(ball.name for ball in balls if isParked(ball.x, ball.y))
    if not off:
      return balls
    if self.isKegler():
      return self.kegleGame().unparked(balls)
    return self.view.table.respotted(balls, self.panel.cueName, off)

  def _judgeKegle(self, call: KegleCall, after: tuple,
                  lay: bool) -> None:
    """Keeps keglebillard's game after the shot called 'call', the balls
    at rest as 'after': the balls laid out anew, red in hand again, or
    as they lie, laid so if 'lay'."""
    game, balls = self.kegleGame().judged(call, after)
    self.__kegle_game__ = game
    if lay:
      self.view.balls = balls
    if game.match.layout:
      self._faceTheFoot()

  def _frozenBalls(self, ) -> tuple:
    """Returns the balls the cue ball rests frozen to."""
    if not self.resting():
      return ()
    return self.referee().frozenTo(self.view.balls,
                                   self.panel.cueName)[0]

  def _late(self, ) -> bool:
    """Tells whether the shot clock, if the rules keep one, ran out;
    keglebillard keeps none. The window only ever plays by the default
    rules, which keep none either: until some match is given a clock,
    no shot is late."""
    if self.isKegler():
      return False
    limit = self.match().rules.shotClock
    if not limit or self.__rest_clock__ is None:
      return False
    return time.monotonic() - self.__rest_clock__ > limit

  def _stopMoving(self, ) -> None:
    """Lets a drag turn the camera again."""
    self.moving = False
    self.toolBar.moveButton.checked = False
    self.view.setMoving(self.__placing_red__)

  def _stopPlacing(self, ) -> None:
    """Lets a drag no longer put red down, red no longer held if it
    still was, as by a stroke begun before the button was let go."""
    if self.__placing_red__:
      self.__placing_red__ = False
      self.__grabbed_ball__ = ''
      self.view.setMoving(self.moving)

  def _soundToggled(self, *_) -> None:
    """Turns the sounds on or off as the toolbar's 'Sound' is ticked."""
    self.sounds.enabled = self.toolBar.soundBox.checked

  def _layoutViews(self, ) -> None:
    """Shows the table, or the full map in its place while it is chosen
    and no shot is shown: a shot is always shown on the table; and the
    panel's point struck and power there only while the full map shows,
    gone from the panel else (the user: the GUI too cluttered)."""
    full = self.fullShown and not (self.playing or self.walking
                                   or self.computerDue())
    self.view.setVisible(not full)
    self.fullMap.setVisible(full)
    self.panel.setControlsLive(full)
    playing = not self.walking
    self.toolBar.setVisible(playing)
    self.panel.setVisible(playing)
    self.unfoldedMap.setVisible(playing and self.unfolded)

  def _showCounter(self, recording: Recording) -> None:
    """Shows over the view the cushions the cue ball has met so far in
    the shot shown, counted up to the second ball it meets, and which
    balls it has met; the point, once called. Nothing for a lag."""
    book = self.phrasebook()
    if self.isKegler():
      field = self.recorderFor(recording.ballsAt(0.0)).fieldOf()
      words = _kegleCounterWords(recording, self.__play_time__, field,
                                 book)
    else:
      words = _counterWords(recording, self.__play_time__, book)
    verdict = self.__shot_verdict__
    if words and self.callShown and verdict is not None and (
        verdict[0] is not None):
      words += '   —   ' + _calledWords(verdict[0], book)
    self.view.setCounter(words)

  def _kegleCall(self, recording: Recording) -> KegleCall:
    """Returns the keglebillard referee's call on 'recording', over, in
    the sandbox: the pins it left fallen and red's carom counted, its
    fouls called, red played from where it lay, the series begun."""
    recorder = self.recorderFor(recording.ballsAt(0.0))
    shot = KegleShot(recording.touchesOf(), recorder.fallenOf(recording))
    return KegleReferee(recorder.motion.table, self.phrasebook()).call(
      shot, Streak())

  def _faceTheFoot(self, ) -> None:
    """Turns the camera to face the foot, as the players stand at the
    head to lag (article 2.1.02) and to break: the far cushion ahead,
    the near one behind; its pitch kept, also while the view glides
    back from watching a shot whole ('_headTo')."""
    self._headTo(0.0, -1.0)

  def _showTrenches(self, ) -> None:
    """Shows the trenches instead of the shadow while a shot is aimed
    from the cue ball (the user): ball 1's way along the aim to the
    first cushion or ball it touches, or whereabouts it stops before,
    and, if it meets a ball, that ball's way after ('Trenches'); struck
    as the panel has it or, while a stroke is pulled back, as hard as
    letting it go would strike it. By the new simulation they are the
    ways that engine sends the balls, found by the worker once it is
    ready ('_steppedTrenches'); till they come, and else, the shadow
    alone. While no shot is aimed, or none by the new simulation, its
    last trenches are forgotten: an aim taken later never shows them.
    On the computer's turn nobody aims, and it has the work of finding
    them for its thinking."""
    panel, view = self.panel, self.view
    aim, waits = None, self.computerDue()
    if self.settingUp() and not (self.ghosting or self.walking or waits):
      if panel.lookName == panel.cueName:
        aim = view.cameraHeading()
    if aim is None:
      self._forgetTrenches()
      view.clearTrenches()
      return
    speed = panel.speed
    if self.__pull_press__ is not None and self.__pull_armed__:
      speed = 1000.0 * self.springSpeed(self.__pull_back__)
    engine, rise = self.engine(), self._laidRise(aim)
    if not isinstance(engine, SteppedMotion):
      self._forgetTrenches()
      trenches = Trenches(view.table, engine.cloth, self.cue)
      view.setTrenches(trenches.trenchesOf(
        view.balls, panel.cueName, aim[0], aim[1], speed, panel.top,
        panel.side, rise))
      return
    found = None
    if not self._readying():
      if self.isKegler():
        engine = SteppedKegleMotion(KegleTable(view.table), engine)
      found = self._steppedTrenches(SteppedTrenches(
        engine, self.cue, panel.cueName, aim[0], aim[1], speed,
        panel.top, panel.side, rise))
    if found is None:
      view.clearTrenches()
    else:
      view.setTrenches(found)

  def _forgetTrenches(self, ) -> None:
    """Forgets the trenches asked of the worker and those that came
    last ('_steppedTrenches')."""
    self.__trench_asked__ = None
    self.__trench_shown__ = None

  def _steppedTrenches(self, shot: SteppedTrenches) -> tuple | None:
    """Returns the trenches of 'shot' from the balls as they lie, by
    the new simulation, never waiting for them: the worker finds them,
    which has nothing to play while a shot is aimed, one shot asked at a
    time, the newest once the one before has come, so that a turning
    aim is followed. Till those of 'shot' are there, those that came
    last, a frame or two old, as long as they set off where its cue ball
    lies; 'None' where there are none such. A worker gone before they
    came has them found here, the window waiting: what that raises is
    raised once, the shot then having none."""
    key = shot, self.view.balls
    asked = self.__trench_asked__
    if asked is not None:
      for trenches in self.worker.received():
        self.__trench_asked__ = None
        self.__trench_shown__ = asked, trenches
      if self.__trench_asked__ is not None and not self.worker.running:
        self.__trench_asked__ = None
        self.__trench_shown__ = asked, ()
        self.__trench_shown__ = asked, asked[0].trenchesOf(asked[1])
    shown = self.__trench_shown__
    if self.__trench_asked__ is None and (
        shown is None or shown[0] != key):
      self.__trench_asked__ = key
      try:
        self.worker.start(*key)
      except OSError:
        self.worker.close()
    if shown is None or _cuePlace(shown[0]) != _cuePlace(key):
      return None
    return shown[1]

  def _readying(self, ) -> bool:
    """Tells whether the game played is to be played by the new
    simulation and no worker has shown it ready for it yet: the first time
    on a machine it is compiled, some seconds, later loaded, some tenths
    of one; each game has its own kernels."""
    if self.gameKind() in self.__physics_ready__:
      return False
    return isinstance(self.engine(), SteppedMotion)

  def _unready(self, ) -> str:
    """Returns the game the new simulation is to be made ready for next,
    empty for none: at a table the one played there; walking the room,
    where either table may be sat down to, three-cushion, then
    keglebillard."""
    if not isinstance(self.engine(), SteppedMotion):
      return ''
    for game in GAMES if self.walking else (self.gameKind(), ):
      if game not in self.__physics_ready__:
        return game
    return ''

  def _readyPhysics(self, ) -> None:
    """Has the new simulation made ready while a game is to be
    played by it and it is not ready for it ('_unready'): the last of the
    maps' workers plays an opening's balls of that game, lying still, by
    it, and so compiles it for all, walking the room too, so that it is
    there by the time a table is sat down to. That worker plays for the
    maps alone, which wait for it anyway: never the 'worker', for one busy
    compiling has every stroke wait, the other engine's too. Till it is
    ready nothing else is asked of it, no
    trenches, no map's ways and no thought of the computer's, so that
    one process compiles it and not five; a stroke may be struck, and
    has the 'worker' compile it too: it is ready then as well once the
    first of that shot has come. The one asked gone, the others are left
    to find out for themselves. Then has the status say how it stands
    with it ('_physicsWords')."""
    readier, table = self.previewerHigh, self.view.table
    game, asked = self._unready(), self.__physics_asked__
    if game and game != asked:
      asked = self.__physics_asked__ = game
      balls = (KegleTable(table) if game == 'kegler' else table).opening()
      try:
        readier.start(self.recorderFor(balls, 1000.0, game), balls)
      except OSError:
        readier.close()
    if asked and (readier.received() or not readier.running):
      self.__physics_ready__ |= {asked}
      self.__physics_asked__ = ''
    shot, recorder = self.__shot_recording__, self.__play_recorder__
    if shot is not None and shot.count() > 0:
      if isinstance(recorder, SteppedRecorder):
        self.__physics_ready__ |= {'carom'}
      elif isinstance(recorder, SteppedKegleRecorder):
        self.__physics_ready__ |= {'kegler'}
    self._sayPhysics()

  def _physicsWords(self, ) -> str:
    """Returns the phrase that says what is amiss with the new
    simulation: it is being made ready ('_readying'), or it was asked
    for and is not to be had, said until a stroke is
    struck ('_playOut'), but while the computer thinks, which the status
    then tells; nothing when all is well."""
    if self._readying():
      return 'status.readying'
    if self.__physics_lacking__ and self.__computer_asked__ is None:
      return 'status.lacking'
    return ''

  def _sayPhysics(self, ) -> None:
    """Has the panel's status say what is amiss with the new simulation
    ('_physicsWords') for as long as it is, and at a lag the club
    board's line, which says what the status does; and how things stand
    again after."""
    key = self._physicsWords()
    if key:
      self.__physics_said__ = True
      words = self.__language_book__.said(key)
      if self.panel.status != words:
        self.panel.status = words
        self._pushBoards()
    elif self.__physics_said__:
      self.__physics_said__ = False
      self.refresh()

  def _showUnfolded(self, ) -> None:
    """Shows the balls in the maps of the table unfolded, beside it and
    full, as they lie or move, and, while a shot is aimed from the cue
    ball, the arc of its English; none, and no shot played for the maps,
    from a cue ball waiting in a pocket."""
    panel, view = self.panel, self.view
    aim = None
    if self.resting() and not self.ghosting:
      if panel.lookName == panel.cueName and not self._waits(
          panel.cueName):
        aim = view.cameraHeading()
    for shown, unfolded in ((self.unfolded, self.unfoldedMap),
                            (self.fullShown, self.fullMap)):
      if shown:
        unfolded.showShot(view.balls, panel.cueName, aim, panel.top,
                          panel.side, panel.speed, self._laidRise(aim))
    self._preview(aim)

  def _preview(self, aim: tuple[float, float] | None) -> None:
    """Has the 'previewers' play the shot aimed on the table, all the
    balls as they lie, the moment it changes, while still aiming (the
    user), dropping the ones under way: as aimed, and off one standard
    deviation of the maps' 'spread' to either side; and hands the maps
    the runs as they come, the referee's call on the shot as aimed with
    them. Meanwhile the maps show their estimate, also till the engine
    chosen is ready ('_readying'). A map switched on
    after the shot was asked for is told it is being played, or handed
    it as played, at once: the shot is not played again for it. A call
    that cannot be made, the referee raising, leaves the maps their
    runs, without words, and what was raised is raised on, once for the
    shot aimed ('_previewCalled')."""
    maps = [shown for on, shown in ((self.unfolded, self.unfoldedMap),
                                    (self.fullShown, self.fullMap)) if on]
    if aim is None or not maps:
      return
    key = maps[0].shotKey()
    if self._readying():
      for one in maps:
        if not one.working():
          one.showWorking(key)
      return
    if key != self.__preview_key__:
      self._startPreview(key, aim, maps[0].unfolded.spread)
      for one in maps:
        one.showWorking(key)
      return
    recordings, runs = self.__preview_recordings__, self.__preview_runs__
    if recordings is None:
      return
    came = False
    for k, previewer in enumerate(self.previewers()):
      if runs[k] is not None:
        continue
      recording = recordings[k]
      for stretch in previewer.received():
        recording = recording.joined(stretch)
      recordings[k] = recording
      if recording.over:
        runs[k] = maps[0].unfolded.runOf(recording)
        came = True
    late = [one for one in maps if not one.runs()]
    if runs[0] is None:
      for one in late:
        if not one.working():
          one.showWorking(key)
      return
    if not came and not late:
      return
    shown = tuple(runs) if all(run is not None for run in runs) else (
      runs[0],)
    words, fault = self._previewCalled(key, recordings[0], aim)
    for one in (maps if came else late):
      one.showRuns(key, shown, words)
    if fault is not None:
      raise fault

  def _dropPreview(self, ) -> None:
    """Forgets the shot played for the maps, another engine or another
    game to play it from now on: aimed the same, it is played anew, the
    maps showing no way of the old one."""
    self.__preview_key__ = None
    for shown in (self.unfoldedMap, self.fullMap):
      shown.showRuns((), (), '')

  def previewers(self, ) -> tuple[ShotWorker, ShotWorker, ShotWorker]:
    """The 'previewers' method returns the workers playing the shot
    aimed for the maps: as aimed, and off to either side."""
    return self.previewer, self.previewerLow, self.previewerHigh

  def _startPreview(self, key: tuple, aim: tuple[float, float],
                    spread: float) -> None:
    """Starts the previewers on the shot 'key', aimed 'aim', the aim off
    'spread' degrees either side for the two last. One making the new
    simulation ready lets go of that for it ('_readyPhysics')."""
    self.__physics_asked__ = ''
    panel, view = self.panel, self.view
    cue = self.cueBall()
    recorder = self.recorderFor(view.balls, self.__preview_rate__)
    angle = math.atan2(aim[1], aim[0])
    turns = (0.0, -math.radians(spread), math.radians(spread))
    rise = self._laidRise(aim)
    recordings = []
    for previewer, turn in zip(self.previewers(), turns):
      struck = self.cue.sent(cue, math.cos(angle + turn),
                             math.sin(angle + turn), panel.speed,
                             panel.top, panel.side, view.table.radius,
                             rise)
      balls = tuple(struck if ball.name == cue.name else ball
                    for ball in view.balls)
      recordings.append(Recording(tuple(ball.name for ball in balls),
                                  recorder.rate))
      try:
        previewer.start(recorder, balls)
      except OSError:
        previewer.close()
    self.__preview_key__ = key
    self.__preview_fault__ = None
    self.__preview_recordings__ = recordings
    self.__preview_runs__ = [None, None, None]

  def _previewCalled(self, key: tuple, recording: Recording,
                     aim: tuple[float, float]) -> tuple:
    """Returns the referee's call on the shot previewed
    ('_previewWords') and 'None'. A call that cannot be made, the
    referee raising, is no words and what was raised, for '_preview' to
    raise on once the maps have their runs: the first time it is asked
    of the shot 'key' as the previewers were last started on it; after
    that no words and 'None', so that no later frame raises it again."""
    if self.__preview_fault__ == key:
      return '', None
    try:
      return self._previewWords(recording, aim), None
    except Exception as exception:
      self.__preview_fault__ = key
      return '', exception

  def _previewWords(self, recording: Recording,
                    aim: tuple[float, float]) -> str:
    """Returns the referee's call on the shot previewed, 'recording',
    aimed 'aim', as the game stands; nothing in a lag or between
    games."""
    game = self.__window_mode__ == 'game'
    match = self.match()
    if game and match.phase in ('lag', 'choose', 'over'):
      return ''
    if self.isKegler():
      if not game:
        return self._kegleCall(recording).words
      recorder = self.recorderFor(self.view.balls, recording.rate)
      return self.kegleGame().called(recording, recorder,
                                     self.phrasebook()).words
    shot = Shot(self.panel.cueName, match.cueBall() if game else '',
                self.view.balls, recording.touchesOf(), recording.last(),
                self._redFirst(), aim[0], aim[1], False, False)
    return self.referee().call(shot).words

  def enterRoom(self, ) -> None:
    """The 'enterRoom' method stands the player up to walk the room,
    first person, cue in hand (the user): the shot under way and any
    stroke let go, the panel, the bar and the maps out of the way, the
    keys walking instead of aiming; 'useAsked' (E) near a table opens
    its start menu. A ball still held in a drag is let go of first
    where it was dragged to, as the button does ('letGo'): the balls
    stay on the table left as they lie."""
    self.letGo()
    self._stopPlaying()
    self._stopMoving()
    self._stopPlacing()
    self.walking = True
    self.__inventory_open__ = False
    self.view.stopAiming()
    self.view.clearTrenches()
    self._setPlayKeys(False)
    self.view.setWalking(True)
    self._showInventory()
    self._layoutViews()
    self.view.setLooking(True)
    self._pushBoards()
    self.__colours_game__ = ''
    self._wordColours()

  def sitDown(self, kind: str, mode: str) -> None:
    """The 'sitDown' method has the player play at 'kind's table, 'carom'
    or 'kegler', in 'mode', a 'game' begun anew or the 'sandbox', laid
    out as it opens: the view the table played at, the bar and the
    panel back, the keys aiming. The mode is set first, as 'showKegler'
    does: the kind then begins anew in it ('setKind'), where the mode
    set last would leave the sandbox the layout of the game left. From
    now on the club board over a table left shows the game left there
    ('boards')."""
    self.walking = False
    self.satDown = True
    self.__inventory_open__ = False
    self._showInventory()
    self.view.setWalking(False)
    self._setPlayKeys(True)
    self.setMode(mode)
    self.setKind(kind)
    self._layoutViews()
    self.refresh()

  def standUp(self, ) -> None:
    """The 'standUp' method leaves the table played at to walk the room,
    the player standing at its foot end, facing it, the table's club
    board still showing the game left there."""
    kind = self.__game_kind__
    self.satDown = True
    self.enterRoom()
    self.view.walkTo(*self.room.beside(kind))

  def useAsked(self, ) -> None:
    """The 'useAsked' method answers E (the user): walking, the inventory
    opened or closed, or, near a table, its new game menu; playing, the
    table's menu, a stroke pulled back called off first and a ball held
    in a drag let go of where it was dragged to ('letGo'): the menu
    takes the button's release, which the cloth then never hears of, so
    E ends the drag itself, whatever is chosen in the menu or nothing.
    A menu shows at the view's middle, not waiting for a choice, the
    mouse let go while it is up."""
    if self.walking and self.__inventory_open__:
      self.closeInventory()
      return
    if self.walking:
      kind = self.view.nearTable()
      if not kind:
        self.openInventory()
        return
      menu = self.startMenu(kind)
      self.view.setLooking(False)
      menu.aboutToHide.connect(self._menuHidden)
    else:
      self.cancelStroke()
      self.letGo()
      menu = self.tableMenu()
    middle = self.view.rect().center()
    menu.popup(self.view.mapToGlobal(middle))

  def inventoryItems(self, ) -> list[dict]:
    """The 'inventoryItems' method returns what the walker carries, each
    its 'name' and 'label': the cue, for now (the user: other stuff
    later)."""
    return [{'name': 'cue', 'label': self.__language_book__.said(
      'item.cue')}]

  def heldItem(self, ) -> str:
    """The 'heldItem' method returns the name of the item in hand, empty
    when the hands are empty."""
    return self.__held_item__

  def openInventory(self, ) -> None:
    """The 'openInventory' method opens the inventory over the view
    (the user: E, as in the block-building games), the mouse let go to
    pick from it."""
    if not self.walking:
      return
    self.__inventory_open__ = True
    self.view.setLooking(False)
    self._showInventory()

  def closeInventory(self, ) -> None:
    """The 'closeInventory' method closes the inventory, the mouse
    looking round again."""
    self.__inventory_open__ = False
    self._showInventory()
    if self.walking:
      self.view.setLooking(True)

  def chooseItem(self, name: str) -> None:
    """The 'chooseItem' method takes the item 'name' in hand, or, held
    already, puts it away, the hands empty."""
    held = '' if self.__held_item__ == name else name
    self.__held_item__ = held
    self._showInventory()

  def _showInventory(self, ) -> None:
    """Shows the inventory as it stands: its items, the one held, open
    or closed."""
    self.view.setInventory(self.inventoryItems(), self.__held_item__,
                           self.__inventory_open__)

  def _escapeAsked(self, ) -> None:
    """Esc while walking: closes the inventory, or lets the mouse go,
    its pointer shown; a click takes it back."""
    if self.__inventory_open__:
      self.closeInventory()
    elif self.view.isLooking():
      self.view.setLooking(False)

  def _menuHidden(self, ) -> None:
    """A table's menu gone while still walking: the mouse looks round
    again."""
    if self.walking and not self.__inventory_open__:
      self.view.setLooking(True)

  def startMenu(self, kind: str) -> QMenu:
    """The 'startMenu' method returns the menu E opens by 'kind's table:
    its name, 'Play a game', 'Sandbox', and 'Walk on'."""
    menu, book = self._useMenu(), self.__language_book__
    title = menu.addAction(book.said('table.kegler' if kind == 'kegler'
                                     else 'table.carom'))
    title.setEnabled(False)
    menu.addSeparator()
    play = menu.addAction(book.said('use.play'))
    play.triggered.connect(lambda *_: self.sitDown(kind, 'game'))
    sandbox = menu.addAction(book.said('use.sandbox'))
    sandbox.triggered.connect(lambda *_: self.sitDown(kind, 'sandbox'))
    menu.addAction(book.said('use.walk'))
    return menu

  def tableMenu(self, ) -> QMenu:
    """The 'tableMenu' method returns the menu E opens at the table played
    at: 'Back to the table', 'New game', and 'Leave the table'."""
    menu, book = self._useMenu(), self.__language_book__
    menu.addAction(book.said('use.back'))
    again = menu.addAction(book.said('use.new'))
    again.triggered.connect(lambda *_: self.newGame())
    leave = menu.addAction(book.said('use.leave'))
    leave.triggered.connect(lambda *_: self.standUp())
    return menu

  def _useMenu(self, ) -> QMenu:
    """Returns a new, empty menu for E, the last one let go."""
    if self.__use_menu__ is not None:
      self.__use_menu__.deleteLater()
    self.__use_menu__ = QMenu(self)
    return self.__use_menu__

  def _setPlayKeys(self, on: bool) -> None:
    """Lets the keys that aim, tilt and move the point struck act, while
    playing, or not, while walking, so the walker has them."""
    for key in (self.turnLeftKey, self.turnRightKey, self.tiltUpKey,
                self.tiltDownKey, self.spinUpKey, self.spinDownKey,
                self.spinLeftKey, self.spinRightKey, self.centreKey,
                self.raiseKey, self.lowerKey, self.levelKey):
      key.setEnabled(True if on else False)

  def boards(self, ) -> tuple[dict, dict]:
    """The 'boards' method returns what the club boards show (the user: a
    diegetic scoreboard): over the table played at, the game as it
    stands, the line saying what just happened ('_say'), in the language
    spoken; over the other, a free table. Walking the room before any
    table was sat down to ('satDown'), both are free: the game the
    window was built with is nobody's."""
    kegler, book = self.isKegler(), self.__language_book__
    idle = _idleBoard(not kegler, book)
    if self.walking and not self.satDown:
      return _idleBoard(kegler, book), idle
    if self.__window_mode__ != 'game':
      live = _idleBoard(kegler, book)
      live['title'] = book.said('board.sandbox')
      live['line'] = self._saidLine() or book.said('board.sandboxline')
      live['tone'] = self.__board_tone__
      _dotted(live, book)
      return live, idle
    return self._gameBoard(), idle

  def _gameBoard(self, ) -> dict:
    """Returns the club board of the game played: the players, each
    beside the ball he plays, their points, figures, run and way to the
    distance; the centre, with the inning or the series the player at
    the table is in, a match not being played the last begun; and the
    line: what was last said ('_saidLine'), else how the match stands,
    at a lag the status, which tells who sets his shot. Three-cushion's
    innings count those begun, keglebillard's series those ended: the
    one under way is one more. A player is at the table in the
    equalizing inning as in any. For the score bar over the view
    ('ScoreBar.qml', the same facts near) also the match's phase with
    the word for the lag, and whether keglebillard's next pins need a
    cushion (5.11), with its words."""
    match, kegler, book = self.match(), self.isKegler(), self.phrasebook()
    distance = match.distance if kegler else match.rules.distance
    playing = match.phase in ('play', 'break', 'equalizing')
    at = match.current if playing else -1
    run = match.run if playing else 0
    if kegler:
      figures = [('%d' % match.series[k], '%.2f' % match.average(k),
                  '%d' % match.best[k]) for k in (0, 1)]
      labels = [book.said(key) for key in ('board.ser', 'board.avg',
                                           'board.best')]
      roundLabel = book.said('board.series')
      rounds = match.series[at] + 1 if playing else max(match.series)
      colours = [self._boardColours(name) for name in ('white', 'yellow')]
      beads, tier = math.ceil(run / 4), _tierOf(run, 12, 20)
      due = min(match.streak.reds, 2) if playing else 0
      lamp, lampOn = book.said('board.final'), bool(match.final)
    else:
      figures = [('%d' % match.innings[k], '%.3f' % match.average(k),
                  '%d' % match.best[k]) for k in (0, 1)]
      labels = [book.said(key) for key in ('board.inn', 'board.avg',
                                           'board.hr')]
      roundLabel = book.said('board.inning')
      rounds = match.innings[at] if playing else max(match.innings)
      colours = [self._boardColours(name) for name in match.balls]
      beads, tier = run, _tierOf(run, 3, 5)
      due = -1
      lamp = book.said('board.matchball')
      lampOn = playing and match.scores[at] == distance - 1
    said = self._saidLine()
    line = said or match.said(book)
    if match.phase == 'lag' and not said:
      line = self.panel.status or line
    return _dotted({
      'wood': 'oak' if kegler else 'ebony',
      'title': book.said('board.to', distance),
      'names': list(match.names),
      'balls': [ball for ball, _ in colours],
      'leds': [led for _, led in colours],
      'inks': [_inkOn(ball) for ball, _ in colours],
      'rims': [ball if contrastOf(ball, _BOARD_GROUND) >= _BALLS_SHOW
               else led for ball, led in colours],
      'dot': self._markedDot(),
      'points': list(match.scores),
      'stats': [list(row) for row in figures],
      'labels': labels,
      'shares': [min(score / max(distance, 1), 1.0)
                 for score in match.scores],
      'at': at,
      'won': match.winner if match.phase == 'over' else -1,
      'run': run,
      'beads': beads,
      'tier': tier,
      'roundLabel': roundLabel,
      'round': rounds % 100,
      'clock': '%d' % match.rules.shotClock
               if not kegler and match.rules.shotClock else '',
      'due': due,
      'lamp': lamp,
      'lampOn': bool(lampOn),
      'line': line,
      'tone': self.__board_tone__,
      'runLabel': book.said('board.run'),
      'clockLabel': book.said('board.clock'),
      'dueLabel': book.said('board.due'),
      'phase': match.phase,
      'lagLabel': book.said('board.lag'),
      'cushionDue': bool(kegler and playing and match.streak.cushionDue),
      'cushionLabel': book.said('board.cushion'),
    }, book)

  def _boardColours(self, name: str) -> tuple[str, str]:
    """Returns the two tones the boards draw the ball 'name' with, the
    ball and the player's figures: the boards' own while the ball is as
    it was made, else the colour the livery gives it, the figures paler
    where they would not be read on the dark board."""
    livery, made = self.livery(), Livery(self.gameKind())
    told = _BOARD_COLOURS[livery.game()]
    if name in told and livery.primaryOf(name) == made.primaryOf(name):
      return told[name]
    ball = livery.tintOf(name)
    return ball, readableOf(ball, _BOARD_GROUND, _FIGURES_SHOW)

  def _markedDot(self, ) -> str:
    """Returns the colour of the dot keglebillard's marked white wears on
    the score bar: the bar's own black till its marks are given one."""
    livery, made = self.livery(), Livery(self.gameKind())
    mark = livery.secondaryOf('yellow')
    return _MARKED_DOT if mark == made.secondaryOf('yellow') else mark

  def _pushBoards(self, ) -> None:
    """Shows the club boards as 'boards' has them."""
    live, idle = self.boards()
    self.view.setBoards(live, idle)

  def minimapMenu(self, ) -> QMenu:
    """The 'minimapMenu' method returns the corner's menu (the user):
    'Previous', the last shot's ways shown again; 'Clear', the ways
    taken away; 'Options', for the corner, none yet; and 'History', each
    shot of this game, newest first, its ways shown when chosen."""
    if self.__minimap_menu__ is not None:
      self.__minimap_menu__.deleteLater()
    menu = self.__minimap_menu__ = QMenu(self)
    history, book = self.__shot_history__ or [], self.__language_book__
    previous = menu.addAction(book.said('mini.previous'))
    previous.setEnabled(bool(history) and not self.playing)
    previous.triggered.connect(
      lambda *_: self.showShotOf(len(self.__shot_history__ or []) - 1))
    clear = menu.addAction(book.said('mini.clear'))
    clear.setEnabled(not self.playing)
    clear.triggered.connect(lambda *_: self.clearMinimap())
    options = menu.addMenu(book.said('mini.options'))
    none = options.addAction(book.said('mini.none'))
    none.setEnabled(False)
    past = menu.addMenu(book.said('mini.history'))
    if not history:
      empty = past.addAction(book.said('mini.empty'))
      empty.setEnabled(False)
    for index in reversed(range(len(history))):
      action = past.addAction(history[index][0])
      action.setEnabled(not self.playing)
      action.triggered.connect(
        lambda *_, index=index: self.showShotOf(index))
    return menu

  def showShotOf(self, index: int) -> None:
    """The 'showShotOf' method shows on the corner, and from above, the
    ways the balls went in shot 'index' of this game, the hand behind
    each ball struck; not while a shot is shown."""
    history = self.__shot_history__ or []
    if self.playing or not 0 <= index < len(history):
      return
    paths, bold, hands = history[index][1:4]
    self.view.setTrails(paths, bold, hands)

  def clearMinimap(self, ) -> None:
    """The 'clearMinimap' method takes the ways shown on the corner
    away; not while a shot is shown."""
    if not self.playing:
      self._clearTrails()

  def _minimapMenuAt(self, x: float, y: float) -> None:
    """Shows the corner's menu at 'x', 'y' on the view, without waiting
    for a choice."""
    menu = self.minimapMenu()
    menu.popup(self.view.mapToGlobal(QPoint(int(x), int(y))))

  def _aimBegun(self, ) -> None:
    """Takes the last shot's ways off the corner as the next shot begins
    to be aimed (the user): the camera turned, a map dragged, a stroke
    begun; 'Previous' brings them back."""
    if not self.playing:
      self._clearTrails()
    elif self.__early_setup__:
      self.__aimed_early__ = True

  def _keepHistory(self, ) -> None:
    """Keeps the shot just played among this game's, for 'History': its
    words, its trails, and the balls before it, those a mulligan lays
    to take it back; none for a pin flung (the debug 'flingPin'), which
    no mulligan takes back on its own; and, last, how its words are
    said, of a phrasebook and its number, by which they are said again
    in another language ('_saidAgain')."""
    recording = self.__shot_recording__
    if recording is None or self.__play_kind__ == 'replay':
      return
    if self.__shot_history__ is None:
      self.__shot_history__ = []
    verdict = self.__shot_verdict__ or self._verdict()
    record = self.__shot_record__ or {}
    caller = None if verdict is None else verdict[3]
    key = 'mini.lag' if record.get('kind') == 'lag' else 'mini.shot'

    def labelled(book: Phrasebook, number: int) -> str:
      """Returns the shot's words in the 'History', in 'book's
      language, the shot the 'number'th of its game."""
      words = '' if caller is None else caller(book)[1]
      return book.said(key, number, words or book.said('mini.played'))

    label = labelled(self.phrasebook(), len(self.__shot_history__) + 1)
    paths, bold, hands = self._trailsOf(recording, recording.known())
    flung = record.get('kind') == 'fling'
    before = None if flung else self.__mulligan_balls__
    self.__shot_history__.append((label, paths, bold, hands, before,
                                  labelled))

  def _aim(self, ) -> None:
    """Turns the camera round the ball looked from and shows the aim, if
    the next shot may be set up, and, once all rest, starts the shot
    clock. No aim shows while the cue ball waits in a pocket: there is
    nothing to strike; nor on the computer's turn, who is seen to take
    his own at the table ('_showOpponent')."""
    if self.walking or not self.settingUp():
      return
    self.view.aimAt(self.lookBall())
    if self._waits(self.panel.cueName) or self.computerDue():
      self.view.stopAiming()
    if self.resting() and self.__rest_clock__ is None:
      self.__rest_clock__ = time.monotonic()


def _idleBoard(kegler: bool, book: Phrasebook) -> dict:
  """Returns the club board of a table no one plays at, in 'book's
  language: its wood, no players, the line asking for a player."""
  keys = (('board.ser', 'board.avg', 'board.best') if kegler
          else ('board.inn', 'board.avg', 'board.hr'))
  return _dotted({'wood': 'oak' if kegler else 'ebony',
                  'title': book.said('board.free'),
                  'names': ['', ''], 'points': [0, 0],
                  'stats': [['', '', ''], ['', '', '']], 'at': -1,
                  'won': -1, 'run': 0, 'beads': 0, 'shares': [0, 0],
                  'roundLabel': '', 'clock': '', 'due': -1, 'lamp': '',
                  'lampOn': False,
                  'labels': [book.said(key) for key in keys],
                  'runLabel': book.said('board.run'),
                  'clockLabel': book.said('board.clock'),
                  'dueLabel': book.said('board.due'),
                  'line': book.said('board.freeline'),
                  'tone': 'neutral'}, book)


def _dotted(board: dict, book: Phrasebook) -> dict:
  """Returns 'board' with its line's dots, sampled from a font, in a
  language whose letters the board's 5 by 7 glyphs cannot draw
  ('Phrasebook.dotted'), 'DOT_ROWS' rows high; else as it is."""
  if book.dotted():
    board['dots'] = dotsOf(board.get('line', ''), DOT_ROWS)
    board['dotRows'] = DOT_ROWS
  return board


def _tierOf(run: int, warm: int, hot: int) -> str:
  """Returns how the run meter glows at 'run': green, amber from 'warm',
  red from 'hot'."""
  return 'red' if run >= hot else 'amber' if run >= warm else 'green'


def _stillFrom(recording: Recording, name: str) -> float:
  """Returns from when in 'recording', played out, ball 'name' lies
  where it stays, if spinning in place: the time of the first sample
  after it last moved, nought if it never moved."""
  index = recording.names.index(name)
  places = recording.placesOf(0, recording.count())[:, index, :]
  if not len(places):
    return 0.0
  off = numpy.hypot(*(places - places[-1]).T) > _STILL_WITHIN
  moved = numpy.nonzero(off)[0]
  if not len(moved):
    return 0.0
  return float(moved[-1] + 1) / recording.rate


def _counterWords(recording: Recording, upto: float,
                  book: Phrasebook) -> str:
  """Returns the cushions the cue ball met in 'recording' by 'upto' s,
  counted up to the second ball it meets, and the balls, each ticked
  once met, in 'book's language; empty unless one ball was struck."""
  struck = recording.struck()
  if len(struck) != 1:
    return ''
  cue = struck[0].name
  cushions, met = 0, []
  for time, touch in recording.touches:
    if time > upto:
      break
    if cue not in (touch.first, touch.second):
      continue
    if touch.kind == 'cushion' and len(met) < 2:
      cushions += 1
    elif touch.kind == 'ball':
      other = touch.second if touch.first == cue else touch.first
      if other not in met:
        met.append(other)
  return '%s   %s' % (book.counted('count.cushion', cushions),
                      _metMarks(recording, cue, met, book))


def _kegleCounterWords(recording: Recording, upto: float,
                       field: PinField, book: Phrasebook) -> str:
  """Returns how many pins are down in keglebillard's 'recording' at
  'upto' s, as the rules count them, set in 'field', and the balls the
  cue ball has met by then, each ticked once met, in 'book's language;
  empty unless one ball was struck."""
  struck = recording.struck()
  if len(struck) != 1:
    return ''
  cue, met = struck[0].name, []
  for time, touch in recording.touches:
    if time > upto:
      break
    if touch.kind == 'ball' and cue in (touch.first, touch.second):
      other = touch.second if touch.first == cue else touch.first
      if other not in met:
        met.append(other)
  field.setRows(recording.pinsAt(upto), recording.names)
  return '%s   %s' % (book.said('counter.pins', len(field.fallen())),
                      _metMarks(recording, cue, met, book))


def _metMarks(recording: Recording, cue: str, met: list,
              book: Phrasebook) -> str:
  """Returns the balls of 'recording' but 'cue', each by its button's
  name in 'book's language, ticked if among 'met'."""
  out = []
  for name in recording.names:
    if name != cue:
      button = 'marked' if book.isMarked() and name == 'yellow' else name
      out.append('%s %s' % (book.said('button.%s' % button),
                            '✓' if name in met else '·'))
  return '   '.join(out)


def _worded(call: Call | KegleCall) -> tuple:
  """Returns 'call' and its words, as a verdict begins."""
  return call, call.words


def _scored(call: object) -> bool:
  """Tells whether 'call' scored: a three-cushion point, or points in
  keglebillard."""
  if isinstance(call, KegleCall):
    return call.points > 0
  return True if getattr(call, 'point', False) else False


def _calledWords(call: object, book: Phrasebook) -> str:
  """Returns the call shown after the counter, in 'book's language:
  the point or none, or keglebillard's points, a foul or no score."""
  if isinstance(call, KegleCall):
    if call.foul:
      return book.said('counter.foul')
    if call.points:
      return book.said('counter.points', call.points)
    return book.said('counter.none')
  if getattr(call, 'point', False):
    return book.said('counter.point')
  return book.said('counter.miss')


#  The phrase that names each opponent in the menu 'Opponent': nobody,
#  another player, or the computer at a level in 'LEVELS'.
_OPPONENT_WORDS = {'': 'opponent.human', 'beginner': 'opponent.beginner',
                   'club': 'opponent.club', 'master': 'opponent.master'}


#  The phrase that names each rule book in the menu 'Rules'.
_RULES_WORDS = {'ffb': 'rules.ffb', 'ddbu': 'rules.ddbu'}
#  The engines the games may be played by: 'classic', the one there
#  was before ('Motion'), and 'stepped', the new simulation
#  ('SteppedMotion'); and the phrase that names each in the menu
#  'Physics'.
PHYSICS = ('classic', 'stepped')
_PHYSICS_WORDS = {'classic': 'physics.classic',
                  'stepped': 'physics.stepped'}
#  How a three-cushion game may open: as a formation of the Korean
#  tours' nine spots told beforehand, as one drawn for each match, or
#  from the FFB's fixed spots; and the phrase that names each in the
#  menu 'Opening'.
OPENINGS = ('told', 'drawn', 'fixed')
_OPENING_WORDS = {'told': 'opening.told', 'drawn': 'opening.drawn',
                  'fixed': 'opening.fixed'}


def _cuePlace(asked: tuple) -> tuple:
  """Returns the ball a shot's trenches set off with and where it lies:
  of 'asked', the shot, a 'SteppedTrenches', and the balls."""
  shot, balls = asked
  named = {ball.name: ball for ball in balls}
  return shot.cue, named[shot.cue].x, named[shot.cue].y


def _sentences(first: str, second: str) -> str:
  """Returns 'first' and, if there is one, 'second' after it, a
  full stop and a space between them."""
  if not second:
    return first
  return '%s. %s' % (first.rstrip('.'), second)


def _colourOf(colour: str) -> Color:
  """Returns the colour '#rrggbb' as a 'Color'."""
  shade = QColor(colour)
  return Color(shade.red(), shade.green(), shade.blue())


def _inkOn(ball: str) -> str:
  """Returns the colour the points are written in on the colour of a
  'ball': dark or pale, whichever shows on it the more plainly."""
  return max(_INKS, key=lambda ink: contrastOf(ink, ball))


def savedOpening() -> str:
  """Returns how the billiards were last told to open a three-cushion
  game, kept by 'BilliardsWindow.chooseOpening': 'fixed', the FFB's
  spots, 'drawn' from the Korean tours' nine spots, or, as when never
  told, 'told', the formation the user showed from a Korean broadcast
  (the user: "make that be the default")."""
  saved = QSettings(*_SETTINGS).value('opening', '')
  return str(saved) if saved in OPENINGS else 'told'


def savedRules() -> str:
  """Returns the rule book the billiards were last told to judge
  three-cushion by, kept by 'BilliardsWindow.chooseRules': 'ddbu', the
  Danish union's, or, as when never told, 'ffb', the French
  federation's (the user: "Have the French rules be the default")."""
  saved = QSettings(*_SETTINGS).value('rules', '')
  return str(saved) if saved in CODES else 'ffb'


def savedPhysics() -> str:
  """Returns the engine the billiards were last told to play both
  games by, kept by 'BilliardsWindow.choosePhysics': 'stepped', the new
  simulation, or, as when never told, 'classic', the one there was
  before."""
  saved = QSettings(*_SETTINGS).value('physics', '')
  return str(saved) if saved in PHYSICS else 'classic'


def savedBallDesign(game: str) -> BallDesign:
  """Returns the marks the balls of 'game', one of 'GAMES', were last told
  to carry, kept by 'BilliardsWindow.chooseBallDesign'; until each game
  had its own, those both had, or, before the colours had a window of
  their own, those kept with them; never told, or kept as what is no
  design, the default, the Korean tours' ('BallDesign')."""
  settings = QSettings(*_SETTINGS)
  saved = _keptValue(settings, 'marks' if settings.contains('marks')
                     else 'balls')
  if isinstance(saved, dict):
    saved = saved.get(game)
  return BallDesign.fromSaved(saved)


def savedLiveries() -> tuple[Livery, ...]:
  """Returns the colours each game was last told to have, in the order
  of 'GAMES', kept by 'BilliardsWindow.chooseLivery'; until then what
  was chosen before each game had a livery is taken over: the balls'
  colours and their marks', for both games, and the tables' cloths. What
  was never told, or is kept as what is no colours, is as made, and all
  else as told: one game's colours, the balls' or the tables' that
  cannot be read lose none of the others."""
  settings = QSettings(*_SETTINGS)
  liveries = {game: Livery(game) for game in GAMES}
  if settings.contains('colours'):
    kept = _keptValue(settings, 'colours')
    for saved in kept if isinstance(kept, list) else ():
      with suppress(ValueError):
        livery = Livery.fromSaved(saved)
        liveries[livery.game()] = livery
  else:
    balls, table = (_keptValue(settings, key) for key in ('balls', 'table'))
    for game in GAMES:
      if balls is not None:
        with suppress(ValueError):
          liveries[game] = liveries[game].withOlderBalls(balls)
      if table is not None:
        with suppress(ValueError):
          liveries[game] = liveries[game].withOlderTable(table)
  return tuple(liveries.values())


def _keptValue(settings: QSettings, key: str) -> object:
  """Returns what 'settings' keep under 'key', written as JSON; 'None'
  for nothing, or for what is not so written."""
  try:
    return json.loads(str(settings.value(key, 'null')))
  except ValueError:
    return None


def savedOpponent() -> str:
  """Returns the opponent the billiards were last told to play
  against, kept by 'BilliardsWindow.chooseOpponent': a level of the
  computer's, or nothing, another player, as when never told."""
  saved = QSettings(*_SETTINGS).value('opponent', '')
  return str(saved) if saved in LEVELS else ''


def savedLanguage() -> str:
  """Returns the language the billiards were last told to speak, kept
  by 'BilliardsWindow.chooseLanguage'; never told, the first of the
  system's languages, as its user ranks them, that they speak
  ('Phrasebook.languageAmong'): the language its menus are in, not its
  region (an English Mac set to Denmark speaks English), else
  English."""
  saved = QSettings(*_SETTINGS).value('language', '')
  if saved in Phrasebook.languages():
    return str(saved)
  return Phrasebook.languageAmong(QLocale.system().uiLanguages())
