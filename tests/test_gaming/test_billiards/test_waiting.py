"""
TestWaiting covers the opponent between his turns, 'Intermission', and his
turns begun from there, over drawn pieces of games at both tables
('WaitingFootage'): seated from the start, called to the table, struck,
called off his stroke or sent back before he knows it, back to his chair,
called again at any moment of that: walking there, sitting down, seated,
getting up. The claims are those of 'WaitingMeasures': limbs of constant
length, feet on the floor and nowhere under it, nothing of him nor of his
stick through the chair, the walls or the player's eye, no joint jumping
as he is told something; and seated, his seat on the seat, his back by the
back, his thighs level, his free hand on one of them, the stick upright on
the floor and clear of his face, his eyes on the balls.

Not every claim holds in every frame: what did not, over 160 pieces looked
at (2026-12-27), is held here to stay as seldom and as small.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from . import BilliardsTest
from ._turn_check._waiting_footage import WaitingFootage
from ._turn_check._waiting_measures import CHAIR_LINES, WaitingMeasures

#  What he may be doing: a turn's words, and those of the chair.
PHASES = ('thinking', 'walking', 'bending', 'feathering', 'drawing',
          'striking', 'following', 'rising', 'watching', 'leaving',
          'getting up', 'returning', 'sitting down', 'seated')
#  Pieces of a seed none of his numbers was tuned on, and how many.
SEED, PIECES = 172, 20
#  The claims that held in every one of the pieces looked at.
ALWAYS = tuple(line[0] for line in CHAIR_LINES) + (
  'bone length off', 'girdle or fingers past range',
  'bones off the person planned', 'foot under the floor',
  'foot on the floor under the table', 'body through walls, other table',
  "body from the player's eye", 'phase not a known word',
  'nobody holds the stick', 'hips sink as he walks')
#  Those that did not: the share of frames that may break one, some three
#  times what was seen, and the worst it may be, in the claim's unit.
SELDOM = {
  'both feet off the floor': (0.001, 30.0),
  'planted foot slides, a frame': (0.0015, 12.0),
  'elbow bent the wrong way': (0.004, 60.0),
  'knee bent the wrong way': (0.001, 30.0),
  'hip, spine or neck past range': (0.002, 15.0),
  'body through table': (0.020, 40.0),
  'body through stick': (0.002, 90.0),
  'body through itself': (0.005, 150.0),
  'stick through table': (0.006, 90.0),
  'thighs through each other': (0.002, 160.0),
  'walks too fast': (0.012, 2400.0),
  'joint too fast, share of limit': (0.030, 3.0),
  'joint jerks, share of limit': (0.030, 10.0),
}


class TestWaiting(BilliardsTest):
  """Tests for 'Intermission' and the turns begun from it."""

  #  20 pieces of some 27 s at sixty frames a second, every claim measured:
  #  some 100 s of processor at home.
  __time_out__ = 700.0

  def test_whole_pieces(self) -> None:
    """Whole pieces of games hold the claims, each always or all but
    always; and he is told what he is told at every moment there is."""
    measures, met = WaitingMeasures(PHASES), set()
    for number in range(PIECES):
      film = WaitingFootage(SEED, number)
      measures.take(film)
      met.update((word, phase) for word, _, phase in film.events)
    for phase in ('seated', 'returning', 'sitting down'):
      self.assertIn(('begins', phase), met)
    for phase in ('getting up', 'thinking'):
      self.assertIn(('rests', phase), met)
      self.assertIn(('decided', phase), met)
    self.assertTrue(any(word == 'dropped' for word, _ in met))
    self.assertTrue(any(word == 'struck' for word, _ in met))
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
