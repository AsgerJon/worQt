"""
TestKeglePins covers 'PinField', keglebillard's pins as rigid bodies on
the cloth, moved with the balls by 'KegleMotion': a pin left standing
stays, upright inside its ring, and falls asleep; tipped less than its
tipping angle it rocks back, past it it falls and lies; a ball rolled
into a pin knocks it over, keeping most of its speed, the pin credited
to it, its touches logged; a ball rolled midway between two pins
passes, both left standing (the user); a pin knocked into the next
knocks it over too, credited to the ball that started it; the compiled
kernel fells the same pins as the plain Python it is checked against;
a pin fallen onto a ball sleeps leaning on it, 'propped', in the plain
Python as in the kernel, and wakes and falls as the ball is gone; the
pins as a sample holds them come back as they were. The felt brakes a
pin twisting on it (the user: the felt should damp the pin): one spun
as a top on a point of its foot's edge comes to rest in seconds, where
it went on for half a minute, a shot waiting on it, its twist never
turned the other way, and one spinning in the air keeps its spin; one
left balanced on that edge, over a point of it or over the flat
between two, not even creeping, sleeps as it leans, counted down, and
holds no shot open; one the felt slows but cannot hold creeps on and
is left awake to stand again or to fall, as it would, and none of
those holds a shot open longer than half a minute. A pin asleep
holds against a ball barely moving and wakes for a faster one; fallen
against a cushion most sleep leaning on it, and fallen onto another
pin, both sleep. A pin knocked into a cushion's block comes off it
with no more energy than it brought. One step of the kernel and one
of the plain Python, from the same state, leave the pins alike, and
are as long; a pin evaporated stays so in both, whatever mark it
carries, and a pin still in the air, bearing on nothing, is put to
sleep by neither.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from worQt.gaming.billiards import STILL, Ball, Cloth, KegleMotion
from worQt.gaming.billiards import KegleTable, PinContacts, PinField
from worQt.gaming.billiards._kegle_pins import GRAVITY, _rotated, _turned

from . import BilliardsTest

TABLE = KegleTable()
CLOTH = Cloth()
MOTION = KegleMotion()
RADIUS = TABLE.table.radius


def rolling(name: str, x: float, y: float, speed: float) -> Ball:
  """A ball at 'x', 'y' rolling along the table at 'speed' mm/s."""
  return Ball(name, x, y, STILL, 0.0, speed, -speed / RADIUS, 0.0, 0.0)


def tipped(degrees: float) -> PinField:
  """A field of the left pin alone, tipped 'degrees' over on its foot's
  edge, its foot still on its spot, let go."""
  field = PinField(TABLE, (1,))
  pin = field.pins[0]
  pin.q = _turned([1.0, 0.0, 0.0, 0.0], [math.radians(degrees), 0.0, 0.0],
                  1.0)
  foot = field.footAt(pin)
  x, y = TABLE.pinSpots()[1]
  lift = field.shape.foot() * math.sin(math.radians(degrees))
  pin.p = [pin.p[0] + x - foot[0], pin.p[1] + y - foot[1],
           pin.p[2] - foot[2] + lift]
  pin.awake = True
  return field


def tippedOver(degrees: float, way: float) -> PinField:
  """A field of the left pin alone, tipped 'degrees' over on its
  foot's edge and let go at rest, its foot on its spot, leaning 'way'
  degrees round from a point of that edge: at nought over the point,
  at 22.5 over the flat between two."""
  field = PinField(TABLE, (1,))
  pin = field.pins[0]
  lean, turn = math.radians(degrees), math.radians(way)
  pin.q = _turned([1.0, 0.0, 0.0, 0.0],
                  [-lean * math.sin(turn), lean * math.cos(turn), 0.0], 1.0)
  low = min(field._world(pin, local)[0][2] for local in field.foot)
  foot = field.footAt(pin)
  x, y = TABLE.pinSpots()[1]
  pin.p = [pin.p[0] + x - foot[0], pin.p[1] + y - foot[1], pin.p[2] - low]
  pin.awake = True
  return field


def playedOut(field: PinField, most: float) -> float:
  """Plays the pins of 'field' on, no ball on the table, until none
  moves, 'most' seconds at most; returns how long it took."""
  passed = 0.0
  while field.awake() and passed < most:
    MOTION.played((), field, 0.5)
    passed += 0.5
  return passed


def twisting(spin: float) -> PinField:
  """A field of the left pin alone on one point of its foot's edge,
  tipped the 8.8 degrees it falls past, twisting 'spin' rad/s about the
  upright line through that point, as a top."""
  field = tipped(8.8)
  pin = field.pins[0]
  places = [field._world(pin, local)[0] for local in field.foot]
  heights = [place[2] for place in places]
  low = places[heights.index(min(heights))]
  pin.w = [0.0, 0.0, spin]
  pin.v = [-spin * (pin.p[1] - low[1]), spin * (pin.p[0] - low[0]), 0.0]
  return field


def spunTop() -> PinField:
  """A field of the left pin alone as a shot once left it (the hunt's
  seed 2003, 13 s in, the balls at rest): knocked off its spot,
  leaning on its foot's edge and twisting 167 rad/s about the upright,
  a top going round."""
  field = PinField(TABLE, (1,))
  pin = field.pins[0]
  pin.p = [479.2263756545279, 2188.1015039711597, 45.646316986995224]
  pin.v = [30.493713385937, 55.29781800805522, 0.0015931843331825624]
  pin.q = [-0.300734320455122, -0.01904112450586151,
           0.06518011404260803, -0.9512874732757396]
  pin.w = [3.7158908322474327, -1.9263482912440235, -166.83708936732734]
  pin.awake = True
  return field


def lying(x: float, y: float) -> PinField:
  """A field of the middle pin alone, lying on the cloth with its
  middle at 'x', 'y', its top toward the foot cushion, awake."""
  field = PinField(TABLE, (0,))
  pin = field.pins[0]
  pin.q = _turned([1.0, 0.0, 0.0, 0.0], [math.radians(92.97), 0.0, 0.0],
                  1.0)
  pin.p = [x, y, 9.2]
  pin.awake = True
  return field


def energyOf(field: PinField, pin: object) -> float:
  """The energy of 'pin', in mJ: of its motion, of its turning, and of
  its height over the cloth."""
  along, across = field.inertia
  mass = field.shape.mass
  axis = _rotated(pin.q, (0.0, 0.0, 1.0))
  spun = sum(w * a for w, a in zip(pin.w, axis))
  tumbled = max(sum(w * w for w in pin.w) - spun * spun, 0.0)
  moving = 0.5 * mass * sum(v * v for v in pin.v)
  turning = 0.5 * (along * spun * spun + across * tumbled)
  return 1e-6 * (moving + turning + mass * GRAVITY * pin.p[2])


def thrown(p: list, v: list, q: list, w: list) -> PinField:
  """A field of the middle pin alone, in the air at 'p', turned 'q',
  flying at 'v' and spinning at 'w'."""
  field = PinField(TABLE, (0,))
  pin = field.pins[0]
  pin.p, pin.v, pin.q, pin.w, pin.awake = p, v, q, w, True
  return field


def inABlock(field: PinField, pin: object) -> bool:
  """Whether 'pin' presses a cushion's block, or is about to: some of
  its energy is in the block's spring then."""
  carom = TABLE.table
  for x, y, z, size in field.spheres:
    place = field._world(pin, (x, y, z))[0]
    if place[2] - size < carom.top and min(
        place[0], carom.width - place[0], place[1],
        carom.length - place[1]) < size:
      return True
  return False


#  Pins in the air about to knock a cushion's block, each its place,
#  speed, turn and spin: thrown so, the block once gave them energy.
THROWN = (
  ([944.1994512185486, 143.1115708146132, 94.89272115511491],
   [-826.6515708600128, -1055.061344359828, -210.67044051188861],
   [-0.02149569414483495, 0.8760447761867401, 0.4811887589915105,
    -0.02325647155881691],
   [26.315076331013046, 9.64749182354256, -17.342909216035988]),
  ([650.2108942549044, 2758.5830249526575, 120.71407096555599],
   [350.7668994182392, 215.42773542959668, 559.6942696327314],
   [-0.16121967572566748, -0.3380401968040869, -0.6881951896446602,
    -0.6213891071249278],
   [-28.71506125580918, -32.444729962805106, 21.210597380985195]),
  ([714.3927264346922, 2733.872657630523, 70.33274608222837],
   [676.5230103066469, 2405.0251267935814, 685.2348164181024],
   [-0.17637990060589365, 0.3873399678546828, 0.9047800572303801,
    -0.015196315434287578],
   [29.627728966617894, 10.357638661603636, -11.102643583476267]))


class TestKeglePins(BilliardsTest):
  """Tests for 'PinField'."""

  #  The plain Python the kernel is checked against takes some 25 s of
  #  compute alone: the default 30 s leaves no room on a busy machine.
  __time_out__ = 240.0

  def test_stands(self) -> None:
    """A pin left standing stays upright inside its ring, and falls
    asleep."""
    field = PinField(TABLE, (0,))
    field.pins[0].awake = True
    MOTION.played((), field, 0.5)
    pin = field.pins[0]
    self.assertTrue(field.stands(pin))
    self.assertFalse(pin.awake)
    self.assertEqual(field.fallen(), ())

  def test_tipping(self) -> None:
    """Tipped 6 degrees, less than its 8.8, a pin rocks back and stands;
    tipped 12, it falls and lies."""
    back = tipped(6.0)
    MOTION.played((), back, 3.0)
    self.assertTrue(back.stands(back.pins[0]))
    over = tipped(12.0)
    MOTION.played((), over, 1.0)
    self.assertGreater(math.degrees(over.tilt(over.pins[0])), 80.0)
    self.assertFalse(over.stands(over.pins[0]))

  def test_knocked(self) -> None:
    """A ball rolled into a pin knocks it over, keeping most of its
    speed, the pin credited to it, the ball's touches on it logged, the
    first as it meets it (it may catch the falling pin again)."""
    x, y = TABLE.pinSpots()[3]
    field = PinField(TABLE, (3,))
    ball = rolling('white', x, y - 200.0, 1500.0)
    after, touches = MOTION.played((ball,), field, 0.4)
    self.assertEqual(field.fallen(), ((3, 'white'),))
    alone = CLOTH.advanced(ball, 0.4, RADIUS)
    self.assertGreater(math.hypot(after[0].vx, after[0].vy),
                       0.75 * math.hypot(alone.vx, alone.vy))
    self.assertEqual(touches[0], ('pin', 'white', '3'))
    self.assertEqual(set(touches), {('pin', 'white', '3')})

  def test_passes_between(self) -> None:
    """A ball rolled midway between two pins passes them, both left
    standing (the user: it must be possible), touching neither."""
    spots = TABLE.pinSpots()
    x = 0.5 * (spots[0][0] + spots[1][0])
    field = PinField(TABLE, (0, 1))
    after, touches = MOTION.played((rolling('white', x, spots[0][1] - 200.0,
                                            1000.0),), field, 0.5)
    self.assertEqual(field.fallen(), ())
    self.assertGreater(after[0].y, spots[0][1] + 100.0)
    self.assertEqual(touches, ())

  def test_chain(self) -> None:
    """A ball knocking a pin into the next knocks both over, both
    credited to the ball."""
    x, y = TABLE.pinSpots()[3]
    field = PinField(TABLE, (0, 3))
    MOTION.played((rolling('yellow', x, y - 250.0, 1500.0),), field, 0.6)
    self.assertEqual(sorted(field.fallen()), [(0, 'yellow'),
                                              (3, 'yellow')])

  def test_kernel_agrees(self) -> None:
    """The compiled kernel ('KegleMotion') fells the same pins, credited
    to the same ball, as the plain Python ('playedSlowly'), the ball
    meeting no cushion meanwhile."""
    x, y = TABLE.pinSpots()[3]
    ball = rolling('white', x, y - 250.0, 3000.0)
    fast, slow = PinField(TABLE), PinField(TABLE)
    MOTION.played((ball,), fast, 0.4)
    slow.playedSlowly((ball,), 0.4, CLOTH)
    self.assertEqual(sorted(fast.fallen()), sorted(slow.fallen()))
    self.assertTrue(fast.fallen())

  def test_prop_gone(self) -> None:
    """A pin fallen onto a ball at rest sleeps leaning on it, 'propped',
    in the plain Python ('playedSlowly') as in the kernel, at much the
    same lean; stepped on with the ball there it sleeps on as it lies;
    with the ball gone it wakes in the first step, and falls, to lie on
    the cloth."""
    x, y = TABLE.pinSpots()[1]
    ball = Ball('white', x, y - 85.0)
    fast, slow = tipped(12.0), tipped(12.0)
    after, _ = MOTION.played((ball,), fast, 1.0)
    slow.playedSlowly((ball,), 1.0, CLOTH)
    for field in (fast, slow):
      pin = field.pins[0]
      self.assertEqual((pin.awake, pin.propped), (False, True))
      self.assertTrue(30.0 < math.degrees(field.tilt(pin)) < 70.0)
    self.assertLess(abs(fast.tilt(fast.pins[0])
                        - slow.tilt(slow.pins[0])), math.radians(2.0))
    pin, lean = fast.pins[0], fast.tilt(fast.pins[0])
    rows = [list(each) for each in after]
    for _ in range(20):
      fast.step(rows, 1e-4)
    self.assertEqual((pin.awake, pin.propped), (False, True))
    self.assertEqual(fast.tilt(pin), lean)
    fast.step([], 1e-4)
    self.assertEqual((pin.awake, pin.propped), (True, False))
    fast.playedSlowly((), 0.6, CLOTH)
    self.assertFalse(pin.awake)
    self.assertGreater(math.degrees(fast.tilt(pin)), 80.0)

  def test_twist_dies(self) -> None:
    """A pin on one point of its foot's edge twisting about the upright
    line through it, as a top, is braked by the felt under it (the
    user: the felt should damp the pin): twisting 30 rad/s it has
    stopped, or sleeps, within 3 s, where it once went on untouched;
    twisting either way its twist dies, but for the wobble of its
    coning, a fifth of a rad/s, and is gone in little over a second,
    never turned the other way, while one spinning in the air, the
    felt not under it, keeps its spin; and it loses its twist at the
    rate the felt's patch
    gives, two thirds of the grip times the patch times its weight,
    over its inertia about the upright, in the plain Python as in the
    kernel."""
    field = twisting(30.0)
    pin = field.pins[0]
    MOTION.played((), field, 3.0)
    self.assertTrue(not pin.awake or abs(pin.w[2]) < 1.0)
    for sense in (1.0, -1.0):
      field = twisting(30.0 * sense)
      pin, last = field.pins[0], 30.0
      for _ in range(60):
        MOTION.played((), field, 0.02)
        twist = sense * pin.w[2]
        self.assertGreater(twist, -1e-9)
        self.assertLess(twist, last + 0.5)
        last = twist
      self.assertLess(last, 0.01)
    for slowly in (False, True):
      field = PinField(TABLE, (1,))
      pin = field.pins[0]
      pin.p[2], pin.w, pin.awake = 200.0, [0.0, 0.0, 30.0], True
      if slowly:
        field.playedSlowly((), 0.05, CLOTH)
      else:
        MOTION.played((), field, 0.05)
      self.assertEqual(pin.w, [0.0, 0.0, 30.0])
      self.assertTrue(150.0 < pin.p[2] < 200.0)
    fast, slow = twisting(30.0), twisting(30.0)
    contacts = fast.contacts
    along, across = fast.inertia
    lean = fast.tilt(fast.pins[0])
    about = along * math.cos(lean) ** 2 + across * math.sin(lean) ** 2
    rate = 2.0 / 3.0 * contacts.clothFriction * contacts.patch * \
      fast.shape.mass * GRAVITY / about
    self.assertGreater(rate, 10.0)
    MOTION.played((), fast, 0.3)
    slow.playedSlowly((), 0.3, CLOTH)
    for field in (fast, slow):
      lost = 30.0 - field.pins[0].w[2]
      self.assertTrue(0.8 * 0.3 * rate < lost < 1.25 * 0.3 * rate, lost)
    self.assertAlmostEqual(fast.pins[0].w[2], slow.pins[0].w[2], 3)

  def test_top_comes_to_rest(self) -> None:
    """A pin a shot left twisting 167 rad/s on its foot's edge, a top
    wobbling round for another 20 s with the balls long at rest, the
    shot waiting on it, is braked by the felt: 4 s on it has lost over a
    third of its twist, where it lost a fourteenth, and within 12 s it
    is asleep or down for good, leaning past 20 degrees."""
    field = spunTop()
    pin = field.pins[0]
    MOTION.played((), field, 4.0)
    self.assertLess(abs(pin.w[2]), 110.0)
    passed = 4.0
    while passed < 12.0 and pin.awake and \
        math.degrees(field.tilt(pin)) < 20.0:
      MOTION.played((), field, 0.25)
      passed += 0.25
    self.assertLess(passed, 12.0)

  def test_balanced_sleeps(self) -> None:
    """A pin let go at rest on a point of its foot's edge at the 8.8
    degrees it falls past, its centre of mass over that edge within the
    felt's reach, stands balanced, not even creeping: it sleeps as it
    leans, in the kernel and in the plain Python, 'propped' on nothing,
    counted down, where it once stayed awake for ever, the shot waiting
    on it. Tipped 8.2 degrees it still rocks back and stands; 9.4, it
    still falls. So too over the flat between two points of that
    edge, where it falls past 8.2 degrees: let go there it sleeps as it
    leans, six tenths of a degree short of it it stands again, as much
    past it it falls."""
    fast, slow = tipped(8.8), tipped(8.8)
    MOTION.played((), fast, 1.0)
    slow.playedSlowly((), 0.8, CLOTH)
    for field in (fast, slow):
      pin = field.pins[0]
      self.assertEqual((pin.awake, pin.propped), (False, False))
      self.assertTrue(8.0 < math.degrees(field.tilt(pin)) < 9.5)
      self.assertEqual(field.fallen(), ((1, '?'),))
    self.assertTrue(MOTION.resting((), fast))
    back = tipped(8.2)
    MOTION.played((), back, 4.0)
    self.assertTrue(back.stands(back.pins[0]))
    self.assertFalse(back.pins[0].awake)
    over = tipped(9.4)
    MOTION.played((), over, 1.5)
    self.assertGreater(math.degrees(over.tilt(over.pins[0])), 80.0)
    for way, middle in ((0.0, 8.8), (22.5, 8.15)):
      field = tippedOver(middle, way)
      pin = field.pins[0]
      MOTION.played((), field, 1.0)
      self.assertEqual((pin.awake, pin.propped), (False, False), way)
      self.assertLess(abs(math.degrees(field.tilt(pin)) - middle), 0.05)
      self.assertEqual(field.fallen(), ((1, '?'),))
      self.assertTrue(MOTION.resting((), field))
      back = tippedOver(middle - 0.6, way)
      self.assertLess(playedOut(back, 6.0), 6.0, way)
      self.assertTrue(back.stands(back.pins[0]), way)
      over = tippedOver(middle + 0.6, way)
      self.assertLess(playedOut(over, 6.0), 6.0, way)
      self.assertGreater(math.degrees(over.tilt(over.pins[0])), 80.0, way)

  def test_creepers_stand(self) -> None:
    """A pin the felt slows but cannot hold is not balanced: let go at
    rest over the flat between two points of its foot's edge a third
    of a degree short of the 8.2 it falls past, it creeps back, its
    top a fiftieth of a mm a second, for some seconds, then rocks back
    and stands, counted standing; it is not put to sleep as it leans,
    counted down, as it was for a while, the felt's hold taken for
    rest. A second on it is awake yet, in the kernel and in the plain
    Python, and it stands within 20 s; as much past the 8.2 it creeps
    over and lies. Nearer the 8.2 than a fifth of a degree it creeps
    less than a hundredth of a mm a second, and sleeps as it leans
    ('test_balanced_sleeps'): balanced, for all a shot can wait."""
    for degrees in (7.82, 7.85):
      field = tippedOver(degrees, 22.5)
      pin = field.pins[0]
      MOTION.played((), field, 1.0)
      self.assertTrue(pin.awake, degrees)
      self.assertLess(abs(math.degrees(field.tilt(pin)) - degrees), 0.05)
      self.assertLess(playedOut(field, 20.0), 20.0, degrees)
      self.assertTrue(field.stands(pin), degrees)
      self.assertEqual(field.fallen(), (), degrees)
    slow = tippedOver(7.85, 22.5)
    slow.playedSlowly((), 1.0, CLOTH)
    self.assertTrue(slow.pins[0].awake)
    self.assertLess(abs(math.degrees(slow.tilt(slow.pins[0])) - 7.85), 0.05)
    over = tippedOver(8.46, 22.5)
    pin = over.pins[0]
    MOTION.played((), over, 1.0)
    self.assertTrue(pin.awake)
    self.assertLess(playedOut(over, 20.0), 20.0)
    self.assertGreater(math.degrees(over.tilt(pin)), 80.0)

  def test_creepers_end(self) -> None:
    """No pin the felt slows holds a shot open for long. Let go at
    rest over the flat between two points of its foot's edge, and 0.7
    degrees round from its middle, from a quarter of a degree short of
    the 8.2 it falls past to a third of a degree past it, every
    fiftieth of a degree, each is asleep within 32 s, standing,
    leaning or lying; and so are the slowest lies found, by the edges
    of the band that sleeps leaning: 7.964 degrees (it stands after
    27 s), 8.3534 (it lies after 29 s) and 8.0021 a fifth of a degree
    round from the flat's middle (it stands after 29 s, the longest
    wait measured). A shot may last a minute. Were pins creeping half
    as fast left awake too ('creep' 0.005), seven of these would be
    awake yet."""
    lies = [(way, 7.9 + 0.02 * k) for way in (22.5, 23.2)
            for k in range(31)]
    lies += [(22.5, 7.964), (22.5, 8.3534), (67.698, 8.0021)]
    for way, degrees in lies:
      field = tippedOver(degrees, way)
      self.assertLess(playedOut(field, 32.0), 32.0, (way, degrees))

  def test_asleep_holds(self) -> None:
    """A pin asleep holds against a ball barely coming into it, as the
    cloth does: a ball rolled into a standing pin from a hair off at
    5 mm/s leaves it asleep on its spot, credited to no ball; at
    50 mm/s it wakes it, credited to that ball. In the kernel and in
    the plain Python, there on a cloth pushing no ball back as its roll
    ends (the kernel's steps near a pin leave that out)."""
    x, y = TABLE.pinSpots()[3]
    plain = PinField(TABLE, (3,))
    touch = max(math.sqrt(max((RADIUS + size) ** 2
                              - (z + plain.centre - RADIUS) ** 2, 0.0))
                for _, _, z, size in plain.spheres)
    for speed, credit in ((5.0, ''), (50.0, 'white')):
      ball = rolling('white', x, y - touch - 0.05, speed)
      fast, slow = PinField(TABLE, (3,)), PinField(TABLE, (3,))
      MOTION.played((ball,), fast, 0.2)
      slow.playedSlowly((ball,), 0.2, Cloth(*CLOTH[:4], 0.0, *CLOTH[5:]))
      for field in (fast, slow):
        pin = field.pins[0]
        self.assertEqual(pin.credit, credit)
        if not credit:
          self.assertFalse(pin.awake)
          self.assertEqual(pin.p[:2], [x, y])
          self.assertEqual(field.fallen(), ())

  def test_held_sleeps(self) -> None:
    """A pin held by what it leans on may sleep as it leans: of twelve
    pins let fall against the foot cushion from 45 to 95 mm off it,
    most end asleep leaning on it (the rest slide down to lie, or go on
    rattling on its edge), each of those 'propped', counted down; and a
    pin fallen onto a standing one: both are asleep within 5 s, however
    they end, neither waking the other for ever."""
    spot = TABLE.pinSpots()[1][1]
    leaned = 0
    for degrees in (12.0, 20.0):
      for far in (45.0, 55.0, 65.0, 75.0, 85.0, 95.0):
        field = tipped(degrees)
        pin = field.pins[0]
        reach = field.shape.foot() * math.cos(math.radians(degrees))
        pin.p = [700.0, pin.p[1] - spot + far + reach, pin.p[2]]
        MOTION.played((), field, 3.0)
        lean = math.degrees(field.tilt(pin))
        if not pin.awake and 20.0 < lean < 80.0:
          leaned += 1
          self.assertTrue(pin.propped, (degrees, far))
          self.assertFalse(field.stands(pin))
    self.assertGreaterEqual(leaned, 6)
    x, y = TABLE.pinSpots()[0]
    for degrees, apart in ((12.0, 50.0), (12.0, 75.0), (25.0, 60.0),
                           (25.0, 90.0)):
      pair = PinField(TABLE, (0, 1))
      falling = tipped(degrees).pins[0]
      falling.p = [x, falling.p[1] - spot + y + apart, falling.p[2]]
      pair.pins[1] = falling
      MOTION.played((), pair, 5.0)
      self.assertFalse(pair.awake(), (degrees, apart))
      self.assertFalse(pair.stands(falling))

  def test_cushion_gives_no_energy(self) -> None:
    """A pin knocked into a cushion's block comes off it with no more
    energy than it brought, in the kernel and in the plain Python,
    where the block once threw it back with up to seven times as much,
    its stiff spring stepped too coarsely. Pins thrown at a block from
    the air, turning, no ball on the table: between its knocks a pin's
    energy, of its motion, its turning and its height, only falls (5 %
    and 2 mJ for the steps' hair). And a ball rolled square at the head
    pin sends it into the head cushion: from when the ball is 200 mm
    behind it the pin's energy never rises."""
    for number, state in enumerate(THROWN):
      for slowly in (False, True)[:2 if number < 2 else 1]:
        field = thrown(*(list(part) for part in state))
        pin = field.pins[0]
        least = energyOf(field, pin)
        for _ in range(100):
          if slowly:
            field.playedSlowly((), 0.004, CLOTH)
          else:
            MOTION.played((), field, 0.004)
          if pin.off or not pin.awake:
            break
          if inABlock(field, pin):
            continue
          now = energyOf(field, pin)
          self.assertLess(now, 1.05 * least + 2.0, (number, slowly))
          least = min(least, now)
    x, y = TABLE.pinSpots()[3]
    shots = ((3750.0, 3.0, True), (3750.0, 3.0, False),
             (5250.0, 5.0, False), (5500.0, -6.0, False))
    for speed, off, slowly in shots:
      field = PinField(TABLE, (3,))
      pin = field.pins[0]
      balls = (rolling('white', x + off, y - 300.0, speed),)
      most = None
      for _ in range(150):
        if slowly:
          balls = field.playedSlowly(balls, 0.004, CLOTH)
        else:
          balls, _ = MOTION.played(balls, field, 0.004)
        if pin.off:
          break
        now = energyOf(field, pin)
        if math.hypot(pin.p[0] - balls[0].x, pin.p[1] - balls[0].y) < 200.0:
          most = None
          continue
        if most is not None:
          self.assertLess(now, 1.05 * most + 2.0, (speed, off, slowly))
        most = now if most is None else max(most, now)

  def test_step_agrees(self) -> None:
    """One step of the kernel and one of the plain Python, from the
    same state, leave the pins alike, their speeds and spins to nine
    places, and whether each sleeps, is off, is credited: a ball with
    side spin pressed into a pin, and one off its middle (the ball's
    speed taken anew for the rub); a pin lying and rolling; one into a
    cushion; one twisting on its foot's edge and one balanced there
    (the felt's grip, and its hold: still for that step); three in a
    row, the first struck, the one it wakes pushing the third in the
    same step; a pin evaporated past the left cushion, asleep,
    still marked 'propped' as it slept before it was knocked off the
    table, beside a pin that moves: it is left where it evaporated,
    out of play, not woken to be thrown back onto the table by the
    cushion's block; and pins lying, falling asleep in that step: two
    side by side, half a mm apart, each 'propped' by the other, which
    may be knocked away, and one beside a cushion's block, which holds
    nothing of it, not 'propped'. And a pin balanced on its foot's
    edge, still, a hair short of the time it may sleep after: bearing
    on the felt it falls asleep in that step; the same pin 5 mm up in
    the air, bearing on nothing, does not, and falls, in both: no pin
    sleeps hanging in the air (play does not get there, whatever lifts
    a pin holding it; the rule is held whole all the same). The turn
    alone
    differs, exact in the plain Python, to the first order in the
    kernel. And the step is as long in both: by a pin evaporated (it
    meets nothing), and by a cushion's block, fine as a pin's foot is
    about to knock it, coarse while it is still 20 mm off."""
    x, y = TABLE.pinSpots()[3]
    states = []
    for side, spin in ((0.0, 40.0), (6.0, 0.0), (-5.0, -30.0)):
      field = PinField(TABLE, (3,))
      deep = math.sqrt((RADIUS + field.widest - 0.4) ** 2 - side * side)
      ball = Ball('white', x + side, y - deep, STILL, 0.0, 1500.0,
                  -1500.0 / RADIUS, 0.0, spin)
      states.append(('ball %r' % ((side, spin),), field, (ball,)))
    field = lying(x, y)
    field.pins[0].w, field.pins[0].v = [0.0, -20.0, 0.0], [-190.0, 0.0, 0.0]
    states.append(('rolling', field, ()))
    field = PinField(TABLE, (0,))
    pin = field.pins[0]
    pin.q = _turned([1.0, 0.0, 0.0, 0.0], [0.0, math.radians(-20.0), 0.0],
                    1.0)
    pin.p, pin.v, pin.w = [22.0, 800.0, 43.0], [-200.0, 30.0, 0.0], [
      0.0, -3.0, 1.0]
    pin.awake = True
    states.append(('cushion', field, ()))
    states.append(('twisting', twisting(30.0), ()))
    field = tipped(8.8)
    field.pins[0].p[2] -= 0.001
    states.append(('balanced', field, ()))
    field = PinField(TABLE, (0, 2, 1))
    first, middle, last = field.pins
    apart = 2.0 * field.widest - 0.3
    middle.p = [x + 200.0, y, middle.p[2]]
    first.p = [middle.p[0] - apart, y, first.p[2]]
    last.p = [middle.p[0] + apart, y, last.p[2]]
    first.v, first.awake = [800.0, 0.0, 0.0], True
    first.mover = first.credit = 'white'
    states.append(('row', field, (Ball('white', 200.0, 300.0),)))
    field = PinField(TABLE, (0, 1))
    gone, moving = field.pins
    gone.p = [-0.5, 900.0, 60.0]
    gone.off, gone.awake, gone.propped = True, False, True
    moving.awake, moving.w = True, [0.5, 0.0, 0.0]
    states.append(('evaporated', field, ()))
    slack, nearly = PinContacts().slack, PinContacts().settle - 1e-6
    beside = PinField(TABLE, (0, 1))
    for k, pin in enumerate(beside.pins):
      pin.q = _turned([1.0, 0.0, 0.0, 0.0], [math.radians(92.97), 0.0, 0.0],
                      1.0)
      pin.p = [x + 300.0 + k * (2.0 * beside.widest + 0.5), y, 9.2]
      pin.awake = True
    block = lying(700.0, TABLE.table.length - 45.6)
    for tag, field in (('side by side', beside), ('by a block', block)):
      MOTION.played((), field, 1.0)
      self.assertFalse(field.awake(), tag)
      for pin in field.pins:
        pin.awake, pin.propped, pin.quiet = True, False, nearly
      states.append((tag, field, ()))
    gap = beside.pins[1].p[0] - beside.pins[0].p[0] - 2.0 * beside.widest
    self.assertTrue(0.0 < gap < slack, gap)
    self.assertTrue(0.0 < block._blockGap(block.pins[0]) < slack)
    for tag, lift in (('poised', -0.001), ('in the air', 5.0)):
      field = tipped(8.8)
      field.pins[0].p[2] += lift
      field.pins[0].quiet = PinContacts().poise - 1e-6
      states.append((tag, field, ()))
    for tag, fast, balls in states:
      slow = PinField(TABLE, tuple(pin.number for pin in fast.pins))
      for one, other in zip(fast.pins, slow.pins):
        other.p, other.v = list(one.p), list(one.v)
        other.q, other.w = list(one.q), list(one.w)
        other.awake, other.credit = one.awake, one.credit
        other.mover, other.quiet = one.mover, one.quiet
        other.off, other.propped = one.off, one.propped
      rows = [list(ball) for ball in balls]
      self.assertEqual(MOTION.busy(balls, fast), True, tag)
      due = slow.stepFor(rows)
      used = MOTION.hitsOf(balls, fast).run(1e-12, True)[1]
      self.assertEqual(used, due, tag)
      slow.step(rows, used)
      for one, other in zip(fast.pins, slow.pins):
        for mine, theirs in zip(one.v + one.w, other.v + other.w):
          self.assertAlmostEqual(mine, theirs, 9, tag)
        for mine, theirs in zip(one.q, other.q):
          self.assertAlmostEqual(mine, theirs, 6, tag)
        self.assertEqual(
          (one.awake, one.off, one.credit, one.mover, one.propped),
          (other.awake, other.off, other.credit, other.mover,
           other.propped), tag)
        self.assertAlmostEqual(one.quiet, other.quiet, 12, tag)
      if tag == 'row':
        self.assertTrue(fast.pins[2].awake)
        self.assertEqual(fast.pins[2].credit, 'white')
      if tag == 'balanced':
        self.assertEqual(fast.pins[0].quiet, used)
      if tag == 'evaporated':
        for field in (fast, slow):
          pin = field.pins[0]
          self.assertEqual((pin.off, pin.awake), (True, False))
          self.assertEqual(pin.p, [-0.5, 900.0, 60.0])
      if tag in ('side by side', 'by a block'):
        for field in (fast, slow):
          for pin in field.pins:
            self.assertEqual((pin.awake, pin.propped),
                             (False, tag == 'side by side'), tag)
      if tag in ('poised', 'in the air'):
        for field in (fast, slow):
          pin = field.pins[0]
          self.assertEqual((pin.awake, pin.quiet),
                           (tag == 'in the air', 0.0), tag)
          self.assertEqual(pin.v[2] < 0.0, tag == 'in the air', tag)
    coarse = PinContacts().coarse
    field = PinField(TABLE, (0, 1))
    moving, gone = field.pins
    gone.off = True
    gone.p = [moving.p[0] + 15.0, moving.p[1], moving.p[2]]
    moving.awake, moving.v = True, [3000.0, 0.0, 0.0]
    self.assertEqual(field.stepFor([]), coarse)
    self.assertEqual(MOTION.hitsOf((), field).run(1e-12, True)[1], coarse)
    for clear, step in ((0.5, 0.1 / 3000.0), (20.0, coarse)):
      field = lying(700.0, TABLE.table.length - 45.1 - clear)
      field.pins[0].v = [0.0, 3000.0, 0.0]
      self.assertAlmostEqual(field._blockGap(field.pins[0]), clear, 1)
      due = field.stepFor([])
      self.assertAlmostEqual(due, step, 12)
      self.assertEqual(MOTION.hitsOf((), field).run(1e-12, True)[1], due)

  def test_rows(self) -> None:
    """The pins as a sample holds them come back as they were: where
    they are, how they are turned, the ball each is credited to."""
    x, y = TABLE.pinSpots()[3]
    field = PinField(TABLE)
    MOTION.played((rolling('red', x, y - 250.0, 3000.0),), field, 0.3)
    names = ('white', 'yellow', 'red')
    again = PinField(TABLE)
    again.setRows(field.rows(names), names)
    self.assertEqual(again.fallen(), field.fallen())
    for one, other in zip(field.pins, again.pins):
      self.assertEqual((one.number, one.p, one.q, one.credit),
                       (other.number, other.p, other.q, other.credit))
