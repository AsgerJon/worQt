"""
The 'worQt.billiards_physics' package is research into the physics of
billiards, apart from the game ('worQt.gaming.billiards'), by the
user's procedure: a small learned model of the table, a list of hard
rules it must obey, a list of softer predictions that give it a loss,
and rounds that add rules and predictions and teach it again.

- Physics: the learned table: rigid spheres on a flat bed whose three
  contact laws are small nets, ClothLaw, CushionLaw and CollisionLaw,
  some two thousand numbers in all; played a step of time after a
  step, the steps finer while a ball is at a cushion and finer still
  while two balls are together: cushion and balls push and rub moment
  by moment. ContactFollower takes balls through one contact alone, and
  TableWalls is what no ball gets through. A ball may leave the bed:
  SlateLaw is how the slate bears it, lets it go and takes it again, and
  offOf tells which balls are off the table.
- HardRule, hardRules: a rule the table obeys whatever it has learned,
  held by how the laws are built and proved by a search for a breach.
- Prediction, predictions: something the table ought to show, with its
  source and the room it is given, and the loss for missing it.
- exams, setAside: predictions the table is looked at by after each round
  and never taught: whole shots of the user's, a dropped ball, hops and
  jumps; and what was taught once and is no longer.
- Inquiry: a table, the rules and the predictions of a round: it
  teaches the table, proves the rules and tells how each prediction
  fares. ContactLedger has the balls of all predictions played
  through a cushion, and through their meetings, in one go.
- wallShares: how much of what each net is asked it answers right at a
  wall it may not pass: a watch kept on the teaching, told each round.
- taughtTables, openQuestions: several tables taught the same things
  from different starts, and the balls at a cushion they disagree most
  about: what nothing said so far decides, the next things to ask.
- ClubShot, clubShots, landings, shotQuestions: a shot a player can
  lay out in diamonds, the list of them, where a table lands their
  balls on the cushions, and the shots that tell tables apart best
  beside what a stroke a little off does: the questions for the club.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from ._measures import BACK, CLOSEST, CUSHIONS, DEEPEST, DIAMOND, FINE
from ._measures import FINEST, GRAVITY, HAIR, LENGTH, MASS, NOSE, RADIUS
from ._measures import REACH, STEP, WIDTH
from ._heights import offOf
from ._cloth_law import ClothLaw
from ._cushion_law import CushionLaw
from ._collision_law import CollisionLaw
from ._slate_law import SlateLaw
from ._physics import Physics
from ._hard_rule import HardRule
from ._prediction import Prediction
from ._contact_ledger import ContactLedger
from ._rules import hardRules
from ._predictions import predictions, setAside
from ._inquiry import Inquiry
from ._club_shot import ClubShot
from ._shots import clubShots
from ._landings import TOUCHES, landings
from ._exams import exams
from ._walls import wallShares
from ._doubts import openQuestions, shotQuestions, taughtTables

__all__ = (
  'BACK',
  'CLOSEST',
  'CUSHIONS',
  'DEEPEST',
  'DIAMOND',
  'FINE',
  'FINEST',
  'GRAVITY',
  'HAIR',
  'LENGTH',
  'MASS',
  'NOSE',
  'RADIUS',
  'REACH',
  'STEP',
  'WIDTH',
  'offOf',
  'ClothLaw',
  'CushionLaw',
  'CollisionLaw',
  'SlateLaw',
  'Physics',
  'HardRule',
  'Prediction',
  'ContactLedger',
  'hardRules',
  'predictions',
  'setAside',
  'exams',
  'Inquiry',
  'taughtTables',
  'openQuestions',
  'ClubShot',
  'clubShots',
  'TOUCHES',
  'landings',
  'shotQuestions',
  'wallShares',
)
