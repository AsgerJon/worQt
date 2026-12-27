"""
JudgeMeasures is the shared check with the lines it lacks.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy

from worQt.gaming.billiards._person._body_plan import SIDES
from ._measurement import Measurement
from ._posture_measures import PostureMeasures
from worQt.gaming.billiards._person._shot_decision import STICK_LENGTH

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._turn_footage import TurnFootage

#  (name, limit, unit, whether the limit is the least). CHOICES. A shoulder
#  takes the upper arm some 55 degrees back of where it hangs, and behind
#  the back no more than some 8 across to the other side.
MORE = (
  ('arm folded behind the back', 3.0, 'deg', False),
  ('upper arm through trunk', 45.0, 'mm', False),
  ('thighs through each other', 45.0, 'mm', False),
  ('nobody holds the stick', 45.0, 'mm', False),
  ('hips sink as he walks', 130.0, 'mm', False),
)
_BACK, _ACROSS = 55.0, 8.0


class JudgeMeasures(PostureMeasures):
  """
  JudgeMeasures adds to 'PostureMeasures': no arm folds behind the back,
  as the prototype 'album' had it of itself; the outer half of an upper arm
  is not in the trunk, nor one thigh in the other; from the first frame to
  the last a hand is at the stick; and he does not squat as he walks. In
  a mirror the hand that bridges is the left; while the stick is still in
  the other hand of a left-handed stroke, 'bridge' is not looked at.
  """

  __slots__ = ()

  def __init__(self, phases: tuple) -> None:
    """The '__init__' method begins with nothing seen."""
    super().__init__(phases)
    self.kept.update({line[0]: Measurement(*line) for line in MORE})

  def take(self, film: TurnFootage, module: object) -> None:
    """The 'take' method holds the turn against every line."""
    super().take(film, module)
    self._arms(film)
    self._more(film)

  def _body(self, film: TurnFootage) -> None:
    """The body, as the shared check has it, but the 'bridge' let be
    anywhere between the two hands while neither bridges."""
    j = film.joints
    kept, bridge = j['bridge'], j['bridge'].copy()
    idle = ((film.seconds < film.strike - 1.7)
            | (film.seconds > film.strike + 0.15))
    way = j['rightHand'] - j['leftHand']
    share = (((bridge - j['leftHand']) * way).sum(-1)
             / numpy.maximum((way * way).sum(-1), 1e-9))
    near = numpy.linalg.norm(
      bridge - j['leftHand'] - numpy.clip(share, 0.0, 1.0)[:, None] * way,
      None, -1) <= 95.0
    bridge[idle & near] = j['leftHand'][idle & near]
    j['bridge'] = bridge
    super()._body(film)
    j['bridge'] = kept

  def _arms(self, film: TurnFootage) -> None:
    """The arms: not folded behind the back."""
    j = film.joints
    up = _unit(j['neck'] - j['chest'])
    right = j['rightShoulder'] - j['leftShoulder']
    right = _unit(right - (right * up).sum(-1)[:, None] * up)
    ahead = numpy.cross(up, right)
    columns, notes = [], []
    for side, sign in zip(SIDES, (-1.0, 1.0)):
      upper = _unit(j[side + 'Elbow'] - j[side + 'Shoulder'])
      rear = -(upper * ahead).sum(-1)
      inward = -sign * (upper * right).sum(-1)
      back = numpy.degrees(numpy.arcsin(numpy.clip(rear, -1.0, 1.0)))
      over = numpy.degrees(numpy.arcsin(numpy.clip(inward, -1.0, 1.0)))
      columns += [back - _BACK, numpy.where(back > 10.0, over - _ACROSS,
                                            -90.0)]
      notes += [side + ' too far back', side + ' across behind']
      #  Nor the wrist behind the back past the middle.
      off = j[side + 'Wrist'] - j['chest']
      behind = -(off * ahead).sum(-1) - 60.0
      past = -sign * (off * right).sum(-1)
      columns.append(0.1 * numpy.minimum(behind, past))
      notes.append(side + ' hand behind the back')
    self._worstOf('arm folded behind the back', film, columns, notes)

  def _more(self, film: TurnFootage) -> None:
    """Upper arms and trunk, thigh and thigh, hand and stick."""
    j = film.joints
    columns = []
    for side in SIDES:
      arm = _along(j[side + 'Shoulder'], j[side + 'Elbow'], 0.5, 1.0, 9)
      thick = numpy.linspace(46.0, 42.0, 9)
      for one, other, first, last in (('pelvis', 'chest', 112.0, 125.0),
                                      ('chest', 'neck', 125.0, 80.0)):
        trunk = _along(j[one], j[other], 0.0, 1.0, 12)
        columns.append(_deepest(arm, thick, trunk, numpy.linspace(
          first, last, 12)))
    self._worstOf('upper arm through trunk', film, columns,
                  ['left', 'left', 'right', 'right'])
    thick = numpy.linspace(69.0, 56.0, 12)
    legs = [_along(j[side + 'Hip'], j[side + 'Knee'], 0.5, 1.0, 12)
            for side in SIDES]
    self._seen('thighs through each other', film,
               _deepest(legs[0], thick, legs[1], thick))
    way = _unit(j['butt'] - j['tip'])
    least = numpy.full(len(way), math.inf)
    for side in SIDES:
      off = j[side + 'Hand'] - j['tip']
      along = numpy.clip((off * way).sum(-1), 0.0, STICK_LENGTH)
      least = numpy.minimum(least, numpy.linalg.norm(
        off - along[:, None] * way, None, -1))
    self._seen('nobody holds the stick', film, least)
    #  Upright, his hips are some 925 over the floor; a brisk walk takes 55.
    upright = numpy.array([word in ('thinking', 'walking', 'leaving')
                           for word in film.phases])
    sunk = 925.0 - (j['pelvis'][:, 1] - film.lie.geometry.floor)
    self._seen('hips sink as he walks', film, sunk[upright],
               film.seconds[upright])


def _unit(ways: numpy.ndarray) -> numpy.ndarray:
  """Returns 'ways' made of length one."""
  return ways / numpy.linalg.norm(ways, None, -1, True)


def _along(start: numpy.ndarray, end: numpy.ndarray, first: float,
           last: float, count: int) -> numpy.ndarray:
  """Returns 'count' places from share 'first' to 'last' of a bone, frames
  by places by three."""
  shares = numpy.linspace(first, last, count)[None, :, None]
  return start[:, None] + shares * (end - start)[:, None]


def _deepest(one: numpy.ndarray, thick: numpy.ndarray, other: numpy.ndarray,
             wide: numpy.ndarray) -> numpy.ndarray:
  """Returns how deep two rows of balls lie in each other, a frame a
  number."""
  apart = numpy.linalg.norm(one[:, :, None] - other[:, None], None, -1)
  deep = thick[None, :, None] + wide[None, None] - apart
  return deep.reshape(len(deep), -1).max(1)
