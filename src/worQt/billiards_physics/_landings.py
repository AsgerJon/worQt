"""
Where the balls of shots laid out touch the cushions, as a table plays
them.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from ._geometry import offAny, overlapsOf, roomOf
from ._heights import BALL, heightOf
from ._measures import CUSHIONS, DIAMOND, FINE, FINEST, RADIUS

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor

  from ._physics import Physics

#  How many of a ball's touches on the cushions are told.
TOUCHES = 3


def landings(physics: Physics, shots: tuple, strokes: tuple,
             seconds: float = 6.0, step: float = 0.002) -> tuple:
  """The 'landings' function plays 'shots' on the table 'physics',
  each once for every stroke of 'strokes', and returns where their
  balls touch the cushions, a tensor to a shot. A stroke is (pace,
  lift, shift, turn), as 'ClubShot.balls' takes them: the stroke as
  told is (1, 0, 0, 0). In a shot's tensor, [stroke, ball, touch, 0]
  is the number in 'CUSHIONS' of the cushion that ball touches as its
  first, second and third, below nought where it never got that far
  within 'seconds', or went off the table first; [stroke, ball, touch,
  1] is the place of the ball's middle along that cushion as it first
  touches it, before the cushion has given at all, in diamonds: along the
  table for a long cushion, across it for a short one. The tables are
  played 'step' seconds at a time while nothing is about to happen
  ('Physics.played'), and a touch is placed by the share of the step the
  ball has gone as it gets to the cushion."""
  told = [None] * len(shots)
  for count in sorted({len(shot.places()) for shot in shots}):
    members = [at for at, shot in enumerate(shots)
               if len(shot.places()) == count]
    struck = torch.stack([shots[at].balls(*stroke) for at in members
                          for stroke in strokes])
    device = next(physics.parameters()).device
    touched = _touched(physics, struck.to(device), seconds, step).cpu()
    touched = touched.reshape(len(members), len(strokes), count, TOUCHES, 2)
    for row, at in enumerate(members):
      told[at] = touched[row]
  return tuple(told)


def _touched(physics: Physics, balls: Tensor, seconds: float,
             step: float) -> Tensor:
  """Returns the touches of the tables 'balls' played 'seconds': for
  every table, ball and touch the cushion's number and the place along
  it ('landings'). A ball touches a cushion in the step in which it
  gets to it from off it; as long as it then stays in the cushion that
  is one touch, and one that flies over the cushion touches none. Of two
  cushions touched in one step the one got to first is told first. The
  touches are noted while the tables are played, each table by steps of its
  own; a table whose balls have all touched as often as is told, or all lie
  still, is played no further."""
  tables, count = balls.shape[0], balls.shape[1]
  seen = torch.zeros(tables, count, dtype=torch.long, device=balls.device)
  told = torch.full((tables, count, TOUCHES, 2), float('nan'),
                    device=balls.device)
  told[..., 0] = -1.0
  #  Which number of a ball is its place along each cushion.
  along = torch.tensor([1 if nx != 0.0 else 0 for _, (nx, _), _ in CUSHIONS],
                       device=balls.device)
  rooms = [roomOf(balls, offAny(balls)).clamp_min(0.0)]

  def noted(before: Tensor, after: Tensor) -> Tensor:
    """Notes the touches of one step, and tells which tables are over."""
    had, room = rooms.pop(), roomOf(after, offAny(after))
    rooms.append(room)
    share = torch.where((had >= 0.0) & (room < 0.0),
                        had / (had - room).clamp_min(1e-12), torch.inf)
    while bool((share < torch.inf).any()):
      first, number = share.min(0)
      share = share.scatter(0, number.unsqueeze(0), torch.inf)
      table, ball = ((first < torch.inf) & (seen < TOUCHES)).nonzero(
        as_tuple=True)
      gone, which = first[table, ball], number[table, ball]
      way = along[which]
      place = before[table, ball, way] + gone * (
        after[table, ball, way] - before[table, ball, way])
      touch = seen[table, ball]
      told[table, ball, touch, 0] = which.to(told)
      told[table, ball, touch, 1] = place / DIAMOND
      seen[table, ball] = touch + 1
    return (seen >= TOUCHES).all(-1) | _still(after, room)

  with torch.no_grad():
    physics.played(balls, seconds, step, FINE, FINEST, noted)
  return told


def _still(balls: Tensor, room: Tensor) -> Tensor:
  """Tells of each of the tables 'balls' whether nothing moves any of its
  balls any more: no speed, and no spin that may set one rolling, by more
  than a tenth of a millimetre a second; and none pressed into another or,
  its 'room' below nought ('roomOf'), into a cushion, which would send it
  off again."""
  moves = torch.maximum(balls[..., 2:4].abs().amax(-1),
                        RADIUS * balls[..., 4:6].abs().amax(-1))
  height = heightOf(balls, BALL)
  if height is not None:
    moves = torch.where((height == 0.0) & (balls[..., 8] == 0.0), moves, 1.0)
  still = (moves < 1e-4).all(-1)
  if not bool(still.any()):
    return still
  still = still & (room >= 0.0).all(-1).all(0)
  if balls.shape[-2] == 1:
    return still
  return still & (overlapsOf(balls, offAny(balls)) <= 0.0).all(-1)
