"""
OpponentScene draws the opponent in the 3D view, and draws the player's
eye back from the table to see him.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

from PySide6.QtGui import QQuaternion, QVector3D

from ._garment import Garment

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._table_view import TableView

UP = QVector3D(0.0, 1.0, 0.0)
#  How far a joint has to go before his body is laid anew, as seen, radians:
#  some half a pixel. A CHOICE. And mm he takes up round his middle, all of
#  him with his stick, seated.
SEEN = 0.0003
ROUND = 1100.0


class OpponentScene:
  """
  OpponentScene hands the scene of 'view', 'carom.qml', what of the
  opponent is seen: 'worn' his body round his joints ('Garment'), how
  solid he stands, and the stick in his hand; 'seated' how solid his chair
  is; 'chalked' the chalk, 'carried' the ball he has in hand; 'watched'
  where the player's eye is, and how much of the way there. All in the
  scene's mm. Before the scene is loaded nothing is drawn.

  Laying his body is most of what he costs: it is done only once a joint
  has gone as far as the eye can tell, and not while he is outside the
  picture.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('_view', '_garment', '_given', '_laid', '_share',
               '_carrying', '_chairSolid')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, view: TableView) -> None:
    """The '__init__' method takes the 'view' he is drawn in."""
    self._view = view
    self._garment = None
    self._given = self._laid = None
    self._share = 0.0
    self._carrying = False
    self._chairSolid = 1.0

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def worn(self, joints: dict, solid: float) -> None:
    """The 'worn' method draws him with his joints at 'joints', 'solid'
    of him there: one all, nought none."""
    root = self._view.rootObject()
    if root is None:
      return
    if self._garment is None:
      self._garment = Garment()
    if solid > 0.0 and self._shown(joints) and self._moved(joints):
      self._garment.worn(joints)
      self._laid = joints
      if self._given is not root:
        #  Only now: a shape with no corners yet is not to be drawn.
        self._given = root
        root.setProperty('opponentBody', self._garment)
    tip, butt = QVector3D(*joints['tip']), QVector3D(*joints['butt'])
    root.setProperty('opponentTip', tip)
    root.setProperty('opponentTurn', QQuaternion.rotationTo(
      UP, (butt - tip).normalized()))
    root.setProperty('opponentSolid', float(solid))

  def unworn(self, ) -> None:
    """The 'unworn' method draws nothing of him any more."""
    root = self._view.rootObject()
    if root is not None:
      root.setProperty('opponentSolid', 0.0)
      root.setProperty('chalkShown', False)

  def seated(self, solid: float) -> None:
    """The 'seated' method draws the chair of the table played at, 'solid'
    of it there: one all, nought none."""
    root = self._view.rootObject()
    if root is not None and solid != self._chairSolid:
      self._chairSolid = solid
      root.setProperty('chairSolid', float(solid))

  def carried(self, name: str, place: tuple = None) -> None:
    """The 'carried' method draws the ball 'name' at 'place', in his
    hand, wherever the table has it; at 'None' where the table has
    it."""
    root = self._view.rootObject()
    if root is None:
      return
    if place is not None:
      root.setProperty('%sPlace' % name, QVector3D(*place))
    elif self._carrying:
      self._view.balls = self._view.balls
    self._carrying = place is not None

  def chalked(self, place: tuple = None) -> None:
    """The 'chalked' method draws the cube of chalk at 'place', or none
    for 'None'."""
    root = self._view.rootObject()
    if root is None:
      return
    root.setProperty('chalkShown', place is not None)
    if place is not None:
      root.setProperty('chalkPlace', QVector3D(*place))

  def watched(self, share: float, eye: tuple, towards: tuple,
              degrees: float) -> None:
    """The 'watched' method has the player's eye 'share' of the way from
    where the table's camera is to 'eye', there looking at 'towards' and
    taking in 'degrees' from bottom to top; nought is the table's camera
    as ever."""
    root = self._view.rootObject()
    if root is None:
      return
    if share > 0.0:
      root.setProperty('watchPlace', QVector3D(*eye))
      root.setProperty('watchTowards', QVector3D(*towards))
      root.setProperty('watchView', float(degrees))
    if share != self._share:
      self._share = share
      root.setProperty('watchShare', float(share))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _moved(self, joints: dict) -> bool:
    """Tells whether any of 'joints' is seen to be elsewhere than where his
    body was laid last."""
    if self._laid is None or self._given is not self._view.rootObject():
      return True
    eye = self._view.sceneValue('cameraPlace')
    eye = eye.x(), eye.y(), eye.z()
    near = math.dist(eye, joints['pelvis']) - ROUND
    least = SEEN * max(near, 0.0)
    return any(math.dist(place, self._laid[name]) > least
               for name, place in joints.items())

  def _shown(self, joints: dict) -> bool:
    """Tells whether he may be in the picture: any but the table's own
    camera's is taken to show him, and the corner to show all who are
    nearer to the table than that."""
    view = self._view
    if view.sceneValue('overhead') or view.sceneValue('watching'):
      return True
    x, _, z = joints['pelvis']
    if abs(x) < view.sceneValue('overheadReach') + ROUND:
      return True
    eye, way = view.sceneValue('tableEye'), view.sceneValue('cameraForward')
    off = QVector3D(*joints['pelvis']) - eye
    apart = off.length()
    if apart <= ROUND:
      return True
    tall = math.tan(math.radians(0.5 * view.sceneValue('cameraView')))
    wide = view.width() / max(view.height(), 1)
    half = math.atan(tall * math.hypot(1.0, wide))
    turn = math.acos(min(max(QVector3D.dotProduct(off, way) / apart, -1.0),
                         1.0))
    return turn < half + math.asin(ROUND / apart)
