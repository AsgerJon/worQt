"""
The 'worQt.gaming.billiards' package is billiards, three-cushion
carambole first: the table and its balls, needing no Qt;
'worQt.gaming.billiards.gui' shows them in 3D.

- CaromTable: the shape of a three-cushion table, its spots and
  diamonds, and the balls as a game opens.
- Ball: a ball on the table, its name, where it lies, how it is turned
  and how high it is over the cloth.
- turnOf, STILL, Turn: turns as unit quaternions, and the turn that
  leaves a ball as it is.
- Cloth: the felt, moving a single ball over it exactly: sliding,
  rolling, spinning in place, still.
- Cushion, Carom: how the cushions push back, Mathavan et al.'s (2010)
  cushion with the user's squaring past where it holds, and how two
  balls meet, every value adjustable; mathavanRebound, their rigid
  cushion, the reference.
- Motion: the balls on the table, over the cloth exactly, through
  their hits on the cushions and on each other step by step; 'played'
  also logs each contact as it begins, a 'Touch', the cushions named
  as in 'CUSHIONS'; 'glided' and 'collided' are its pieces, a 'Glide'
  on the cloth and the steps through hits, 'Hits', which a 'Recorder'
  runs on sample by sample; 'playedAll' plays many shots in one go,
  compiled from end to end by 'StrokeLanes'.
- Recorder, Recording, Stretch, STATE, PIN_STATE: a shot played at
  once and sampled, streamed a stretch at a time, and shown from the
  samples, keglebillard's pins with the balls.
- SteppedMotion, SteppedRecorder: the other engine, handed wherever
  'Motion' plays a shot and 'Recorder' records one: the research's
  table ('worQt.billiards_physics'), stepped through time, compiled;
  hundreds of tables played in one go. Its balls hop, fly and go off the
  table, 'isParked' telling one that is.
- SteppedTrenches: what 'Trenches' finds, on that table, in either game:
  the ways ball 1 and ball 2 go, cut from the shot aimed as it plays it.
- SteppedData, steppedData, STEPPED_FILE: the numbers that table has
  learned, read from the data file '_stepped_writer' writes.
- Outcome, DECIDING, LOOKS: from when in a shot recorded its outcome is
  settled as a player at the table sees it: no touch of a kind in
  'DECIDING' to come, the pins counted as they end, and no ball moving
  towards a ball, a pin or a pocket, looked at 'LOOKS' times a second.
- Stance, PIN_AIR: the way the player first faces at the cue ball as
  the view comes back to it: at the nearest ball no pin is in the way
  of, or past the pins, 'PIN_AIR' of a ball's width clear of them.
- Formation: a three-cushion opening drawn from nine spots, one of
  each three, as the Korean tours draw it for a match: '3-4-8'.
- Livery, GAMES: all the colours of a game: its cloth and cushions,
  each ball and its marks, keglebillard's pins and their rings;
  LiveryHistory: those a game had before, and the marks, to undo and
  redo a change.
- BallDesign, MARKS, MOST: the marks that show how the balls turn,
  none, circles or rectangles, of any size, shape and number;
  MARK_COUNTS, MARK_SIZES, MARK_SHAPES: those offered to choose from.
- Clearance, AIR, STICK: how far the stick's butt must be lifted to
  pass over the cushion and rail behind the cue ball, 'AIR' mm clear
  of them, the stick as wide as 'STICK': the lower the point struck,
  the more.
- Skill, LEVELS, Deliberation, KINDS, NICENESS, Imagination,
  StanceLibrary, Candidate, Decision, Neighbourhood, CaromIdeas,
  KegleIdeas, CaromOpponent, KegleOpponent, LagFinder: the computer
  opponent: a hand of a level thinking a stroke out on the real engine,
  the strokes a player would think of played in its head and rated by
  how forgiving they are, the stroke then executed with the hand's own
  slips; thought out a step at a time, by a 'ShotWorker' in a process
  of its own, made ready for it before the first stroke is asked.
- RacePlan, Tournament, SlipLedger, Itinerary: how it finds the most
  forgiving stroke in three-cushion: what is listed and how the race is
  run on an engine, the race itself, what every slip played says of
  every stroke near it, and what the cue ball met on its way, a kiss
  above all, which it fears.
- Trails, ribbonMesh: the way each ball of a shot went, as far as it is
  shown, and the flat ribbon it is drawn with on the cloth.
- Trench, Trenches, trenchMesh: the way ball 1 sets off along the aim
  and ball 2's after it meets it, to a cushion, a ball or its rest, as
  a shot sends them, and the trench they are drawn with on the cloth.
- Room, TABLES: the billiard room the game opens in, both tables in it,
  walked first person: kept on the floor, out of the walls and tables,
  near a table to play there.
- ShotWorker: shots played in a process of their own, streamed back.
- Descent: the way a ball that left the table falls, over the rail and
  down to the room's floor, for the eye and the ear alone.
- kernelsLoaded: a module of Warp kernels made ready in this process,
  compiled by one process for all.
- KeglePin, PROFILE: a keglebillard pin's shape and mass, toppling.
- PinField, PinContacts: the pins as rigid bodies on the cloth, knocked
  over by balls and each other, credited to the ball that set them going.
- KegleGame: a keglebillard game as it is played, shot by shot, the
  game loop: the match, how the balls lie for each shot, the call.
- KegleMotion, KegleHits, KegleRecorder, ZONE: keglebillard's balls and
  pins moved together, through their hits stepped in one compiled
  kernel, and a shot of them played at once and sampled; KegleLane: the
  arrays they are moved in; KegleRehearsal: a stroke played as the
  computer opponent plays it in its head, nothing kept of the way.
- SteppedKegleMotion, SteppedKegleRecorder, SteppedKegleRehearsal: the
  same three on the other engine, 'SteppedMotion's: its balls among the
  same pins, over the same pockets, hopping over a pin and off the table.
- KegleTable, KegleShot, Streak, KegleCall, KegleReferee, KegleMatch,
  DISTANCES, KEGLE_PHASES, PIN_POINTS, RED_POINTS: keglebillard, the
  second game, as Den Danske Billard Union's rules have it: the table
  with pockets, pins and spots, the referee's calls, 'PIN_POINTS' a pin
  a white topples and 'RED_POINTS' for red meeting both whites, and the
  match to a distance of 200 to 800, through its 'KEGLE_PHASES'.
- Cue: the stick, just another cushion, one that moves: striking a ball
  at a point on its face, squirting it off the stick's line; 'sent'
  sends it along a line as a player aims.
- Unfolded, Crossing, Hit, Fan, Run: the table unfolded, every cushion a
  mirror into a copy of it; English as an arc across the copies, where
  it crosses a cushion's line; where it first meets a ball; the fan of
  where the two may go then; and a 'Run', a shot as the engine played
  it, every ball's way unfolded.
- Rules, Shot, Call, Referee: three-cushion judged as the FFB's Code
  sportif carambole has it; 'FROZEN', how near is touching.
- Match, PHASES: a match between two players, the lag, innings, runs,
  the equalizing inning, sets.
- prismMesh, tableMeshes, diamondMesh, latheMesh: the table's cushions,
  woodwork and diamonds as triangles, after the tables of Søren
  Søgaard, and a solid of revolution's, a pin's or the cue's.
- Phrasebook, ENGLISH: the words the billiards speak, in English,
  Danish, French, Korean or Flemish; the referees and matches word
  their calls in the language of the book they are given.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from ._phrasebook import ENGLISH, Phrasebook
from ._kernel_loading import kernelsLoaded
from ._carom_table import STILL, Turn, turnOf, Ball, CaromTable
from ._cloth import Cloth
from ._cushion import Cushion
from ._mathavan import mathavanRebound
from ._carom import Carom
from ._motion import CUSHIONS, Touch, Glide, Hits, Motion
from ._stroke_lanes import StrokeLanes
from ._recorder import STATE, PIN_STATE, Stretch, Recording, Recorder
from ._stepped_data import STEPPED_FILE, SteppedData, steppedData
from ._stepped_motion import SteppedMotion
from ._stepped_recorder import SteppedRecorder
from ._trails import Trails, ribbonMesh
from ._trenches import Trench, Trenches, trenchMesh
from ._stepped_trenches import SteppedTrenches
from ._room import TABLES, Room
from ._shot_worker import ShotWorker
from ._cue import Cue
from ._unfolded import Crossing, Hit, Fan, Run, Unfolded
from ._referee import CODES, FROZEN, Rules, Shot, Call, Referee
from ._match import PHASES, Match
from ._kegle_table import KegleTable
from ._kegle_pin import PROFILE, KeglePin
from ._kegle_pins import PinContacts, PinField
from ._kegle_lane import KegleLane
from ._kegle_motion import ZONE, KegleMotion, KegleHits, KegleRecorder
from ._kegle_rehearsal import KegleRehearsal
from ._stepped_kegle_motion import SteppedKegleMotion
from ._stepped_kegle_recorder import SteppedKegleRecorder
from ._stepped_kegle_rehearsal import SteppedKegleRehearsal
from ._kegle_referee import PIN_POINTS, RED_POINTS, KegleShot, Streak
from ._kegle_referee import KegleCall, KegleReferee
from ._kegle_match import DISTANCES, KEGLE_PHASES, KegleMatch
from ._kegle_game import KegleGame
from ._outcome import DECIDING, LOOKS, Outcome
from ._stance import PIN_AIR, Stance
from ._clearance import AIR, STICK, Clearance
from ._formation import Formation
from ._ball_design import MARKS, MOST, BallDesign
from ._ball_design import MARK_COUNTS, MARK_SHAPES, MARK_SIZES
from ._livery import GAMES, Livery
from ._livery_history import LiveryHistory
from ._skill import LEVELS, Skill
from ._candidate import Candidate
from ._decision import Decision
from ._neighbourhood import Neighbourhood
from ._itinerary import Itinerary
from ._race_plan import RacePlan
from ._slip_ledger import SlipLedger
from ._tournament import Tournament
from ._stance_library import StanceLibrary
from ._imagination import Imagination
from ._carom_ideas import CaromIdeas
from ._kegle_ideas import KegleIdeas
from ._carom_opponent import CaromOpponent
from ._kegle_opponent import KegleOpponent
from ._lag_finder import LagFinder
from ._deliberation import KINDS, NICENESS, Deliberation
from ._table_shapes import prismMesh, tableMeshes, diamondMesh
from ._table_shapes import latheMesh
from ._descent import Descent

__all__ = (
  'STILL',
  'Turn',
  'turnOf',
  'Ball',
  'CaromTable',
  'Cloth',
  'Cushion',
  'mathavanRebound',
  'Carom',
  'CUSHIONS',
  'Touch',
  'Glide',
  'Motion',
  'Hits',
  'StrokeLanes',
  'STATE',
  'PIN_STATE',
  'Stretch',
  'Recording',
  'Recorder',
  'STEPPED_FILE',
  'SteppedData',
  'steppedData',
  'SteppedMotion',
  'SteppedRecorder',
  'SteppedTrenches',
  'Trails',
  'ribbonMesh',
  'Trench',
  'TABLES',
  'Room',
  'Trenches',
  'trenchMesh',
  'ShotWorker',
  'Cue',
  'Crossing',
  'Hit',
  'Fan',
  'Run',
  'Unfolded',
  'FROZEN',
  'CODES',
  'Rules',
  'Shot',
  'Call',
  'Referee',
  'PHASES',
  'Match',
  'KegleTable',
  'PROFILE',
  'KeglePin',
  'PinContacts',
  'PinField',
  'ZONE',
  'KegleMotion',
  'KegleHits',
  'KegleLane',
  'KegleRehearsal',
  'KegleRecorder',
  'SteppedKegleMotion',
  'SteppedKegleRecorder',
  'SteppedKegleRehearsal',
  'PIN_POINTS',
  'RED_POINTS',
  'KegleShot',
  'Streak',
  'KegleCall',
  'KegleReferee',
  'DISTANCES',
  'KEGLE_PHASES',
  'KegleMatch',
  'KegleGame',
  'DECIDING',
  'LOOKS',
  'Outcome',
  'PIN_AIR',
  'Stance',
  'AIR',
  'STICK',
  'Clearance',
  'Formation',
  'MARKS',
  'MOST',
  'MARK_COUNTS',
  'MARK_SHAPES',
  'MARK_SIZES',
  'BallDesign',
  'GAMES',
  'Livery',
  'LiveryHistory',
  'LEVELS',
  'Skill',
  'Candidate',
  'Decision',
  'Neighbourhood',
  'Itinerary',
  'RacePlan',
  'SlipLedger',
  'Tournament',
  'StanceLibrary',
  'Imagination',
  'CaromIdeas',
  'KegleIdeas',
  'CaromOpponent',
  'KegleOpponent',
  'LagFinder',
  'KINDS',
  'NICENESS',
  'Deliberation',
  'prismMesh',
  'tableMeshes',
  'diamondMesh',
  'latheMesh',
  'Descent',
  'kernelsLoaded',
  'ENGLISH',
  'Phrasebook',
)
