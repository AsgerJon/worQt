"""
TestNeckBones covers 'NeckBones', the neck of the man the opponent looks
like, through whole turns, as an anatomist would ask of it: the seven
vertebrae ever as far apart as they were made, none turned far on the one
below, the skull carried over the shoulders and not hung before them, the
eyes on what he looks at; and the skin on it: a jaw that is bone, a throat
that is not drawn out, and no skin through the shirt.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from worQt.gaming.billiards._person import Manikin, TableTurn
from worQt.gaming.billiards._person._likeness import (HEAD, RIBS,
                                                      VERTEBRAE, Likeness)

from . import BilliardsTest
from ._turn_check._stroke_lies import strokeLie

SEED, TURNS, STEP = 83, 14, 0.25


class TestNeckBones(BilliardsTest):
  """Tests for 'NeckBones'."""

  def postures(self) -> list:
    """What he does and his joints, all through some turns up to the
    stroke, right-handed and left-handed."""
    out = []
    for number in range(TURNS):
      lie = strokeLie(SEED, number)
      turn = TableTurn(lie.undecided())
      early = [turn.jointsAt(STEP * k) for k in range(12)]
      out += [('thinking', joints) for joints in early]
      strike = turn.decided(3.0, lie.decision)
      for now in numpy.arange(3.0, strike, STEP):
        out.append((turn.phaseAt(float(now)), turn.jointsAt(float(now))))
    return out

  def test_bones(self) -> None:
    """No neck gets longer or shorter, and none is broken: the vertebrae
    are as far apart as they were made, to a hair more or less, and each
    turned less than 14 degrees on the one below."""
    manikin, man = Manikin(), Likeness()
    chain = man.of(*VERTEBRAE, HEAD)
    made = numpy.linalg.norm(numpy.diff(man.at[chain], 1, 0), None, 1)
    self.assertAlmostEqual(float(made.sum()), 129.0, delta=2.0)
    for word, joints in self.postures():
      motion = manikin.motionOf(joints)
      here = motion.went(chain, man.at[chain])
      long = numpy.linalg.norm(numpy.diff(here, 1, 0), None, 1)
      self.assertLess(float(numpy.abs(long - made).max()), 0.3, word)
      turns = motion.turns[chain]
      for below, above in zip(turns, turns[1:]):
        cosine = 0.5 * (float(numpy.trace(below.T @ above)) - 1.0)
        self.assertLess(math.degrees(math.acos(min(cosine, 1.0))), 14.0,
                        word)

  def test_head_carried(self) -> None:
    """His head is over his shoulders, down on the stick too, and near
    where the posture has it; and his eyes are over the stick then."""
    manikin, man = Manikin(), Likeness()
    eyes = man.at[man.of('LEye', 'REye')].mean(0)
    skull, beside, apart = man.of(HEAD), [], []
    for word, joints in self.postures():
      motion = manikin.motionOf(joints)
      seen = motion.went(skull, eyes)[0]
      top = motion.went(skull, man.at[skull])[0]
      foot = motion.went(man.of(RIBS), man.at[man.of(VERTEBRAE[0])])[0]
      self.assertGreater(top[1] - foot[1], 15.0, word)
      apart.append(math.dist(seen, joints['eyes']))
      if word in ('feathering', 'drawing', 'striking'):
        tip, butt = (numpy.array(joints[name]) for name in ('tip', 'butt'))
        side = numpy.cross(butt - tip, (0.0, 1.0, 0.0))
        beside.append(abs((seen - tip) @ side) / numpy.linalg.norm(side))
    self.assertLess(float(numpy.median(apart)), 60.0)
    self.assertLess(float(numpy.median(beside)), 35.0)

  def test_eyes(self) -> None:
    """His eyes look where the posture has him look, whatever is left of
    the way by a neck that goes no farther; the lids have room for it."""
    manikin, man = Manikin(), Likeness()
    for word, joints in self.postures():
      motion = manikin.motionOf(joints)
      look = numpy.subtract(joints['eyes'], joints['head'])
      look /= numpy.linalg.norm(look)
      ball, skull = (motion.turns[man.of(name)[0]] for name in
                     ('LEye', HEAD))
      self.assertGreater(float(look @ ball[:, 2]),
                         math.cos(math.radians(6.0)), word)
      self.assertGreater(float(skull[:, 2] @ ball[:, 2]),
                         math.cos(math.radians(28.5)), word)

  def test_skin(self) -> None:
    """The jaw is bone: no part of the chin moves against the skull. Of
    the skin on the neck no more than a side of a triangle in a hundred
    is drawn out farther than in the strokes that ask the most of him,
    looked at from all sides and found good, 2.6 times, by the open
    collar; and folds are no flatter than with his chin on the collar.
    """
    manikin, man = Manikin(), Likeness()
    weights, head = man.weights, man.numbers[HEAD]
    y, z = man.places[:, 1], man.places[:, 2]
    chin = ((z > 85.0) & (y > 1567.0) & (y < 1650.0)
            & (man.spots[:, 0] > 0.5))
    self.assertGreater(int(chin.sum()), 60)
    self.assertGreater(float(weights[chin, head].min()), 0.99)
    neck = weights[:, man.of(*VERTEBRAE)].sum(1) > 0.5
    sides = numpy.concatenate((man.faces[:, :2], man.faces[:, 1:],
                               man.faces[:, ::2]))
    sides = sides[neck[sides].all(1)]
    made = numpy.linalg.norm(man.places[sides[:, 0]]
                             - man.places[sides[:, 1]], None, 1)
    sides, made = sides[made > 5.0], made[made > 5.0]
    self.assertGreater(len(sides), 300)
    for word, joints in self.postures():
      places = manikin.dressed(joints)[:, :3]
      long = numpy.linalg.norm(places[sides[:, 0]] - places[sides[:, 1]],
                               None, 1) / made
      self.assertLess(float(numpy.percentile(long, 99.0)), 2.8, word)
      self.assertGreater(float(numpy.percentile(long, 1.0)), 0.28, word)

  def test_under_the_shirt(self) -> None:
    """No skin comes out through collar or waistcoat: from hardly any
    corner of the neck does the way in to the vertebra behind it go
    through cloth."""
    manikin, man = Manikin(), Likeness()
    chain = man.of(RIBS, *VERTEBRAE)
    skin = ((man.spots[:, 0] > 0.5) & (man.places[:, 1] < 1610.0)
            & (man.weights[:, man.numbers[HEAD]] < 0.5))
    corners, share = numpy.where(skin)[0], man.weights[:, chain][skin]
    share /= share.sum(1)[:, None]
    spots = man.at[chain]
    spots[0] = spots[1] - (0.0, 12.0, 0.0)
    middle = man.places[man.faces].mean(1)
    cloth = man.faces[(man.spots[man.faces][:, :, 0] < 0.5).all(1)
                      & (middle[:, 1] > 1440.0)
                      & (numpy.hypot(middle[:, 0], middle[:, 2]) < 120.0)]
    for word, joints in self.postures()[::2]:
      places = manikin.dressed(joints)[:, :3].astype(float)
      axis = share @ manikin.motionOf(joints).went(chain, spots)
      out = _crossed(axis, places[corners], places[cloth])
      self.assertLess(int(out.sum()), 4, word)


def _crossed(start: numpy.ndarray, end: numpy.ndarray,
             cloth: numpy.ndarray) -> numpy.ndarray:
  """Returns whether the way from each place of 'start' to its own of
  'end', all but the last 2 mm of it, goes through one of the triangles
  'cloth'."""
  way = end - start
  long = numpy.linalg.norm(way, None, 1)
  one, two = cloth[:, 1] - cloth[:, 0], cloth[:, 2] - cloth[:, 0]
  side = numpy.cross(way[:, None], two[None])
  size = (one[None] * side).sum(2)
  size = numpy.where(numpy.abs(size) < 1e-9, 1e-9, size)
  off = start[:, None] - cloth[None, :, 0]
  first = (off * side).sum(2) / size
  turned = numpy.cross(off, one[None])
  second = (way[:, None] * turned).sum(2) / size
  far = (two[None] * turned).sum(2) / size
  most = 1.0 - 2.0 / numpy.maximum(long, 4.0)
  return ((first >= 0.0) & (second >= 0.0) & (first + second <= 1.0)
          & (far > 0.0) & (far < most[:, None])).any(1)
