"""
The small pieces the laws are made of, compiled, as the research's
'_parts' has them: a net that tells one number, what such a net may make
of a plain number, and a length smooth at nought. 'real' is the kind of
number every kernel of the stepped table counts in.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})

real = wp.float64
#  A ball on the table: (x, y, vx, vy, wx, wy, wz, z, vz), 'z' the height
#  of its lowest point over where that is as it lies at rest on the cloth
#  and 'vz' its speed up; and as a law sees it along a line: (vt, vn, wt,
#  wn, wz, z, vz). The research tells a table without the last two as long
#  as every ball lies on the bed; here such balls have noughts there, and
#  nothing is worked out of a height that is nought.
TableBall = wp.types.vector(9, real)
SeenBall = wp.types.vector(7, real)
#  A change of a ball's speed and spin, along the table or along a line.
BallChange = wp.types.vector(5, real)


#  A net of one number is told in pieces ('NetShape'): how many numbers a
#  piece is, a power of its way each, and how far the pieces go, in what
#  the nets are asked by, m/s most of them: twice as fast as a ball ever
#  slips. Asked of more the net itself is worked out.
PIECE = 8
ASKED = 20.0


@wp.struct
class NetShape:
  """Where one small net's numbers lie and how it is built: 'first',
  the place of its first number among all the nets' numbers, layer
  after layer, each its weights row by row and then its biases;
  'inputs', one or two; 'width' of each of its 'layers' layers under
  the last, a row of theirs and of the last's laid out 'wide' long,
  the width filled up with noughts to whole fours; 'says', nought for
  a net whose last layer is nought throughout: it tells nought whatever
  it is asked, untaught, and is not worked out; and, for a net of one
  input, how many 'pieces' tell what 'timesOf' makes of it, 'PIECE'
  numbers each, the first at 'table', nought where it is worked out."""
  first: wp.int32
  inputs: wp.int32
  width: wp.int32
  wide: wp.int32
  layers: wp.int32
  says: wp.int32
  pieces: wp.int32
  table: wp.int32


@wp.func
def drawnIn(value: real) -> real:
  """The hyperbolic tangent of 'value', to the last digit of one: by
  one exponential, which is a good deal quicker than 'wp.tanh', and a
  net asks for dozens."""
  return real(1.0) - real(2.0) / (wp.exp(value + value) + real(1.0))


@wp.func
def summed(numbers: wp.array(dtype=real), at: int, wide: int,
           hidden: wp.array(dtype=real), here: int) -> real:
  """The 'wide' weights at 'at' times a layer's numbers, those at
  'here' in 'hidden', added up in four sums at once: one after another
  each would wait for the one before."""
  one = real(0.0)
  two = real(0.0)
  three = real(0.0)
  four = real(0.0)
  for j in range(0, wide, 4):
    one = one + numbers[at + j] * hidden[here + j]
    two = two + numbers[at + j + 1] * hidden[here + j + 1]
    three = three + numbers[at + j + 2] * hidden[here + j + 2]
    four = four + numbers[at + j + 3] * hidden[here + j + 3]
  return (one + two) + (three + four)


@wp.func
def told(net: NetShape, numbers: wp.array(dtype=real),
         hidden: wp.array(dtype=real), one: real, other: real) -> real:
  """What 'net' tells of 'one' and, asked of two, 'other': through its
  layers, each summed and drawn in by a hyperbolic tangent, to the one
  number of its last ('denseNet'). 'hidden' is room for the layers'
  numbers, twice as many as the widest net is 'wide'."""
  if net.says == 0:
    return real(0.0)
  width = net.width
  wide = net.wide
  at = net.first
  bias = at + width * net.inputs
  for i in range(width):
    total = numbers[bias + i] + numbers[at + i * net.inputs] * one
    if net.inputs == 2:
      total = total + numbers[at + i * net.inputs + 1] * other
    hidden[i] = drawnIn(total)
  at = bias + width
  here = int(0)
  for _ in range(net.layers - 1):
    there = wide - here
    bias = at + width * wide
    for i in range(width):
      hidden[there + i] = drawnIn(numbers[bias + i] + summed(
        numbers, at + i * wide, wide, hidden, here))
    at = bias + width
    here = there
  return numbers[at + wide] + summed(numbers, at, wide, hidden, here)


@wp.func
def timesOf(net: NetShape, numbers: wp.array(dtype=real),
            hidden: wp.array(dtype=real), asked: real, span: real) -> real:
  """How many times its plain number a law has where its 'net' of one
  input is 'asked': from one 'span'th to 'span' times, whatever the net
  says, and once where it says nothing. It comes from the net's pieces,
  the same to a last digit or two ('SteppedData'): the cloth asks three
  nets of every ball at every step, and worked out they are most of what a
  shot costs."""
  if net.says == 0:
    return real(1.0)
  if net.pieces > 0 and asked < real(ASKED):
    place = asked * (real(net.pieces) / real(ASKED))
    piece = int(place)
    way = real(2.0) * (place - real(piece)) - real(1.0)
    at = net.table + PIECE * piece
    out = numbers[at + 7]
    for power in range(6, -1, -1):
      out = out * way + numbers[at + power]
    return out
  return wp.exp(wp.log(span) * wp.tanh(told(net, numbers, hidden, asked,
                                            real(0.0))))


@wp.func
def lengthOf(x: real, y: real, z: real) -> real:
  """The length of 'x', 'y', 'z', smooth at nought."""
  return wp.sqrt(x * x + y * y + z * z + real(1e-18))


@wp.func
def sigmoid(value: real) -> real:
  """The share, between nought and one, 'value' stands for."""
  return real(1.0) / (real(1.0) + wp.exp(-value))
