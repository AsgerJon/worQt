"""
TrunkBones lays the pelvis, the spine and the ribs of the man the opponent
looks like.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy

from ._bone_frames import framesOf, longOf, unitsOf
from ._bone_motion import BoneMotion
from ._likeness import RIBS, Likeness

#  CHOICES, by eye. Where on the man as made our 'neck' is, from the
#  middle of his shoulders; how much the pelvis tips after the thighs.
_NECK, _AFTER = (0.0, 12.0, -4.0), 0.35
_CHEST = 280.0 / 490.0  # of the way up the back, 'BodyPlan's own
_LEFT = (1.0, 0.0, 0.0)


class TrunkBones:
  """
  TrunkBones lays the trunk. The posture tells it by three joints,
  'pelvis', 'chest' and 'neck': the lower spine goes along the first two,
  the ribs along the last two, what is between half of each. 'ribsWay' is
  the way the ribs go in the man as made, for the neck on them.
  """

  __slots__ = ('ribsWay', '_free', '_bow', '_freeAt', '_freeFrames',
               '_long', '_bowAt', '_bowFrame')

  def __init__(self, man: Likeness) -> None:
    """The '__init__' method measures the 'man' as made."""
    at, left = man.at, numpy.array(_LEFT)
    self._free, self._bow = man.of('Pelvis', 'Spine', RIBS), man.of('Spine1')
    hips = at[man.of('L Thigh', 'R Thigh')].mean(0)
    neck = at[man.of('L UpperArm', 'R UpperArm')].mean(0) + _NECK
    chest = hips + _CHEST * (neck - hips)
    low, high = chest - hips, neck - chest
    self.ribsWay = high
    self._freeAt = numpy.array((hips, hips, neck))
    self._freeFrames = framesOf(numpy.array((low, low, high)),
                                numpy.array((left, left, left)))
    self._long = longOf(numpy.array((low, high)))
    self._bowAt = at[self._bow]
    self._bowFrame = framesOf((low + high)[None], left[None])

  def laid(self, motion: BoneMotion, joints: dict) -> None:
    """The 'laid' method lays them in 'motion' for the posture's
    'joints'."""
    pelvis, neck = joints['pelvis'], joints['neck']
    ways = numpy.array((joints['chest'] - pelvis, neck - joints['chest']))
    stretch = longOf(ways) / self._long
    low, high = units = unitsOf(ways)
    hipway, girdle, legs = unitsOf(numpy.array((
      joints['leftHip'] - joints['rightHip'],
      joints['leftShoulder'] - joints['rightShoulder'],
      2.0 * pelvis - joints['leftKnee'] - joints['rightKnee'])))
    motion.laid(
      self._free, self._freeAt, self._freeFrames,
      numpy.array((pelvis, pelvis, neck)),
      numpy.array((low + _AFTER * legs, low, high)),
      numpy.array((hipway, hipway, girdle)),
      numpy.array(((1.0,), stretch[0], stretch[1])))
    motion.laid(self._bow, self._bowAt, self._bowFrame,
                motion.went(self._free[1:2], self._bowAt),
                units.sum(0)[None], (hipway + girdle)[None],
                0.5 * stretch.sum(0)[None])
