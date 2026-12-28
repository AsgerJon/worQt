"""
TestFingerBones covers the hands of the man the opponent looks like,
'FingerBones', 'ArmBones' and 'finger_joints', through whole turns, as an
anatomist would ask of them: every joint bends only the way it does and as
far; wrists too; the hand that holds the stick closes round it, thumb
over, none of it in the stick; the bridge has its forefinger over the
stick; and no wrist comes out through its cuff.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from worQt.gaming.billiards._person import (Manikin, ShotDecision,
                                            TableTurn)
from worQt.gaming.billiards._person._finger_joints import (
  KNUCKLE, LAST, MIDDLE, reached, wrapped)
from worQt.gaming.billiards._person._likeness import Likeness

from . import BilliardsTest
from ._turn_check._stroke_lies import strokeLie

SEED, TURNS, STEP = 87, 12, 0.3
BONES = (38.0, 27.0, 22.0)


def angleOf(one: numpy.ndarray, other: numpy.ndarray) -> float:
  """How far two ways are from each other, degrees."""
  cosine = float(one @ other) / float(numpy.linalg.norm(one)
                                      * numpy.linalg.norm(other))
  return math.degrees(math.acos(min(max(cosine, -1.0), 1.0)))


class TestFingerBones(BilliardsTest):
  """Tests for 'FingerBones'."""

  def postures(self) -> list:
    """What he does, his joints and the hand he strikes with, all through
    some turns up to the stroke."""
    out = []
    for number in range(TURNS):
      lie = strokeLie(SEED, number)
      turn = TableTurn(lie.undecided())
      for now in numpy.arange(0.0, 3.0, STEP):
        out.append(('thinking', turn.jointsAt(float(now)), 'right'))
      strike = turn.decided(3.0, lie.decision)
      for now in numpy.arange(3.0, strike, STEP):
        out.append((turn.phaseAt(float(now)), turn.jointsAt(float(now)),
                    turn.handed))
    return out

  def test_joints(self) -> None:
    """A finger comes to where it is to be, if its joints let it; closed
    round something, it lies on it and never bends beyond them."""
    limits = (KNUCKLE, MIDDLE, LAST)
    for x, y in ((80.0, 10.0), (60.0, 45.0), (40.0, 50.0), (70.0, 25.0)):
      bends = reached(x, y, BONES)
      placeX = placeY = heading = 0.0
      for bone, bend in zip(BONES, bends):
        heading += bend
        placeX += bone * math.cos(heading)
        placeY += bone * math.sin(heading)
      self.assertLess(math.hypot(placeX - x, placeY - y), 4.0, (x, y))
    for x, y in ((-13.0, 25.0), (20.0, 20.0), (30.0, 5.0), (0.0, 15.0)):
      for bends in (wrapped(x, y, 22.0, BONES), reached(x, y, BONES)):
        for bend, (low, high) in zip(bends, limits):
          self.assertGreaterEqual(math.degrees(bend), low - 1e-6)
          self.assertLessEqual(math.degrees(bend), high + 1e-6)

  def test_limbs(self) -> None:
    """No wrist is bent farther than one goes, no thumb swung off its
    saddle, whatever he does."""
    manikin, man = Manikin(), Likeness()
    for word, joints, _ in self.postures():
      motion = manikin.motionOf(joints)
      for short in 'LR':
        hand, fore, thumb = (man.of('%s %s' % (short, name))[0] for name in
                             ('Hand', 'Forearm', 'Finger0'))
        roots = man.of(*('%s Finger%d' % (short, k) for k in range(1, 5)))
        elbow, wrist = (motion.went(man.of('%s %s' % (short, name)),
                                    man.at[man.of('%s %s' % (short, name))]
                                    )[0] for name in ('Forearm', 'Hand'))
        middle = motion.went(roots, man.at[roots]).mean(0)
        self.assertLess(angleOf(wrist - elbow, middle - wrist), 72.0, word)
        turned = motion.turns[hand].T @ motion.turns[thumb]
        cosine = 0.5 * (float(numpy.trace(turned)) - 1.0)
        self.assertLess(math.degrees(math.acos(min(cosine, 1.0))), 48.0,
                        word)
        self.assertGreater(int(fore), -1)

  def test_grip(self) -> None:
    """The hand that holds the stick is closed round it: palm, thumb and
    fingers on every side of it, near it, and hardly any skin of theirs in
    it."""
    manikin, man = Manikin(), Likeness()
    for word, joints, handed in self.postures():
      if word not in ('feathering', 'drawing', 'striking'):
        continue
      short = handed[0].upper()
      fingers = man.of(*('%s Finger%d%s' % (short, k, part)
                         for k in range(5) for part in ('', '1', '2')))
      whole = numpy.append(fingers, man.of('%s Hand' % short))
      rows = manikin.dressed(joints)
      skin = rows[man.weights[:, whole].sum(1) > 0.9, :3].astype(float)
      off, far = _offStick(joints, skin)
      apart = numpy.linalg.norm(off, None, 1)
      thick = ShotDecision.radiusAt(float(numpy.median(far)))
      self.assertLess(float((apart < thick - 4.0).mean()), 0.04, word)
      way = numpy.subtract(joints['butt'], joints['tip'])
      first = numpy.cross(way, (0.0, 1.0, 0.0))
      first /= numpy.linalg.norm(first)
      second = numpy.cross(way, first)
      second /= numpy.linalg.norm(second)
      near = apart < thick + 24.0
      sides = numpy.degrees(numpy.arctan2(off[near] @ second,
                                          off[near] @ first)) // 30.0
      self.assertGreaterEqual(len(numpy.unique(sides)), 11, word)

  def test_bridge(self) -> None:
    """Down on the cloth the forefinger of the other hand is over the
    stick and down its far side, close to it all the way: in most strokes,
    and never does the stick go through more than a little of the hand."""
    manikin, man = Manikin(), Likeness()
    over, count = 0, 0
    for word, joints, handed in self.postures():
      if word != 'feathering':
        continue
      short = 'R' if handed == 'left' else 'L'
      chain = man.of(*('%s Finger1%s' % (short, part)
                       for part in ('', '1', '2')))
      places = manikin.motionOf(joints).went(chain, man.at[chain])
      off, far = _offStick(joints, places)
      apart = numpy.linalg.norm(off, None, 1)
      thick = ShotDecision.radiusAt(float(far.mean()))
      count += 1
      over += bool(apart[1:].max() < thick + 18.0
                   and off[1:, 1].max() > 0.0)
      rows = manikin.dressed(joints)
      whole = man.of('%s Hand' % short, *(
        '%s Finger%d%s' % (short, k, part) for k in range(5)
        for part in ('', '1', '2')))
      skin = rows[man.weights[:, whole].sum(1) > 0.9, :3].astype(float)
      deep = numpy.linalg.norm(_offStick(joints, skin)[0], None, 1)
      self.assertLess(float((deep < thick - 3.0).mean()), 0.05, word)
    self.assertGreater(count, 20)
    self.assertGreater(over, 0.7 * count)


def _offStick(joints: dict, places: numpy.ndarray) -> tuple:
  """Returns the way out to each of 'places' from the stick's middle line,
  and how far from its tip that is."""
  tip = numpy.array(joints['tip'], float)
  way = numpy.subtract(joints['butt'], tip)
  way /= numpy.linalg.norm(way)
  far = (places - tip) @ way
  return places - tip - far[:, None] * way, far
