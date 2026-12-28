"""
Likeness is the man the opponent looks like, as he was made: his skin and
clothes, his bones, and how much of each bone every part of him follows.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from pathlib import Path

import numpy

FOLDER = Path(__file__).parent.parent / 'man'
HEAD, RIBS = 'Head', 'Spine2'
EYES = ('LEye', 'REye')
VERTEBRAE = ('C7', 'C6', 'C5', 'C4', 'C3', 'C2', 'C1')
#  Where the lowest vertebra of the neck stands on the ribs, and where the
#  skull rests on the topmost, a little below and behind the ears' holes,
#  mm in the man as made; and how far the neck's bow, hollow behind, is
#  before the straight way between. READ OFF his outline and Gray's plates.
_FOOT, _TOP, _BOW = (0.0, 1524.0, -34.0), (0.0, 1650.0, -10.0), 7.0


class Likeness:
  """
  Likeness is a man standing with his arms out, in mm, 'y' up, facing
  along 'z', his left at 'x' above nought, the floor at nought. A corner of
  his triangles is a place, a way out and a spot on his picture:

  - 'places', 'normals' and 'spots', a row a corner; 'faces', which three
    make up each triangle;
  - 'numbers', every bone's number by its name, and 'at', where each
    begins;
  - 'weights', a row a corner, how much of it goes with each bone.

  The bones of his face, which move nothing here, are the skull's, but for
  his eyes. The one bone his maker gave the neck is not used: it had the
  skin of all the neck go with the skull and bend at the collar. In its
  place are the seven vertebrae a neck has, 'VERTEBRAE' from the ribs up,
  and the skin goes with them by 'neck', how far up between ribs and skull
  each corner is, worked out as he was taken over.

  He is 'Business_Male_04' of the Microsoft Rocketbox avatar library, MIT
  licence, 'man/LICENSE.md'; 'man/SOURCE.md' tells how he was taken over.
  """

  __slots__ = ('places', 'normals', 'spots', 'faces', 'numbers', 'at',
               'weights')

  def __init__(self, ) -> None:
    """The '__init__' method reads him from his file."""
    with numpy.load(FOLDER / 'man.npz') as kept:
      self.places = kept['places'].astype(numpy.float32)
      self.normals = kept['normals'].astype(numpy.float32)
      self.spots, self.faces = kept['spots'], kept['faces']
      names = [str(name) for name in kept['bones']]
      parents, begins = kept['parents'], kept['at'].astype(float)
      which, much = kept['which'], kept['much']
      neck = kept['neck'].astype(float)
    owners = [self._ownerOf(k, names, parents) for k in range(len(names))]
    own = sorted(set(owners))
    self.numbers = {names[bone]: k for k, bone in enumerate(own)}
    self.at = begins[own]
    count = len(self.places)
    self.weights = numpy.zeros((count, len(own)), numpy.float32)
    column = numpy.array([own.index(owner) for owner in owners])
    rows = numpy.arange(count)
    for k in range(which.shape[1]):
      numpy.add.at(self.weights, (rows, column[which[:, k]]), much[:, k])
    self._necked(neck)

  def of(self, *names: str) -> numpy.ndarray:
    """The 'of' method returns the numbers of the bones 'names'; one he
    has not raises."""
    return numpy.array([self.numbers[name] for name in names])

  def _necked(self, neck: numpy.ndarray) -> None:
    """Puts the vertebrae in, and hangs the corners that are of the neck,
    'neck' nought or more, on the two bones each is between."""
    count = len(self.numbers)
    share = numpy.arange(len(VERTEBRAE))[:, None] / len(VERTEBRAE)
    foot, top = numpy.array(_FOOT), numpy.array(_TOP)
    places = foot + share * (top - foot)
    places[:, 2:] += 4.0 * _BOW * share * (1.0 - share)
    self.at = numpy.concatenate((self.at, places))
    self.at[self.numbers[HEAD]] = top
    self.numbers |= {name: count + k for k, name in enumerate(VERTEBRAE)}
    self.weights = numpy.concatenate((self.weights, numpy.zeros(
      (len(neck), len(VERTEBRAE)), numpy.float32)), 1)
    chain = self.of(RIBS, *VERTEBRAE, HEAD)
    whole = self.weights[:, self.of(RIBS, HEAD, 'Neck')].sum(1)
    #  What else hung on that one bone, some cloth, is the ribs'.
    old, ribs = self.numbers['Neck'], self.numbers[RIBS]
    self.weights[:, ribs] += self.weights[:, old]
    self.weights[:, old] = 0.0
    of = numpy.where((neck >= 0.0) & (whole > 0.0))[0]
    self.weights[of[:, None], self.of(RIBS, HEAD)] = 0.0
    up = numpy.clip(neck[of], 0.0, 1.0) * (len(chain) - 1)
    below = numpy.minimum(up.astype(int), len(chain) - 2)
    self.weights[of, chain[below]] = whole[of] * (below + 1.0 - up)
    self.weights[of, chain[below + 1]] = whole[of] * (up - below)

  @staticmethod
  def _ownerOf(bone: int, names: list, parents: numpy.ndarray) -> int:
    """Returns the bone that 'bone' moves with: itself, or the skull for
    all that hangs on it."""
    above = bone
    while above >= 0 and names[bone] not in EYES:
      if names[above] == HEAD:
        return above
      above = int(parents[above])
    return bone
