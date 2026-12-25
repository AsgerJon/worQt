"""
Decision is what the opponent decided, and what the deciding cost.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations


class Decision:
  """
  Decision is the stroke the opponent means to play, 'chosen' (a
  'Candidate'), whether a scoring stroke was 'found', how many strokes
  it played in its head, 'evaluations', in how many 'seconds', how many
  of the candidates scored as meant, 'seeds', how many were listed,
  'listed', the 'stage' the choice came from ('rated', 'unrated',
  'fallback' or 'unplayed') and the runners up, 'others'. 'seconds' is
  the wall clock, 'cpu' the processor's seconds of the one process
  (the honest cost on a shared machine); 'place' is where red in hand
  is put down.
  """

  __slots__ = ('chosen', 'found', 'evaluations', 'seconds', 'seeds',
               'listed', 'stage', 'others', 'place', 'cpu')

  def __init__(self, chosen: object, found: bool, evaluations: int,
               seconds: float, seeds: int, listed: int, stage: str,
               others: list) -> None:
    self.chosen = chosen
    self.found = found
    self.evaluations = evaluations
    self.seconds = seconds
    self.seeds = seeds
    self.listed = listed
    self.stage = stage
    self.others = others
    self.place = None
    self.cpu = 0.0

  def row(self, ) -> dict:
    """The 'row' method returns the decision as plain values."""
    return {'chosen': self.chosen.row(), 'found': self.found,
            'evaluations': self.evaluations,
            'seconds': round(self.seconds, 2),
            'cpu': round(self.cpu, 2), 'seeds': self.seeds,
            'listed': self.listed, 'stage': self.stage,
            'others': [other.row() for other in self.others],
            'place': self.place}
