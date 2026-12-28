"""
PostureMeasures holds a turn against every line of what must hold: the
body, the stick, what they may not go through, the address, and how it
all moves.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy

from worQt.gaming.billiards._person._body_plan import SIDES, SOLE, TIPS
from worQt.gaming.billiards._person._body_plan import BodyPlan
from ._measurement import Measurement
from worQt.gaming.billiards._person._shot_decision import (
  FOLLOW_SECONDS, JOINT, STICK, STICK_LENGTH)
from ._turn_footage import AFTER, RATE

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._turn_footage import TurnFootage

#  What is measured, in the order it is said: (name, limit, unit, whether
#  the limit is the least). ALL LIMITS ARE CHOICES.
LINES = (
  #  The body.
  ('bone length off', 1.0, 'mm', False),
  ('girdle or fingers past range', 2.0, 'mm', False),
  ('bones off the person planned', 8.0, '%', False),
  ('knee bent the wrong way', 0.0, 'deg', False),
  ('elbow bent the wrong way', 0.0, 'deg', False),
  ('hip, spine or neck past range', 0.0, 'deg', False),
  #  The feet.
  ('both feet off the floor', 8.0, 'mm', False),
  ('foot under the floor', 4.0, 'mm', False),
  ('foot on the floor under the table', 0.0, 'mm', False),
  ('planted foot slides, a frame', 1.5, 'mm', False),
  ('foot lifted, no reach asking it', 0.0, 'mm', False),
  #  Through nothing.
  ('body through table', 5.0, 'mm', False),
  ('body through lying balls', 0.5, 'mm', False),
  ('body through rolling balls', 3.0, 'mm', False),
  ('body through pins', 0.5, 'mm', False),
  ('body through stick', 8.0, 'mm', False),
  ('body through itself', 25.0, 'mm', False),
  ('body through walls, other table', 0.0, 'mm', False),
  ('body from the player\'s eye', 250.0, 'mm', True),
  ('stick through table', 1.5, 'mm', False),
  ('stick through balls or pins', 1.0, 'mm', False),
  #  The address: from 1.7 s before the strike, if the stick lies on the
  #  decision's line by then, else from when it does and no later than
  #  1.2 s before, to the end of the follow through.
  ('stick off the game\'s line', 0.5, 'mm', False),
  ('stick on its line before', 1.2, 's', True),
  ('fingers off cloth or rail', 6.0, 'mm', False),
  ('stick off the bridge', 5.0, 'mm', False),
  ('bridge too near or far', 0.0, 'mm', False),
  ('bridge hand moves', 3.0, 'mm', False),
  ('grip off the stick', 12.0, 'mm', False),
  ('grip off the butt', 0.0, 'mm', False),
  ('grip slides along', 30.0, 'mm', False),
  ('forearm off plumb at the ball', 20.0, 'deg', False),
  ('forearm off square, raised cue', 40.0, 'deg', False),
  ('eyes beside the stick', 50.0, 'mm', False),
  ('eyes behind the ball', 100.0, 'mm', True),
  ('face off the ball and the line', 30.0, 'deg', False),
  ('raised cue: trunk leans', 45.0, 'deg', False),
  ('raised cue: wrist over the cloth', 60.0, 'mm', True),
  #  The turn.
  ('decision to strike, longest', 3.0, 's', False),
  ('decision to strike, shortest', 2.0, 's', True),
  ('the longest, less his walk', 3.0, 's', False),
  ('feathers not two or three', 0.0, 'off', False),
  ('last draw off the backswing', 10.0, 'mm', False),
  ('tip in the ball before the strike', 0.5, 'mm', False),
  ('tip off the ball at the strike', 1.0, 'mm', False),
  ('follow through amiss', 0.0, 'mm', False),
  ('upright again after', 3.0, 's', False),
  ('from the rails at the end', 550.0, 'mm', True),
  ('chest still while thinking', 3.0, 'mm/s', True),
  ('face on a ball, share of time', 0.6, '', True),
  ('walks too fast', 1800.0, 'mm/s', False),
  ('joint too fast, share of limit', 1.0, '', False),
  ('joint jerks, share of limit', 1.0, '', False),
  ('asked again, another answer', 0.01, 'mm', False),
  ('next turn begins elsewhere', 1.0, 'mm', False),
  ('phase not a known word', 0.0, '', False),
  ('a frame, the processor', 1.0, 'ms', False),
  ('begin and decide, the processor', 50.0, 'ms', False),
)

FLEXED = 150.0  # degrees a knee or an elbow bends at most
STRAIGHT = 14.0  # degrees bent under which a limb has no side it bends to
ARM_TWIST, LEG_TWIST = 110.0, 60.0  # degrees either side of straight on
STEEP, RAISED = 25.0, 30.0  # degrees of rise from which a cue is raised
#  mm: how far behind the ball the bridge is, past the backswing at least,
#  and at most; and how much nearer the ball the eyes may be when the cue
#  is raised, almost over it.
BRIDGE = (20.0, 450.0, 100.0)
REACH = 600.0  # mm over the table from which a foot may be lifted
UPRIGHT = 1500.0  # mm the head's middle is over the floor of one standing
FACED = 35.0  # degrees off a ball the face still looks at it
SLIM = 14.0  # mm between the balls a limb is measured as
_LAID = 0.5  # mm off its line the stick at most is while it lies on it
SETTLED = 1.7  # s before the strike from when all of the address holds
WALK = 1500.0  # mm/s, a walk round the table
#  mm/s and m/s^2 a joint may do, a person walking briskly and playing.
_LIMITS = {
  'trunk': (('pelvis', 'chest', 'neck', 'leftHip', 'rightHip',
             'leftShoulder', 'rightShoulder'), 2500.0, 30.0),
  'head': (('head', 'eyes'), 2800.0, 40.0),
  'arm': (('leftElbow', 'rightElbow', 'leftWrist', 'rightWrist',
           'leftHand', 'rightHand', 'bridge', *TIPS), 4000.0, 70.0),
  'leg': (('leftKnee', 'rightKnee', 'leftAnkle', 'rightAnkle', 'leftHeel',
           'rightHeel', 'leftToe', 'rightToe'), 5500.0, 100.0),
  'stick': (('tip', 'butt'), 8000.0, 160.0),
}
_HANDS = ('leftPalm', 'rightFist', *TIPS)


class PostureMeasures:
  """
  PostureMeasures is every 'Measurement' of 'LINES', filled in turn by
  turn: 'take' holds a 'TurnFootage' against them all, 'said' tells them
  a line each, and 'all' returns them. The body is measured as balls laid
  close along the bars of its plan ('BodyPlan.shapes'), every one of them
  against everything at every frame.
  """

  __slots__ = ('phases', 'kept', 'words')

  def __init__(self, phases: tuple) -> None:
    """The '__init__' method begins with nothing seen."""
    self.phases = phases
    self.kept = {line[0]: Measurement(*line) for line in LINES}
    self.words = {'chalk': [0, 0], 'blocked': 0, 'feathers': []}

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def all(self, ) -> tuple:
    """The 'all' method returns every measurement, in order."""
    return tuple(self.kept.values())

  def said(self, ) -> list:
    """The 'said' method returns the lines to print."""
    lines = [one.said() for one in self.all()]
    broken = sum(1 for one in self.all() if not one.holds())
    lines.append('%d of %d lines do not hold' % (broken, len(self.all())))
    chalked, turns = self.words['chalk']
    lines.append('told only: chalked in %d of %d turns; feathers %r; the '
                 'game\'s own stick lay in a ball or pin in %d'
                 % (chalked, turns, self.words['feathers'][:40],
                    self.words['blocked']))
    return lines

  def take(self, film: TurnFootage, module: object) -> None:
    """The 'take' method holds the turn of 'film' against every line;
    'module' is asked for the 'Stance' that goes on from its end."""
    self.words['blocked'] += 1 if film.lie.decision.blocked else 0
    self._body(film)
    self._feet(film)
    self._through(film)
    first = self._stick(film)
    self._address(film, first)
    self._strike(film)
    self._turn(film)
    self._pace(film)
    self._again(film, module)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _seen(self, name: str, film: TurnFootage, values: object,
            moments: object = None, notes: object = None) -> None:
    """Hands 'values' of 'film' to the measurement 'name', at 'moments',
    all the frames' if not given."""
    moments = film.seconds if moments is None else moments
    self.kept[name].seen(film.lie.number, moments, values, notes)

  def _worstOf(self, name: str, film: TurnFootage, columns: list,
               notes: list) -> None:
    """Hands 'name' the worst of 'columns' at each frame, each column
    with its word."""
    table = numpy.array(columns)
    at = table.argmax(0)
    self._seen(name, film, table.max(0), None, [notes[k] for k in at])

  def _body(self, film: TurnFootage) -> None:
    """The bones, the girdle and the ways the joints bend."""
    j, plan = film.joints, film.plan
    bones = plan.bones()
    apart = {name: _long(j[a] - j[b]) for name, (a, b, _) in bones.items()}
    self._worstOf('bone length off', film,
                  [numpy.abs(apart[name] - bones[name][2])
                   for name in bones], list(bones))
    off = []
    ranges = plan.ranges()
    for a, b, least, most in ranges.values():
      long = _long(j[a] - j[b])
      off.append(numpy.maximum(least - long, long - most))
    self._worstOf('girdle or fingers past range', film, off, list(ranges))
    person = BodyPlan().bones()
    self._seen('bones off the person planned', film,
               [100.0 * abs(bones[name][2] / person[name][2] - 1.0)
                for name in person], 0.0, list(person))
    chest = _frameOf(j['neck'] - j['chest'],
                     j['rightShoulder'] - j['leftShoulder'])
    hips = _frameOf(j['chest'] - j['pelvis'], j['rightHip'] - j['leftHip'])
    elbows, knees, past, words = [], [], [], []
    for side in SIDES:
      upper = _unit(j[side + 'Elbow'] - j[side + 'Shoulder'])
      lower = _unit(j[side + 'Wrist'] - j[side + 'Elbow'])
      elbows.append(_hinge(upper, lower, -chest[0], chest[2], ARM_TWIST))
      thigh = _unit(j[side + 'Knee'] - j[side + 'Hip'])
      shank = _unit(j[side + 'Ankle'] - j[side + 'Knee'])
      knees.append(_hinge(thigh, shank, -hips[0], -hips[2], LEG_TWIST))
      #  A thigh swings forward to 130 degrees off the trunk, back to 45,
      #  out to 60.
      ahead = numpy.degrees(numpy.arctan2(_dot(thigh, hips[2]),
                                          -_dot(thigh, hips[0])))
      out = numpy.degrees(numpy.arcsin(numpy.clip(numpy.abs(
        _dot(thigh, hips[1])), 0.0, 1.0)))
      past.append(numpy.maximum(numpy.maximum(ahead - 130.0, -45.0 - ahead),
                                out - 60.0))
      words.append(side + ' hip')
    self._worstOf('elbow bent the wrong way', film, elbows, list(SIDES))
    self._worstOf('knee bent the wrong way', film, knees, list(SIDES))
    past.append(_between(j['chest'] - j['pelvis'], j['neck'] - j['chest'])
                - 50.0)
    past.append(_between(j['neck'] - j['chest'], j['head'] - j['neck'])
                - 70.0)
    past.append(_between(j['eyes'] - j['head'], chest[2]) - 90.0)
    self._worstOf('hip, spine or neck past range', film, past,
                  words + ['spine', 'neck', 'face on the chest'])

  def _feet(self, film: TurnFootage) -> None:
    """The feet, and whether one is lifted for the stroke for nothing."""
    self._steps(film)
    geometry = film.lie.geometry
    met, highs = film.atStrike, []
    for side in SIDES:
      highs.append(min(met[side + 'Heel'][1], met[side + 'Toe'][1]) - SOLE
                   - geometry.floor)
    reach = -geometry.outOf(met['bridge'][0], met['bridge'][2])
    lifted = max(highs) > 30.0
    self._seen('foot lifted, no reach asking it', film,
               [REACH - reach if lifted else -1.0], film.strike)

  def _steps(self, film: TurnFootage) -> None:
    """The feet: on the floor, outside the table, not sliding."""
    j, geometry = film.joints, film.lie.geometry
    lows, slides, unders = [], [], []
    for side in SIDES:
      heel, toe = j[side + 'Heel'], j[side + 'Toe']
      low = numpy.minimum(heel[:, 1], toe[:, 1]) - SOLE - geometry.floor
      lows.append(low)
      down = low <= 8.0
      moved = numpy.minimum(
        numpy.hypot(*numpy.diff(heel[:, ::2], 1, 0).T),
        numpy.hypot(*numpy.diff(toe[:, ::2], 1, 0).T))
      slides.append(numpy.where(down[1:] & down[:-1], moved, 0.0))
      inside = numpy.max([-_outs(geometry, j[side + end])
                          for end in ('Heel', 'Toe', 'Ankle')], 0)
      unders.append(numpy.where(down, inside, -1.0))
    self._seen('both feet off the floor', film, numpy.minimum(*lows))
    self._seen('foot under the floor', film, -numpy.minimum(*lows))
    self._worstOf('foot on the floor under the table', film, unders,
                  list(SIDES))
    worst = numpy.maximum(*slides)
    self._seen('planted foot slides, a frame', film, worst,
               film.seconds[1:])

  def _through(self, film: TurnFootage) -> None:
    """The body and the stick against everything they may not go
    through."""
    lie, j = film.lie, film.joints
    geometry, decision = lie.geometry, lie.decision
    points, thick, owner, names = _balls(film)
    frames, many = points.shape[:2]
    flat = points.reshape(-1, 3)

    def told(name: str, deep: numpy.ndarray) -> None:
      """Hands on how deep each ball of the body lies in something."""
      at = deep.argmax(1)
      self._seen(name, film, deep.max(1), None,
                 [names[owner[k]] for k in at])

    told('body through table',
         thick - geometry.distances(flat).reshape(frames, many))
    told('body through walls, other table',
         thick - geometry.roomDistances(flat).reshape(frames, many))
    after = film.seconds >= film.strike
    lying = numpy.full((frames, many), -1e3)
    for place in film.balls.values():
      apart = _long(points - place[:, None, :])
      lying = numpy.maximum(lying, thick + lie.radius - apart)
    at = lying.argmax(1)
    words = [names[owner[k]] for k in at]
    for name, mask in (('body through lying balls', ~after),
                       ('body through rolling balls', after)):
      chosen = numpy.flatnonzero(mask)
      self._seen(name, film, lying.max(1)[chosen], film.seconds[chosen],
                 [words[k] for k in chosen])
    if lie.pins:
      deep = numpy.full((frames, many), -1e3)
      for foot in lie.pins:
        side = numpy.hypot(points[:, :, 0] - foot[0],
                           points[:, :, 2] - foot[2]) - 10.0
        over = numpy.maximum(points[:, :, 1] - 120.0, 0.0)
        apart = numpy.where(side > 0.0, numpy.hypot(side, over),
                            numpy.where(over > 0.0, over, side))
        deep = numpy.maximum(deep, thick - apart)
      standing = numpy.flatnonzero(~after)
      at = deep.argmax(1)
      self._seen('body through pins', film, deep.max(1)[standing],
                 film.seconds[standing],
                 [names[owner[at[k]]] for k in standing])
    eye = numpy.array(lie.watcher)
    near = _long(points - eye) - thick
    self._seen('body from the player\'s eye', film, near.min(1), None,
               [names[owner[k]] for k in near.argmin(1)])
    #  The stick, a straight line, against each ball of the body but the
    #  hands that hold it.
    way = _unit(j['butt'] - j['tip'])[:, None, :]
    offs = points - j['tip'][:, None, :]
    along = numpy.clip(_dot(offs, way), 0.0, STICK_LENGTH)
    apart = _long(offs - along[:, :, None] * way)
    deep = thick + _thick(along) - apart
    hands = numpy.array([names[k] in _HANDS for k in owner])
    told('body through stick', numpy.where(hands, -1e3, deep))
    self._itself(film, points, thick, owner, names)
    self._stickThrough(film, after, decision)

  def _itself(self, film: TurnFootage, points: numpy.ndarray,
              thick: numpy.ndarray, owner: numpy.ndarray,
              names: list) -> None:
    """The body against itself, the pieces that may meet and are not
    joined."""
    def of(*pieces: str) -> numpy.ndarray:
      return numpy.array([names[k] in pieces for k in owner])

    trunk = of('ribs', 'waist', 'hips', 'skull', 'nape')
    pairs = [(of('leftForearm', 'leftPalm'), trunk, 'left arm in trunk'),
             (of('rightForearm', 'rightFist'), trunk, 'right arm in trunk'),
             (of('leftForearm', 'leftPalm'),
              of('rightForearm', 'rightFist', 'rightUpperArm'), 'arms'),
             (of('leftShank', 'leftSole', 'leftThigh'),
              of('rightShank', 'rightSole'), 'legs'),
             (of('leftShank', 'leftSole'), of('rightThigh'), 'legs'),
             (of('leftUpperArm', 'rightUpperArm'), of('skull'),
              'arm in head')]
    columns = []
    for one, other, _ in pairs:
      a, b = points[:, one], points[:, other]
      apart = _long(a[:, :, None, :] - b[:, None, :, :])
      deep = thick[one][None, :, None] + thick[other][None, None, :] - apart
      columns.append(deep.reshape(len(a), -1).max(1))
    self._worstOf('body through itself', film, columns,
                  [pair[2] for pair in pairs])

  def _stickThrough(self, film: TurnFootage, after: numpy.ndarray,
                    decision: object) -> None:
    """The stick against the table, the balls and the pins; the balls and
    pins the game's own stick lies in are left out before the strike."""
    lie, j = film.lie, film.joints
    along = numpy.linspace(12.0, STICK_LENGTH, 74)
    way = _unit(j['butt'] - j['tip'])
    line = j['tip'][:, None, :] + along[None, :, None] * way[:, None, :]
    thick = _thick(along)
    deep = thick - lie.geometry.distances(line.reshape(-1, 3)).reshape(
      line.shape[:2])
    self._seen('stick through table', film, deep.max(1))
    columns, words = [numpy.full(len(line), -1e3)], ['']
    for name, places in film.balls.items():
      inside = (thick + lie.radius
                - _long(line - places[:, None, :])).max(1)
      if name in decision.blocked:
        inside = numpy.full(len(line), -1e3)
      columns.append(inside)
      words.append(name)
    for foot in lie.pins:
      name = 'pin%d' % lie.pins.index(foot)
      if any(word.startswith('pin') for word in decision.blocked):
        continue
      side = numpy.hypot(line[:, :, 0] - foot[0], line[:, :, 2] - foot[2])
      inside = numpy.where(line[:, :, 1] - thick < 120.0,
                           10.0 + thick - side, -1e3).max(1)
      columns.append(numpy.where(after, -1e3, inside))
      words.append(name)
    self._worstOf('stick through balls or pins', film, columns, words)

  def _stick(self, film: TurnFootage) -> int:
    """How the stick lies on the decision's line; returns the first
    frame from which it does so without a break until the strike."""
    off, _ = _onLine(film.joints['tip'], film.joints['butt'],
                     film.lie.decision)
    last = film.frameAt(film.strike) - 1
    first = last
    while first > 0 and off[first - 1] <= _LAID:
      first -= 1
    if off[last] > _LAID:
      first = last + 1
    self._seen('stick on its line before', film,
               film.strike - film.seconds[min(first, last)], film.strike)
    begin = min(max(first, film.frameAt(film.strike - SETTLED)),
                film.frameAt(film.strike - 1.2))
    end = film.frameAt(film.strike + FOLLOW_SECONDS)
    self._seen('stick off the game\'s line', film, off[begin:end],
               film.seconds[begin:end])
    return begin

  def _address(self, film: TurnFootage, begin: int) -> None:
    """The hands, the forearm and the head over the stick, from frame
    'begin' to the end of the stroke."""
    lie, j = film.lie, film.joints
    decision, geometry = lie.decision, lie.geometry
    end = film.frameAt(film.strike + FOLLOW_SECONDS)
    meets = film.frameAt(film.strike)
    when, moments = slice(begin, end), film.seconds[begin:end]
    tips = numpy.array([[abs(x_[1] - 9.0 - geometry.surfaceAt(x_[0], x_[2]))
                         for x_ in j[tip][when]] for tip in TIPS])
    self._seen('fingers off cloth or rail', film, numpy.sort(tips, 0)[1],
               moments)
    start, way = numpy.array(decision.tip), numpy.array(decision.way)

    def onLine(points: numpy.ndarray) -> tuple:
      """Returns how far along the decision's line 'points' lie and how
      far off it."""
      offs = points - start
      along = offs @ way
      return along, _long(offs - along[:, None] * way)

    _, backs = _onLine(j['tip'], j['butt'], decision)
    along, apart = onLine(j['bridge'][when])
    self._seen('stick off the bridge', film,
               numpy.abs(apart - _thick(numpy.maximum(
                 along - backs[when], 0.0))), moments)
    least = (0.0 if decision.rise >= STEEP else BRIDGE[0]) \
      + decision.backswing
    self._seen('bridge too near or far', film,
               numpy.maximum(least - along, along - BRIDGE[1]), moments)
    self._seen('bridge hand moves', film, numpy.maximum(
      _long(j['bridge'][when] - film.atStrike['bridge']),
      _long(j['leftHand'][when] - film.atStrike['leftHand'])), moments)
    along, apart = onLine(j['rightHand'][when])
    held = along - backs[when]
    self._seen('grip off the stick', film, apart, moments)
    self._seen('grip off the butt', film,
               numpy.maximum(JOINT - held, held - STICK_LENGTH), moments)
    self._seen('grip slides along', film, [held.max() - held.min()],
               film.strike)
    met = film.atStrike
    forearm = met['rightWrist'] - met['rightElbow']
    if decision.rise < STEEP:
      self._seen('forearm off plumb at the ball', film,
                 [_angle(forearm, (0.0, -1.0, 0.0))], film.strike)
    else:
      self._seen('forearm off square, raised cue', film,
                 [abs(90.0 - _angle(forearm, decision.way))], film.strike)
    before = slice(begin, meets)
    aim, ball = numpy.array(decision.aim), numpy.array(decision.ball)
    offs = j['eyes'][before] - start
    self._seen('eyes beside the stick', film,
               numpy.abs(offs[:, 0] * -aim[2] + offs[:, 2] * aim[0]),
               film.seconds[before])
    self._seen('eyes behind the ball', film,
               (BRIDGE[2] if decision.rise >= STEEP else 0.0)
               - (j['eyes'][before] - ball) @ aim, film.seconds[before])
    face = j['eyes'][before] - j['head'][before]
    self._seen('face off the ball and the line', film, numpy.minimum(
      _between(face, ball - j['eyes'][before]),
      _between(face, numpy.broadcast_to(aim, face.shape))),
               film.seconds[before])
    if decision.rise >= RAISED:
      self._seen('raised cue: trunk leans', film,
                 [_angle(met['neck'] - met['pelvis'], (0.0, 1.0, 0.0))],
                 film.strike)
      wrist = met['leftWrist']
      self._seen('raised cue: wrist over the cloth', film,
                 [wrist[1] - geometry.surfaceAt(wrist[0], wrist[2])],
                 film.strike)

  def _strike(self, film: TurnFootage) -> None:
    """The feathering, the last draw, the ball met and the follow
    through."""
    j, decision = film.joints, film.lie.decision
    off, backs = _onLine(j['tip'], j['butt'], decision)
    last = film.frameAt(film.strike)
    first = last
    while first > 0 and off[first - 1] <= _LAID:
      first -= 1
    peaks = _peaks(backs[first:last])
    feathers = max(len(peaks) - 1, 0)
    self.words['feathers'].append(feathers)
    self._seen('feathers not two or three', film,
               [max(2 - feathers, feathers - 3)], film.strike)
    most = peaks[-1] if peaks else 0.0
    self._seen('last draw off the backswing', film,
               [abs(most - decision.backswing)], film.strike)
    self._seen('tip in the ball before the strike', film,
               -backs[first:last] if last > first else [0.0],
               film.seconds[first:last] if last > first else film.strike)
    met = film.atStrike
    missed, back = _onLine(met['tip'][None], met['butt'][None], decision)
    self._seen('tip off the ball at the strike', film,
               [math.hypot(float(back[0]), float(missed[0]))], film.strike)
    past = -backs[film.frameAt(film.strike + FOLLOW_SECONDS)]
    self._seen('follow through amiss', film,
               [max(0.2 * decision.backswing - past, past - 200.0)],
               film.strike + FOLLOW_SECONDS)

  def _turn(self, film: TurnFootage) -> None:
    """The turn round the stroke: thinking, watching, getting up and
    out of the way."""
    j, geometry = film.joints, film.lie.geometry
    seconds, strike = film.seconds, film.strike
    lead = strike - film.decided
    self._seen('decision to strike, longest', film, [lead], strike)
    self._seen('decision to strike, shortest', film, [lead], strike)
    begun, met = film.frameAt(film.decided), film.frameAt(strike)
    walk = numpy.hypot(*numpy.diff(j['pelvis'][begun:met, ::2], 1, 0).T)
    self._seen('the longest, less his walk', film,
               [lead - walk.sum() / WALK], strike)
    tall = (j['head'][:, 1] - geometry.floor > UPRIGHT) & (_between(
      j['neck'] - j['pelvis'], numpy.array((0.0, 1.0, 0.0))) < 20.0)
    up = seconds[(seconds > strike) & tall]
    self._seen('upright again after', film,
               [up[0] - strike if len(up) else AFTER + 1.0], strike)
    pelvis = j['pelvis'][-1]
    self._seen('from the rails at the end', film,
               [geometry.outOf(pelvis[0], pelvis[2])], seconds[-1])
    thinks = film.frameAt(film.decided)
    if film.decided > 1.5:
      went = _long(numpy.diff(j['chest'][:thinks], 1, 0)).sum()
      self._seen('chest still while thinking', film,
                 [went / film.decided], film.decided)
    looks = (seconds < film.decided) | ((seconds > strike + 0.3)
                                        & (seconds < strike + 4.0))
    face = (j['eyes'] - j['head'])[looks]
    least = numpy.min([_between(face, (places - j['eyes'])[looks])
                       for places in film.balls.values()], 0)
    self._seen('face on a ball, share of time', film,
               [float((least < FACED).mean())], strike)
    hands = numpy.minimum(_long(j['tip'] - j['leftHand']),
                          _long(j['tip'] - j['rightHand']))
    self.words['chalk'][0] += 1 if (hands[:thinks] < 90.0).any() else 0
    self.words['chalk'][1] += 1
    strange = [0.0 if word in self.phases else 1.0 for word in film.phases]
    self._seen('phase not a known word', film, strange, None, film.phases)
    self._seen('a frame, the processor', film,
               [float(numpy.median(film.frameMs))], strike)
    self._seen('begin and decide, the processor', film, [film.madeMs],
               film.decided)

  def _pace(self, film: TurnFootage) -> None:
    """How fast everything goes and how suddenly."""
    j = film.joints
    walk = RATE * numpy.hypot(*numpy.diff(j['pelvis'][:, ::2], 1, 0).T)
    self._seen('walks too fast', film, walk, film.seconds[1:])
    fast, jerks, words = [], [], []
    for names, speed, push in _LIMITS.values():
      for name in names:
        went = numpy.diff(j[name], 1, 0) * RATE
        fast.append(_long(went) / speed)
        jerks.append(_long(numpy.diff(went, 1, 0)) * RATE / 1000.0 / push)
        words.append(name)
    for name, table, moments in (
        ('joint too fast, share of limit', fast, film.seconds[1:]),
        ('joint jerks, share of limit', jerks, film.seconds[1:-1])):
      table = numpy.array(table)
      self._seen(name, film, table.max(0), moments,
                 [words[k] for k in table.argmax(0)])

  def _again(self, film: TurnFootage, module: object) -> None:
    """The stance asked again for moments gone by, out of order, and the
    next turn's stance begun from the last frame."""
    picked = list(range(film.frameAt(film.decided), len(film.seconds),
                        37))[::-1]
    apart, moments = [], []
    for k in picked:
      joints = film.stance.jointsAt(film.seconds[k])
      apart.append(max(math.dist(joints[name], film.joints[name][k])
                       for name in film.joints))
      moments.append(film.seconds[k])
    self._seen('asked again, another answer', film, apart, moments)
    last = {name: places[-1] for name, places in film.joints.items()}
    after = module.Stance(film.lie.undecided(),
                          film.carryover()).jointsAt(0.0)
    self._seen('next turn begins elsewhere', film,
               [max(math.dist(after[name], last[name]) for name in last)],
               film.seconds[-1])


def _long(vectors: numpy.ndarray) -> numpy.ndarray:
  """Returns how long each of 'vectors', its last axis three, is."""
  return numpy.sqrt((vectors * vectors).sum(-1))


def _unit(vectors: numpy.ndarray) -> numpy.ndarray:
  """Returns 'vectors' made of length one."""
  return vectors / numpy.maximum(_long(vectors), 1e-9)[..., None]


def _dot(one: numpy.ndarray, other: numpy.ndarray) -> numpy.ndarray:
  """Returns the products of two rows of vectors."""
  return (one * other).sum(-1)


def _between(one: numpy.ndarray, other: numpy.ndarray) -> numpy.ndarray:
  """Returns the angles, degrees, between two rows of vectors."""
  return numpy.degrees(numpy.arccos(numpy.clip(
    _dot(_unit(one), _unit(other)), -1.0, 1.0)))


def _angle(one: tuple, other: tuple) -> float:
  """Returns the angle, degrees, between two vectors."""
  return float(_between(numpy.array(one, float)[None],
                        numpy.array(other, float)[None])[0])


def _frameOf(up: numpy.ndarray, right: numpy.ndarray) -> tuple:
  """Returns the ways up, right and forward, each of length one, square
  to each other, of a trunk that has 'up' and, near enough, 'right'."""
  up = _unit(up)
  right = _unit(right - _dot(right, up)[..., None] * up)
  return up, right, numpy.cross(up, right)


def _hinge(upper: numpy.ndarray, lower: numpy.ndarray, rest: numpy.ndarray,
           ahead: numpy.ndarray, twist: float) -> numpy.ndarray:
  """Returns by how many degrees a hinge is bent as it cannot be, below
  nought where it can: 'upper' and 'lower' the ways of the two bones, a
  row a frame. Hanging along 'rest' the lower bone bends towards 'ahead';
  swung elsewhere the shortest way, that way swings with it, and the
  upper bone may be twisted 'twist' degrees either way about itself. A
  limb all but straight bends nowhere; one swung all but opposite to
  'rest' has no shortest way and is asked only how far it bends."""
  bent = _between(upper, lower)
  over = numpy.cross(rest, upper)
  lean = _dot(rest, upper)
  once = numpy.cross(over, ahead)
  swung = ahead + once + numpy.cross(over, once) / numpy.maximum(
    1.0 + lean, 1e-3)[:, None]
  side = lower - _dot(lower, upper)[:, None] * upper
  off = _between(swung, side) - twist
  off = numpy.where((bent < STRAIGHT) | (lean < -0.85), -1.0, off)
  return numpy.maximum(off, bent - FLEXED)


def _outs(geometry: object, points: numpy.ndarray) -> numpy.ndarray:
  """Returns how far each of 'points' is outside the rails' outer edges
  seen from above, below nought over the table."""
  outX = numpy.abs(points[:, 0]) - geometry.outerX
  outZ = numpy.abs(points[:, 2]) - geometry.outerZ
  return numpy.maximum(outX, outZ)


def _balls(film: TurnFootage) -> tuple:
  """Returns the body as balls along the bars of its plan: their middles,
  frames by balls by three, their radii, each one's bar by its place, and
  the bars' names."""
  j, places, thick, owner, names = film.joints, [], [], [], []
  bones = {frozenset(bone[:2]): bone[2] for bone in
           film.plan.bones().values()}
  for name, first, second, radius, other in film.plan.shapes():
    long = bones.get(frozenset((first, second)))
    if long is None:
      long = float(_long(j[first] - j[second]).max())
    count = 1 if first == second else max(int(long / SLIM) + 1, 2)
    for share in numpy.linspace(0.0, 1.0, count):
      places.append(j[first] + share * (j[second] - j[first]))
      thick.append(radius + share * (other - radius))
      owner.append(len(names))
    names.append(name)
  return (numpy.stack(places, 1), numpy.array(thick), numpy.array(owner),
          names)


def _thick(along: numpy.ndarray) -> numpy.ndarray:
  """Returns the stick's radius at each of 'along' mm from its tip."""
  return numpy.interp(along, [row[0] for row in STICK],
                      [row[1] for row in STICK])


def _onLine(tips: numpy.ndarray, butts: numpy.ndarray,
            decision: object) -> tuple:
  """Returns how far off the decision's line the farther end of the stick
  is at each frame, and how far back along it the tip is."""
  start, way = numpy.array(decision.tip), numpy.array(decision.way)
  offs = tips - start
  backs = offs @ way
  others = butts - start
  off = numpy.maximum(_long(offs - backs[:, None] * way),
                      _long(others - (others @ way)[:, None] * way))
  wrong = (others @ way) < backs
  return numpy.where(wrong, 1e4, off), backs


def _peaks(backs: numpy.ndarray) -> list:
  """Returns how far back the stick went each time it was drawn back 8 mm
  or more and came forward again as far."""
  if not len(backs):
    return []
  out, low, high, rising = [], float(backs[0]), float(backs[0]), True
  for back in backs:
    if rising:
      high = max(high, float(back))
      if high - low >= 8.0:
        if high - back >= 8.0:
          out.append(high)
          rising, low = False, float(back)
      elif back < low:
        low = high = float(back)
    else:
      low = min(low, float(back))
      if back - low >= 8.0:
        rising, high = True, float(back)
  return out
