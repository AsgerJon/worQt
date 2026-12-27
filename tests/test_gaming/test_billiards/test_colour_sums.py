"""
TestColourSums covers '_colour_sums', the reckoning with colours: their
parts and a mix of two; how bright one is and how plainly one shows on
another; a colour made pale enough to be read on a dark ground, and no
paler; and one made darker or paler till it is told from another, no
further than it takes.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import random

from worQt.gaming.billiards._colour_sums import (
  apartOf, brightnessOf, contrastOf, farOf, mixedOf, partsOf, readableOf)

from . import BilliardsTest


class TestColourSums(BilliardsTest):
  """
  TestColourSums covers the functions of '_colour_sums'.
  """

  def test_parts_and_mix(self) -> None:
    """A colour's parts, and a mix from the one colour to the other."""
    self.assertEqual(partsOf('#1b4fc4'), (0x1b, 0x4f, 0xc4))
    self.assertEqual(mixedOf('#102030', '#ffffff', 0.0), '#102030')
    self.assertEqual(mixedOf('#102030', '#ffffff', 1.0), '#ffffff')
    self.assertEqual(mixedOf('#000000', '#646464', 0.5), '#323232')

  def test_shown(self) -> None:
    """Black and white are as far apart as there is, a colour and itself
    not at all, whichever is told first."""
    self.assertEqual((brightnessOf('#000000'), brightnessOf('#ffffff')),
                     (0.0, 1.0))
    self.assertAlmostEqual(contrastOf('#000000', '#ffffff'), 21.0, 9)
    self.assertAlmostEqual(contrastOf('#ffffff', '#000000'), 21.0, 9)
    self.assertEqual(contrastOf('#c4141b', '#c4141b'), 1.0)
    self.assertAlmostEqual(farOf('#000000', '#ffffff'), 255.0, 9)
    self.assertEqual(farOf('#123456', '#123456'), 0.0)

  def test_readable(self) -> None:
    """A colour read on the ground already stays as it is; one that is
    not is made just paler enough; on white nothing is."""
    ground = '#15181c'
    self.assertEqual(readableOf('#f5b21b', ground, 4.5), '#f5b21b')
    for colour in ('#17181a', '#000000', '#1b4fc4', '#7b1e33'):
      paler = readableOf(colour, ground, 4.5)
      self.assertNotEqual(paler, colour)
      self.assertGreaterEqual(contrastOf(paler, ground), 4.5)
      self.assertLess(contrastOf(paler, ground), 4.8)
    with self.assertRaises(ValueError):
      readableOf('#808080', '#ffffff', 4.5)

  def test_apart(self) -> None:
    """A colour far enough from the other stays as it is; one that is
    not goes just as far as it takes, darker beside white, paler beside
    black, the way it differs already where there is room; and there is
    a colour far enough from any."""
    self.assertEqual(apartOf('#c4141b', '#ffffff', 40.0), '#c4141b')
    for same, darker in (('#ffffff', True), ('#f2ecd9', True),
                         ('#000000', False), ('#17181a', False)):
      told = apartOf(same, same, 40.0)
      self.assertEqual(brightnessOf(told) < brightnessOf(same), darker)
      self.assertGreaterEqual(farOf(told, same), 40.0)
      self.assertLess(farOf(told, same), 44.0)
    paler = apartOf('#909090', '#808080', 40.0)
    self.assertGreater(brightnessOf(paler), brightnessOf('#808080'))
    rng = random.Random(7)
    for _ in range(300):
      other = '#%06x' % rng.randrange(1 << 24)
      near = mixedOf(other, '#%06x' % rng.randrange(1 << 24), 0.1)
      self.assertGreaterEqual(farOf(apartOf(near, other, 40.0), other),
                              40.0)
