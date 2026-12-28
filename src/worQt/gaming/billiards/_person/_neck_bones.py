"""
NeckBones lays the seven vertebrae of the neck of the man the opponent
looks like, his skull on them, and his eyes in it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from ._bone_frames import crossed, framesOf, unitsOf
from ._bone_motion import BoneMotion
from ._likeness import VERTEBRAE, Likeness

#  How much of the way each of the eight joints from the ribs to the skull
#  gives, nodding and turning. The neck nods all along, the joint under the
#  skull the most (Gray, 'Anatomy of the Human Body'); of the bones' turning
#  over half is done between the first two, but the skin over them gives
#  evenly, and it is the skin that is seen.
_NODS = (0.09, 0.12, 0.14, 0.14, 0.12, 0.10, 0.09, 0.20)
_TURNS = (0.08, 0.10, 0.12, 0.13, 0.14, 0.15, 0.16, 0.12)
#  Degrees a neck gives at most here, short of what a living one does: chin
#  down, chin up (farther, as Gray has it), to a side, an ear to its
#  shoulder. CHOICES. Up to 'EASY' of each the head does as it is told,
#  then ever less; the eyes look on by themselves, 'EYES' at most.
DOWN, UP, ASIDE, TILTED = 48.0, 66.0, 62.0, 34.0
EASY, EYES = 0.55, 28.0
#  How much of the way up his head is upright whatever the neck does, as
#  'nape', the way from neck to head, is the rest of it. CHOICES.
_NAPE, _UPRIGHT = 0.45, 0.62


class NeckBones:
  """
  NeckBones lays the neck as a chain of bones of one length: from the ribs
  up each vertebra is turned a share more of the way to how the skull is
  turned, and stands on the one below it, so that the neck bends in a bow
  and never stretches. The skull is where the topmost has it: near a
  posture's 'head', and nearer the truth. It is turned to where the face
  is to look, as far as a neck goes, and the eyes the rest.
  """

  __slots__ = ('_ribs', '_chain', '_skull', '_eyes', '_ribsFrame',
               '_links', '_foot', '_at', '_eyesAt', '_nods', '_turns')

  def __init__(self, man: Likeness, ribsWay: numpy.ndarray) -> None:
    """The '__init__' method measures the 'man' as made, 'ribsWay' the way
    his ribs' axis goes."""
    self._ribs = man.of('Spine2')
    self._chain, self._skull = man.of(*VERTEBRAE), man.of('Head')
    self._eyes = man.of('LEye', 'REye')
    self._ribsFrame = framesOf(ribsWay[None],
                               numpy.array(((1.0, 0.0, 0.0),)))[0]
    self._at = numpy.concatenate((man.at[self._chain], man.at[self._skull]))
    self._foot, self._eyesAt = man.at[self._chain][:1], man.at[self._eyes]
    self._links = self._at[1:] - self._at[:-1]
    self._nods, self._turns = numpy.cumsum(_NODS), numpy.cumsum(_TURNS)

  def laid(self, motion: BoneMotion, joints: dict) -> None:
    """The 'laid' method lays them in 'motion', the ribs laid already, for
    the posture's 'joints'."""
    ribs = framesOf(joints['neck'] - joints['chest'],
                    joints['leftShoulder'] - joints['rightShoulder']
                    ).T @ self._ribsFrame
    face, nape = unitsOf(numpy.array((
      joints['eyes'] - joints['head'], joints['head'] - joints['neck'])))
    up = _NAPE * nape
    up[1] += _UPRIGHT
    skull = framesOf(face, up)[[2, 1, 0]].T * (-1.0, 1.0, 1.0)
    asked = _anglesOf(ribs.T @ skull)
    given = (_eased(asked[0], ASIDE, ASIDE), _eased(asked[1], UP, DOWN),
             _eased(asked[2], TILTED, TILTED))
    turned = ribs @ _turnedBy(self._turns * given[0], self._nods * given[1],
                              self._nods * given[2])
    #  Each stands on the one below, turned half way between the two.
    links = 0.5 * (turned[:-1] + turned[1:]) @ self._links[..., None]
    foot = motion.went(self._ribs, self._foot)
    here = numpy.concatenate((foot, foot + numpy.cumsum(links[..., 0], 0)))
    bones = numpy.concatenate((self._chain, self._skull))
    motion.turns[bones] = turned
    motion.offs[bones] = here - (turned @ self._at[..., None])[..., 0]
    self._look(motion, turned[-1], face)

  def _look(self, motion: BoneMotion, skull: numpy.ndarray,
            face: numpy.ndarray) -> None:
    """Turns the eyes in the 'skull' to look along 'face', as far as eyes
    go."""
    ahead = skull[:, 2]
    axis = crossed(ahead, face)
    size = float(numpy.sqrt(axis @ axis))
    turned = skull
    if size > 1e-4:
      angle = min(math.atan2(size, float(ahead @ face)), math.radians(EYES))
      x, y, z = axis / size
      cross = numpy.array(((0.0, -z, y), (z, 0.0, -x), (-y, x, 0.0)))
      turned = (numpy.eye(3) + math.sin(angle) * cross
                + (1.0 - math.cos(angle)) * cross @ cross) @ skull
    motion.offs[self._eyes] = motion.went(
      numpy.repeat(self._skull, 2), self._eyesAt) - self._eyesAt @ turned.T
    motion.turns[self._eyes] = turned


def _eased(angle: float, most: float, least: float) -> float:
  """Returns 'angle', radians, as far as a joint that gives 'most' degrees
  one way and 'least' the other goes along: all of it at first, then ever
  less."""
  limit = math.radians(most if angle > 0.0 else least)
  size, easy = abs(angle), EASY * limit
  if size > easy:
    room = limit - easy
    size = easy + room * (1.0 - math.exp((easy - size) / room))
  return math.copysign(size, angle)


def _anglesOf(turn: numpy.ndarray) -> tuple[float, float, float]:
  """Returns how a skull turned by 'turn' on the ribs is turned to the
  left, tipped back and leant to the right, radians, in that order."""
  return (math.atan2(turn[0, 2], turn[2, 2]),
          math.asin(min(max(float(turn[1, 2]), -1.0), 1.0)),
          math.atan2(turn[1, 0], turn[1, 1]))


def _turnedBy(aside: numpy.ndarray, back: numpy.ndarray,
              leant: numpy.ndarray) -> numpy.ndarray:
  """Returns the matrices '_anglesOf' tells these angles of, one for each
  row."""
  sa, ca = numpy.sin(aside), numpy.cos(aside)
  sb, cb = numpy.sin(back), numpy.cos(back)
  sl, cl = numpy.sin(leant), numpy.cos(leant)
  return numpy.stack((
    ca * cl - sa * sb * sl, -ca * sl - sa * sb * cl, sa * cb,
    cb * sl, cb * cl, sb,
    -sa * cl - ca * sb * sl, sa * sl - ca * sb * cl, ca * cb),
    -1).reshape(-1, 3, 3)
