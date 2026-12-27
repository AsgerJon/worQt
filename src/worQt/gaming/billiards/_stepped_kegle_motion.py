"""
SteppedKegleMotion moves keglebillard's balls and pins together by the
stepped table: the research's laws for the balls, the pins' own for the
pins.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from ._kegle_pin import KeglePin
from ._kegle_pins import PinContacts, PinField
from ._kegle_table import KegleTable
from ._stepped_kegle_tables import SteppedKegleTables
from ._stepped_motion import SteppedMotion

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._carom_table import Ball
  from ._stepped_data import SteppedData


class SteppedKegleMotion:
  """
  SteppedKegleMotion moves keglebillard's balls and pins together on its
  'table' as 'KegleMotion' does, by the other engine ('SteppedMotion', the
  user: "expand the simulation to cover the kegler game as well"): the
  balls by the laws the stepped table 'motion' was taught, not one of their
  numbers changed, the pins shaped as 'shape' and meeting things as
  'contacts' has it, as they do on the game's own; compiled in one kernel,
  on one clock ('_stepped._kegle_play').

  What the balls' laws did not know is worked out from what they say. The
  cushions are cut away over the pockets in straight slots
  ('KegleTable.pockets'): beside a slot a cushion pushes as anywhere, and
  its end as a nose does, along the line from it to the ball, at whatever
  height the ball comes ('_stepped._slots'). A ball whose middle comes over
  a hole falls, and is in it, a 'Touch' of kind 'pocket', once it is as low
  as the cloth, on it at once; one flying over goes on. One that touches the
  leather at the back of a slot is in the hole; one higher than that is off
  the table, a 'Touch' of kind 'off'. Either is laid aside, where
  'KegleTable.pocketOf' tells which hole, or that it was none.

  A pin pushes a ball along the line between them, up and down too, so a
  ball hops over a lying pin, lands on one, or flies over one standing. A
  ball weighs what the stepped table has it weigh, 210 g, where the game's
  own engine has the pins meet one of 207; the springs between them are
  made to it, so they last as long and give back as much ('PinContacts').
  A pin evaporates as it flies over a cushion, stays where it falls, and
  sleeps, all as there; over a hole it lies as on the cloth.

  A shot ends as its balls rest. One may come to rest up on fallen pins:
  it is left there, 'Ball.z' above nought; whoever takes the pins up lays
  it down.

  Two are equal when their table, motion, shape and contacts are.
  """

  __slots__ = ('table', 'motion', 'shape', 'contacts')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, table: KegleTable = None, motion: SteppedMotion = None,
               shape: KeglePin = None, contacts: PinContacts = None) -> None:
    """The '__init__' method keeps the keglebillard 'table', the stepped
    'motion' of the carom table it is drilled from, and the pins' 'shape'
    and 'contacts': those the game has, of each not given. A motion that is
    no stepped one raises, and so does one on another carom table."""
    table = KegleTable() if table is None else table
    motion = SteppedMotion() if motion is None else motion
    if not isinstance(motion, SteppedMotion):
      raise TypeError("a 'SteppedKegleMotion' plays by a 'SteppedMotion', "
                      'not by %r' % (motion,))
    if motion.table != table.table:
      raise ValueError('the balls move on %r, and the pockets are drilled '
                       'into %r' % (motion.table, table.table))
    self.table = table
    self.motion = motion
    self.shape = KeglePin() if shape is None else shape
    self.contacts = PinContacts() if contacts is None else contacts

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  Python API   # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __eq__(self, other: object) -> bool:
    """The '__eq__' method tells whether 'other' moves the same balls and
    pins the same way."""
    if not isinstance(other, SteppedKegleMotion):
      return NotImplemented
    return self._fields() == other._fields()

  def __hash__(self, ) -> int:
    """The '__hash__' method returns the same for equal motions."""
    return hash(self._fields())

  def __reduce__(self, ) -> tuple:
    """Lets the motion be handed to another process."""
    return SteppedKegleMotion, self._fields()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def data(self, ) -> SteppedData:
    """The 'data' method returns the numbers the balls are played by."""
    return self.motion.data()

  def fieldOf(self, numbers: tuple = None) -> PinField:
    """The 'fieldOf' method returns the pins 'numbers', all five if
    'None', standing on their spots, asleep."""
    return PinField(self.table, numbers, self.shape, self.contacts)

  def played(self, balls: tuple[Ball, ...], field: PinField,
             seconds: float) -> tuple[tuple[Ball, ...], tuple]:
    """The 'played' method returns 'balls' as they are 'seconds' later, or
    once they rest, the pins of 'field' moved on with them, and the
    contacts that began meanwhile, in the order they began, each a 'Touch'
    once, one there as they are struck among them. Whoever plays a shot a
    piece at a time hands balls and field on as they came."""
    tables = SteppedKegleTables(self.data(), (tuple(balls),), (field,),
                                seconds, True)
    log = []
    while not tables.over():
      tables.run()
      log.extend(touch for _, touch in tables.touches())
    tables.raised(0, field)
    return tables.balls(), tuple(log)

  def resting(self, balls: tuple[Ball, ...], field: PinField) -> bool:
    """The 'resting' method tells whether every ball of 'balls' is still,
    pushed by nothing the cloth does not hold it against, or gone from the
    table, and no pin of 'field' moves that still matters: as a shot
    ends."""
    tables = SteppedKegleTables(self.data(), (tuple(balls),), (field,), 0.0,
                                True)
    tables.run()
    return tables.rests()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _fields(self, ) -> tuple:
    """Returns what the motion is made of, in order."""
    return self.table, self.motion, self.shape, self.contacts
