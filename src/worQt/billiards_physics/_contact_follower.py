"""
ContactFollower follows a ball, or two, through one contact from its first
touch to its last.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from ._geometry import leanOf, seenAlong, turnedBack
from ._heights import BALL, SEEN, heightOf, lineOf, tilted, widened
from ._lookahead import briefer
from ._measures import GRAVITY, HAIR, MASS, RADIUS

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor

  from ._physics import Physics

#  The longest a ball is followed through a cushion, and two balls through
#  their meeting, in seconds.
LONGEST = 0.05
LONGEST_TOGETHER = 0.002


class ContactFollower:
  """
  ContactFollower follows balls through one contact alone, from the first
  touch to the last, by the forces and the steps of the table 'physics': no
  other ball, no cushion but the one, and no place on the table. It tells
  how they come out of it, and what they were given on the way.

  'throughCushion' takes balls through a cushion, 'throughMeeting' two and
  two through their meeting, 'throughLanding' balls that come down on the
  cloth. All the balls handed go at once, each until it is out: a ball's
  way through a cushion is a hundred steps, and a hundred balls take them as
  fast as one. What the numbers told are is said where they are asked for:
  'Physics.struck', 'Physics.parted' and 'Physics.landed', and the methods
  beside them. The impulses and the works are 'reckoned' only where they are
  asked for, and are None otherwise: a table that is taught needs neither.
  """

  __slots__ = ('__followed_physics__',)

  def __init__(self, physics: Physics) -> None:
    """The '__init__' method keeps the table 'physics'."""
    self.__followed_physics__ = physics

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  A CUSHION  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def throughCushion(self, inward: Tensor, fine: float,
                     reckoned: bool = False) -> tuple:
    """The 'throughCushion' method returns the balls 'inward' as they part
    from the cushion they are seen from and just touch; how long each was
    in it and how deep ('Physics.staysOf'); the impulses each took on the
    way ('Physics.impulsesOf') and the works done on it
    ('Physics.worksOf'), where they are 'reckoned': each followed 'fine'
    seconds at a time until it is out of the cushion again, 'LONGEST' at the
    most, or as many shorter steps for a ball in the air ('briefer'). Balls
    handed without heights are followed without them until the slate no
    longer holds one."""
    physics = self.__followed_physics__
    ball, width = inward, inward.shape[-1]
    depth = torch.zeros_like(inward[..., 0])
    out = inward[..., 1] >= 0.0
    if heightOf(inward, SEEN) is not None:
      out = lineOf(inward[..., 5])[2] * inward[..., 6] <= inward[..., 1]
    lasts, deepest = torch.zeros_like(depth), torch.zeros_like(depth)
    still = torch.zeros_like(inward[..., 0:2])
    impulses, works = None, None
    for _ in range(max(int(round(LONGEST / fine)), 1)):
      if bool(out.all()):
        break
      span = briefer(heightOf(ball, SEEN), fine)
      kick, forces = physics.kickOf(ball, depth, span)
      kicked = ball + kick
      load = physics.cushion.loadOf(forces, heightOf(ball, SEEN))
      if heightOf(ball, SEEN) is None and not bool(
          physics.slate.holds(load).all()):
        ball, kicked = widened(ball, SEEN), widened(kicked, SEEN)
      after, floor, raised = physics.borne(torch.cat((still, kicked), -1),
                                           load, span)
      after = after[..., 2:]
      if reckoned:
        took, did = _givenAtNose(ball, kicked, after, forces, floor, raised,
                                 span, width > SEEN)
        impulses = _summed(impulses, took, out)
        works = _summed(works, did, out)
      sunk = depth - 0.5 * (ball[..., 1] + after[..., 1]) * span
      if after.shape[-1] > SEEN:
        #  As a ball rises or falls it touches nearer the nose or farther.
        sunk = sunk + (lineOf(after[..., 5])[3] - lineOf(ball[..., 5])[3])
      ball = torch.where(out.unsqueeze(-1), ball, after)
      #  Of the step it comes out in a ball is in the cushion until it has
      #  gone as far as it was deep.
      share = torch.where(sunk < 0.0, depth / (depth - sunk).clamp_min(
        1e-12), 1.0)
      lasts = lasts + torch.where(out, 0.0, share * span)
      depth = torch.where(out, depth, sunk)
      deepest = torch.maximum(deepest, depth)
      out = out | (sunk < 0.0)
    if reckoned and impulses is None:
      wide = width > SEEN
      impulses = inward.new_zeros(*depth.shape, 11 if wide else 6)
      works = inward.new_zeros(*depth.shape, 4 if wide else 3)
    return (ball[..., :width], torch.stack((lasts, deepest), -1), impulses,
            works)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  A MEETING  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def throughMeeting(self, one: Tensor, other: Tensor, finest: float,
                     reckoned: bool = False) -> tuple:
    """The 'throughMeeting' method returns the balls 'one' and 'other' as
    they part from the meeting they are seen in, just touching, seen along
    the line they were handed along; the level line of their middles as they
    part ('Physics.metLineOf'); the impulses of the meeting
    ('Physics.metImpulsesOf') and the works ('Physics.metWorksOf'), where
    they are 'reckoned': the two followed 'finest' seconds at a time until
    they are apart again, 'LONGEST_TOGETHER' at the most. As they go past
    each other the line of their middles turns, a degree at a hard thin
    hit, and they push and rub each other along it as it is at every step.
    Balls handed without heights are followed without them until the slate
    no longer holds one."""
    physics = self.__followed_physics__
    first, second, width = one, other, one.shape[-1]
    overlap = torch.zeros_like(one[..., 0])
    #  The line now, across the one the balls were handed along and along
    #  it.
    way = torch.zeros_like(overlap), torch.ones_like(overlap)
    lean = leanOf(first, second, overlap)
    out = tilted(one, lean)[..., 1] - tilted(other, lean)[..., 1] <= 0.0
    still = one.new_zeros(2, *overlap.shape, 2)
    impulses, works = None, None
    for _ in range(max(int(round(LONGEST_TOGETHER / finest)), 1)):
      if bool(out.all()):
        break
      lean = leanOf(first, second, overlap)
      a, b, forces = physics.kicksOf(first, second, overlap, finest, lean)
      a, b = first + a, second + b
      down, lifted = physics.collision.loadsOf(forces, lean)
      load = torch.stack((down, lifted))
      if lean is None and not bool(physics.slate.holds(load).all()):
        first, second = widened(first, SEEN), widened(second, SEEN)
        a, b = widened(a, SEEN), widened(b, SEEN)
      after, floor, raised = physics.borne(torch.cat((still, torch.stack(
        (a, b))), -1), load, finest)
      ra, rb = after[..., 2:]
      closing = 0.5 * (first + ra) - 0.5 * (second + rb)
      if reckoned:
        took, did = _givenBetween(
          (first, a, ra, floor[0], raised[0]),
          (second, b, rb, floor[1], raised[1]),
          forces, lean, way, finest, width > SEEN)
        impulses = _summed(impulses, took, out)
        works = _summed(works, did, out)
      sunk = _sunkOn(overlap, closing, lean, finest)
      turned = _lineAfter(overlap, closing, lean, finest)
      keep = out.unsqueeze(-1)
      first = torch.where(keep, first, seenAlong(ra, *turned))
      second = torch.where(keep, second, seenAlong(rb, *turned))
      way = tuple(torch.where(out, was, now) for was, now in zip(
        way, _asHanded(*turned, way)))
      overlap = torch.where(out, overlap, sunk)
      out = out | (sunk < 0.0)
    if reckoned and impulses is None:
      wide = width > SEEN
      impulses = one.new_zeros(*overlap.shape, 16 if wide else 9)
      works = one.new_zeros(*overlap.shape, 3 if wide else 2)
    return (turnedBack(first, *way)[..., :width],
            turnedBack(second, *way)[..., :width], torch.stack(way, -1),
            impulses, works)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  A LANDING  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def throughLanding(self, balls: Tensor, fine: float) -> tuple:
    """The 'throughLanding' method returns 'balls' as they leave the cloth
    they come down on, or lie on it; the impulses each took on the way
    ('Physics.landImpulsesOf'); and the works ('Physics.landWorksOf'): each
    followed 'fine' seconds at a time, 'LONGEST' at the most. Balls handed
    without their heights lie on the bed already, and raise; so does one
    still in the air over the cloth it is to come down on."""
    physics = self.__followed_physics__
    height = heightOf(balls, BALL)
    if height is None:
      raise ValueError('a ball told without its height does not land')
    out = balls[..., 8] >= 0.0
    if bool((~out & (height > physics.slate.sink)).any()):
      raise ValueError('a ball in the air is played down to the cloth '
                       'before it lands')
    impulses = balls.new_zeros(*balls.shape[:-1], 3)
    works = balls.new_zeros(*balls.shape[:-1], 2)
    load = torch.ones_like(balls[..., 0])
    for _ in range(max(int(round(LONGEST / fine)), 1)):
      if bool(out.all()):
        break
      after, floor, raised = physics.borne(balls, load, fine)
      mean = 0.5 * (balls + after)
      after = torch.cat((after[..., 0:2] + mean[..., 2:4] * fine,
                         after[..., 2:]), -1)
      rubbed = MASS * (after[..., 2:4] - balls[..., 2:4])
      _, _, vx, vy, wx, wy, *_ = mean.unbind(-1)
      took = torch.cat(((floor * MASS * GRAVITY * fine).unsqueeze(-1),
                        rubbed), -1)
      did = torch.stack((raised, rubbed[..., 0] * (vx - RADIUS * wy)
                         + rubbed[..., 1] * (vy + RADIUS * wx)), -1)
      impulses = _summed(impulses, took, out)
      works = _summed(works, did, out)
      balls = torch.where(out.unsqueeze(-1), balls, after)
      height, rising = balls[..., 7], balls[..., 8]
      out = out | ((height >= physics.slate.sink) & (rising > 0.0)) | (
        (height == 0.0) & (rising == 0.0))
    return balls, impulses, works


def _summed(told: Tensor | None, more: Tensor, out: Tensor) -> Tensor:
  """Returns what was 'told' so far and 'more', a row of numbers to each
  ball, but for the balls that are 'out'; None is nothing so far."""
  more = torch.where(out.unsqueeze(-1), 0.0, more)
  return more if told is None else told + more


def _givenAtNose(ball: Tensor, kicked: Tensor, after: Tensor, forces: Tensor,
                 floor: Tensor, raised: Tensor, seconds: float | Tensor,
                 wide: bool) -> tuple[Tensor, Tensor]:
  """Returns what a step of 'seconds' in a cushion gave 'ball': the
  impulses as 'Physics.impulsesOf' lists them and the works as
  'Physics.worksOf' does, those of a ball told with its height where it is
  'wide'. The nose gave it 'forces' and made it 'kicked'; the slate pushed
  it by 'floor' weights, did the work 'raised' by it, and left it as it is
  'after'."""
  slate = MASS * (after[..., 0:2] - kicked[..., 0:2])
  push, up, along = forces.unbind(-1)
  sine, cosine, tangent, _ = lineOf(heightOf(ball, SEEN))
  took = [push / cosine * seconds, up * seconds, along * seconds,
          floor * MASS * GRAVITY * seconds, slate[..., 1], slate[..., 0]]
  if wide:
    took += [(push + sine * up) * seconds,
             (cosine * up - tangent * push) * seconds,
             sine * along * seconds, cosine * along * seconds,
             torch.full_like(push, MASS * GRAVITY) * seconds]
  #  The work of a force over the step: the force times the way its
  #  touching point goes, at the mean of its speed before and after.
  vt, vn, wt, wn, wz, *tail = (0.5 * (ball + after)).unbind(-1)
  off, rose = vn, vn * sine - RADIUS * wt
  if tail:
    off, rose = vn - tangent * tail[1], rose + tail[1] * cosine
  did = [push * off * seconds,
         (up * rose + along * (vt + RADIUS * (
           wn * sine + wz * cosine))) * seconds,
         slate[..., 1] * (vn + RADIUS * wt) + slate[..., 0] * (
           vt - RADIUS * wn)]
  return (torch.stack(took, -1),
          torch.stack(did + [raised] if wide else did, -1))


def _givenBetween(one: tuple, other: tuple, forces: Tensor,
                  lean: tuple | None, way: tuple, seconds: float,
                  wide: bool) -> tuple[Tensor, Tensor]:
  """Returns what a step of 'seconds' together gave two balls: the impulses
  as 'Physics.metImpulsesOf' lists them and the works as
  'Physics.metWorksOf' does, those of balls told with their heights where
  they are 'wide'. Of 'one' and of the 'other' is told how it was as the
  step began, how the 'forces' between them left it, how the slate did, by
  how many weights that pushed and the work it did; 'lean' is how the line
  of their middles leans and 'way' the level line under it."""
  first, kickedOne, leftOne, floorOne, raisedOne = one
  second, kickedOther, leftOther, floorOther, raisedOther = other
  across, push, up = forces.unbind(-1)
  took = [(across * seconds, push * seconds, up * seconds)]
  for left, kicked in ((leftOne, kickedOne), (leftOther, kickedOther)):
    rubbed = MASS * (left[..., 0:2] - kicked[..., 0:2])
    took.append(_asHanded(rubbed[..., 0], rubbed[..., 1], way))
  took.append(tuple(floor * MASS * GRAVITY * seconds
                    for floor in (floorOne, floorOther)))
  if wide:
    sine, cosine = lean
    took += [
      _asHanded(across * seconds, (cosine * push - sine * up) * seconds,
                way), ((sine * push + cosine * up) * seconds,),
      _asHanded(-up * seconds, -sine * across * seconds, way),
      (cosine * across * seconds,
       torch.full_like(push, MASS * GRAVITY * seconds))]
  #  The work of a force over the step: the force times the way the two
  #  touching points go past or towards each other, at the mean of their
  #  speeds before and after.
  a = tilted(0.5 * (first + leftOne), lean)
  b = tilted(0.5 * (second + leftOther), lean)
  slid = a[..., 0] - b[..., 0] - RADIUS * (a[..., 4] + b[..., 4])
  rose = RADIUS * (a[..., 2] + b[..., 2])
  if a.shape[-1] > SEEN:
    rose = rose + a[..., 6] - b[..., 6]
  did = [-push * (a[..., 1] - b[..., 1]) * seconds,
         -(across * slid + up * rose) * seconds]
  return (torch.stack([each for group in took for each in group], -1),
          torch.stack(did + [raisedOne + raisedOther] if wide else did, -1))


def _asHanded(across: Tensor, along: Tensor, way: tuple) -> tuple:
  """Returns what points 'across' and 'along' the line of two balls'
  middles as it is now, 'way' as the balls were handed, across and along
  the line they were handed along."""
  aside, ahead = way
  return across * ahead + along * aside, along * ahead - across * aside


def _sunkOn(overlap: Tensor, closing: Tensor, lean: tuple | None,
            seconds: float) -> Tensor:
  """Returns how far two balls 'overlap' into each other are after
  'seconds' in which the first moves by the other as 'closing' has it: as
  much further as they close along the line of their middles, less what
  going past each other square to it takes them apart."""
  told = tilted(closing, lean)
  past = told[..., 0] ** 2
  if told.shape[-1] > SEEN:
    past = past + told[..., 6] ** 2
  return overlap + told[..., 1] * seconds - past * (
    seconds * seconds / (4.0 * RADIUS))


def _lineAfter(overlap: Tensor, closing: Tensor, lean: tuple | None,
               seconds: float) -> tuple[Tensor, Tensor]:
  """Returns the level line of the middles of two balls after 'seconds',
  across the one it is as they begin and along it: the two are 'overlap'
  into each other, and the first moves by the other as 'closing' has it."""
  level = 2.0 * RADIUS - HAIR - overlap
  level = level if lean is None else level * lean[1]
  across = -closing[..., 0] * seconds
  along = level - closing[..., 1] * seconds
  far = torch.sqrt(across * across + along * along)
  return across / far, along / far
