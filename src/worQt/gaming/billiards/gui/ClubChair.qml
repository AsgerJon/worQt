//  Apache-2.0 license
//  Copyright (c) 2026 Asger Jon Vistisen
//
//  The chair by the wall the opponent waits in ('ClubChair' in Python has
//  its sizes and its place): dark lacquered wood, 'wood' its material, and
//  dark leather, each a shape made in Python and this chair's own, no
//  other's; standing where 'plan', the room's, has it, 'floor' below the
//  cloths. 'solid' under one it fades, where it would be in the player's
//  way.

import QtQuick
import QtQuick3D

Node {
  id: chair
  property var plan: null
  property real floor: 800
  property real solid: 1
  property var frame: null
  property var seat: null
  property Material wood
  visible: plan !== null && solid > 0.01
  opacity: solid
  position: plan ? Qt.vector3d(plan.x, -floor, plan.z)
                 : Qt.vector3d(0, -floor, 0)
  eulerRotation.y: plan ? plan.yaw : 0

  Model {
    geometry: chair.frame
    materials: chair.wood
  }
  Model {
    geometry: chair.seat
    materials: PrincipledMaterial {
      baseColor: "#3b1a14"
      metalness: 0
      roughness: 0.55
      specularAmount: 0.6
    }
  }
}
