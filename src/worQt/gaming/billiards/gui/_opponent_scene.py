"""
OpponentScene draws the opponent in the 3D view, and draws the player's
eye back from the table to see him.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtGui import QQuaternion, QVector3D

from ._garment import Garment

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._table_view import TableView

UP = QVector3D(0.0, 1.0, 0.0)


class OpponentScene:
  """
  OpponentScene hands the scene of 'view', 'carom.qml', what of the
  opponent is seen: 'worn' his body round his joints ('Garment'), how
  solid he stands, and the stick in his hand; 'chalked' the chalk,
  'carried' the ball he has in hand; 'watched' where the player's eye is,
  and how much of the way there. All in the scene's mm. Before the scene
  is loaded nothing is drawn.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('_view', '_garment', '_given', '_share', '_carrying')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, view: TableView) -> None:
    """The '__init__' method takes the 'view' he is drawn in."""
    self._view = view
    self._garment = None
    self._given = None
    self._share = 0.0
    self._carrying = False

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
    if solid > 0.0:
      self._garment.worn(joints)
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
