"""
CushionLaw is how a cushion pushes and rubs a ball pressing into it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch
from torch import nn

from ._heights import lineOf
from ._measures import COSINE, FINE, GRAVITY, MASS, RADIUS
from ._parts import denseNet, logit, pacesOf, timesOf

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor


class CushionLaw(nn.Module):
  """
  CushionLaw is how a cushion pushes and rubs a ball while the ball
  presses into it, moment by moment (the user: "a proper physics
  simulation that steps through time increments such that spin, speed
  and etc. are preserved from step to step"; and of the cushion: "a
  very UNDER-damped mass-spring-damper"). It is a law of forces: what
  they do to the ball over a step of time is the table's to work out
  ('Physics').

  A ball is (vt, vn, wt, wn, wz) along the last axis, seen from the
  cushion: its speed along the cushion and off it, below nought going
  in; its spin about the cushion's line, about the line square to it
  along the cloth, and about the upright. The cushion's line, its
  inward normal and the upright are a right hand's thumb, first and
  second fingers. 'depth' is how far the ball's middle has sunk past
  the place where it first touches the nose, in metres. A ball that may
  leave the bed has its height and its speed up at the end, and the
  line to its middle is the line at that height ('lineOf'). The nets
  are taught on balls lying on the bed; that they say as much of one
  higher up, at the same depth and rate, is trust.

  'forces' returns three forces on the ball, in newtons: the push off
  the cushion along the cloth; the nose's friction up the nose; its
  friction along the cushion. The push is a spring's and a damper's:
  so much for the depth, and so much more or less for how fast the
  ball sinks or rises; never a pull. The spring's part hangs on the
  depth alone, so it gives back what it took and no more ('storedIn'
  is what it holds meanwhile); the damper's is against the motion, at
  most 'DAMPEST' of what would stop the ball dead. The damper has to be
  pressed to work: it grows with the depth from nought where the ball
  first touches, half of itself at 'SOFT', and so a cushion does not
  strike a ball as it touches it. Well in it is 'LEAST_DAMPED' at the
  least: so the cushion gives back less than it took, always. Two small
  nets tell how stiff the spring is at a depth, within 'SPAN' times
  either way, and how strong the damper at a depth and a rate.

  PACKED: past 'PACKED' metres the rubber is squeezed together and a
  second spring, 'HARD' newtons a metre, pushes as well. It is not
  learned. It has stopped the hardest ball, 10 m/s square in, before the
  depth no ball gets to ('DEEPEST'): without it such a ball ran into that
  wall, which is only there so that nothing can go through it, and came
  off a third slower for it.

  The friction is against the slip of the ball's surface at the nose
  as it is at that instant, a share of the nose's press on the ball:
  'upGrip' of it for the slip up and down the nose, 'alongGrip' for
  the slip along the cushion, each a number of the law's own, at most
  'TIGHTEST'. Under a slip of 'EASE' it eases off, a grip becoming a
  hold; and however hard the press, it takes a fine step of the table at
  the least to end a slip, or it would turn the slip round, and round
  again in the next. So no friction ever works for the slip it acts on.

  The nose touches a ball on the bed above its middle: its press along
  the line to the ball's middle is the push over that line's cosine, and
  it presses the ball into the slate by the line's sine; the friction up
  the nose lifts the ball. The slate bears that ('loadOf'), and the
  cloth rubs the harder for it ('ClothLaw'). A ball higher than the nose
  is pressed up by the same line, off the slate.

  Until taught the nets say nothing, and the law is a plain one: a
  spring that keeps a ball about 'LASTS' seconds, a damper of 'DAMPED'
  that alone would send one sliding in at 2 m/s back at nine tenths of its
  speed, and one grip both ways. With what the nose and the cloth rub off
  it, it comes back at 0.83.
  """

  #  The user has a ball about 10 ms in a cushion. How far that may be
  #  learned away from is a choice: a spring 1.4 times as stiff or as soft
  #  has it there 8.5 to 11.8 ms.
  LASTS = 0.01
  SPAN = 1.4
  DAMPED = 0.0442
  DAMPEST = 0.3
  LEAST_DAMPED = 0.005
  #  Choices all three: how deep a ball is as the damper is half of what it
  #  comes to, where the rubber is packed, and how hard it is then: hard
  #  enough at the softest and least damped the law may learn, and soft
  #  enough for the steps a cushion is played by. How high a ball hops that
  #  comes at more than 5 m/s hangs on the last two and on the slate
  #  ('SlateLaw.LASTS').
  SOFT = 0.0005
  PACKED = 0.015
  HARD = 9e5
  TIGHTEST = 0.6
  UP_GRIP = 0.14
  ALONG_GRIP = 0.14
  EASE = 0.01
  DEEP = 0.006

  def __init__(self, ) -> None:
    """The '__init__' method makes the two nets and the law's own
    numbers, each as the plain law has it."""
    nn.Module.__init__(self)
    self.springNet = denseNet(1, 8, 1)
    self.damperNet = denseNet(2, 16, 1)
    self.damperRaw = nn.Parameter(torch.tensor(logit(
      (self.DAMPED - self.LEAST_DAMPED)
      / (self.DAMPEST - self.LEAST_DAMPED))))
    self.upGripRaw = nn.Parameter(torch.tensor(
      logit(self.UP_GRIP / self.TIGHTEST)))
    self.alongGripRaw = nn.Parameter(torch.tensor(
      logit(self.ALONG_GRIP / self.TIGHTEST)))

  def upGrip(self, ) -> Tensor:
    """The 'upGrip' method returns the friction the nose gives against
    a slip up or down it, a share of its press."""
    return self.TIGHTEST * torch.sigmoid(self.upGripRaw)

  def alongGrip(self, ) -> Tensor:
    """The 'alongGrip' method returns the friction the nose gives
    against a slip along the cushion, a share of its press."""
    return self.TIGHTEST * torch.sigmoid(self.alongGripRaw)

  def plainStiffness(self, ) -> float:
    """The 'plainStiffness' method returns how stiff the spring is until
    taught, in newtons a metre: a ball turns round on it in 'LASTS'."""
    return MASS * (math.pi / self.LASTS) ** 2

  def stiffnessOf(self, depth: Tensor) -> Tensor:
    """The 'stiffnessOf' method returns how stiff the cushion's spring
    is with the ball 'depth' metres in, in newtons a metre; the harder
    one of rubber packed together is not in it ('packedOf')."""
    return self.plainStiffness() * timesOf(self.springNet,
                                           depth / self.DEEP, self.SPAN)

  def packedOf(self, depth: Tensor) -> Tensor:
    """The 'packedOf' method returns how far past 'PACKED' a ball 'depth'
    metres in has got, in metres: how far the harder spring is pressed."""
    return (depth - self.PACKED).clamp_min(0.0)

  def mostOf(self, depth: Tensor) -> Tensor:
    """The 'mostOf' method returns the hardest the cushion's springs push
    a ball 'depth' metres in whatever is learned, in newtons."""
    return self.plainStiffness() * self.SPAN * depth.clamp_min(0.0) + (
      self.HARD * self.packedOf(depth))

  def storedIn(self, depth: Tensor) -> Tensor:
    """The 'storedIn' method returns the energy the cushion's springs
    hold with a ball 'depth' metres in, in joules: what it took to
    press them so far, and what they have to give back. None for a ball
    not in the cushion."""
    sunk = depth.clamp_min(0.0)
    parts = 16
    held = torch.zeros_like(sunk)
    for part in range(parts):
      at = sunk * ((part + 0.5) / parts)
      held = held + self.stiffnessOf(at) * at
    return held * sunk / parts + 0.5 * self.HARD * self.packedOf(sunk) ** 2

  def dampingOf(self, depth: Tensor, rate: Tensor) -> Tensor:
    """The 'dampingOf' method returns how strong the cushion's damper
    is with the ball 'depth' metres in and sinking 'rate' m/s, as a
    share of what would stop the ball dead: nought as it first
    touches."""
    return self._pressedDamping(depth, rate) * depth / (depth + self.SOFT)

  def _pressedDamping(self, depth: Tensor, rate: Tensor) -> Tensor:
    """Returns what the net makes of the damper at 'depth' and 'rate',
    between 'LEAST_DAMPED' and 'DAMPEST': its share well in."""
    told = self.damperNet(torch.stack((depth / self.DEEP, rate), -1)
                          ).squeeze(-1)
    return self.LEAST_DAMPED + (self.DAMPEST - self.LEAST_DAMPED) * (
      torch.sigmoid(told + self.damperRaw))

  def ranges(self, ) -> dict[str, tuple[Tensor, float, float]]:
    """The 'ranges' method returns what each net makes of its numbers in
    play, with the least and the most it may make of them: at the depths
    and the rates balls coming square at 0.1 to 4.5 m/s, no deeper than
    'PACKED', go through on the plain spring ('wallShares')."""
    paces = pacesOf(self, 0.1, 4.5, 16).unsqueeze(-1)
    turn = (torch.arange(16).to(paces) + 0.5) * math.pi / 16.0
    depth = paces * self.LASTS / math.pi * torch.sin(turn)
    plain = self.plainStiffness()
    return {
      'spring': (self.stiffnessOf(depth), plain / self.SPAN,
                 plain * self.SPAN),
      'damper': (self._pressedDamping(depth, paces * torch.cos(turn)),
                 self.LEAST_DAMPED, self.DAMPEST)}

  def forces(self, ball: Tensor, depth: Tensor) -> Tensor:
    """The 'forces' method returns the forces on 'ball', 'depth' in the
    cushion, three along the last axis: the push off the cushion along
    the cloth, the nose's friction up the nose, and its friction along
    the cushion, in newtons. A ball not in the cushion feels none."""
    vt, vn, wt, wn, wz, *tail = ball.unbind(-1)
    sine, cosine, tangent, _ = lineOf(tail[0] if tail else None)
    #  How fast the ball sinks into the cushion: by going at it, and by
    #  rising or falling along the nose.
    rate = tangent * tail[1] - vn if tail else -vn
    sunk = depth.clamp_min(0.0)
    stiff = self.stiffnessOf(sunk)
    damper = 2.0 * self.dampingOf(sunk, rate) * torch.sqrt(stiff * MASS)
    if tail:
      #  The steeper the line, the less of the ball there is to stop along
      #  the cloth: its mass by the square of the cosine.
      damper = damper * (cosine / COSINE)
    push = stiff * sunk + self.HARD * self.packedOf(sunk) + damper * rate
    push = torch.where(depth > 0.0, push.clamp_min(0.0), 0.0)
    #  The slip of the ball's surface at the nose, up it and along the
    #  cushion, and the nose's press along the line to the ball's middle.
    up = vn * sine - RADIUS * wt
    up = up + tail[1] * cosine if tail else up
    along = vt + RADIUS * (wn * sine + wz * cosine)
    press = push / cosine
    upGrip, alongGrip = self.upGrip(), self.alongGrip()
    #  The slip that such a press's friction ends in one fine step: a
    #  friction moves a sphere's surface three and a half times as much as
    #  it moves the sphere.
    ends = 3.5 * torch.maximum(upGrip, alongGrip) * press * FINE / MASS
    held = press / torch.maximum(torch.sqrt(
      up * up + along * along + self.EASE * self.EASE), ends)
    return torch.stack((push, -upGrip * held * up,
                        -alongGrip * held * along), -1)

  @staticmethod
  def loadOf(forces: Tensor, height: Tensor = None) -> Tensor:
    """The 'loadOf' method returns what the slate would have to bear
    for a ball the cushion acts on with 'forces' to stay as high as it
    is, as a multiple of the ball's weight: its weight, the nose's
    press down along the line to a ball at 'height' (up, for one above
    the nose), less the lift of the friction up the nose. Below nought
    the ball is lifted: the slate only pushes ('SlateLaw')."""
    _, cosine, tangent, _ = lineOf(height)
    push, up = forces[..., 0], forces[..., 1]
    return 1.0 + (push * tangent - up * cosine) / (MASS * GRAVITY)
