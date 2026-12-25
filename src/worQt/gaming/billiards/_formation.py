"""
Formation is a three-cushion opening drawn from nine spots, as the
Korean PBA tour draws it for a match.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from random import Random
  from typing import Self

  from ._carom_table import Ball, CaromTable

#  The spots each ball's place is drawn from, as the tour numbers them:
#  the breaker's ball on the head string, the other player's across the
#  middle of the table, red on the foot string.
ROWS = ((1, 2, 3), (4, 5, 6), (7, 8, 9))
#  The formation the user showed from a Korean broadcast, a player about
#  to open her match (tmp/billards_initial_shot.png, measured): the
#  breaker's ball on the head spot, the other player's across the
#  middle on the breaker's left, 175 mm off the middle line in the
#  picture, red on the foot spot. The tours tell the formation of an
#  event beforehand and draw only for their last rounds; this is the
#  one told unless another is.
TOLD = (2, 4, 8)


class Formation:
  """
  Formation is a three-cushion opening drawn from nine spots (the user:
  "from Korean broadcasts, I have seen a frankly more compelling initial
  shot. Please investigate and make that be the default"). So the PBA
  and LPBA tours of Korea open: nine spots lie on the table, three on
  the head string, three across its middle and three on the foot
  string, numbered 1 to 9 as the breaker sees them from the head, each
  three from his left to his right; before a match one spot of each
  three is drawn, the first for the breaker's ball, white, the second
  for the other player's, the third for red, and that formation opens
  every set of the match. It is told by its numbers, '3-4-8'. The
  breaker may strike either ball first: the rule of the fixed opening,
  red first, is not the tour's.

  Twenty-seven formations there are, each as likely ('drawn'). A
  formation is its three numbers, 'head', 'middle' and 'foot'; it is
  laid on a table by 'ballsOn', the spots where 'placesOn' says: the
  middle spot of each three on the long middle line, the head spot,
  the middle spot and the foot spot, the others 'CaromTable.apart'
  either side of it, as the two the FFB already has beside the head
  spot. That measure is an assumption: the tour's own pictures show the
  spots so, its rule book was not found. Found: the draw, one spot of
  each three, the numbering, that a formation holds for the match, and
  that either ball may be struck first (thebilliards.kr, 2023-08, on
  the team league's '3-4-8'; a Korean player's notes on the tour's
  rules with its pictures). The user's own picture of a broadcast
  bears the spots out: the ball beside the middle line lies 175 mm off
  it. The tours tell an event's formation beforehand, drawing only for
  the last rounds: 'told' is the formation of that picture, 'TOLD'.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('__formation_numbers__',)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, head: int, middle: int, foot: int) -> None:
    """The '__init__' method keeps the spots drawn: 'head', 1 to 3, the
    breaker's ball's; 'middle', 4 to 6, the other player's; 'foot', 7
    to 9, red's. A number of another three raises."""
    numbers = (head, middle, foot)
    for number, row in zip(numbers, ROWS):
      if number not in row:
        raise ValueError('a formation is a spot of each of %r, not %r'
                         % (ROWS, numbers))
    self.__formation_numbers__ = tuple(int(number) for number in numbers)

  @classmethod
  def drawn(cls, rng: Random) -> Self:
    """The 'drawn' method returns a formation drawn with 'rng', one
    spot of each three, every one of the twenty-seven as likely."""
    return cls(*(rng.choice(row) for row in ROWS))

  @classmethod
  def told(cls, ) -> Self:
    """The 'told' method returns the formation an opening is laid as
    where none is drawn: 'TOLD', the one the user showed from a Korean
    broadcast."""
    return cls(*TOLD)

  @classmethod
  def every(cls, ) -> tuple:
    """The 'every' method returns the twenty-seven formations, in the
    order of their numbers."""
    return tuple(cls(head, middle, foot) for head in ROWS[0]
                 for middle in ROWS[1] for foot in ROWS[2])

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PYTHON API   # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __eq__(self, other: object) -> bool:
    """Formations of the same three spots are the same."""
    if not isinstance(other, Formation):
      return NotImplemented
    return self.__formation_numbers__ == other.__formation_numbers__

  def __hash__(self, ) -> int:
    return hash(self.__formation_numbers__)

  def __repr__(self, ) -> str:
    return 'Formation(%d, %d, %d)' % self.__formation_numbers__

  def __reduce__(self, ) -> tuple:
    """A formation goes to another process as its three numbers."""
    return Formation, self.__formation_numbers__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def numbers(self, ) -> tuple[int, int, int]:
    """The 'numbers' method returns the three spots drawn: the
    breaker's ball's, the other player's, red's."""
    return self.__formation_numbers__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def said(self, ) -> str:
    """The 'said' method returns the formation as the tour tells it,
    its three numbers: '3-4-8'."""
    return '%d-%d-%d' % self.__formation_numbers__

  def placesOn(self, table: CaromTable) -> tuple:
    """The 'placesOn' method returns where the three spots drawn are on
    'table', each 'x' and 'y': the breaker's ball's, the other
    player's, red's ('spotOn')."""
    return tuple(self.spotOn(table, number)
                 for number in self.__formation_numbers__)

  def ballsOn(self, table: CaromTable, cue: str) -> tuple[Ball, ...]:
    """The 'ballsOn' method returns the balls, 'white', 'yellow' and
    'red', laid on 'table' as the formation has them for the breaker
    playing the ball 'cue': that ball on the head string's spot, the
    other player's on the middle's, red on the foot string's; each
    turned its own way, as a hand put it there. A cue ball neither
    white nor yellow raises."""
    if cue not in ('white', 'yellow'):
      raise ValueError("the breaker plays 'white' or 'yellow', not %r"
                       % (cue,))
    other = 'yellow' if cue == 'white' else 'white'
    head, middle, foot = self.placesOn(table)
    return table.laid({cue: head, other: middle, 'red': foot})

  @staticmethod
  def spotOn(table: CaromTable, number: int) -> tuple[float, float]:
    """The 'spotOn' method returns where spot 'number' of the nine is
    on 'table', as the tour numbers them, the breaker standing at the
    head facing the foot: 1, 2 and 3 on the head string from his left,
    the table's larger 'x', to his right; 4, 5 and 6 across the middle
    of the table; 7, 8 and 9 on the foot string. Another number
    raises."""
    if number not in range(1, 10):
      raise ValueError('the spots are numbered 1 to 9, not %r'
                       % (number,))
    row, column = divmod(number - 1, 3)
    along = (0.75, 0.5, 0.25)[row] * table.length
    return 0.5 * table.width + (1 - column) * table.apart, along
