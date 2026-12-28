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
HEAD = 'Head'


class Likeness:
  """
  Likeness is a man standing with his arms out, in mm, 'y' up, facing
  along 'z', his left at 'x' above nought, the floor at nought. A corner of
  his triangles is a place, a way out and a spot on his picture:

  - 'places', 'normals' and 'spots', a row a corner; 'faces', which three
    make up each triangle;
  - 'numbers', every bone's number by its name, and 'at', where each
    begins; 'eyes', the point between his eyes' middles;
  - 'weights', a row a corner, how much of it goes with each bone.

  The bones of his face, which move nothing here, are the skull's.

  He is 'Business_Male_04' of the Microsoft Rocketbox avatar library, MIT
  licence, 'man/LICENSE.md'; 'man/SOURCE.md' tells how he was taken over.
  """

  __slots__ = ('places', 'normals', 'spots', 'faces', 'numbers', 'at',
               'eyes', 'weights')

  def __init__(self, ) -> None:
    """The '__init__' method reads him from his file."""
    with numpy.load(FOLDER / 'man.npz') as kept:
      self.places = kept['places'].astype(numpy.float32)
      self.normals = kept['normals'].astype(numpy.float32)
      self.spots, self.faces = kept['spots'], kept['faces']
      names = [str(name) for name in kept['bones']]
      parents, begins = kept['parents'], kept['at'].astype(float)
      which, much = kept['which'], kept['much']
    self.eyes = 0.5 * (begins[names.index('LEye')]
                       + begins[names.index('REye')])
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

  def of(self, *names: str) -> numpy.ndarray:
    """The 'of' method returns the numbers of the bones 'names'; one he
    has not raises."""
    return numpy.array([self.numbers[name] for name in names])

  @staticmethod
  def _ownerOf(bone: int, names: list, parents: numpy.ndarray) -> int:
    """Returns the bone that 'bone' moves with: itself, or the skull for
    all that hangs on it."""
    above = bone
    while above >= 0:
      if names[above] == HEAD:
        return above
      above = int(parents[above])
    return bone
