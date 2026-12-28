"""
Manikin is the opponent as he is seen: the man he looks like, hung on the
joints of a posture, every frame anew.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from ._arm_bones import FINGERS, ArmBones
from ._bone_frames import unitsOf
from ._bone_motion import BoneMotion
from ._finger_bones import FingerBones
from ._leg_bones import LegBones
from ._likeness import Likeness
from ._neck_bones import NeckBones
from ._trunk_bones import TrunkBones

WIDTH = 8  # numbers a corner: place, way out, spot on his picture
SIDES = ('left', 'right')


class Manikin:
  """
  Manikin dresses a posture in a 'Likeness': 'dressed(joints)' returns the
  corners of his triangles, a row a corner of 'WIDTH' numbers, and
  'faces()' which three make up each, the same ever. The joints are a
  posture's, by name ('BodyPlan'), in the scene's mm. Every bone goes
  where they have it ('TrunkBones', 'NeckBones', 'ArmBones',
  'FingerBones', 'LegBones'), and each corner with the bones it hangs on,
  by its weights. A hand is open or shut as its fingertips are, so a
  left-handed stroke is dressed as well.
  """

  __slots__ = ('_man', '_trunk', '_neck', '_arms', '_fingers', '_legs',
               '_rows', '_ends')

  def __init__(self, ) -> None:
    """The '__init__' method reads the man and measures him."""
    man = self._man = Likeness()
    self._trunk, self._legs = TrunkBones(man), LegBones(man)
    self._neck = NeckBones(man, self._trunk.ribsWay)
    self._arms = ArmBones(man)
    self._fingers = FingerBones(man, self._arms.hands())
    self._rows = numpy.zeros((len(man.places), WIDTH), numpy.float32)
    self._rows[:, 6:] = man.spots
    #  The places with a one after each, for the way each is moved.
    self._ends = numpy.concatenate((
      man.places, numpy.ones((len(man.places), 1), numpy.float32)), 1)

  def faces(self, ) -> numpy.ndarray:
    """The 'faces' method returns which three corners make up each
    triangle, counter-clockwise seen from outside."""
    return self._man.faces

  def motionOf(self, joints: dict) -> BoneMotion:
    """The 'motionOf' method returns where his bones are for a posture's
    'joints'."""
    places = {name: numpy.array(place, float)
              for name, place in joints.items()}
    tips = numpy.array([[places.get(side + name, places[side + 'Hand'])
                         for name in FINGERS] for side in SIDES])
    motion = BoneMotion(len(self._man.numbers))
    self._trunk.laid(motion, places)
    self._neck.laid(motion, places)
    hands, shut = self._arms.laid(motion, places, tips)
    self._fingers.laid(motion, places, hands, shut, tips)
    self._legs.laid(motion, places)
    return motion

  def dressed(self, joints: dict) -> numpy.ndarray:
    """The 'dressed' method returns the corners for a posture's 'joints';
    the next call writes over them."""
    man, motion = self._man, self.motionOf(joints)
    moves = numpy.concatenate((motion.turns, motion.offs[..., None]), 2)
    blend = (man.weights @ moves.reshape(-1, 12).astype(numpy.float32)
             ).reshape(-1, 3, 4)
    self._rows[:, :3] = numpy.einsum('kij,kj->ki', blend, self._ends)
    self._rows[:, 3:6] = unitsOf(numpy.einsum(
      'kij,kj->ki', blend[:, :, :3], man.normals))
    return self._rows


def openSide(joints: dict) -> str:
  """The 'openSide' function returns which hand of 'joints' has its
  fingers out, 'left' or 'right': the one they reach further from."""
  left, right = (sum(math.dist(joints[side + name], joints[side + 'Hand'])
                     for name in FINGERS) for side in SIDES)
  return 'left' if left >= right else 'right'
