//  Apache-2.0 license
//  Copyright (c) 2026 Asger Jon Vistisen
//
//  The opponent as he stands in the scene: his body, 'garment', hung on
//  his joints in Python ('Garment'), in the scene's mm, painted with his
//  own pictures, body and head side by side ('../man/'); the game's
//  own stick in his hands, of 'shapes', its tip at 'tip', turned 'turn';
//  'solid' under one, he dissolves; and, while 'chalked', the cube of
//  chalk on the tip, at 'chalkPlace'.

import QtQuick
import QtQuick3D

Node {
  id: opponent
  property var garment: null
  property var shapes: ({})
  property real solid: 1
  property vector3d tip: Qt.vector3d(0, 0, 0)
  property quaternion turn: Qt.quaternion(1, 0, 0, 0)
  property bool chalked: false
  property vector3d chalkPlace: Qt.vector3d(0, 0, 0)
  visible: garment !== null && solid > 0.01

  component Picture: Texture {
    generateMipmaps: true
    mipFilter: Texture.Linear
  }

  Model {
    geometry: opponent.garment
    materials: CustomMaterial {
      property real fillStrength: 0.2
      property real solid: opponent.solid
      property TextureInput colourMap: TextureInput {
        texture: Picture { source: "../man/colour.jpg" }
      }
      property TextureInput reliefMap: TextureInput {
        texture: Picture { source: "../man/relief.jpg" }
      }
      property TextureInput shineMap: TextureInput {
        texture: Picture { source: "../man/shine.jpg" }
      }
      shadingMode: CustomMaterial.Shaded
      vertexShader: "player.vert"
      fragmentShader: "player.frag"
    }
  }

  Node {
    visible: opponent.solid > 0.5
    position: opponent.tip
    rotation: opponent.turn
    Repeater3D {
      //  As the cue in the player's hands: tip, ferrule, shaft, butt.
      model: [["cueTip", "#3a5f8f", 0.8], ["cueFerrule", "#f1ede2", 0.35],
              ["cueShaft", "#e3c58f", 0.3], ["cueButt", "#1d1410", 0.25]]
      delegate: Model {
        geometry: opponent.shapes[modelData[0]] || null
        materials: PrincipledMaterial {
          baseColor: modelData[1]
          roughness: modelData[2]
        }
      }
    }
  }

  Model {
    visible: opponent.chalked
    source: "#Cube"
    position: opponent.chalkPlace
    eulerRotation: Qt.vector3d(20, 35, 0)
    scale: Qt.vector3d(0.21, 0.21, 0.21)
    materials: PrincipledMaterial {
      baseColor: "#2f6fb5"
      metalness: 0
      roughness: 0.9
    }
  }
}
