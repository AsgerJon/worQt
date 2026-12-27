"""
Costume is the opponent as he is seen: a person in what players wear,
laid round the joints of his posture, every frame anew.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from ._head_shape import HeadShape
from ._tube_set import TubeSet, arcWeights, bendWeights, gridFaces
from ._tube_set import gridNormals
from ._vectors import cross, dot, less, lengthOf, mixed, plus, summed, unit

#  The colours, each with how rough it is. ALL CHOICES: dark trousers a
#  good deal lighter than the floor, so that he is seen to stand.
SKIN = ('#c58a68', 0.55)
HAIR = ('#3b2a1f', 0.75)
SHIRT = ('#ece9e1', 0.8)
WAISTCOAT = ('#6b2433', 0.62)
TROUSERS = ('#474a54', 0.85)
SHOES = ('#1b1614', 0.28)
TIE = ('#1a1a20', 0.45)
#  What the fragment shader knows each piece by, to draw its details.
PLAIN, TRUNK, YOKE, FACE, SHOE, SLEEVE = range(6)
WIDTH = 14  # numbers a corner: place, way out, spot, piece, colour

FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Little')
#  A finger's length from its knuckle and its knuckle's place, mm towards
#  the thumb's side and ahead of the knuckles' middle, and how thick it
#  is at the knuckle and at the tip.
_LONG = (72.0, 92.0, 98.0, 92.0, 76.0)
_KNUCKLES = ((31.0, -52.0), (30.0, -2.0), (10.0, 3.0), (-10.0, 1.0),
             (-29.0, -6.0))
_THICK = ((11.5, 8.5), (9.6, 7.6), (9.8, 7.8), (9.4, 7.4), (8.4, 6.8))
_BROAD, _SLIM = 32, 14  # points round a limb, and round a finger


class Costume:
  """
  Costume dresses a posture: 'dressed(joints)' returns the corners of
  its triangles, a row a corner of 'WIDTH' numbers, and 'faces()' which
  three make up each, the same ever. The joints are a posture's, by name
  ('BodyPlan'), in the scene's mm; the hand whose fingertips reach the
  further has its fingers out, the other is closed about the stick
  ('openSide'), so a left-handed stroke is dressed as well.

  He is made of tubes ('TubeSet'): trousers, their seat and two legs; a
  waistcoat, trunk and shoulders; two sleeves; neck and collar; the
  palms and ten fingers; and of what never bends, the head with its hair
  and ears ('HeadShape'), the shoes and the bow tie. Neck opening,
  buttons, eyes and lips are drawn by the shader, 'player.frag', from
  the corners' 'spot', where on its piece in mm each lies.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Class Variables. Each tube: its places along it, mm from its first
  #  joint, and there how far it reaches out aside and ahead.
  __trunk__ = ((46.0, 140.0, 102.0), (52.0, 159.0, 119.0),
               (90.0, 158.0, 118.0), (125.0, 152.0, 112.0),
               (165.0, 149.0, 108.0), (205.0, 152.0, 110.0),
               (245.0, 157.0, 113.0), (285.0, 163.0, 117.0),
               (320.0, 168.0, 120.0), (350.0, 170.0, 120.0),
               (380.0, 171.0, 119.0), (408.0, 170.0, 116.0),
               (432.0, 165.0, 110.0), (454.0, 155.0, 101.0),
               (474.0, 137.0, 90.0), (492.0, 108.0, 78.0),
               (506.0, 72.0, 64.0))
  __seat__ = ((0.0, 100.0, 60.0), (26.0, 140.0, 94.0),
              (56.0, 160.0, 108.0), (90.0, 169.0, 115.0),
              (118.0, 164.0, 114.0), (142.0, 154.0, 108.0),
              (170.0, 139.0, 97.0), (205.0, 124.0, 84.0),
              (226.0, 116.0, 76.0))
  __leg__ = ((-62.0, 34.0, 44.0), (-46.0, 60.0, 76.0), (-20.0, 80.0, 98.0),
             (20.0, 87.0, 106.0), (70.0, 87.0, 103.0),
             (130.0, 83.0, 95.0), (200.0, 77.0, 84.0), (280.0, 70.0, 74.0),
             (350.0, 65.0, 68.0), (390.0, 63.0, 66.0), (420.0, 62.0, 65.0),
             (450.0, 61.0, 64.0), (490.0, 59.0, 62.5), (560.0, 57.0, 61.0),
             (640.0, 55.0, 59.0), (720.0, 53.5, 59.0), (790.0, 53.5, 61.0),
             (812.0, 54.0, 62.0), (813.0, 49.0, 57.0), (806.0, 30.0, 34.0))
  __sleeve__ = ((-46.0, 0.0), (-42.0, 23.0), (-32.0, 39.0), (-15.0, 50.0),
                (10.0, 55.0), (50.0, 53.5), (110.0, 49.5), (180.0, 46.0),
                (250.0, 43.5), (285.0, 43.0), (305.0, 43.0), (325.0, 42.5),
                (360.0, 41.0), (420.0, 38.0), (480.0, 34.5), (506.0, 33.0),
                (508.0, 36.0), (552.0, 34.5), (553.0, 30.0),
                (546.0, 20.0))
  #  Over the shoulders from the left one to the neck, a share of the way:
  #  how far down and how far ahead; the other half is its likeness.
  __yoke__ = ((-1.0, 22.0, 26.0), (-0.995, 40.0, 45.0), (-0.94, 50.0, 56.0),
              (-0.85, 53.0, 61.0), (-0.7, 55.0, 67.0), (-0.5, 58.0, 75.0),
              (-0.27, 62.0, 82.0), (0.0, 63.0, 84.0))
  __shoe__ = ((0.0, 6.0, 40.0), (3.0, 20.0, 50.0), (14.0, 29.0, 60.0),
              (40.0, 34.0, 76.0), (70.0, 34.0, 86.0), (100.0, 33.0, 84.0),
              (130.0, 36.0, 68.0), (165.0, 43.0, 52.0),
              (205.0, 45.5, 43.0), (232.0, 41.0, 38.0),
              (250.0, 33.0, 33.0), (261.0, 21.0, 27.0),
              (265.5, 7.0, 16.0))
  __tie__ = ((-50.0, 15.0, 3.0), (-49.0, 18.0, 5.0), (-34.0, 16.5, 7.0),
             (-14.0, 8.5, 7.0), (-9.0, 8.0, 7.5), (-8.5, 10.5, 9.5),
             (8.5, 10.5, 9.5), (9.0, 8.0, 7.5), (14.0, 8.5, 7.0),
             (34.0, 16.5, 7.0), (49.0, 18.0, 5.0), (50.0, 15.0, 3.0))
  __lowered__ = 17.0  # mm the skull is let down onto the neck

  __slots__ = ('_head', '_broad', '_slim', '_solid', '_rows', '_faces',
               '_parts')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, ) -> None:
    """The '__init__' method cuts the pieces: what is the same whatever
    the posture is worked out here."""
    self._head = HeadShape()
    self._broad, self._slim = TubeSet(_BROAD), TubeSet(_SLIM)
    #  What each run of corners is: (first, past, piece, colour).
    self._parts, self._solid = [], {}
    self._cutClothes()
    self._cutHands()
    self._cutSolids()
    self._coloured()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def faces(self, ) -> numpy.ndarray:
    """The 'faces' method returns which three corners make up each
    triangle, counter-clockwise seen from outside."""
    return self._faces

  def corners(self, ) -> int:
    """The 'corners' method returns how many corners there are."""
    return len(self._rows)

  def dressed(self, joints: dict) -> numpy.ndarray:
    """The 'dressed' method returns the corners as 'joints' have him, a
    row each: its place, the way out of him there, its 'spot', which
    piece it is of and how far ahead on the face, its colour and how
    rough. The array is the same one every time, written anew."""
    broad, slim = self._broad.corners(), self._slim.corners()
    self._written(0, *self._broad.laid(*self._clothes(joints)))
    self._written(broad, *self._slim.laid(*self._hands(joints)))
    first = broad + slim
    for name, frame, place in self._stiff(joints):
      points, out = self._solid[name]
      self._written(first, points @ frame + place, out @ frame)
      first += len(points)
    return self._rows

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _written(self, first: int, points: numpy.ndarray,
               out: numpy.ndarray) -> None:
    """Writes places and ways out from corner 'first' on."""
    past = first + len(points)
    self._rows[first:past, 0:3] = points
    self._rows[first:past, 3:6] = out

  #  Cutting, once.  # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _sewn(self, tubes: TubeSet, mix: numpy.ndarray, first: int,
            sizes: tuple, ways: object, way: int, piece: int,
            colour: tuple) -> None:
    """Adds a tube, 'sizes' each ring's breadth and depth, to 'tubes',
    and notes what piece it is and its colour; 'ways', if not a row a
    ring, is the one way all its rings' breadth points."""
    if ways is None:
      ways = numpy.ones((len(mix), 1))
    ring = tubes.added(mix, first, *sizes, ways, way)
    start = ring * tubes.count
    if tubes is self._slim:
      start += self._broad.corners()
    self._parts.append((start, start + len(mix) * tubes.count, piece,
                        colour))

  def _cutClothes(self, ) -> None:
    """Cuts what is laid round trunk and limbs; '_clothes' says which
    place and which way is which."""
    tubes = self._broad
    trunk, seat, leg, sleeve, yoke = (numpy.array(rows) for rows in (
      self.__trunk__, self.__seat__, self.__leg__, self.__sleeve__,
      self.__yoke__))
    #  The trunk turns from the way of the hips to the shoulders'.
    turn = numpy.linspace(0.0, 1.25, len(trunk)).clip(0.0, 1.0)
    ways = numpy.stack((1.0 - turn, turn), 1)
    self._sewn(tubes, bendWeights(trunk[:, 0], 280.0, 210.0, 150.0), 0,
               (trunk[:, 1], trunk[:, 2]), ways, 0, TRUNK, WAISTCOAT)
    yoke = numpy.concatenate((yoke, yoke[-2::-1] * (-1.0, 1.0, 1.0)))
    share = yoke[:, 0]
    #  Along the line between the shoulders, lifted to the neck midway.
    self._sewn(tubes, numpy.stack((
      -0.5 * share, 0.5 * share, share ** 2, 1.0 - share ** 2), 1), 3,
      (yoke[:, 1], yoke[:, 2]), None, 2, YOKE, WAISTCOAT)
    self._sewn(tubes, bendWeights(seat[:, 0], 90.0, 280.0, 80.0), 7,
               (seat[:, 1], seat[:, 2]), None, 0, PLAIN, TROUSERS)
    mix = bendWeights(leg[:, 0], 420.0, 415.0, 62.0)
    for k in (0, 1):
      self._sewn(tubes, mix, 10 + 3 * k, (leg[:, 1], leg[:, 2]), None,
                 3 + k, PLAIN, TROUSERS)
    mix = bendWeights(sleeve[:, 0], 305.0, 260.0, 44.0)
    for k in (0, 1):
      self._sewn(tubes, mix, 16 + 3 * k, (sleeve[:, 1], sleeve[:, 1]), None,
                 5 + k, SLEEVE, SHIRT)
    size = numpy.array((63.0, 60.0, 57.0, 55.0, 54.0, 53.5, 54.0, 55.0,
                        55.0))
    self._sewn(tubes, arcWeights(numpy.linspace(0.0, 1.0, 9)), 22,
               (size, size), None, 1, PLAIN, SKIN)
    high = numpy.array((-34.0, 4.0, 25.0, 26.5, 20.0, 0.0)) / 100.0
    size = numpy.array((74.0, 66.5, 61.0, 58.0, 56.0, 55.0))
    self._sewn(tubes, numpy.stack((1.0 - high, high), 1), 25,
               (size, 1.02 * size), None, 1, PLAIN, SHIRT)
    tubes.fixed()

  def _cutHands(self, ) -> None:
    """Cuts palms and fingers; '_hands' says which place and which way is
    which: the hand that is open first, then the one closed about the
    stick."""
    tubes = self._slim
    along = numpy.array((-0.5, 0.0, 0.35, 0.65, 0.88, 1.0, 1.07))
    palm = numpy.stack((1.0 - along, along), 1)
    self._sewn(tubes, palm, 0, (
      numpy.array((27.0, 26.0, 33.0, 38.0, 40.0, 38.0, 24.0)),
      numpy.array((21.0, 20.0, 18.0, 16.0, 14.5, 12.0, 5.0))), None, 0,
      PLAIN, SKIN)
    past = numpy.array((0.55, 0.88, 1.0))
    shares = numpy.linspace(0.0, 1.0, 9)
    bow = numpy.zeros((12, 4))
    bow[:9, :3] = arcWeights(shares)
    bow[9:, 2], bow[9:, 3] = 1.0 - past, past
    for k, thick in enumerate(_THICK):
      self._sewn(tubes, bow, 2 + 4 * k, _tapered(thick), None, 0, PLAIN,
                 SKIN)
    #  The closed hand hangs on five things alone: the wrist, the hand and
    #  three ways, along the stick, out of the hand's back, and the way it
    #  points. All else is so much of each.
    wrist, hand, stick, out, point = numpy.eye(5)
    end = hand + 15.0 * out - 4.0 * point
    self._sewn(tubes, palm[:, :1] * wrist + palm[:, 1:] * end, 22, (
      numpy.array((27.0, 26.0, 32.0, 37.0, 40.0, 40.0, 30.0)),
      numpy.array((21.0, 20.0, 18.0, 16.0, 14.0, 12.0, 6.0))), None, 1,
      PLAIN, SKIN)
    bends = numpy.stack((
      0.58 * wrist + 0.42 * hand - 20.0 * stick - 4.0 * out,
      hand - 20.0 * point - 36.0 * stick - 21.0 * out,
      hand + 14.0 * point - 27.0 * stick - 23.0 * out))
    line = arcWeights(shares) @ bends
    onward = bends[2] - bends[1]
    onward = onward * _THICK[0][1] / numpy.sqrt((onward * onward).sum())
    line = numpy.concatenate((line, bends[2] + past[:, None] * onward))
    self._sewn(tubes, line, 22, _tapered(_THICK[0]), None, 2, PLAIN, SKIN)
    turns = numpy.radians(numpy.linspace(-38.0, 205.0, 9))
    for where, reach, thick in zip((-29.0, -9.5, 10.0, 28.5),
                                   (23.0, 24.0, 23.5, 21.0), _THICK[1:]):
      ring = (numpy.cos(turns)[:, None] * out
              + numpy.sin(turns)[:, None] * point)
      line = hand + where * stick + reach * ring
      onward = math.cos(turns[-1]) * point - math.sin(turns[-1]) * out
      line = numpy.concatenate((line, line[-1] + past[:, None] * thick[1]
                                * onward))
      self._sewn(tubes, line, 22, _tapered(thick), None, 1, PLAIN, SKIN)
    tubes.fixed()

  def _cutSolids(self, ) -> None:
    """Cuts what never bends: head, hair, ears, tie and shoes, each about
    its own middle."""
    head, solid = self._head, self._solid
    shoe, tie = self._shoeGrid(), self._tieGrid()
    #  The left shoe is the right one in the mirror, its points told the
    #  other way round so that it faces out.
    left = numpy.roll(shoe[:, ::-1] * (-1.0, 1.0, 1.0), 1, 1)
    grids = [('face', head.face, head.faceNormals, FACE, SKIN),
             ('hair', head.hair, head.hairNormals, PLAIN, HAIR),
             ('ear0', head.ears[0], head.earNormals[0], PLAIN, SKIN),
             ('ear1', head.ears[1], head.earNormals[1], PLAIN, SKIN),
             ('tie', tie, gridNormals(tie), PLAIN, TIE),
             ('shoe0', left, gridNormals(left), SHOE, SHOES),
             ('shoe1', shoe, gridNormals(shoe), SHOE, SHOES)]
    first = self._broad.corners() + self._slim.corners()
    faces = [self._broad.faces(0), self._slim.faces(self._broad.corners())]
    for name, points, out, piece, colour in grids:
      solid[name] = points.reshape(-1, 3), out.reshape(-1, 3)
      faces.append(gridFaces(*points.shape[:2], first))
      past = first + len(solid[name][0])
      self._parts.append((first, past, piece, colour))
      first = past
    self._faces = numpy.concatenate(faces).astype(numpy.uint32)
    self._rows = numpy.zeros((first, WIDTH), numpy.float32)

  def _coloured(self, ) -> None:
    """Fills in what of the corners never changes: spot, piece and
    colour."""
    rows = self._rows
    turns = 2.0 * numpy.pi * numpy.arange(_BROAD) / _BROAD
    over = {}
    for first, past, piece, (colour, rough) in self._parts:
      rows[first:past, 8] = piece
      rows[first:past, 10:13] = _linear(colour)
      rows[first:past, 13] = rough
      over.setdefault(piece, []).append(slice(first, past))
    #  Behind, two metres down, past any detail of the front.
    trunk, yoke = numpy.array(self.__trunk__), numpy.array(self.__yoke__)
    aside = trunk[:, 1:2] * numpy.cos(turns)
    high = (trunk[:, :1] - 490.0) * numpy.ones(_BROAD)
    high = numpy.where(numpy.sin(turns) > -0.02, high, -2000.0)
    self._spotted(over[TRUNK][0], aside, high)
    yoke = numpy.concatenate((yoke, yoke[-2::-1] * (-1.0, 1.0, 1.0)))
    aside = 150.0 * yoke[:, :1] * numpy.ones(_BROAD)
    high = yoke[:, 1:2] * numpy.cos(turns) - 14.0
    high = numpy.where(numpy.sin(turns) < 0.02, high, -2000.0)
    self._spotted(over[YOKE][0], aside, high)
    long = numpy.array(self.__sleeve__)[:, :1] * numpy.ones(_BROAD)
    for where in over[SLEEVE]:
      self._spotted(where, 40.0 * numpy.cos(turns) + 0.0 * long, long)
    face = self._solid['face'][0]
    self._spotted(over[FACE][0], face[:, 0], face[:, 1])
    rows[over[FACE][0], 9] = face[:, 2]
    for name, where in zip(('shoe0', 'shoe1'), over[SHOE]):
      points = self._solid[name][0]
      self._spotted(where, points[:, 2], points[:, 1])

  def _spotted(self, where: slice, first: numpy.ndarray,
               second: numpy.ndarray) -> None:
    """Fills in the spots of the corners 'where'."""
    self._rows[where, 6] = first.ravel()
    self._rows[where, 7] = second.ravel()

  @staticmethod
  def _shoeGrid() -> numpy.ndarray:
    """Returns the right shoe about the heel's end on the floor: 'x' to
    the right, 'y' up, 'z' back, rings from heel to toe, flat below."""
    rows = numpy.array(Costume.__shoe__)
    turns = 2.0 * numpy.pi * numpy.arange(20) / 20
    #  Up first, then right: they go round the way ahead.
    up, aside = numpy.cos(turns), numpy.sin(turns)
    up = numpy.sign(up) * numpy.abs(up) ** numpy.where(up < 0.0, 0.35, 0.9)
    aside = numpy.sign(aside) * numpy.abs(aside) ** 0.8
    #  The toe points in a little, as a right shoe's does.
    lean = -7.0 * numpy.clip((rows[:, 0] - 120.0) / 140.0, 0.0, 1.0) ** 2
    x = rows[:, 1:2] * aside + lean[:, None]
    y = 0.5 * rows[:, 2:3] * (1.0 + up)
    z = -rows[:, 0:1] * numpy.ones(20)
    return numpy.stack((x, y, z), -1)

  @staticmethod
  def _tieGrid() -> numpy.ndarray:
    """Returns the bow tie about its knot, 'x' to the right, 'y' up, 'z'
    back."""
    rows = numpy.array(Costume.__tie__)
    turns = 2.0 * numpy.pi * numpy.arange(12) / 12
    x = rows[:, 0:1] * numpy.ones(12)
    return numpy.stack((x, rows[:, 1:2] * numpy.cos(turns),
                        rows[:, 2:3] * numpy.sin(turns)), -1)

  #  Dressing, every frame.  # # # # # # # # # # # # # # # # # # # # # # # #

  def _clothes(self, j: dict) -> tuple[numpy.ndarray, numpy.ndarray]:
    """Returns the places and the ways his clothes hang on."""
    pelvis, chest, neck = j['pelvis'], j['chest'], j['neck']
    left, right = j['leftShoulder'], j['rightShoulder']
    hips = unit(less(j['rightHip'], j['leftHip']))
    across = less(right, left)
    girdle = unit(across)
    loin, back = unit(less(chest, pelvis)), unit(less(neck, chest))
    #  In from the shoulders, where the sleeves come out, and a little
    #  under them.
    inside = plus((0.0, 0.0, 0.0), girdle, lengthOf(across) - 42.0)
    middle = plus(mixed(left, right, 0.5), back, -14.0)
    places = [pelvis, chest, neck, (0.0, 0.0, 0.0), inside, middle,
              plus(neck, back, -9.0)]
    thighs = [unit(less(j[side + 'Knee'], j[side + 'Hip']))
              for side in ('left', 'right')]
    under = unit(summed(1.0, thighs[0], 1.0, thighs[1], -0.7, loin))
    places += [plus(pelvis, under, 90.0), pelvis, chest]
    ways = [hips, girdle, back]
    for ends, aside, bend in ((('Hip', 'Knee', 'Ankle'), hips, -3.0),
                              (('Shoulder', 'Elbow', 'Wrist'), girdle,
                               3.0)):
      for side in ('left', 'right'):
        start, joint, end = (j[side + name] for name in ends)
        places += [start, joint, end]
        #  Held square to the way the limb bends, as it bends.
        turn = cross(unit(less(joint, start)), unit(less(end, joint)))
        ways.append(plus(aside, turn, bend))
    up, ahead = self._headUp(j)
    under = plus(plus(j['head'], up, -58.0 - self.__lowered__), ahead, -16.0)
    start, turn = plus(neck, back, -20.0), plus(neck, back, 50.0)
    places += [start, turn, under]
    #  The collar, round the neck where it comes out of the waistcoat.
    way = unit(less(mixed(turn, under, 0.4), mixed(start, turn, 0.4)))
    front = cross(back, girdle)
    middle = plus(summed(0.42, start, 0.46, turn, 0.12, under), front, -5.0)
    places += [middle, plus(middle, way, 100.0)]
    return numpy.array(places), numpy.array(ways)

  @staticmethod
  def _headUp(j: dict) -> tuple[tuple, tuple]:
    """Returns the way up his head and the way his face looks: a head is
    held upright more than it follows the neck."""
    face = unit(less(j['eyes'], j['head']))
    nape = unit(less(j['head'], j['neck']))
    up = (0.45 * nape[0], 0.62 + 0.45 * nape[1], 0.45 * nape[2])
    return unit(plus(up, face, -dot(up, face))), face

  def _hands(self, j: dict) -> tuple[numpy.ndarray, numpy.ndarray]:
    """Returns the places and the ways his hands hang on: the one whose
    fingers are out, then the one closed about the stick."""
    side = openSide(j)
    other, sign = ('right', 1.0) if side == 'left' else ('left', -1.0)
    tips = [j[side + name] for name in FINGERS]
    wrist, hand = j[side + 'Wrist'], j[side + 'Hand']
    point = unit(less(hand, wrist))
    across = plus(less(tips[1], tips[4]), less(tips[2], tips[4]), 0.35)
    across = unit(plus(across, point, -dot(across, point)))
    up = cross(across, point)
    up = (sign * up[0], sign * up[1], sign * up[2])
    places = [wrist, plus(hand, point, 4.0)]
    for k, tip in enumerate(tips):
      aside, ahead = _KNUCKLES[k]
      knuckle = plus(plus(plus(hand, across, aside), point, ahead), up,
                     -1.0)
      far = math.dist(tip, knuckle)
      #  It bends as much as it is too long: the fingers up, the thumb out
      #  to its own side.
      lift = 0.5 * math.sqrt(max(_LONG[k] ** 2 - far * far, 16.0))
      knee = mixed(knuckle, tip, 0.46)
      if k:
        knee = plus(knee, up, lift)
      else:
        knee = plus(plus(knee, across, 0.55 * lift), up, 0.22 * lift)
      #  Through the knee, not only towards it.
      pull = summed(1.6, knee, -0.3, knuckle, -0.3, tip)
      onward = unit(less(tip, pull))
      places += [knuckle, pull, tip, plus(tip, onward, _THICK[k][1])]
    wrist, hand = j[other + 'Wrist'], j[other + 'Hand']
    stick = unit(less(j['butt'], j['tip']))
    way = less(hand, wrist)
    down = unit(plus(way, stick, -dot(way, stick)))
    out = cross(stick, down)
    out = (sign * out[0], sign * out[1], sign * out[2])
    places += [wrist, hand, stick, out, down]
    return numpy.array(places), numpy.array((across, stick, down))

  def _stiff(self, j: dict) -> list:
    """Returns where what never bends is and how it is turned: its name,
    its own three axes in the scene, and its middle."""
    up, face = self._headUp(j)
    head = numpy.array(plus(j['head'], up, -self.__lowered__))
    frame = numpy.array((cross(face, up), up, face))
    out = [(name, frame, head) for name in ('face', 'hair', 'ear0', 'ear1')]
    girdle = unit(less(j['rightShoulder'], j['leftShoulder']))
    back = unit(less(j['neck'], j['chest']))
    back = unit(plus(back, girdle, -dot(back, girdle)))
    behind = cross(girdle, back)
    out.append(('tie', numpy.array((girdle, back, behind)), numpy.array(
      plus(plus(j['neck'], back, 27.0), behind, -73.0))))
    for name, side in (('shoe0', 'left'), ('shoe1', 'right')):
      heel = j[side + 'Heel']
      ahead = unit(less(j[side + 'Toe'], heel))
      up = less(j[side + 'Ankle'], heel)
      up = unit(plus(up, ahead, -dot(up, ahead)))
      behind = (-ahead[0], -ahead[1], -ahead[2])
      out.append((name, numpy.array((cross(ahead, up), up, behind)),
                  numpy.array(plus(plus(heel, ahead, -30.0), up, -30.0))))
    return out


def openSide(joints: dict) -> str:
  """The 'openSide' function returns which hand of 'joints' has its
  fingers out, 'left' or 'right': the one they reach further from."""
  left, right = (sum(math.dist(joints[side + name], joints[side + 'Hand'])
                     for name in FINGERS) for side in ('left', 'right'))
  return 'left' if left >= right else 'right'


def _tapered(thick: tuple) -> tuple[numpy.ndarray, numpy.ndarray]:
  """Returns how thick a finger is at its twelve rings, 'thick' at its
  ends, the last three rounding it off."""
  first, last = thick
  past = numpy.array((0.55, 0.88, 1.0))
  size = numpy.concatenate((numpy.linspace(first, last, 9), last
                            * numpy.sqrt(1.0 - past * past)))
  return size, size


def _linear(colour: str) -> tuple:
  """Returns the colour '#rrggbb' as the shaders want it, linear."""
  values = [int(colour[k:k + 2], 16) / 255.0 for k in (1, 3, 5)]
  return tuple(value / 12.92 if value <= 0.04045
               else ((value + 0.055) / 1.055) ** 2.4 for value in values)
