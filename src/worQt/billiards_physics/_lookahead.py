"""
What the balls of a table are about to touch, and how long a step it may be
played by until then.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from ._geometry import meetingOf, nosesOf, pairsOf
from ._heights import BALL, heightOf, lineOf
from ._measures import COSINE, GRAVITY, NOSE, RADIUS

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor

#  A touch nearer in time than this is now, in seconds. A step that would
#  go past a touch ends half as long before it, so that the step after it
#  is the first of the contact, whatever the last digit says. A choice,
#  a twenty-fifth of the finest step.
_SOONEST = 2e-7


def halfWay(deep: Tensor, into: Tensor, seconds: float | Tensor) -> Tensor:
  """The 'halfWay' function returns how deep a contact is half-way through
  'seconds', that is 'deep' as they begin and gone further into at 'into'
  m/s; below nought where the two do not touch yet: a step that would go
  past a touch ends just before it, so what is to touch in this one touches
  now ('_SOONEST')."""
  return torch.where(deep + into * _SOONEST > 0.0,
                     deep + 0.5 * into * seconds, -1.0)


def briefer(height: Tensor | None, fine: float) -> float | Tensor:
  """The 'briefer' function returns how long a step a ball at 'height' is
  taken through a cushion by, 'fine' seconds on the bed. The less of a ball
  there is to stop along the cloth, its mass by the square of the line's
  cosine, the sooner a cushion's spring sends it back, by the cosine
  itself; a step shrinks as much, a sixth of 'fine' on the cushion's top."""
  if height is None or not bool((height != 0.0).any()):
    return fine
  return fine * (lineOf(height)[1] / COSINE)


def landingAhead(balls: Tensor, sink: float, step: float) -> tuple:
  """The 'landingAhead' function returns which tables have a ball on the
  slate's spring, which touches a ball lower than 'sink', or one that lands
  now; and how long each is to go on for a ball in the air not to land
  within the step."""
  height = heightOf(balls, BALL)
  if height is None:
    long = torch.full_like(balls[..., 0, 0], step)
    return torch.zeros_like(long, dtype=torch.bool), long
  rising, low = balls[..., 8], height < sink
  loose = (height != 0.0) | (rising != 0.0)
  above = (height - sink).clamp_min(0.0)
  fall = (rising + torch.sqrt(rising * rising + 2.0 * GRAVITY * above)
          ) / GRAVITY
  fall = torch.where(loose & ~low, fall, torch.inf)
  return ((loose & low) | (fall <= _SOONEST)).any(-1), _justBefore(fall,
                                                                   step)


def cushionsAhead(balls: Tensor, room: Tensor, pull: Tensor, step: float,
                  fine: float) -> tuple:
  """The 'cushionsAhead' function returns which tables have a ball in a
  cushion, or one that may touch one within 'step' seconds at its speed and
  pulled as hard as 'pull'; how long their fine steps are; and how long
  each table is to go on for no ball to touch a cushion within the step.
  'room' is how far each ball is from each cushion's touch, below nought in
  it, a row to a cushion. A ball in the air at a cushion, or on its top,
  sinks into it the faster and comes out the sooner the steeper the line to
  it is: its fine steps are the shorter for it ('briefer')."""
  nx, ny = nosesOf(balls)
  into = -(balls[..., 2] * nx + balls[..., 3] * ny)
  ahead = (into.clamp_min(0.0) + pull * step) * step
  brief = torch.full_like(balls[..., 0, 0], fine)
  height = heightOf(balls, BALL)
  if height is None:
    close = room < ahead
  else:
    rising = balls[..., 8]
    loose = (height != 0.0) | (rising != 0.0)
    #  How much nearer a cushion each ball in the air may come to be
    #  touched within the step: its reach at the lowest it gets, but that
    #  no reach is more than the one level with the nose.
    lowest = torch.minimum(height, height + (
      rising - 0.5 * GRAVITY * step) * step).clamp_min(NOSE - RADIUS)
    _, cosine, tangent, reach = lineOf(height)
    nearer = torch.where(loose, lineOf(lowest)[3] - reach, 0.0)
    into = into + tangent * rising
    pressed = loose & (room < into.clamp_min(0.0) * fine)
    brief = torch.where(pressed.any(0), fine * (cosine / COSINE),
                        fine).amin(-1)
    close = pressed | (room - nearer < ahead)
  when = torch.where((room > 0.0) & (into > 0.0),
                     room / into.clamp_min(1e-9), torch.inf)
  return close.any(-1).any(0), brief, _justBefore(when.amin(0), step)


def ballsAhead(balls: Tensor, owed: Tensor, off: Tensor | None,
               pull: Tensor, step: float, fine: float) -> tuple:
  """The 'ballsAhead' function returns which tables have two balls that
  may meet within 'step' seconds, at their speeds and each pulled as hard
  as 'pull'; which have two that are together or may meet within 'fine';
  and how long each is to go on for no two to touch within the step."""
  i, j = pairsOf(balls)
  room, closing, when = meetingOf(balls, owed, i, j)
  if off is not None:
    gone = off[..., i] | off[..., j]
    room = torch.where(gone, 1.0, room)
    when = torch.where(gone, torch.inf, when)
  drawn = pull[..., i] + pull[..., j]
  soon = room < (closing + drawn * step) * step
  now = (room < 0.0) | (room < (closing + drawn * fine) * fine)
  return soon.any(-1), now.any(-1), _justBefore(when, step)


def _justBefore(when: Tensor, step: float) -> Tensor:
  """Returns how long the step of each table is that ends just before the
  first of the touches 'when' seconds from now, told along the last axis:
  'step' where there is none within that, and one that is now does not
  count, the step is to go through it ('_SOONEST')."""
  when = torch.where(when > _SOONEST, when - 0.5 * _SOONEST, step)
  return when.amin(-1).clamp_max(step)
