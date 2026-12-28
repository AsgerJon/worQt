"""
FingerBones lays the ten fingers of the man the opponent looks like.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy

from ._bone_frames import crossed, framesOf, longOf, squared, unitsOf
from ._bone_motion import BoneMotion
from ._likeness import Likeness

#  CHOICES. How far the middle joint bends at most, radians, the last one
#  bending so much of it more; how much a thumb bends towards the fingers
#  besides towards the palm; mm the fingertip's middle is short of its
#  end; how surely a corner must be the tip's own to measure it by.
_BENDS, _LAST = 1.95, 1.6
_THUMB, _PAD, _OWN = 0.6 / 50.0, 6.0, 0.6
_STEPS = 48


class FingerBones:
  """
  FingerBones lays thumbs and fingers, three bones each, all at once. A
  posture tells where a fingertip is; the finger bends just so much that
  it is as far from its knuckle as that, towards the palm, the thumb
  towards the fingers too. One that is farther off than the finger is
  long is pointed at.
  """

  __slots__ = ('_bones', '_hands', '_middles', '_chains', '_knuckles',
               '_frames', '_long', '_bends', '_reach')

  def __init__(self, man: Likeness, palms: numpy.ndarray) -> None:
    """The '__init__' method measures the 'man' as made, 'palms' the way
    out of either palm of his."""
    self._bones = numpy.array([[man.of(*('%s Finger%d%s' % (side, k, part)
                                         for part in ('', '1', '2')))
                                for k in range(5)] for side in 'LR'])
    self._hands = numpy.repeat(man.of('L Hand', 'R Hand')[:, None], 5, 1)
    at = man.at[self._bones]
    ends = numpy.array([[self._tipOf(man, bones) for bones in row]
                        for row in self._bones])
    chain = numpy.concatenate((at, ends[:, :, None]), 2)
    self._chains, self._knuckles = at, at[:, :, 0]
    ways = chain[:, :, 1:] - chain[:, :, :-1]
    inward = self._inward(numpy.repeat(palms[:, None], 5, 1),
                          self._knuckles)
    self._frames = framesOf(ways, crossed(ways, inward[:, :, None]))
    self._long = longOf(ways)[..., 0]
    #  How far off the tip is, for how much the middle joint bends.
    self._bends = numpy.linspace(0.0, _BENDS, _STEPS)
    self._reach = numpy.hypot(*self._endOf(self._long[..., None],
                                           self._bends))

  def laid(self, motion: BoneMotion, palms: numpy.ndarray,
           tips: numpy.ndarray) -> None:
    """The 'laid' method lays them in 'motion', the hands laid already,
    'palms' the way out of each palm now, 'tips' where the fingertips
    are to be."""
    base = motion.went(self._hands, self._knuckles)
    goal = tips - base
    far, way = longOf(goal)[..., 0], unitsOf(goal)
    bend = numpy.array([[numpy.interp(-far[i, k], -self._reach[i, k],
                                      self._bends)
                         for k in range(5)] for i in range(2)])
    ahead, off = self._endOf(self._long, bend)
    lead = numpy.arctan2(off, ahead)
    inward = unitsOf(squared(self._inward(palms[:, None], base), way))
    angles = numpy.stack((-lead, bend - lead, _LAST * bend - lead), -1)
    ways = (numpy.cos(angles)[..., None] * way[:, :, None]
            + numpy.sin(angles)[..., None] * inward[:, :, None])
    steps = self._long[..., None] * ways
    here = base[:, :, None] + numpy.cumsum(steps, 2) - steps
    hinge = numpy.broadcast_to(crossed(way, inward)[:, :, None], ways.shape)
    motion.laid(self._bones, self._chains, self._frames, here, ways, hinge,
                numpy.ones((2, 5, 3, 1)))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @staticmethod
  def _tipOf(man: Likeness, bones: numpy.ndarray) -> numpy.ndarray:
    """Returns the middle of a fingertip: along its last bone from the
    joint before, as far as the skin that follows it goes, less the
    pad."""
    before, last = man.at[bones[1]], man.at[bones[2]]
    way = unitsOf(last - before)
    skin = man.places[man.weights[:, bones[2]] > _OWN]
    if not len(skin):
      raise ValueError('a finger of his has no tip')
    return last + (float(((skin - last) @ way).max()) - _PAD) * way

  @staticmethod
  def _endOf(long: numpy.ndarray, bend: numpy.ndarray) -> tuple:
    """Returns where the tip is, along the first bone and off it, its
    bones 'long', the middle joint bent by 'bend'."""
    if long.ndim > bend.ndim + 1:
      first, second, third = (long[..., k, :] for k in range(3))
    else:
      first, second, third = (long[..., k] for k in range(3))
    return (first + second * numpy.cos(bend) + third * numpy.cos(
      _LAST * bend), second * numpy.sin(bend) + third * numpy.sin(
      _LAST * bend))

  @staticmethod
  def _inward(palms: numpy.ndarray,
              knuckles: numpy.ndarray) -> numpy.ndarray:
    """Returns the way each finger bends: with the palm, the thumb
    towards the middle finger's knuckle too."""
    out = numpy.broadcast_to(palms, knuckles.shape).copy()
    out[:, 0] += _THUMB * (knuckles[:, 2] - knuckles[:, 0])
    return out
