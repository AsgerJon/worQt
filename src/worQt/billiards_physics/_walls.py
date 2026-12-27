"""
A watch on the walls between which the laws' nets are held.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._physics import Physics

#  How near a wall counts as on it: 2 per cent of the wall.
_NEAR = 0.02


def wallShares(physics: Physics) -> dict[str, float]:
  """The 'wallShares' function returns, for every net of the table
  'physics', how much of what it is asked in play it answers within two
  per cent of a wall, the least or the most it may say: nought where it
  never comes near one, and one where it does nothing else; and one or
  nought for the one number two balls' spring is learned by. What a net is
  asked in play is its law's to know ('ranges'). A net on its wall has
  been pushed as far as it may go: the predictions want something of it
  that it is not free to give, or that it should not. So the learned
  cloth, and after it the cushion's spring, lay on their walls for
  rounds before anyone looked."""
  told = {}
  with torch.no_grad():
    for word, law in (('cloth', physics.cloth), ('cushion', physics.cushion),
                      ('balls', physics.collision)):
      for net, (value, least, most) in law.ranges().items():
        near = (value <= least * (1.0 + _NEAR)) | (
          value >= most * (1.0 - _NEAR))
        told['%s, %s' % (word, net)] = float(near.to(value).mean())
  return told
