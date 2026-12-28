"""
ArmBones lays both arms of the man the opponent looks like, from the
collar bones to the hands.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from ._arm_posture import FORE, UPPER
from ._bone_frames import (alongOf, crossed, framesOf, longOf, softly,
                           squared, unitsOf)
from ._bone_motion import BoneMotion
from ._leg_bones import BENT
from ._likeness import Likeness
from ._vectors import bentLimb

FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Little')
#  CHOICES, by eye. A hand whose fingertips are on the average nearer its
#  middle than the first, in mm, is shut, farther than the first and the
#  second together open; the middle line of a stick in a shut hand is so
#  far into the palm from the knuckles, and so far back towards the wrist;
#  how much the forearm rolls with the hand.
_SHUT, _OPENING = 44.0, 22.0
_PALM, _BACK, _ROLLED = 32.0, 12.0, 0.8
#  How far a wrist gives, degrees: the hand up and down on the forearm, to
#  the thumb's side and to the little finger's. ROUND FIGURES of the usual
#  ranges, a little inside them. Up to 'EASY' of each it goes as told.
UP, DOWN, THUMBWARDS, OUTWARDS = 62.0, 66.0, 20.0, 32.0
EASY = 0.7
#  How far a forearm rolls the hand either way from where it was as he was
#  made, half way between palm up and palm down, degrees. Fingertips tell
#  it surely only where they lie across the hand by 'TOLD' mm and more; by
#  the first or less the elbow tells it.
ROLLS, TOLD = 100.0, (8.0, 30.0)
_AHEAD = (0.0, 0.0, 1.0)


class ArmBones:
  """
  ArmBones lays collar bone, upper arm, forearm and hand, left and right
  at once. The elbow's hinge is square to both halves of the arm. A
  posture's 'Hand' is the middle of the knuckles of an open hand, and of
  one that is shut the stick's middle line in it; which way the knuckles
  lie, from the forefinger's to the little one's, its fingertips tell. A
  hand asked to bend farther on the wrist than one does is turned back
  about that middle, the stick then going slanting through the fist, and
  wrist and elbow come along.
  """

  __slots__ = ('_collars', '_uppers', '_fores', '_hands', '_ribs', '_at',
               '_collarFrames', '_upperFrames', '_foreFrames', '_longs',
               '_handFrames', '_hinges', '_knuckles', '_points',
               '_across', '_palms', '_twists')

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
    self._handFrames = framesOf(self._points, self._across)
    self._twists = squared(self._hinges, self._points)

  def hands(self, ) -> numpy.ndarray:
    """The 'hands' method returns, for either hand of the man as made, the
    ways it points, towards its thumb and out of its palm."""
    return numpy.stack((self._points, unitsOf(squared(
      self._across, self._points)), self._palms), 1)

  def laid(self, motion: BoneMotion, joints: dict,
           tips: numpy.ndarray) -> tuple:
    """The 'laid' method lays them in 'motion' for the posture's
    'joints', 'tips' the five fingertips of either hand, and returns of
    either hand the three ways it lies, along it, towards the thumb and
    out of the palm, and how far it is shut, nought to one."""
    shoulders, elbows, wrists, hands = (
      numpy.array((joints['left' + name], joints['right' + name]))
      for name in ('Shoulder', 'Elbow', 'Wrist', 'Hand'))
    root, shoulder, elbow, wrist = self._at
    ribs = motion.turns[self._ribs]
    collars = motion.spanned(
      self._collars, root, self._collarFrames, self._longs[0],
      motion.went(self._ribs, root), shoulders, ribs @ _AHEAD)
    plain = unitsOf((collars @ self._hinges[..., None])[..., 0])
    reach = longOf(tips[:, 1:] - hands[:, None]).mean(1)
    shut = softly((_SHUT + _OPENING - reach) / _OPENING)
    ways = self._waysOf(
      unitsOf(hands - wrists), tips, joints['tip'] - joints['butt'],
      _hingeOf(shoulders, elbows, wrists, plain), shut)
    held = self._knuckles + shut * (_PALM * self._palms
                                    - _BACK * self._points)
    ways, wrists, elbows = self._eased(ways, held - self._at[3], hands,
                                       shoulders, elbows, wrists)
    hinge = _hingeOf(shoulders, elbows, wrists, plain)
    motion.spanned(self._uppers, shoulder, self._upperFrames, self._longs[1],
                   shoulders, elbows, hinge)
    turns = motion.laid(self._hands, held, self._handFrames, hands,
                        ways[:, 0], ways[:, 1], numpy.ones((2, 1)))
    twist = unitsOf((turns @ self._twists[..., None])[..., 0])
    motion.spanned(self._fores, elbow, self._foreFrames, self._longs[2],
                   elbows, motion.went(self._hands, wrist),
                   unitsOf(hinge) + _ROLLED * twist)
    return ways, shut[:, 0]

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _waysOf(self, point: numpy.ndarray, tips: numpy.ndarray,
              stick: numpy.ndarray, hinge: numpy.ndarray,
              shut: numpy.ndarray) -> numpy.ndarray:
    """Returns how the hands lie, for either the way it points, towards its
    thumb, and out of its palm: as the fingertips tell, or, where they
    tell little, as the elbow's 'hinge' has it, and no farther round from
    that than a forearm rolls, but for a hand that is 'shut' about the
    stick."""
    told = squared(tips[:, 1] + 0.35 * tips[:, 2] - 1.35 * tips[:, 4],
                   point)
    along = squared(stick[None], point)
    told = numpy.where(longOf(told) < 8.0, shut * along, told)
    sure = softly((longOf(told) - TOLD[0]) / (TOLD[1] - TOLD[0]))
    sides = numpy.array(((1.0,), (-1.0,)))
    #  The hinge lies in the hand as it did in the man as made.
    hinge = unitsOf(squared(hinge, point))
    _, cosine, sine = (alongOf(unitsOf(self._twists), way) for way in (
      self._points, unitsOf(squared(self._across, self._points)),
      self._palms))
    easy = cosine * hinge - sine * sides * crossed(point, hinge)
    across = unitsOf(sure * unitsOf(told) + (1.0 - sure) * easy)
    aside = crossed(point, easy)
    for i in range(2):
      angle = math.atan2(float(across[i] @ aside[i]),
                         float(across[i] @ easy[i]))
      gives = _limited(angle, ROLLS, ROLLS)
      gives += float(shut[i, 0]) * (angle - gives)
      across[i] = math.cos(gives) * easy[i] + math.sin(gives) * aside[i]
    return numpy.stack((point, across, crossed(point, across) * sides), 1)

  def _eased(self, ways: numpy.ndarray, arms: numpy.ndarray,
             hands: numpy.ndarray, shoulders: numpy.ndarray,
             elbows: numpy.ndarray, wrists: numpy.ndarray) -> tuple:
    """Returns the hands' 'ways' with no wrist bent farther than one goes,
    and the wrists and elbows that go with them: each hand turned about
    its middle, which stays, 'arms' the way there from the wrist in the
    man as made."""
    arms = (self.hands() @ arms[..., None])[..., 0]
    ways, wrists, elbows = ways.copy(), wrists.copy(), elbows.copy()
    for i in range(2):
      for _ in range(3):
        wrists[i] = hands[i] - arms[i] @ ways[i]
        pole = elbows[i] - 0.5 * (shoulders[i] + wrists[i])
        elbow, held = bentLimb(
          tuple(shoulders[i].tolist()), tuple(wrists[i].tolist()), UPPER,
          FORE, tuple(pole.tolist()))
        elbows[i] = elbow
        fore = unitsOf(numpy.subtract(held, elbow))
        ahead, aside, down = (float(fore @ way) for way in ways[i])
        lifted = math.atan2(-down, ahead)
        leant = math.asin(min(max(-aside, -1.0), 1.0))
        gives = (_limited(lifted, UP, DOWN),
                 _limited(leant, THUMBWARDS, OUTWARDS))
        if abs(gives[0] - lifted) + abs(gives[1] - leant) < 0.004:
          break
        flat = math.cos(gives[1])
        there = (flat * math.cos(gives[0]) * ways[i, 0]
                 - math.sin(gives[1]) * ways[i, 1]
                 - flat * math.sin(gives[0]) * ways[i, 2])
        ways[i] = ways[i] @ _turnedOnto(there, fore).T
    return ways, wrists, elbows


def _hingeOf(shoulders: numpy.ndarray, elbows: numpy.ndarray,
             wrists: numpy.ndarray, plain: numpy.ndarray) -> numpy.ndarray:
  """Returns the elbows' hinges, square to both halves of the arm; 'plain'
  where that is as good as straight."""
  hinge = crossed(unitsOf(elbows - shoulders), unitsOf(wrists - elbows))
  bent = softly(longOf(hinge) / BENT)
  return bent * unitsOf(hinge) + (1.0 - bent) * plain


def _limited(angle: float, most: float, least: float) -> float:
  """Returns 'angle', radians, as far as a joint goes that gives 'most'
  degrees one way and 'least' the other: all of it at first, then ever
  less."""
  limit = math.radians(most if angle > 0.0 else least)
  size, easy = abs(angle), EASY * limit
  if size > easy:
    room = limit - easy
    size = easy + room * (1.0 - math.exp((easy - size) / room))
  return math.copysign(size, angle)


def _turnedOnto(one: numpy.ndarray, other: numpy.ndarray) -> numpy.ndarray:
  """Returns the matrix that turns 'one' onto 'other', both of length one,
  by the shortest way."""
  axis, cosine = crossed(one, other), float(one @ other)
  x, y, z = axis
  cross = numpy.array(((0.0, -z, y), (z, 0.0, -x), (-y, x, 0.0)))
  return numpy.eye(3) + cross + cross @ cross / max(1.0 + cosine, 1e-6)
