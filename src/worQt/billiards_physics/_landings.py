"""
Where the balls of shots laid out touch the cushions, as a table plays
them.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from ._measures import CUSHIONS, DIAMOND, REACH
from ._parts import lengthOf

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
  within 'seconds'; [stroke, ball, touch, 1] is the place of the
  ball's middle along that cushion as it touches, in diamonds: along
  the table for a long cushion, across it for a short one. The table
  is played 'step' seconds at a time, and a touch is placed half way
  through the step it falls in."""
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
  it ('landings'). A ball touches a cushion in the step that turns it
  from going into the cushion to going off it, close by it."""
  tables, count = balls.shape[0], balls.shape[1]
  seen = torch.zeros(tables, count, dtype=torch.long, device=balls.device)
  told = torch.full((tables, count, TOUCHES, 2), float('nan'),
                    device=balls.device)
  told[..., 0] = -1.0
  with torch.no_grad():
    for _ in range(max(int(round(seconds / step)), 1)):
      before = balls
      balls = physics.played(before, step, step)
      near = lengthOf(before[..., 2:4]) * step + 0.002
      half = 0.5 * (before + balls)
      for number, (_, (nx, ny), along) in enumerate(CUSHIONS):
        into = -(before[..., 2] * nx + before[..., 3] * ny)
        away = balls[..., 2] * nx + balls[..., 3] * ny
        off = balls[..., 0] * nx + balls[..., 1] * ny - along - REACH
        hit = (into > 0.0) & (away > 0.0) & (off <= near) & (seen < TOUCHES)
        if not bool(hit.any()):
          continue
        table, ball = hit.nonzero(as_tuple=True)
        touch = seen[table, ball]
        told[table, ball, touch, 0] = float(number)
        told[table, ball, touch, 1] = half[table, ball,
                                           1 if nx != 0.0 else 0] / DIAMOND
        seen = seen + hit.long()
      if bool((seen >= TOUCHES).all()):
        break
      if float((balls[..., 2:4] ** 2).sum(-1).max()) < 1e-8:
        break
  return told
