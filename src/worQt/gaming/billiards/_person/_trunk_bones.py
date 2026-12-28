"""
TrunkBones lays the pelvis, the spine, the neck and the skull of the man
the opponent looks like.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy

from ._bone_frames import crossed, framesOf, longOf, unitsOf
from ._bone_motion import BoneMotion
from ._likeness import Likeness

#  CHOICES, by eye. Where on the man as made our 'neck' is, from the
#  middle of his shoulders, and the skull's middle from between his eyes;
#  how much the pelvis tips after the thighs; how much of the way up his
#  head is upright whatever the neck does, as 'nape' is the rest of it.
_NECK, _SKULL = (0.0, 12.0, -4.0), (0.0, 0.0, -90.0)
_CHEST = 280.0 / 490.0  # of the way up the back, 'BodyPlan's own
_AFTER, _NAPE, _UPRIGHT = 0.35, 0.45, 0.62
_LEFT, _AHEAD, _UP = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)


class TrunkBones:
  """
  TrunkBones lays all that is not a limb. The posture tells the trunk by
  three joints, 'pelvis', 'chest' and 'neck': the lower spine goes along
  the first two, the ribs along the last two, what is between half of
  each. The skull is where the posture has it, at its own size, held
  upright more than it follows the neck, which is laid between.
  """

  __slots__ = ('_free', '_bow', '_nape', '_freeAt', '_freeFrames', '_long',
               '_bowAt', '_bowFrame', '_napeAt', '_napeFrame', '_napeLong',
               '_skullAt')

  def __init__(self, man: Likeness) -> None:
    """The '__init__' method measures the 'man' as made."""
    at, left = man.at, numpy.array(_LEFT)
    self._free = man.of('Pelvis', 'Spine', 'Spine2', 'Head')
    self._bow, self._nape = man.of('Spine1'), man.of('Neck')
    hips = at[man.of('L Thigh', 'R Thigh')].mean(0)
    neck = at[man.of('L UpperArm', 'R UpperArm')].mean(0) + _NECK
    chest = hips + _CHEST * (neck - hips)
    low, high = chest - hips, neck - chest
    self._freeAt = numpy.array((hips, hips, neck, man.eyes + _SKULL))
    self._freeFrames = framesOf(
      numpy.array((low, low, high, _AHEAD)),
      numpy.array((left, left, left, _UP)))
    self._long = longOf(numpy.array((low, high)))
    self._bowAt = at[self._bow]
    self._bowFrame = framesOf((low + high)[None], left[None])
    skull = at[man.of('Head')]
    way = skull - at[self._nape]
    self._napeAt, self._skullAt = at[self._nape], skull
    self._napeFrame = framesOf(way, left[None])
    self._napeLong = longOf(way)

  def laid(self, motion: BoneMotion, joints: dict) -> None:
    """The 'laid' method lays them in 'motion' for the posture's
    'joints'."""
    pelvis, neck, head = joints['pelvis'], joints['neck'], joints['head']
    ways = numpy.array((joints['chest'] - pelvis, neck - joints['chest']))
    stretch = longOf(ways) / self._long
    low, high = units = unitsOf(ways)
    hipway, girdle = unitsOf(numpy.array((
      joints['leftHip'] - joints['rightHip'],
      joints['leftShoulder'] - joints['rightShoulder'])))
    legs, face, nape = unitsOf(numpy.array((
      2.0 * pelvis - joints['leftKnee'] - joints['rightKnee'],
      joints['eyes'] - head, head - neck)))
    up = _NAPE * nape
    up[1] += _UPRIGHT
    motion.laid(
      self._free, self._freeAt, self._freeFrames,
      numpy.array((pelvis, pelvis, neck, head)),
      numpy.array((low + _AFTER * legs, low, high, face)),
      numpy.array((hipway, hipway, girdle, up)),
      numpy.array(((1.0,), stretch[0], stretch[1], (1.0,))))
    motion.laid(self._bow, self._bowAt, self._bowFrame,
                motion.went(self._free[1:2], self._bowAt),
                units.sum(0)[None], (hipway + girdle)[None],
                0.5 * stretch.sum(0)[None])
    side = girdle + unitsOf(crossed(up, face))
    motion.spanned(self._nape, self._napeAt, self._napeFrame,
                   self._napeLong,
                   motion.went(self._free[2:3], self._napeAt),
                   motion.went(self._free[3:], self._skullAt), side[None])
