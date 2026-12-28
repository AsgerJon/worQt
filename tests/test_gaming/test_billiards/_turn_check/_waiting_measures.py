"""
WaitingMeasures holds the opponent between his turns against what must
hold of anybody, and of one going to a chair and sitting in it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import numpy

from worQt.gaming.billiards._person._body_plan import SIDES
from worQt.gaming.billiards._person._convex_prism import ConvexPrism
from worQt.gaming.billiards._person._shot_decision import STICK_LENGTH
from ._judge_measures import JudgeMeasures
from ._measurement import Measurement
from ._posture_measures import _balls, _between, _thick

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._waiting_footage import WaitingFootage

#  (name, limit, unit, whether the limit is the least). CHOICES.
CHAIR_LINES = (
  ('body through chair', 0.0, 'mm', False),
  ('stick through chair', 0.0, 'mm', False),
  ('seated: seat off the leather', 25.0, 'mm', False),
  ('seated: back off the back', 40.0, 'mm', False),
  ('seated: thighs off level', 12.0, 'deg', False),
  ('seated: knees apart, least', 40.0, 'mm', True),
  ('seated: knees apart, most', 200.0, 'mm', False),
  ('seated: butt off the floor', 8.0, 'mm', False),
  ('seated: a foot moves', 0.5, 'mm', False),
  ('seated: free hand off the thigh', 45.0, 'mm', False),
  ('seated: stick to the face', 150.0, 'mm', True),
  ('seated: eyes off the balls', 40.0, 'deg', False),
  ('butt under the floor', 1.0, 'mm', False),
)
_NEAR = 1500.0  # mm from the chair he is held against it
_BACK = ('ribs', 'waist')
_SEAT = ('hips', 'leftThigh', 'rightThigh')


class WaitingMeasures(JudgeMeasures):
  """
  WaitingMeasures is 'JudgeMeasures' without what only a stroke has: the
  limbs, the feet, how fast everything goes, and what may touch nothing,
  over a whole 'WaitingFootage', the moments he is told something among
  them; and the lines of the chair.
  """

  __slots__ = ()

  def __init__(self, phases: tuple) -> None:
    """The '__init__' method begins with nothing seen."""
    super().__init__(phases)
    self.kept.update({line[0]: Measurement(*line) for line in CHAIR_LINES})

  def take(self, film: WaitingFootage, module: object = None) -> None:
    """The 'take' method holds 'film' against every line."""
    self._body(film)
    self._steps(film)
    self._through(film)
    self._arms(film)
    self._more(film)
    self._pace(film)
    strange = [0.0 if word in self.phases else 1.0 for word in film.phases]
    self._seen('phase not a known word', film, strange, None, film.phases)
    self._chair(film)
    self._sitting(film)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _chair(self, film: WaitingFootage) -> None:
    """The body and the stick against the chair, wherever he is near
    it."""
    j, chair = film.joints, film.lie.geometry.chair
    pieces = [ConvexPrism(*piece) for piece in chair.pieces()]
    near = numpy.hypot(j['pelvis'][:, 0] - chair.x,
                       j['pelvis'][:, 2] - chair.z) < _NEAR
    points, thick, owner, names = _balls(film)
    points, seconds = points[near], film.seconds[near]
    if not len(points):
      return
    gaps = [piece.distances(points.reshape(-1, 3)).reshape(
      points.shape[:2]) - thick for piece in pieces]
    least = numpy.min(gaps, 0)
    at = least.argmin(1)
    self._seen('body through chair', film, -least.min(1), seconds,
               [names[owner[k]] for k in at])
    along = numpy.linspace(4.0, STICK_LENGTH - 4.0, 90)
    way = (j['butt'] - j['tip'])[near] / STICK_LENGTH
    line = j['tip'][near][:, None] + along[None, :, None] * way[:, None]
    gap = numpy.min([piece.distances(line.reshape(-1, 3)).reshape(
      line.shape[:2]) for piece in pieces], 0) - _thick(along)
    self._seen('stick through chair', film, -gap.min(1), seconds)
    seated = numpy.array([word == 'seated' for word in film.phases])[near]
    if not seated.any():
      return
    for line_, piece, bars in (('seated: seat off the leather', 'seat',
                                _SEAT),
                               ('seated: back off the back', 'back',
                                _BACK)):
      which = [one.name for one in pieces].index('chair ' + piece)
      mine = numpy.array([names[k] in bars for k in owner])
      self._seen(line_, film, gaps[which][seated][:, mine].min(1),
                 seconds[seated])

  def _sitting(self, film: WaitingFootage) -> None:
    """How he sits."""
    j, floor = film.joints, film.lie.geometry.floor
    low = j['butt'][:, 1] - floor
    self._seen('butt under the floor', film, -low)
    seated = numpy.array([word == 'seated' for word in film.phases])
    if not seated.any():
      return
    seconds = film.seconds[seated]
    s = {name: places[seated] for name, places in j.items()}
    level = [90.0 - _between(s[side + 'Knee'] - s[side + 'Hip'],
                             numpy.array((0.0, -1.0, 0.0)))
             for side in SIDES]
    self._seen('seated: thighs off level', film,
               numpy.abs(level).max(0), seconds)
    apart = numpy.linalg.norm(s['leftKnee'] - s['rightKnee'], None,
                              1) - 112.0
    self._seen('seated: knees apart, least', film, apart, seconds)
    self._seen('seated: knees apart, most', film, apart, seconds)
    self._seen('seated: butt off the floor', film, low[seated], seconds)
    both = seated[1:] & seated[:-1]
    moved = numpy.max([numpy.linalg.norm(numpy.diff(j[side + end], 1, 0),
                                         None, 1)
                       for side in SIDES for end in ('Heel', 'Toe')], 0)
    self._seen('seated: a foot moves', film, moved[both],
               film.seconds[1:][both])
    hip, knee = s['leftHip'], s['leftKnee']
    way = knee - hip
    share = ((s['leftHand'] - hip) * way).sum(1) / (way * way).sum(1)
    off = s['leftHand'] - hip - share.clip(0.0, 1.0)[:, None] * way
    self._seen('seated: free hand off the thigh', film,
               numpy.linalg.norm(off, None, 1) - 82.0 + 26.0 * share,
               seconds)
    stick = (s['butt'] - s['tip']) / STICK_LENGTH
    offs = s['eyes'] - s['tip']
    offs -= (offs * stick).sum(1)[:, None] * stick
    self._seen('seated: stick to the face', film,
               numpy.linalg.norm(offs, None, 1), seconds)
    face = s['eyes'] - s['head']
    least = numpy.min([_between(face, places[seated] - s['eyes'])
                       for places in film.balls.values()], 0)
    self._seen('seated: eyes off the balls', film, least, seconds)
