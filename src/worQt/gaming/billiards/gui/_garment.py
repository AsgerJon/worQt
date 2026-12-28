"""
Garment subclasses 'QQuick3DGeometry' and hands Qt Quick 3D the
opponent's body, laid anew every frame he moves.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy
from PySide6.QtGui import QVector3D
from PySide6.QtQuick3D import QQuick3DGeometry

from .._person._manikin import WIDTH, Manikin

_SEMANTIC = QQuick3DGeometry.Attribute.Semantic
_TYPES = QQuick3DGeometry.Attribute.ComponentType
_TRIANGLES = QQuick3DGeometry.PrimitiveType.Triangles


class Garment(QQuick3DGeometry):
  """
  Garment subclasses 'QQuick3DGeometry' and holds a 'Manikin' for a
  'Model' in the scene to draw: 'worn(joints)' hangs him on a posture's
  joints, in the scene's mm. Which corners make up which triangle never
  changes, so only the corners are handed over. It is made in Python,
  with no parent; whoever made it keeps it alive.
  """

  __worn_manikin__: Manikin | None = None

  def __init__(self, ) -> None:
    QQuick3DGeometry.__init__(self, )
    self.__worn_manikin__ = Manikin()
    self.setStride(4 * WIDTH)
    self.setPrimitiveType(_TRIANGLES)
    for semantic, first in ((_SEMANTIC.PositionSemantic, 0),
                            (_SEMANTIC.NormalSemantic, 3),
                            (_SEMANTIC.TexCoord0Semantic, 6)):
      self.addAttribute(semantic, 4 * first, _TYPES.F32Type)
    self.addAttribute(_SEMANTIC.IndexSemantic, 0, _TYPES.U32Type)
    self.setIndexData(self.__worn_manikin__.faces().tobytes())

  def worn(self, joints: dict) -> None:
    """The 'worn' method has the model draw him with his joints at
    'joints'."""
    rows = self.__worn_manikin__.dressed(joints)
    self.setVertexData(rows.tobytes())
    low = [float(rows[:, k].min()) for k in range(3)]
    high = [float(rows[:, k].max()) for k in range(3)]
    self.setBounds(QVector3D(*low), QVector3D(*high))
    self.update()
