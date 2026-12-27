"""
OpponentPresence is the opponent in the room: the turns he plays there,
and the player's eye drawn back from the table to watch them.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING, Callable

from .. import Ball, KegleTable
from .._carom_table import isParked
from .._person import EYE, HURRY, Adversary, Onlooker, Vantage
from .._person import openSide
from ._opponent_scene import OpponentScene

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._table_view import TableView

#  s and mm, CHOICES.
FADES = 0.3  # he comes and goes in this time where he cannot walk
STAYS = 1.3  # after the stroke the player looks on at the least
NEAREST = 750.0  # one so near before the eye is not drawn
STRIDE = 1500.0  # mm/s, a walk reckoned with beforehand
SOONEST = 0.9  # before the last ball lies he may be off at the latest
CHALKS = 135.0  # his fingers this near the tip, he chalks it
SET_DOWN = (2.12, 1.66)  # before the strike red goes from hand to cloth
CROWN = 125.0  # from the skull's middle to over the crown
AT_FIRST = (0.0, EYE, 2700.0)  # an eye, till the scene tells where it is


class OpponentPresence:
  """
  OpponentPresence keeps an 'Adversary' at the table shown in 'view',
  from the first turn he plays there on, and the player's eye, an
  'Onlooker', and hands the scene both, 'OpponentScene'. The window
  tells it how the game goes:

  - 'begins': it is his turn, from these balls; 'decides': his stroke is
    known; 'advance' moves him on and tells once the tip has met the
    ball; 'struck': the balls roll;
  - 'falls': a ball goes over the rail, to be seen;
  - 'seen', every frame: whether the player steps back to watch, or is at
    the table; nothing is drawn but there;
  - 'gone': he is to leave, 'atOnce' without being seen to.

  At the table the player is never in his way: one who would stand
  before the player's eye, or between it and the table, is not seen till
  he is out of it. Red in hand he has in his hand, and puts it down as he
  bends to play it.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('_view', '_scene', '_onlooker', '_adversary', '_vantages',
               '_solid', '_leaving', '_lie', '_inHand', '_ball', '_fall')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, view: TableView) -> None:
    """The '__init__' method takes the 'view' of the table."""
    self._view, self._scene = view, OpponentScene(view)
    self._onlooker, self._adversary = Onlooker(), None
    self._vantages = {}
    self._solid, self._leaving = 0.0, False
    self._lie = self._ball = self._fall = None
    self._inHand = False

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @property
  def kind(self, ) -> str:
    """The 'kind' property is the game whose table he is at, empty while
    he is not there."""
    return '' if self._adversary is None else self._adversary.kind

  @property
  def cueName(self, ) -> str:
    """The 'cueName' property is the ball he plays this turn."""
    return self._lie[1]

  @property
  def told(self, ) -> bool:
    """The 'told' property tells whether he knows the stroke he is to
    play and has not struck it yet."""
    adversary = self._adversary
    return (adversary is not None and not self._leaving
            and adversary.meets < math.inf)

  @property
  def watching(self, ) -> bool:
    """The 'watching' property tells whether the player's eye is drawn
    back from the table, or on its way there."""
    return self._onlooker.drawn

  @property
  def share(self, ) -> float:
    """The 'share' property is how much of the way back the eye is."""
    return self._onlooker.share

  @property
  def adversary(self, ) -> Adversary | None:
    """The 'adversary' property is the opponent; 'None' while he is not
    there."""
    return self._adversary

  def strikesIn(self, ) -> float:
    """The 'strikesIn' method returns how many seconds of his own there
    are till the tip meets the ball; infinite while he knows no
    stroke."""
    if not self.told:
      return math.inf
    return self._adversary.meets - self._adversary.clock

  def begins(self, kind: str, cueName: str, balls: tuple[Ball, ...],
             inHand: bool) -> bool:
    """The 'begins' method has him begin his turn at 'kind's table with
    the ball 'cueName' from 'balls', in his hand if 'inHand', once he
    has done with the one before, and tells whether he has; asked again
    of the same lie it only tells."""
    lie = (kind, cueName, tuple(balls), inHand)
    adversary = self._adversary
    if adversary is not None and lie == self._lie:
      return True
    if self._leaving:
      return False
    if adversary is None:
      adversary = Adversary(kind)
    elif self.told or not (adversary.ready()
                           or adversary.struckAt == math.inf):
      return False  # still at the stroke before, or getting up from it
    places = self._placesOf(balls)
    if cueName not in places:
      return False
    geometry, eye = adversary.geometry, self._eyeNow()
    pins = ()
    if kind == 'kegler':
      kegle = KegleTable(geometry.table)
      spots = kegle.pinSpots()
      pins = tuple(geometry.scenePlace(*spots[k], 0.0)
                   for k in kegle.pinsPlaced(balls))
    here = adversary.places() or (adversary.comesFrom(cueName, places,
                                                      eye)[:2],)
    ball = places[cueName]
    strokes = tuple((ball, _wayTo(ball, place))
                    for name, place in places.items() if name != cueName)
    drawn = self._onlooker.eye if self._onlooker.drawn else None
    place = self._vantage(adversary).seeing(eye, here, strokes, drawn)
    adversary.begins(cueName, places, pins, eye, place)
    self._adversary, self._lie = adversary, lie
    self._inHand, self._ball = inHand, ball
    self._onlooker.back(place)
    return True

  def leadFor(self, ball: tuple, aim: tuple) -> float:
    """The 'leadFor' method returns how many seconds before the last ball
    lies still he may be told a stroke at 'ball', (x, y, z), along 'aim'
    along the cloth: by as much as he has to walk to it his hand is
    later on the cloth."""
    x, z = self._adversary.places()[0]
    far = math.hypot(ball[0] - 900.0 * aim[0] - x,
                     ball[2] - 900.0 * aim[2] - z)
    return SOONEST + max(far - 500.0, 0.0) / STRIDE

  def decides(self, ball: tuple, aim: tuple, speed: float, top: float,
              side: float, rise: float) -> None:
    """The 'decides' method tells him his stroke: the ball's middle and
    the way along the cloth, in the scene, the speed in mm/s, the point
    struck and the rise in degrees; the player's eye goes where that is
    seen well."""
    adversary = self._adversary
    adversary.decided(ball, aim, speed, top, side, rise)
    self._ball = ball
    place = self._vantage(adversary).seeing(
      self._eyeNow(), adversary.places(), ((ball, aim),),
      self._onlooker.eye)
    adversary.watchedFrom(place)
    self._onlooker.back(place)

  def advance(self, seconds: float, resting: bool) -> float | None:
    """The 'advance' method moves him on by 'seconds', the balls all
    'resting' or not, and returns, once the tip has met the ball, how
    long ago; 'None' before, and once he 'struck'."""
    if self._adversary is None:
      return None
    self._adversary.advance(seconds, resting)
    return self._adversary.over() if self.told else None

  def struck(self, shown: Callable[[float], tuple]) -> None:
    """The 'struck' method tells him his ball is off, 'shown' having the
    balls as they are so many seconds from now."""
    self._adversary.struck(lambda ahead: self._placesOf(shown(ahead)))

  def held(self, ) -> None:
    """The 'held' method has him wait, the tip at the ball."""
    self._adversary.held()

  def falls(self, now: tuple, ways: tuple) -> None:
    """The 'falls' method has the player step back to see a ball go off
    the table: 'now' where it is, (x, y, z), 'ways' the places on the
    floor it goes through, each (x, z), in the scene."""
    if self._fall is None:
      kind = self.kind or 'carom'
      vantage = self._vantages.get(kind)
      if vantage is None:
        vantage = self._vantage(Adversary(kind))
      self._onlooker.back(vantage.onto(self._eyeNow(), ways), HURRY)
    self._fall = now

  def seen(self, seconds: float, watches: bool,
           balls: tuple[Ball, ...]) -> None:
    """The 'seen' method moves the player's eye on by 'seconds', back
    from the table while he 'watches', else to it, and has the scene draw
    him as he is now; 'balls' as the table has them."""
    onlooker, adversary = self._onlooker, self._adversary
    if (adversary is not None
        and adversary.clock < adversary.struckAt + STAYS):
      #  Never turned away from him while he is still at his stroke.
      watches = watches or (onlooker.drawn
                            and adversary.struckAt < math.inf)
    if not watches:
      self._fall = None
      onlooker.home()
    elif not onlooker.drawn and adversary is not None:
      onlooker.back(adversary.turn.situation.watcher)
    joints = None if adversary is None else adversary.joints()
    places = tuple(self._placesOf(balls).values())
    aspect = self._view.width() / max(self._view.height(), 1)
    if onlooker.drawn and self._fall is not None:
      onlooker.followed(self._fall)
    elif onlooker.drawn and joints is not None:
      x, y, z = joints['head']
      crown = x, y + CROWN, z
      if adversary.struckAt < math.inf:  # the balls, him if he goes too
        onlooker.looked(None, places, (crown,), aspect)
      else:
        needs = [self._ball, joints['pelvis']]
        if self.told:
          needs.append(joints['butt'])
        onlooker.looked(crown, tuple(needs), places, aspect)
    onlooker.advance(seconds)
    self._fades(seconds, joints)
    scene = self._scene
    if onlooker.eye is None:
      scene.watched(0.0, AT_FIRST, (0.0, 0.0, 0.0), 50.0)
    else:
      scene.watched(onlooker.share, onlooker.eye, onlooker.towards,
                    onlooker.degrees)
    if self._adversary is None or not self._view.isVisible():
      return
    scene.worn(joints, self._solid)
    scene.chalked(self._chalkAt(joints))
    if self._inHand:
      scene.carried(self._lie[1], self._carriedAt(joints))

  def gone(self, ) -> None:
    """The 'gone' method has him leave, whatever he was at: he strikes no
    more."""
    self._leaving = self._adversary is not None
    self._setDown()

  def atOnce(self, ) -> None:
    """The 'atOnce' method has him gone and the eye at the table with no
    more ado: another table, or the room walked."""
    self._setDown()
    if self._adversary is None and not self._onlooker.share:
      return
    self._adversary = self._lie = self._fall = None
    self._leaving, self._solid = False, 0.0
    self._onlooker.atOnce()
    self._scene.watched(0.0, AT_FIRST, (0.0, 0.0, 0.0), 50.0)
    self._scene.unworn()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _vantage(self, adversary: Adversary) -> Vantage:
    """Returns the places to look from round his table."""
    kept = self._vantages.get(adversary.kind)
    if kept is None:
      kept = self._vantages[adversary.kind] = Vantage(adversary.geometry)
    return kept

  def _eyeNow(self, ) -> tuple:
    """Returns where the player's eye is now, in the scene."""
    place = self._view.sceneValue('cameraPlace')
    if place is None:
      return AT_FIRST
    return place.x(), place.y(), place.z()

  def _placesOf(self, balls: tuple[Ball, ...]) -> dict:
    """Returns the middle of each of 'balls' that is on the table, in the
    scene, by name."""
    table = self._view.table
    return {ball.name: (ball.x - 0.5 * table.width, table.radius + ball.z,
                        0.5 * table.length - ball.y)
            for ball in balls if not isParked(ball.x, ball.y)}

  def _fades(self, seconds: float, joints: dict) -> None:
    """Has him there, or not where he would be in the player's way, or
    leaving."""
    if joints is None:
      return
    there = not self._leaving
    if there and not self._view.sceneValue('overhead'):
      him = joints['pelvis'][0], joints['pelvis'][2]
      eye, table = self._eyeNow(), self._view.sceneValue('tableEye')
      there = math.dist((eye[0], eye[2]), him) > NEAREST
      if there and table is not None and not self._onlooker.drawn:
        #  At the table, or on the way there: as he will see it.
        there = not self._vantages[self.kind].hides(
          (table.x(), table.y(), table.z()), him)
    step = seconds / FADES if there else -seconds / FADES
    self._solid = min(max(self._solid + step, 0.0), 1.0)
    if self._leaving and self._solid <= 0.0:
      self._adversary = self._lie = None
      self._leaving = False
      self._scene.unworn()

  def _chalkAt(self, joints: dict) -> tuple | None:
    """Returns where the cube of chalk is while he chalks: on the tip;
    'None' else."""
    if self._adversary.phase() != 'thinking' or self._inHand:
      return None
    tip, butt = joints['tip'], joints['butt']
    if math.dist(joints[openSide(joints) + 'Index'], tip) > CHALKS:
      return None
    return tuple(tip[k] + 0.006 * (tip[k] - butt[k]) for k in range(3))

  def _carriedAt(self, joints: dict) -> tuple | None:
    """Returns where red is while he has it in hand: out of sight till he
    knows where to put it, then in his hand, and from there onto the
    cloth as he bends to play it; 'None' once it lies there."""
    left = self.strikesIn()
    first, last = SET_DOWN
    if left == math.inf:
      return (None if self._adversary.struckAt < math.inf
              else (0.0, -3000.0, 0.0))
    if left <= last:
      return None
    side = openSide(joints)
    hand, tips = joints[side + 'Hand'], joints[side + 'Middle']
    held = [0.45 * hand[k] + 0.55 * tips[k] for k in range(3)]
    held[1] -= 24.0
    share = min(max((first - left) / (first - last), 0.0), 1.0)
    share = share * share * (3.0 - 2.0 * share)
    return tuple(held[k] + share * (self._ball[k] - held[k])
                 for k in range(3))

  def _setDown(self, ) -> None:
    """Has the scene draw red where the table has it again."""
    if self._inHand:
      self._inHand = False
      self._scene.carried(self._lie[1], None)


def _wayTo(ball: tuple, place: tuple) -> tuple:
  """Returns the way along the cloth from 'ball' to 'place', of length
  one."""
  x, z = place[0] - ball[0], place[2] - ball[2]
  long = math.hypot(x, z)
  return x / long, 0.0, z / long
