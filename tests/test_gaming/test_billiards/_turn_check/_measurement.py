"""
Measurement is one thing that must hold, how far it was ever broken and
how often.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy


class Measurement:
  """
  Measurement is one line of what must hold: its 'name', the most a value
  may be, or with 'least' the least, 'limit' in 'unit'; and what was
  seen: the 'worst' value, at which 'lie' and moment, 'note' saying
  which joint or piece it was; how many 'frames' and 'turns' were looked
  at and how many of each broke it.
  """

  __slots__ = ('name', 'limit', 'unit', 'least', 'worst', 'lie', 'moment',
               'note', 'frames', 'turns', 'brokenFrames', 'brokenTurns')

  def __init__(self, name: str, limit: float, unit: str,
               least: bool) -> None:
    """The '__init__' method begins with nothing seen."""
    self.name, self.limit, self.unit = name, float(limit), unit
    self.least = True if least else False
    self.worst, self.lie, self.moment, self.note = None, None, None, ''
    self.frames = self.turns = self.brokenFrames = self.brokenTurns = 0

  def seen(self, lie: int, moments: object, values: object,
           notes: object = None) -> None:
    """The 'seen' method takes in the 'values' of one turn, of lie
    number 'lie', one a moment of 'moments'; 'notes' a word for each or
    one for all. No values, nothing seen."""
    values = numpy.atleast_1d(numpy.asarray(values, float))
    moments = numpy.atleast_1d(numpy.asarray(moments, float))
    if not len(values):
      return
    at = int(values.argmin() if self.least else values.argmax())
    value = float(values[at])
    over = values < self.limit if self.least else values > self.limit
    self.frames += len(values)
    self.turns += 1
    self.brokenFrames += int(over.sum())
    self.brokenTurns += 1 if over.any() else 0
    if (self.worst is None or (value < self.worst if self.least
                               else value > self.worst)):
      self.worst, self.lie = value, lie
      self.moment = float(moments[min(at, len(moments) - 1)])
      self.note = (notes if notes is None or isinstance(notes, str)
                   else notes[at]) or ''

  def holds(self, ) -> bool:
    """The 'holds' method tells whether nothing seen broke it; what was
    never seen does not hold."""
    return self.turns > 0 and self.brokenTurns == 0

  def row(self, ) -> dict:
    """The 'row' method returns it as plain values."""
    return {name: getattr(self, name) for name in self.__slots__}

  def said(self, ) -> str:
    """The 'said' method returns it as one line."""
    if self.worst is None:
      return '  ?  %-34s never met in these lies' % (self.name,)
    mark = 'ok ' if self.holds() else 'NOT'
    share = 100.0 * self.brokenFrames / self.frames
    return ('%s  %-34s %s%-7g worst %9.2f %-6s turns %3d/%-3d frames '
            '%5.1f%%  lie %d at %.2f s %s'
            % (mark, self.name, '>=' if self.least else '<=', self.limit,
               self.worst, self.unit, self.brokenTurns, self.turns, share,
               self.lie, self.moment, self.note))
