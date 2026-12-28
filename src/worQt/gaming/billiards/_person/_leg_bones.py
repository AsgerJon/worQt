"""
LegBones lays both legs of the man the opponent looks like, shoes and all.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy

from ._body_plan import ANKLE_UP, SOLE
from ._bone_frames import (crossed, framesOf, longOf, softly, squared,
                           unitsOf)
from ._bone_motion import BoneMotion
from ._likeness import Likeness

#  CHOICES. A knee bent less than this, as a sine, no longer tells by
#  itself which way it bends; how much the shin rolls with the foot.
BENT, _ROLLED = 0.25, 0.4
_UP = (0.0, 1.0, 0.0)


class LegBones:
  """
  LegBones lays thigh, shin, foot and toes, left and right at once. The
  knee's hinge is square to thigh and shin; where the leg is as good as
  straight it is between the hips' way and the foot's. The shoe's sole
  stands where the posture has it, and on his toes these stay flat on the
  floor.
  """

  __slots__ = ('_thighs', '_shins', '_feet', '_toes', '_hips', '_knees',
               '_soles', '_ankles', '_balls', '_thighFrames', '_shinFrames',
               '_footFrames', '_thighLong', '_shinLong')

  def __init__(self, man: Likeness) -> None:
    """The '__init__' method measures the 'man' as made."""
    self._thighs = man.of('L Thigh', 'R Thigh')
    self._shins = man.of('L Calf', 'R Calf')
    self._feet = man.of('L Foot', 'R Foot')
    self._toes = man.of('L Toe0', 'R Toe0')
    self._hips, self._knees = man.at[self._thighs], man.at[self._shins]
    self._ankles, balls = man.at[self._feet], man.at[self._toes]
    thigh, shin = self._knees - self._hips, self._ankles - self._knees
    hinge = crossed(thigh, shin)
    self._thighFrames = framesOf(thigh, hinge)
    self._shinFrames = framesOf(shin, hinge)
    self._thighLong, self._shinLong = longOf(thigh), longOf(shin)
    ahead = (balls - self._ankles) * (1.0, 0.0, 1.0)
    self._footFrames = framesOf(ahead, crossed(numpy.array(_UP), ahead))
    self._soles, self._balls = self._ankles.copy(), balls.copy()
    self._soles[:, 1], self._balls[:, 1] = ANKLE_UP, SOLE

  def laid(self, motion: BoneMotion, joints: dict) -> None:
    """The 'laid' method lays them in 'motion' for the posture's
    'joints'."""
    hips, knees, ankles, heels, toes = (
      numpy.array((joints['left' + name], joints['right' + name]))
      for name in ('Hip', 'Knee', 'Ankle', 'Heel', 'Toe'))
    ahead = unitsOf(toes - heels)
    aside = crossed(unitsOf(squared(ankles - heels, ahead)), ahead)
    hinge = crossed(unitsOf(knees - hips), unitsOf(ankles - knees))
    bent = softly(longOf(hinge) / BENT)
    plain = unitsOf(unitsOf(hips[:1] - hips[1:]) + aside)
    hinge = bent * unitsOf(hinge) + (1.0 - bent) * plain
    motion.spanned(self._thighs, self._hips, self._thighFrames,
                   self._thighLong, hips, knees, hinge)
    whole = numpy.ones((2, 1))
    motion.laid(self._feet, self._soles, self._footFrames, ankles, ahead,
                aside, whole)
    motion.spanned(self._shins, self._knees, self._shinFrames,
                   self._shinLong, knees,
                   motion.went(self._feet, self._ankles),
                   hinge + _ROLLED * aside)
    flat = ahead.copy()
    flat[:, 1] = numpy.maximum(flat[:, 1], 0.0)
    motion.laid(self._toes, self._balls, self._footFrames,
                motion.went(self._feet, self._balls), flat, aside, whole)
