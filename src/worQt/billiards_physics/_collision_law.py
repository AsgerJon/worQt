"""
CollisionLaw is how two balls push and rub each other while they are
pressed together.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch
from torch import nn

from ._measures import FINEST, GRAVITY, MASS, RADIUS
from ._parts import denseNet, logit, pacesOf, timesOf

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor


class CollisionLaw(nn.Module):
  """
  CollisionLaw is how two balls push and rub each other while they are
  pressed together, moment by moment (the user: "a proper physics
  simulation that steps through time increments such that spin, speed
  and etc. are preserved from step to step"). It is a law of forces:
  what they do to the balls over a step of time is the table's to work
  out ('Physics').

  Each ball is (vt, vn, wt, wn, wz) along the last axis, seen along
  the line from the first ball's middle to the second's: its speed
  across that line and along it, its spin about the line across, about
  the line itself, and about the upright; across, along and up a right
  hand's thumb, first and second fingers. 'overlap' is how much nearer
  than two radii the two middles are, in metres. Balls that may leave
  the bed have their height and their speed up at the end, seen along
  the line as it leans ('tilted'), up square to it.

  'forces' returns three forces on the second ball, in newtons: the
  friction across the line of middles, the push along it, and the
  friction up; the first ball feels the opposite of each. The push is
  a spring's and a damper's: so much for the overlap, and so much more
  or less for how fast the balls close or part; never a pull. The
  spring's part hangs on the overlap alone, so it gives back what it
  took and no more ('storedIn' is what it holds meanwhile); the
  damper's is against the motion, at most 'DAMPEST' of what would stop
  the two dead: a small net tells how strong it is at an overlap and a
  rate.

  THE SPRING IS HERTZ'S, of two round things: they touch in a patch that
  grows as they are pressed, so the spring is the stiffer the deeper they
  are, by the square root of the overlap. So a hard hit has the balls
  together for a shorter time than a slow one, and a ball full on two
  that touch sends the far one off and leaves the middle one nearly
  still, as a spring as stiff at any overlap does not. What is learned of
  it is one number, how many times as stiff it is ('springTimes'): how it
  grows is known, and a net left free to say it at each overlap could say
  something so uneven that no step of time keeps the energy. The damper
  grows from nought with the overlap, half of itself at 'SOFT', and is
  'LEAST_DAMPED' at the least well in: two balls do not strike each other
  as they touch, and what is lost is lost in the middle of the meeting.

  The friction drags each ball's surface the way the other's slips
  past it where they touch, as that slip is at that instant, a share
  of the push: 'gripOf' the speed of the slip, which is the less the
  faster the slip, from 'GRIP' and 'SLOW_GRIP' together at no slip down
  to 'GRIP' alone at a fast one, times what a small net says, 'SPAN'
  times either way and 'TIGHTEST' at the most; under a slip of 'EASE' it
  eases off, and it takes one of the table's finest steps at the least to
  end a slip, however hard the push. So no friction ever works for the
  slip it acts on, and what one ball gets the other loses.

  The friction up on one ball is a friction down on the other: it
  lifts the one off the slate and presses the other into it, and the
  cloth rubs each as hard as it is pressed ('loadsOf', 'ClothLaw').

  Until taught the nets say nothing, and the law is a plain one: a
  spring that keeps two balls that meet at 2 m/s together about 'LASTS'
  seconds, a damper of 'DAMPED' that parts them at 0.95 of that speed,
  and the grip as it falls with the slip.
  """

  LASTS = 0.00025
  SPAN = 4.0
  #  A choice: so two balls that meet at 2 m/s are together 0.21 to 0.29 of
  #  a thousandth of a second, whatever is learned.
  SPRING_SPAN = 1.5
  DAMPED = 0.0246
  DAMPEST = 0.3
  LEAST_DAMPED = 0.005
  #  How deep two balls are as the damper is half of what it comes to: a
  #  choice.
  SOFT = 0.00002
  TIGHTEST = 0.3
  #  Three numbers fitted so that a whole hit throws ball 2 as far as
  #  Alciatore's formula has it for pool balls (TP A.14, from memory), cut
  #  15 to 75 degrees at 0.5 to 4 m/s: 0.13 of a degree off in the mean, 0.43
  #  at most. That one takes the grip at the slip a hit begins with; this
  #  law takes it at every instant, along a line of middles that turns as
  #  the balls go past each other, which takes up to half a degree off the
  #  throw of a hard thin cut.
  GRIP = 0.0177
  SLOW_GRIP = 0.0894
  FADES = 1.24
  EASE = 0.01
  #  The overlap at which the spring is as stiff as one that would keep two
  #  balls together 'LASTS' if it were as stiff at any overlap. Two balls
  #  meeting at 2 m/s go a fifth deeper.
  DEEP = 0.00014
  #  Under this overlap, in metres, the spring is no softer: the slope of a
  #  square root has no bounds at nought.
  FAINT = 1e-9

  def __init__(self, ) -> None:
    """The '__init__' method makes the two nets and the spring's and the
    damper's own numbers, each as the plain law has it."""
    nn.Module.__init__(self)
    self.springRaw = nn.Parameter(torch.zeros(()))
    self.damperNet = denseNet(2, 16, 1)
    self.gripNet = denseNet(1, 8, 1)
    self.damperRaw = nn.Parameter(torch.tensor(logit(
      (self.DAMPED - self.LEAST_DAMPED)
      / (self.DAMPEST - self.LEAST_DAMPED))))

  def plainGrip(self, slip: Tensor) -> Tensor:
    """The 'plainGrip' method returns the friction between two balls at a
    slip of 'slip' m/s until taught, a share of their push."""
    return self.GRIP + self.SLOW_GRIP * torch.exp(-self.FADES * slip)

  def gripOf(self, slip: Tensor) -> Tensor:
    """The 'gripOf' method returns the friction between two balls
    whose surfaces slip past each other at 'slip' m/s, a share of
    their push."""
    return (self.plainGrip(slip) * timesOf(self.gripNet, slip, self.SPAN)
            ).clamp_max(self.TIGHTEST)

  def springTimes(self, ) -> Tensor:
    """The 'springTimes' method returns how many times as stiff as the
    plain one the spring between two balls is: a number of the law's own,
    from one 'SPRING_SPAN'th to 'SPRING_SPAN'."""
    return torch.exp(math.log(self.SPRING_SPAN) * torch.tanh(self.springRaw))

  def stiffnessOf(self, overlap: Tensor) -> Tensor:
    """The 'stiffnessOf' method returns how stiff the spring between
    two balls is with them 'overlap' metres into each other, in
    newtons a metre, their push over the overlap: by the square root of
    the overlap."""
    plain = 0.5 * MASS * (math.pi / self.LASTS) ** 2
    return plain * self.springTimes() * torch.sqrt(
      overlap.clamp_min(self.FAINT) / self.DEEP)

  def storedIn(self, overlap: Tensor) -> Tensor:
    """The 'storedIn' method returns the energy the spring between two
    balls holds with them 'overlap' metres into each other, in joules:
    two fifths of the push times the overlap, as a push has it that grows
    by the overlap times its square root; none for two not touching."""
    sunk = overlap.clamp_min(0.0)
    return 0.4 * self.stiffnessOf(sunk) * sunk * sunk

  def dampingOf(self, overlap: Tensor, rate: Tensor) -> Tensor:
    """The 'dampingOf' method returns how strong the damper between
    two balls is with them 'overlap' metres into each other and
    closing at 'rate' m/s, as a share of what would stop them dead:
    nought as they first touch."""
    return self._pressedDamping(overlap, rate) * overlap / (
      overlap + self.SOFT)

  def _pressedDamping(self, overlap: Tensor, rate: Tensor) -> Tensor:
    """Returns what the net makes of the damper at 'overlap' and 'rate',
    between 'LEAST_DAMPED' and 'DAMPEST': its share well in."""
    told = self.damperNet(torch.stack((overlap / self.DEEP, rate), -1)
                          ).squeeze(-1)
    return self.LEAST_DAMPED + (self.DAMPEST - self.LEAST_DAMPED) * (
      torch.sigmoid(told + self.damperRaw))

  def ranges(self, ) -> dict[str, tuple]:
    """The 'ranges' method returns how stiff the spring is learned to be
    and what each net makes of its numbers in play, with the least and the
    most it may be: the damper at the overlaps and the rates two balls
    meeting at 0.1 to 8 m/s go through, the grip at slips from a centimetre
    a second to 7 m/s ('wallShares')."""
    paces = pacesOf(self, 0.1, 8.0, 16).unsqueeze(-1)
    turn = (torch.arange(16).to(paces) + 0.5) * math.pi / 16.0
    #  How deep Hertz's spring has two balls get that it keeps together
    #  'LASTS' where they meet at 2 m/s.
    deepest = self.LASTS / 2.94 * 2.0 ** 0.2 * paces ** 0.8
    overlap = deepest * torch.sin(turn)
    slips = pacesOf(self, 0.01, 7.0, 64)
    grip = self.plainGrip(slips)
    return {
      'spring': (self.springTimes(), 1.0 / self.SPRING_SPAN,
                 self.SPRING_SPAN),
      'damper': (self._pressedDamping(overlap, paces * torch.cos(turn)),
                 self.LEAST_DAMPED, self.DAMPEST),
      'grip': (self.gripOf(slips), grip / self.SPAN,
               (grip * self.SPAN).clamp_max(self.TIGHTEST))}

  def forces(self, one: Tensor, other: Tensor, overlap: Tensor) -> Tensor:
    """The 'forces' method returns the forces on the ball 'other' from
    the ball 'one', the two 'overlap' into each other, three along the
    last axis: the friction across the line of middles, the push along
    it and the friction up, in newtons; 'one' feels the opposite. Two
    balls not touching feel none."""
    closing = one[..., 1] - other[..., 1]
    sunk = overlap.clamp_min(0.0)
    stiff = self.stiffnessOf(sunk)
    damper = 2.0 * self.dampingOf(sunk, closing) * torch.sqrt(
      stiff * 0.5 * MASS)
    push = (stiff * sunk + damper * closing).clamp_min(0.0)
    push = torch.where(overlap > 0.0, push, torch.zeros_like(push))
    #  How the first ball's surface slips past the second's where they
    #  touch: across the line of middles and up.
    across = one[..., 0] - other[..., 0] - RADIUS * (one[..., 4]
                                                     + other[..., 4])
    up = RADIUS * (one[..., 2] + other[..., 2])
    if one.shape[-1] == 7:
      up = up + (one[..., 6] - other[..., 6])
    slip = torch.sqrt(across * across + up * up + self.EASE * self.EASE)
    rub = self.gripOf(slip) * push
    #  The slip it ends in one of the finest steps: three and a half times
    #  what it moves either ball.
    held = rub / torch.maximum(slip, 7.0 * rub * FINEST / MASS)
    return torch.stack((held * across, push, held * up), -1)

  @staticmethod
  def loadsOf(forces: Tensor, lean: tuple = None) -> tuple:
    """The 'loadsOf' method returns what the slate would have to bear
    under the first ball and under the second for them to stay as high
    as they are while 'forces' act between them, each as a multiple of
    a ball's weight: what lifts the second presses the first down, the
    friction up and, where the line of the middles leans up from the
    first to the second by 'lean', a sine and a cosine, the push along
    it. Below nought a ball is lifted ('SlateLaw')."""
    lift = forces[..., 2]
    if lean is not None:
      lift = lean[0] * forces[..., 1] + lean[1] * lift
    lift = lift / (MASS * GRAVITY)
    return 1.0 + lift, 1.0 - lift
