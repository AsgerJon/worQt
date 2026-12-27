"""
Livery is the colours of a game: of its cloth and cushions, of each ball
and its marks, and of keglebillard's pins and their rings.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import re

from ._colour_sums import apartOf, mixedOf

#  The games, each with a livery of its own: three-cushion and
#  keglebillard.
GAMES = ('carom', 'kegler')
#  The things a livery colours, each with two colours, as they were made,
#  '#rrggbb': the table's cloth and cushions; a ball and its marks, by
#  the ball's name in the game, keglebillard's 'yellow' its marked white;
#  a pin and the rings round its waist. Cushions made in no colour of
#  their own are clothed as the bed; keglebillard's white carries no
#  marks, and so has no second colour.
_MADE = {
  'carom': {'table': ('#1593d2', None),
            'white': ('#f2ecd9', '#0e0e0e'),
            'yellow': ('#f5b21b', '#0e0e0e'),
            'red': ('#c4141b', '#0e0e0e')},
  'kegler': {'table': ('#12b3bf', None),
             'white': ('#f2ecd9', None),
             'yellow': ('#f2ecd9', '#0e0e0e'),
             'red': ('#c4141b', '#0e0e0e'),
             'pins': ('#dcbf92', '#5a3a20')},
}
#  What the cloth each game was made with throws back up on the balls,
#  and how much paler than itself any other does: the share of the way
#  to white, about what those two are.
_BOUNCES = {'carom': '#3fb4ea', 'kegler': '#3fd2dc'}
_PALER = 0.3
#  What is drawn in another colour where it is flat, a map, a disc or a
#  trail, till one is chosen for it, as it always was: a red ball brighter
#  than the ball itself, which a lamp lights; and keglebillard's marked
#  white a pale grey, to be told from the white. One of the two whites
#  given another colour, the marked one is kept this far from the other to
#  the eye ('farOf').
_FACES = {'red': '#e0262d'}
_MARKED = '#cfcfcf'
_APART = 40.0
#  What can be made to glow, in its second colour.
_GLOWING = ('pins',)
_COLOUR = re.compile('#[0-9a-f]{6}')


class Livery:
  """
  Livery is all the colours of a 'game', one of 'GAMES' (the user:
  "There should be *one* menu for all colours for each game ... primary
  would be the colour of cloth, secondary be cushions; ball/mark;
  pin/collar rings"). It colours the game's 'things': 'table', the balls
  'white', 'yellow' and 'red' by their names in the rules, whatever they
  are coloured, and in keglebillard 'pins'. Each has a primary colour,
  'primaryOf', cloth, ball or pin, and a secondary one, 'secondaryOf',
  cushions, marks or rings, each '#rrggbb'.

  As made with nothing said a game has the colours it always had; a
  colour chosen is chosen even where it is the one made ('isMade'). A
  cushion given no colour of its own goes with the cloth, whatever that
  is made ('secondaryFollows'). Keglebillard's white carries no marks,
  which tells it from the marked one, there named 'yellow': it has no
  secondary colour ('hasSecondary'), and asking for it raises. The rings
  of the pins may glow in their colour (the user: "Let them be optionally
  glowing with some colour. Visual only"): 'glows'.

  A livery is never changed: 'withPrimary', 'withSecondary', 'withGlow'
  and 'asMade' each return another. 'saved' and 'fromSaved' write it as
  plain values and read it back; 'withOlderBalls' and 'withOlderTable'
  take over what was kept of the colours before there were liveries.
  What is no game, thing, colour or livery raises a 'ValueError'.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('__livery_game__', '__livery_firsts__',
               '__livery_seconds__', '__livery_glowing__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, game: str = 'carom', primaries: dict = None,
               secondaries: dict = None, glowing: list = None) -> None:
    """The '__init__' method takes the colours chosen for 'game', each
    by its thing: the 'primaries' and the 'secondaries'; and the things
    'glowing'. A thing not named is as it was made; a game, a thing or a
    colour there is none of, or a thing that cannot glow, raises a
    'ValueError'."""
    if game not in GAMES:
      raise ValueError('the games are %s, not %r' % (
        ', '.join(GAMES), game))
    self.__livery_game__ = game
    firsts, seconds = {}, {}
    for thing, colour in (primaries or {}).items():
      self._made(thing)
      firsts[thing] = _colour(colour)
    for thing, colour in (secondaries or {}).items():
      if not self.hasSecondary(thing):
        raise ValueError('%s in %s has no second colour' % (thing, game))
      seconds[thing] = _colour(colour)
    for thing in glowing or ():
      if not self.canGlow(thing):
        raise ValueError('%s in %s cannot glow' % (thing, game))
    self.__livery_firsts__ = firsts
    self.__livery_seconds__ = seconds
    self.__livery_glowing__ = tuple(sorted(set(glowing or ())))

  @classmethod
  def fromSaved(cls, saved: object) -> Livery:
    """The 'fromSaved' method returns the livery 'saved' wrote; anything
    else raises a 'ValueError'."""
    if not isinstance(saved, list) or len(saved) not in (3, 4) or not (
        isinstance(saved[1], dict) and isinstance(saved[2], dict)
        and all(isinstance(each, list) for each in saved[3:])):
      raise ValueError('%r is no saved livery' % (saved,))
    return cls(*saved)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PYTHON API   # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __eq__(self, other: object) -> bool:
    """The '__eq__' method tells whether 'other' colours the same game
    the same."""
    if not isinstance(other, Livery):
      return NotImplemented
    return True if self.saved() == other.saved() else False

  def __hash__(self, ) -> int:
    """The '__hash__' method returns the same for liveries alike."""
    return hash((self.game(), tuple(sorted(self.__livery_firsts__.items())),
                 tuple(sorted(self.__livery_seconds__.items())),
                 self.__livery_glowing__))

  def __repr__(self, ) -> str:
    """The '__repr__' method returns the livery as it would be made."""
    return 'Livery(%s)' % ', '.join(repr(each) for each in self.saved())

  def __reduce__(self, ) -> tuple:
    """Lets a livery be handed to another process, as its values."""
    return Livery, tuple(self.saved())

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def game(self, ) -> str:
    """The 'game' method returns the game coloured, one of 'GAMES'."""
    return self.__livery_game__

  def things(self, ) -> tuple[str, ...]:
    """The 'things' method returns what there is to colour in the game:
    the table, the three balls and, in keglebillard, the pins."""
    return tuple(_MADE[self.__livery_game__])

  def primaryOf(self, thing: str) -> str:
    """The 'primaryOf' method returns the first colour of 'thing': of
    the table its cloth, of a ball the ball itself, of the pins their
    wood."""
    first, _ = self._made(thing)
    return self.__livery_firsts__.get(thing, first)

  def secondaryOf(self, thing: str) -> str:
    """The 'secondaryOf' method returns the second colour of 'thing':
    of the table its cushions, the cloth's unless given their own, of a
    ball its marks, of the pins their rings; a thing without one
    ('hasSecondary') raises a 'ValueError'."""
    if not self.hasSecondary(thing):
      raise ValueError('%s in %s has no second colour' % (
        thing, self.game()))
    if self.secondaryFollows(thing):
      return self.primaryOf(thing)
    _, second = self._made(thing)
    return self.__livery_seconds__.get(thing, second)

  def hasSecondary(self, thing: str) -> bool:
    """The 'hasSecondary' method tells whether 'thing' has a second
    colour: all have but keglebillard's white, which carries no
    marks."""
    _, second = self._made(thing)
    return True if second is not None or thing == 'table' else False

  def secondaryFollows(self, thing: str) -> bool:
    """The 'secondaryFollows' method tells whether the second colour of
    'thing' is its first, whatever that is made: cushions given none of
    their own."""
    _, second = self._made(thing)
    return True if (second is None and self.hasSecondary(thing)
                    and thing not in self.__livery_seconds__) else False

  def isMade(self, thing: str) -> bool:
    """The 'isMade' method tells whether 'thing' is as it was made,
    neither of its colours chosen and not glowing."""
    self._made(thing)
    return True if (thing not in self.__livery_firsts__
                    and thing not in self.__livery_seconds__
                    and thing not in self.__livery_glowing__) else False

  def canGlow(self, thing: str) -> bool:
    """The 'canGlow' method tells whether the second colour of 'thing'
    can be made to glow: the rings of the pins."""
    self._made(thing)
    return True if thing in _GLOWING else False

  def glows(self, thing: str) -> bool:
    """The 'glows' method tells whether the second colour of 'thing'
    glows. It is looks only: nothing in the game is any other for it."""
    self._made(thing)
    return True if thing in self.__livery_glowing__ else False

  def bounce(self, ) -> str:
    """The 'bounce' method returns the colour of the light the cloth
    throws back up on what stands on it: a paler shade of its own."""
    cloth = self.primaryOf('table')
    if cloth == _MADE[self.game()]['table'][0]:
      return _BOUNCES[self.game()]
    return mixedOf(cloth, '#ffffff', _PALER)

  def faceOf(self, thing: str) -> str:
    """The 'faceOf' method returns the colour 'thing' is drawn with
    where it is flat, the cloth of a map or a ball alone: its own, but
    red, till a colour is chosen for it, the brighter red such drawings
    always had."""
    if thing in _FACES and thing not in self.__livery_firsts__:
      return _FACES[thing]
    return self.primaryOf(thing)

  def tintOf(self, name: str) -> str:
    """The 'tintOf' method returns the colour the ball 'name' is drawn
    with where it is flat among the others, a disc, a trail, a halo:
    'faceOf', but keglebillard's marked white, as such a drawing shows
    no marks to tell it from the white by, darker or paler than it is
    where the two are too much alike."""
    face = self.faceOf(name)
    if self.game() != 'kegler' or name != 'yellow':
      return face
    if self.isMade('white') and 'yellow' not in self.__livery_firsts__:
      return _MARKED
    return apartOf(face, self.primaryOf('white'), _APART)

  def saved(self, ) -> list:
    """The 'saved' method returns the livery as plain values, to be
    kept and read back by 'fromSaved': the game, the primary and the
    secondary colours chosen, each by its thing, and, where any does,
    the things that glow."""
    saved = [self.__livery_game__, dict(self.__livery_firsts__),
             dict(self.__livery_seconds__)]
    if self.__livery_glowing__:
      saved.append(list(self.__livery_glowing__))
    return saved

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def withPrimary(self, thing: str, colour: str) -> Livery:
    """The 'withPrimary' method returns the livery with the first colour
    of 'thing' made 'colour', and cushions that go with the cloth made
    so with it."""
    game, firsts, seconds, *glowing = self.saved()
    return Livery(game, {**firsts, thing: colour}, seconds, *glowing)

  def withSecondary(self, thing: str, colour: str | None) -> Livery:
    """The 'withSecondary' method returns the livery with the second
    colour of 'thing' made 'colour', or, 'None', as it was made: marks
    and rings in their own dark, cushions in the same as the cloth."""
    game, firsts, seconds, *glowing = self.saved()
    self._made(thing)
    seconds.pop(thing, None)
    if colour is not None:
      seconds[thing] = colour
    return Livery(game, firsts, seconds, *glowing)

  def withGlow(self, thing: str, glows: bool) -> Livery:
    """The 'withGlow' method returns the livery with the second colour
    of 'thing' glowing, or not; a thing that cannot glow raises a
    'ValueError'."""
    game, firsts, seconds = self.saved()[:3]
    glowing = [each for each in self.__livery_glowing__ if each != thing]
    if glows or not self.canGlow(thing):
      glowing.append(thing)
    return Livery(game, firsts, seconds, glowing)

  def asMade(self, thing: str) -> Livery:
    """The 'asMade' method returns the livery with 'thing' in the
    colours it was made in, both, and not glowing."""
    game, firsts, seconds = self.saved()[:3]
    self._made(thing)
    firsts.pop(thing, None)
    seconds.pop(thing, None)
    return Livery(game, firsts, seconds, [
      each for each in self.__livery_glowing__ if each != thing])

  def withOlderBalls(self, balls: object) -> Livery:
    """The 'withOlderBalls' method returns the livery with the balls'
    colours as they were chosen before there were liveries, from their
    design as it was saved then: its marks' one colour the third of its
    values and the balls' own, white, yellow and red, the seventh. Both
    of keglebillard's whites were the white. One left as it was made is
    none chosen; what was never so saved raises a 'ValueError'."""
    if not isinstance(balls, list) or len(balls) != 7 or not (
        isinstance(balls[6], list) and len(balls[6]) == 3):
      raise ValueError('%r is no older design of the balls' % (balls,))
    white, yellow, red = balls[6]
    bodies = {'white': white, 'red': red,
              'yellow': yellow if self.game() == 'carom' else white}
    livery = self
    for name, body in bodies.items():
      first, second = self._made(name)
      if _colour(body) != first:
        livery = livery.withPrimary(name, body)
      if self.hasSecondary(name) and _colour(balls[2]) != second:
        livery = livery.withSecondary(name, balls[2])
    return livery

  def withOlderTable(self, table: object) -> Livery:
    """The 'withOlderTable' method returns the livery with the game's
    cloth and cushions as they were chosen before there were liveries,
    from the tables' design as it was saved then: the cloths and the
    cushions chosen, each by its game. What was never so saved raises a
    'ValueError'."""
    if not isinstance(table, list) or len(table) != 2 or not all(
        isinstance(each, dict) for each in table):
      raise ValueError('%r is no older design of the tables' % (table,))
    cloths, cushions = table
    livery = self
    if self.game() in cloths:
      livery = livery.withPrimary('table', cloths[self.game()])
    if self.game() in cushions:
      livery = livery.withSecondary('table', cushions[self.game()])
    return livery

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _made(self, thing: str) -> tuple[str, str | None]:
    """Returns the two colours 'thing' was made in; raises for what is
    no thing of the game's."""
    made = _MADE[self.__livery_game__]
    if thing not in made:
      raise ValueError('the things of %s are %s, not %r' % (
        self.__livery_game__, ', '.join(made), thing))
    return made[thing]


def _colour(colour: object) -> str:
  """Returns 'colour' as '#rrggbb' in small letters; raises for what is
  no such colour."""
  text = colour.lower() if isinstance(colour, str) else ''
  if _COLOUR.fullmatch(text) is None:
    raise ValueError("a colour is '#rrggbb', not %r" % (colour,))
  return text
