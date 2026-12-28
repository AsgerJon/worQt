"""
ArmBones lays both arms of the man the opponent looks like, from the
collar bones to the hands.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy

from ._bone_frames import (crossed, framesOf, longOf, softly, squared,
                           unitsOf)
from ._bone_motion import BoneMotion
from ._leg_bones import BENT
from ._likeness import Likeness

FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Little')
#  CHOICES, by eye. A hand whose fingertips are on the average nearer its
#  middle than the first, in mm, is shut, farther than the first and the
#  second together open; the middle line of a stick in a shut hand is so
#  far into the palm from the knuckles, and so far back towards the wrist;
#  how much the forearm rolls with the hand.
_SHUT, _OPENING = 44.0, 22.0
_PALM, _BACK, _ROLLED = 26.0, 14.0, 0.8
_AHEAD = (0.0, 0.0, 1.0)


class ArmBones:
  """
  ArmBones lays collar bone, upper arm, forearm and hand, left and right
  at once. The elbow's hinge is square to both halves of the arm. A
  posture's 'Hand' is the middle of the knuckles of an open hand, and of
  one that is shut the stick's middle line in it; which way the knuckles
  lie, from the forefinger's to the little one's, its fingertips tell.
  """

  __slots__ = ('_collars', '_uppers', '_fores', '_hands', '_ribs', '_at',
               '_collarFrames', '_upperFrames', '_foreFrames', '_longs',
               '_hinges', '_knuckles', '_points', '_across', '_palms',
               '_twists')

  def __init__(self, man: Likeness) -> None:
    """The '__init__' method measures the 'man' as made."""
    self._collars, self._uppers, self._fores, self._hands = (
      man.of('L ' + name, 'R ' + name)
      for name in ('Clavicle', 'UpperArm', 'Forearm', 'Hand'))
    self._ribs = man.of('Spine2', 'Spine2')
    self._at = tuple(man.at[each] for each in (
      self._collars, self._uppers, self._fores, self._hands))
    root, shoulder, elbow, wrist = self._at
    self._hinges = unitsOf(crossed(elbow - shoulder, wrist - elbow))
    self._longs = (longOf(shoulder - root), longOf(elbow - shoulder),
                   longOf(wrist - elbow))
    self._collarFrames = framesOf(shoulder - root, numpy.array((_AHEAD,
                                                                _AHEAD)))
    self._upperFrames = framesOf(elbow - shoulder, self._hinges)
    self._foreFrames = framesOf(wrist - elbow, self._hinges)
    first, last = (man.at[man.of('L Finger%d' % k, 'R Finger%d' % k)]
                   for k in (1, 4))
    self._knuckles = 0.25 * sum(
      man.at[man.of('L Finger%d' % k, 'R Finger%d' % k)]
      for k in range(1, 5))
    self._points = unitsOf(self._knuckles - wrist)
    self._across = first - last
    self._palms = unitsOf(crossed(self._points, self._across)) * (
      (1.0,), (-1.0,))
    self._twists = squared(self._hinges, self._points)

  def palms(self, ) -> numpy.ndarray:
    """The 'palms' method returns the way out of either palm of the man
    as made."""
    return self._palms

  def laid(self, motion: BoneMotion, joints: dict,
           tips: numpy.ndarray) -> numpy.ndarray:
    """The 'laid' method lays them in 'motion' for the posture's
    'joints', 'tips' the five fingertips of either hand, and returns the
    way out of each palm."""
    shoulders, elbows, wrists, hands = (
      numpy.array((joints['left' + name], joints['right' + name]))
      for name in ('Shoulder', 'Elbow', 'Wrist', 'Hand'))
    root, shoulder, elbow, wrist = self._at
    ribs = motion.turns[self._ribs]
    collars = motion.spanned(
      self._collars, root, self._collarFrames, self._longs[0],
      motion.went(self._ribs, root), shoulders, ribs @ _AHEAD)
    hinge = crossed(unitsOf(elbows - shoulders), unitsOf(wrists - elbows))
    bent = softly(longOf(hinge) / BENT)
    plain = unitsOf((collars @ self._hinges[..., None])[..., 0])
    hinge = bent * unitsOf(hinge) + (1.0 - bent) * plain
    motion.spanned(self._uppers, shoulder, self._upperFrames, self._longs[1],
                   shoulders, elbows, hinge)
    turns = self._handsLaid(motion, wrists, hands, tips,
                            joints['tip'] - joints['butt'])
    twist = unitsOf((turns @ self._twists[..., None])[..., 0])
    motion.spanned(self._fores, elbow, self._foreFrames, self._longs[2],
                   elbows, motion.went(self._hands, wrist),
                   unitsOf(hinge) + _ROLLED * twist)
    return (turns @ self._palms[..., None])[..., 0]

  def _handsLaid(self, motion: BoneMotion, wrists: numpy.ndarray,
                 hands: numpy.ndarray, tips: numpy.ndarray,
                 stick: numpy.ndarray) -> numpy.ndarray:
    """Lays the hands, and returns how they are turned."""
    point = unitsOf(hands - wrists)
    across = squared(tips[:, 1] + 0.35 * tips[:, 2] - 1.35 * tips[:, 4],
                     point)
    #  Fingertips that tell nothing: a fist lies along the stick.
    across = numpy.where(longOf(across) < 8.0, stick, across)
    reach = longOf(tips[:, 1:] - hands[:, None]).mean(1)
    shut = softly((_SHUT + _OPENING - reach) / _OPENING)
    held = self._knuckles + shut * (_PALM * self._palms
                                    - _BACK * self._points)
    frames = framesOf(held - self._at[3], self._across)
    return motion.laid(self._hands, held, frames, hands, point, across,
                       numpy.ones((2, 1)))
