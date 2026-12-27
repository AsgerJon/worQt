"""
TestTableTurn covers 'TableTurn', the computer opponent as a person at the
table, over whole turns at strokes drawn by chance: three-cushion and
keglebillard, mid-table, frozen to a cushion, in corners, far reaches and
raised cues, with the right hand and the left. The claims are those of
'JudgeMeasures' ('_turn_check'): limbs of constant length, feet on the
floor and not under the table, the stick on the game's own line and its
tip at the ball as it is struck, the hands on the stick, the face to the
ball, two or three feathers, upright again and out of the way after.

Not every claim holds in every frame: what did not, over 600 turns looked
at (2026-12-27), is held here to stay as seldom, a few frames in a
thousand, and as small.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from functools import partial
from types import SimpleNamespace

from worQt.gaming.billiards._person import TableTurn

from . import BilliardsTest
from ._turn_check._judge_measures import JudgeMeasures
from ._turn_check._mirror_image import MirrorImage, mirroredSituation
from ._turn_check._stroke_lies import strokeLie
from ._turn_check._turn_footage import TurnFootage

#  What he may be doing, in the order of a turn.
PHASES = ('thinking', 'walking', 'bending', 'feathering', 'drawing',
          'striking', 'following', 'rising', 'watching', 'leaving')
#  Lies of a seed none of his numbers was tuned on, and how many.
SEED, TURNS = 71, 48
#  The claims that held in every one of the 600 turns.
ALWAYS = (
  'bone length off', 'girdle or fingers past range',
  'bones off the person planned', 'hip, spine or neck past range',
  'foot under the floor', 'foot on the floor under the table',
  'body through walls, other table', "body from the player's eye",
  "stick off the game's line", 'stick on its line before',
  'bridge hand moves', 'grip off the stick', 'grip off the butt',
  'grip slides along', 'eyes behind the ball',
  'face off the ball and the line', 'decision to strike, shortest',
  'feathers not two or three', 'last draw off the backswing',
  'tip in the ball before the strike', 'tip off the ball at the strike',
  'follow through amiss', 'upright again after',
  'from the rails at the end', 'asked again, another answer',
  'next turn begins elsewhere', 'phase not a known word',
  'nobody holds the stick')
#  Those that did not: the share of frames that may break one, some three
#  times what was seen, and the worst it may be, in the claim's unit.
SELDOM = {
  'elbow bent the wrong way': (0.010, 90.0),
  'knee bent the wrong way': (0.002, 40.0),
  'planted foot slides, a frame': (0.002, 12.0),
  'body through table': (0.070, 70.0),
  'body through lying balls': (0.003, 25.0),
  'body through rolling balls': (0.002, 65.0),
  'body through stick': (0.010, 100.0),
  'body through itself': (0.012, 180.0),
  'stick through table': (0.007, 45.0),
  'stick through balls or pins': (0.002, 60.0),
  'arm folded behind the back': (0.006, 60.0),
  'thighs through each other': (0.004, 160.0),
  'joint too fast, share of limit': (0.005, 9.0),
}


class TestTableTurn(BilliardsTest):
  """Tests for 'TableTurn'."""

  #  48 whole turns at sixty frames a second, every claim measured: some
  #  50 s of processor at home.
  __time_out__ = 400.0

  def footageOf(self, number: int) -> tuple:
    """The turn at lie 'number', what it was played with, and the hand he
    strikes with; a left-handed one as seen in a mirror, where the claims,
    made for the right hand, can be read."""
    lie = strokeLie(SEED, number)
    module = SimpleNamespace(Stance=TableTurn)
    film = TurnFootage(module, lie)
    if film.stance.handed == 'right':
      return film, module, 'right'
    mirror = SimpleNamespace(Stance=partial(MirrorImage, TableTurn))
    return TurnFootage(mirror, mirroredSituation(lie)), mirror, 'left'

  def test_whole_turns(self) -> None:
    """Whole turns hold the claims, each always or all but always."""
    measures, hands = JudgeMeasures(PHASES), []
    for number in range(TURNS):
      film, module, hand = self.footageOf(number)
      measures.take(film, module)
      hands.append(hand)
    self.assertGreater(hands.count('right'), hands.count('left'))
    self.assertIn('left', hands)
    kept = {each.name: each for each in measures.all()}
    for name in ALWAYS:
      with self.subTest(name):
        self.assertTrue(kept[name].holds(), kept[name].said())
    for name, (share, worst) in SELDOM.items():
      with self.subTest(name):
        each = kept[name]
        self.assertGreater(each.frames, 0)
        self.assertLessEqual(each.brokenFrames, share * each.frames,
                             each.said())
        self.assertLessEqual(each.worst, worst, each.said())
