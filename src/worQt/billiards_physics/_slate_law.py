"""
SlateLaw is how the slate, with the cloth on it, bears a ball.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch
from torch import nn

from ._measures import GRAVITY, MASS

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor


class SlateLaw(nn.Module):
  """
  SlateLaw is how the slate, with the cloth on it, bears a ball: it
  pushes, never pulls, and it lets go.

  What there is for the slate to bear is a ball's 'load', a multiple of
  its weight: its weight, what a cushion or another ball presses it down
  with, less what they lift it with. A ball LIES on the bed while its
  height and its speed up are both nought and its load is its weight, but
  for no more than that weight again either way ('holds'). It is held
  there, and the slate bears just the load. Any other ball is live: the
  slate pushes it as a spring and a damper while it touches the cloth, not
  at all while it does not, and gravity draws it down. A ball lying at
  rest has pressed the spring 'sink' in, and its height is counted from
  there.

  So a ball a cushion presses is live from the first of the press to the
  last. The slate answers in a thousandth of a second: soon beside the
  hundredth a ball is in a cushion, and a slow one goes with the press as
  if the bed were rigid; but a hard one is on its packed rubber hardly
  longer than that, and what the slate gives back late lifts it.

  A landing lasts ten of the fine steps a table is played by, too few
  to tell how a ball comes back from it to better than a tenth. So the
  slate steps a ball it touches by a BEAT of its own, 'BEAT' seconds at
  the most: its height and its speed up alone, no net and nothing else
  of the ball.

  'LASTS' is how long a ball landing is on the cloth, in seconds: a
  CHOICE without a source, and how high a ball hops that comes at a
  cushion at more than 5 m/s hangs on it. 'LIVELY' is how much of its
  speed down a ball dropped gets back up: the books' number for a pool
  ball on its table, from memory, not measured on a heated bed with a
  carom cloth. 'BEAT' is a choice: at it a ball
  that comes down at 0.3 m/s or more goes back within two hundredths of
  'LIVELY'; a slower one gets less, its weight pressing on through the
  landing. Nothing here is learned.
  """

  LASTS = 0.001
  LIVELY = 0.5
  BEAT = 0.00002

  def __init__(self, ) -> None:
    """The '__init__' method works out the spring and the damper."""
    nn.Module.__init__(self)
    turn = math.pi / self.LASTS
    self.turn = turn
    self.sink = GRAVITY / turn ** 2
    self.eased = 2.0 * _shareOf(self.LIVELY) * turn / GRAVITY

  @staticmethod
  def holds(load: Tensor) -> Tensor:
    """The 'holds' method tells under which of the loads 'load' a ball
    lying on the bed stays as it lies: from none to twice its weight. What
    is let go at the edge of that is a ball its own weight too deep or too
    high, and 'carried' lays one down that has no more motion than that."""
    return (load >= 0.0) & (load <= 2.0)

  def carried(self, height: Tensor, rising: Tensor, load: Tensor,
              seconds: float | Tensor) -> tuple:
    """The 'carried' method returns how hard the slate pushes each ball
    over the next 'seconds', the mean of it as a multiple of the ball's
    weight; the ball's height and speed up after them; and the work of
    that push on the ball, in joules. 'load' is what the slate would
    have to bear for the ball to stay as it is, as such a multiple: its
    weight, what presses it down, less what lifts it, below nought
    where that is the more. A ball the cloth touches within the time is
    taken through it in beats, as many as itself needs whatever balls are
    beside it. One in touch with the cloth that has too little motion up
    and down left to come off it again is laid on the bed."""
    held = self.holds(load)
    lies = (height == 0.0) & (rising == 0.0) & held
    nothing = torch.zeros_like(height)
    ahead = height + (rising - 0.5 * GRAVITY * load * seconds) * seconds
    touches = ~lies & (torch.minimum(height, ahead) < self.sink)
    beats = torch.ceil((seconds + nothing) / self.BEAT - 1e-3)
    beats = torch.where(touches, beats.clamp_min(1.0), 1.0)
    part = seconds / beats
    pushed, worked = nothing, nothing
    for beat in range(int(beats.max())):
      on = beat < beats
      span = torch.where(on, part, 0.0)
      #  The spring is pressed as the ball presses it half-way through the
      #  beat, and the ball goes by the mean of its speeds before and after:
      #  so the spring gives no energy, and a ball in the air falls exactly
      #  as a thing does. A ball that has had its beats goes on by no time.
      half = height + 0.5 * rising * span
      push = (1.0 - half / self.sink - self.eased * rising).clamp_min(0.0)
      push = torch.where(lies, load, torch.where(height < self.sink, push,
                                                 0.0))
      after = rising + GRAVITY * (push - load) * span
      way = 0.5 * (rising + after) * span
      height, worked = height + way, worked + push * way
      pushed, rising = pushed + torch.where(on, push, 0.0), after
    calm = (height < self.sink) & held & (
      rising * rising + (self.turn * height) ** 2 < GRAVITY * self.sink)
    return (pushed / beats, torch.where(calm, nothing, height),
            torch.where(calm, nothing, rising), MASS * GRAVITY * worked)

  def storedIn(self, height: Tensor) -> Tensor:
    """The 'storedIn' method returns what a ball holds by its height
    and the slate's spring under it together, in joules: nought where
    it lies at rest, above nought anywhere else."""
    return torch.where(height < self.sink,
                       0.5 * MASS * (self.turn * height) ** 2,
                       MASS * GRAVITY * (height - 0.5 * self.sink))

  def heldIn(self, height: Tensor) -> Tensor:
    """The 'heldIn' method returns what the slate's spring alone holds
    under a ball at 'height', in joules: a millionth of one where the
    ball lies at rest, its weight pressing the spring in, and nought
    where it does not touch the cloth."""
    return 0.5 * MASS * (self.turn * (self.sink - height).clamp_min(0.0)
                         ) ** 2


def _shareOf(lively: float) -> float:
  """Returns how strong a damper that never pulls must be, as a share of
  what would stop a ball dead, for a spring with it to send the ball
  back 'lively' of its speed, its weight left out: the sine of the angle
  'a' at which exp(-tan(a) (pi - 2 a)) is 'lively'."""
  low, high = 0.0, 0.5 * math.pi
  for _ in range(60):
    angle = 0.5 * (low + high)
    if math.exp(-math.tan(angle) * (math.pi - 2.0 * angle)) > lively:
      low = angle
    else:
      high = angle
  return math.sin(low)
