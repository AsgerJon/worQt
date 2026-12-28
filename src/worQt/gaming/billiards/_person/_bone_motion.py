"""
BoneMotion is where every bone of the opponent's body has gone from where
it was as he was made.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy

from ._bone_frames import framesOf, longOf


class BoneMotion:
  """
  BoneMotion is one posture's bones: of each, by its number, 'turns', the
  matrix it is turned and stretched by, and 'offs', the way it is moved
  after that. A bone is 'laid' by one place on it that is known in both
  the man as made and the posture, the way it lies in both, and a side to
  tell how it is rolled; it stretches along itself alone, so that a man
  whose limbs are some mm other than 'BodyPlan's still has his joints
  where the posture has them. 'went' tells where a place of the man as
  made is gone with a bone.
  """

  __slots__ = ('turns', 'offs')

  def __init__(self, count: int) -> None:
    """The '__init__' method takes how many bones there are."""
    self.turns = numpy.zeros((count, 3, 3))
    self.offs = numpy.zeros((count, 3))

  def laid(self, bones: numpy.ndarray, rest: numpy.ndarray,
           restFrames: numpy.ndarray, here: numpy.ndarray,
           along: numpy.ndarray, side: numpy.ndarray,
           stretch: numpy.ndarray) -> numpy.ndarray:
    """The 'laid' method lays 'bones', a row each: what was at 'rest' is
    'here', what lay along the first of 'restFrames' lies along 'along',
    its second axis towards 'side', and all of it 'stretch' as long along
    itself. It returns how they are turned."""
    frames = framesOf(along, side)
    frames[..., 0, :] *= stretch
    turns = numpy.swapaxes(frames, -1, -2) @ restFrames
    self.turns[bones] = turns
    self.offs[bones] = here - (turns @ rest[..., None])[..., 0]
    return turns

  def went(self, bones: numpy.ndarray,
           places: numpy.ndarray) -> numpy.ndarray:
    """The 'went' method returns where each of 'places' on the man as
    made has gone with its bone of 'bones'."""
    return (self.turns[bones] @ places[..., None])[..., 0] + self.offs[bones]

  def spanned(self, bones: numpy.ndarray, rest: numpy.ndarray,
              restFrames: numpy.ndarray, restLong: numpy.ndarray,
              here: numpy.ndarray, there: numpy.ndarray,
              side: numpy.ndarray) -> numpy.ndarray:
    """The 'spanned' method lays 'bones' from 'here' to 'there', each
    stretched from 'restLong' to as long as that is, and returns how they
    are turned."""
    way = there - here
    return self.laid(bones, rest, restFrames, here, way, side,
                     longOf(way) / restLong)
