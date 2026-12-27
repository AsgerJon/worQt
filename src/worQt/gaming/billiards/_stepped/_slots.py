"""
The cushions of a keglebillard table and its holes, compiled: a cushion
cut away over each hole in a straight slot, so in pieces with ends, as
the balls of the stepped table meet it, and the holes they fall into. The
game's own, the research knowing only whole cushions: with the whole four
('SlotMeasures.pieces' four) every number here is its own, digit for
digit.

A piece ends in a cut square across the cushion. A ball meets it by the
law of the cushion, along the line to the piece's nearest place
('edgeOf'): beside the nose the nose, as anywhere along it; before the
nose's line, past the nose's end, that end, a point, from whichever way;
and over the slot, behind the line, the cut's own edge, as high as the
cushion's top is there, rising from the nose to the back ('CREST'). That
edge slopes, so it pushes a ball towards the table too, a little: were it
to push it only along the cushion, a ball could be lifted by it and let
down for nothing.

A ball whose middle is over a hole has no slate under it: it falls; one
that has fallen as low as it lies on the bed is in the hole ('overHole').
And at the back of the slot is the leather, where the rail begins, as high
as the cushion's top: a ball that touches it goes no further, and into the
hole ('leatherOf'); one that clears it is off the table, as over a whole
cushion.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._geometry import NEVER, fromNose
from ._heights import NoseLine, flies, lineOf, offOf
from ._lookahead import SOONEST, Foresight, justBefore
from ._measures import TableMeasures, cushionOf
from ._parts import TableBall, real

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})

#  How many pieces the cushions are in, whole and cut; and the holes.
WHOLE = 4
CUT = 6
HOLES = 6
#  Which part of a piece a ball is at: its nose, the nose's end, a point,
#  or the cut behind that.
NOSE = 0
TIP = 1
END = 2


@wp.struct
class SlotMeasures:
  """The slots and the holes, in metres: how many 'pieces' the cushions
  are in, 'WHOLE' without slots or 'CUT' with them; the slots' width along
  either cushion of a 'corner', and 'half' of a middle one's; the holes
  'radius' round, their middles as far 'behind' the nose lines."""
  pieces: wp.int32
  corner: real
  half: real
  radius: real
  behind: real


@wp.struct
class CushionEdge:
  """How a ball meets a piece of cushion: the level way off it, 'x' and
  'y', the 'line' to it, and how 'deep' the ball is in it along that way,
  below nought off it; how far its middle is from the place it meets it
  at, 'room'; how much 'steep'er than along a nose the push goes, which is
  one but at a cut; the 'side' the piece is of and which 'part' of it is
  met."""
  x: real
  y: real
  line: NoseLine
  deep: real
  room: real
  steep: real
  side: wp.int32
  part: wp.int32


@wp.func
def stretchOf(given: TableMeasures, slots: SlotMeasures,
              piece: int) -> wp.vec2d:
  """From where to where the piece numbered 'piece' goes along its
  cushion: the left one's two, foot first, the right one's, the foot's and
  the head's; without end where the cushions are whole."""
  if slots.pieces != CUT:
    return wp.vec2d(real(-NEVER), real(NEVER))
  if piece >= WHOLE:
    return wp.vec2d(slots.corner, given.WIDTH - slots.corner)
  if piece % 2 == 0:
    return wp.vec2d(slots.corner, real(0.5) * given.LENGTH - slots.half)
  return wp.vec2d(real(0.5) * given.LENGTH + slots.half,
                  given.LENGTH - slots.corner)


@wp.func
def sideOfPiece(slots: SlotMeasures, piece: int) -> int:
  """The cushion the piece numbered 'piece' is of."""
  if slots.pieces != CUT:
    return piece
  if piece >= WHOLE:
    return piece - 2
  return piece // 2


@wp.func
def edgeOf(given: TableMeasures, slots: SlotMeasures, piece: int,
           ball: TableBall, owed: wp.vec2d) -> CushionEdge:
  """How 'ball', what rounding owes its place 'owed', meets the piece of
  cushion numbered 'piece'."""
  edge = CushionEdge()
  edge.steep = real(1.0)
  side = sideOfPiece(slots, piece)
  stretch = stretchOf(given, slots, piece)
  edge.side = side
  way = cushionOf(side)
  off = fromNose(given, side, ball, owed)
  along = ball[1] + owed[1]
  if side >= 2:
    along = ball[0] + owed[0]
  if along >= stretch[0] and along <= stretch[1]:
    edge.x = way[0]
    edge.y = way[1]
    edge.line = lineOf(given, ball[7])
    edge.room = off
    edge.deep = edge.line.reach - given.HAIR - off
    return edge
  beside = along - wp.clamp(along, stretch[0], stretch[1])
  out = real(0.0)
  if off >= real(0.0):
    edge.part = TIP
    edge.line = lineOf(given, ball[7])
    edge.room = wp.sqrt(off * off + beside * beside)
    out = off / edge.room
    beside = beside / edge.room
    edge.deep = edge.line.reach - given.HAIR - edge.room
  else:
    edge.part = END
    #  The cut's edge is as high as the cushion's top is there, so a ball
    #  meets it as a nose it is that much lower at; and going along the
    #  cut it goes along a slope: the push leans off that by the 'out' it
    #  has towards the table.
    slope = (given.CREST - given.NOSE) / given.BACK
    line = lineOf(given, ball[7] + slope * wp.max(off, -given.BACK))
    out = -slope * line.tangent
    longer = wp.sqrt(real(1.0) + out * out)
    edge.room = wp.abs(beside)
    edge.steep = longer
    edge.deep = line.reach - given.HAIR - edge.room
    line.tangent = line.tangent / longer
    line.cosine = real(1.0) / wp.sqrt(real(1.0)
                                      + line.tangent * line.tangent)
    line.sine = line.tangent * line.cosine
    edge.line = line
    out = out / longer
    beside = wp.sign(beside) / longer
  edge.x = way[0] * out
  edge.y = way[1] * out
  if side < 2:
    edge.y = beside
  else:
    edge.x = beside
  return edge


@wp.func
def clearOf(given: TableMeasures, ball: TableBall) -> bool:
  """Whether 'ball' is further from every nose line than a ball reaches at
  any height: nothing of a cushion, a slot or a hole is at hand of it."""
  far = real(1.001) * given.RADIUS
  return (ball[0] > far and ball[0] < given.WIDTH - far and ball[1] > far
          and ball[1] < given.LENGTH - far)


@wp.func
def deepOf(given: TableMeasures, slots: SlotMeasures, ball: TableBall,
           owed: wp.vec2d) -> real:
  """How deep 'ball' is in the piece of cushion it is the deepest in, or
  the nearest to; below nought off them all."""
  worst = real(-NEVER)
  for piece in range(slots.pieces):
    worst = wp.max(worst, edgeOf(given, slots, piece, ball, owed).deep)
  return worst


@wp.func
def edgesAhead(given: TableMeasures, slots: SlotMeasures, ball: TableBall,
               owed: wp.vec2d, pull: real) -> Foresight:
  """What is coming of 'ball' and the pieces of cushion, as
  'cushionsAhead' has it of whole ones. A ball going by a piece's end may
  come at it from any way: there it counts by all its speed, and the nose
  it would meet further on is watched for too, it may come beside it
  within the step."""
  step = given.STEP
  seen = Foresight()
  seen.brief = given.FINE
  loose = flies(ball)
  whole = lineOf(given, ball[7])
  nearer = real(0.0)
  if loose:
    lowest = wp.max(wp.min(ball[7], ball[7] + (
      ball[8] - real(0.5) * given.GRAVITY * step) * step),
                    given.NOSE - given.RADIUS)
    nearer = lineOf(given, lowest).reach - whole.reach
  when = real(NEVER)
  fast = wp.sqrt(ball[2] * ball[2] + ball[3] * ball[3])
  for piece in range(slots.pieces):
    edge = edgeOf(given, slots, piece, ball, owed)
    line = edge.line
    room = -edge.deep
    into = -(ball[2] * edge.x + ball[3] * edge.y)
    if edge.part == NOSE:
      if room - nearer < (wp.max(into, real(0.0)) + pull * step) * step:
        seen.soon = 1
      into = into + line.tangent * ball[8]
      if loose and room < wp.max(into, real(0.0)) * given.FINE:
        seen.soon = 1
        seen.brief = given.FINE * (line.cosine / given.COSINE)
      if room > real(0.0) and into > real(0.0):
        when = wp.min(when, room / wp.max(into, real(1e-9)))
      continue
    if room - nearer < (fast + pull * step) * step:
      seen.soon = 1
    if loose and room < wp.max(into + line.tangent * ball[8], real(0.0)
                               ) * given.FINE:
      seen.brief = given.FINE * (line.cosine / given.COSINE)
    if edge.part == TIP:
      reach = line.reach - given.HAIR
      over = room * (edge.room + reach)
      cross = into * edge.room
      under = cross * cross - fast * fast * over
      if room > real(0.0) and cross > real(0.0) and under >= real(0.0):
        when = wp.min(when, over / wp.max(wp.sqrt(under) + cross,
                                          real(1e-12)))
      off = fromNose(given, edge.side, ball, owed) - reach
      way = cushionOf(edge.side)
      straight = -(ball[2] * way[0] + ball[3] * way[1])
      if off > real(0.0) and straight > real(0.0):
        when = wp.min(when, off / wp.max(straight, real(1e-9)))
    else:
      into = into + line.tangent * ball[8]
      if room > real(0.0) and into > real(0.0):
        when = wp.min(when, room / wp.max(into * edge.steep, real(1e-9)))
  seen.touch = justBefore(when, step)
  return seen


@wp.func
def holeOf(given: TableMeasures, slots: SlotMeasures,
           hole: int) -> wp.vec2d:
  """The middle of the hole numbered 'hole', as 'KegleTable.holes' has
  them."""
  x = -slots.behind
  if hole % 2 == 1:
    x = given.WIDTH + slots.behind
  if hole >= 4:
    return wp.vec2d(x, real(0.5) * given.LENGTH)
  if hole >= 2:
    return wp.vec2d(x, given.LENGTH + slots.behind)
  return wp.vec2d(x, -slots.behind)


@wp.func
def overHole(given: TableMeasures, slots: SlotMeasures,
             ball: TableBall) -> int:
  """The hole the middle of 'ball' is over, or -1."""
  if slots.pieces != CUT or offOf(given, ball):
    return -1
  mouth = slots.radius
  if ball[0] > mouth and ball[0] < given.WIDTH - mouth:
    return -1
  for h in range(HOLES):
    hole = holeOf(given, slots, h)
    dx = ball[0] - hole[0]
    dy = ball[1] - hole[1]
    if dx * dx + dy * dy <= slots.radius * slots.radius:
      return h
  return -1


@wp.func
def leatherOf(given: TableMeasures, slots: SlotMeasures,
              ball: TableBall) -> int:
  """The hole at the back of whose slot 'ball' touches the leather, or -1:
  an edge 'BACK' behind the nose line, as high as the cushion's top."""
  if slots.pieces != CUT or ball[7] >= given.CREST or offOf(given, ball):
    return -1
  acrossBehind = wp.max(-ball[0], ball[0] - given.WIDTH)
  alongBehind = wp.max(-ball[1], ball[1] - given.LENGTH)
  behind = wp.max(acrossBehind, alongBehind)
  if behind <= real(0.0):
    return -1
  over = wp.max(ball[7] + given.RADIUS - given.CREST, real(0.0))
  left = given.BACK - behind
  if left * left + over * over > given.RADIUS * given.RADIUS:
    return -1
  for h in range(HOLES):
    hole = holeOf(given, slots, h)
    dx = wp.abs(ball[0] - hole[0]) - slots.behind
    dy = wp.abs(ball[1] - hole[1])
    if h < 4:
      if dx < slots.corner and dy - slots.behind < slots.corner:
        return h
    elif acrossBehind > real(0.0) and dy < slots.half and (
        dx < real(0.5) * given.WIDTH):
      return h
  return -1


@wp.func
def holesAhead(given: TableMeasures, slots: SlotMeasures,
               ball: TableBall) -> real:
  """How long until the middle of 'ball' comes over a hole, at its speed
  now, and a hair past its edge; a whole step where that is not within
  one."""
  step = given.STEP
  if slots.pieces != CUT:
    return step
  fast = wp.sqrt(ball[2] * ball[2] + ball[3] * ball[3])
  far = slots.radius + fast * step
  if ball[0] > far and ball[0] < given.WIDTH - far:
    return step
  first = step
  for h in range(HOLES):
    hole = holeOf(given, slots, h)
    dx = ball[0] - hole[0]
    dy = ball[1] - hole[1]
    square = dx * dx + dy * dy
    cross = dx * ball[2] + dy * ball[3]
    over = square - slots.radius * slots.radius
    if square > far * far or over <= real(0.0) or cross >= real(0.0):
      continue
    under = cross * cross - fast * fast * over
    if under >= real(0.0):
      first = wp.min(first, over / wp.max(wp.sqrt(under) - cross,
                                          real(1e-12))
                     + real(0.5) * real(SOONEST))
  return first
