import '@babylonjs/core/Meshes/instancedMesh';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import { PointLight } from '@babylonjs/core/Lights/pointLight';
import { Mesh } from '@babylonjs/core/Meshes/mesh';
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder';
import { CreateCylinder } from '@babylonjs/core/Meshes/Builders/cylinderBuilder';
import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import { PhysicsAggregate } from '@babylonjs/core/Physics/v2/physicsAggregate';
import { PhysicsShapeType } from '@babylonjs/core/Physics/v2/IPhysicsEnginePlugin';
import { Scene } from '@babylonjs/core/scene';
import { buildCollision } from '../collisionFromScene';
import { Door } from '../Door';
import { PropCollider } from '../PropCollider';
import type { LocationContent } from './Location';

const STREET_LENGTH = 64;
const ROAD_HALF_WIDTH = 4;
const WALK_EDGE = 6.5;
const KERB = 0.15;
const LAMP_Z = [-24, -8, 8, 24];

const PALETTE = {
  fog: '#3a3f47',
  cobble: '#4A5048',
  flagstone: '#5a6058',
  brick: '#5b4339',
  clapboard: '#454a4c',
  mourning: '#14110F',
  iron: '#23262a',
  crate: '#6b5236',
  gaslight: '#D9A441',
  window: '#1b1e24',
};

function flatMaterial(scene: Scene, name: string, hex: string): StandardMaterial {
  const material = new StandardMaterial(name, scene);
  material.diffuseColor = Color3.FromHexString(hex);
  material.specularColor = Color3.Black();
  return material;
}

function cobbleMaterial(scene: Scene): StandardMaterial {
  const size = 512;
  const texture = new DynamicTexture('tex_cobble', size, scene, true);
  const context = texture.getContext();
  context.fillStyle = '#2b2f36';
  context.fillRect(0, 0, size, size);

  // Seeded so the street looks the same on every load.
  let seed = 1898;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const rows = 8;
  const columns = 6;
  const stoneW = size / columns;
  const stoneH = size / rows;
  const base = Color3.FromHexString(PALETTE.cobble);
  for (let row = 0; row < rows; row++) {
    for (let column = -1; column < columns; column++) {
      const shade = 1.3 + random() * 0.7;
      const x = column * stoneW + (row % 2) * (stoneW / 2);
      context.fillStyle = base.scale(shade).toHexString();
      context.fillRect(x + 4, row * stoneH + 4, stoneW - 8, stoneH - 8);
    }
  }
  texture.update();

  const material = new StandardMaterial('mat_cobble', scene);
  material.diffuseTexture = texture;
  material.specularColor = new Color3(0.08, 0.08, 0.09);
  return material;
}

/** Collects boxes by material and merges each set, so the whole street costs a few draw calls. */
class StreetBuilder {
  private readonly batches = new Map<StandardMaterial, Mesh[]>();
  private count = 0;

  constructor(private readonly scene: Scene) {}

  private track(material: StandardMaterial, mesh: Mesh): void {
    const batch = this.batches.get(material);
    if (batch) batch.push(mesh);
    else this.batches.set(material, [mesh]);
  }

  /** A box given by its extents, with a matching `COL_` collider unless `solid` is false. */
  box(material: StandardMaterial, minX: number, minY: number, minZ: number, maxX: number, maxY: number, maxZ: number, solid = true): void {
    const id = this.count++;
    const options = { width: maxX - minX, height: maxY - minY, depth: maxZ - minZ };
    const position = new Vector3((minX + maxX) / 2, (minY + maxY) / 2, (minZ + maxZ) / 2);
    const mesh = CreateBox(`box_${id}`, options, this.scene);
    mesh.position.copyFrom(position);
    this.track(material, mesh);
    if (solid) CreateBox(`COL_box_${id}`, options, this.scene).position.copyFrom(position);
  }

  /** A ramp rising toward +Z from (z0, y0) to (z1, y1). */
  ramp(material: StandardMaterial, minX: number, maxX: number, z0: number, y0: number, z1: number, y1: number): void {
    const id = this.count++;
    const thickness = 0.3;
    const length = Math.hypot(z1 - z0, y1 - y0);
    const angle = Math.atan2(y1 - y0, z1 - z0);
    const options = { width: maxX - minX, height: thickness, depth: length };
    const place = (mesh: Mesh) => {
      mesh.rotation.x = -angle;
      mesh.position.set((minX + maxX) / 2, (y0 + y1) / 2 - (Math.cos(angle) * thickness) / 2, (z0 + z1) / 2 + (Math.sin(angle) * thickness) / 2);
    };
    const mesh = CreateBox(`ramp_${id}`, options, this.scene);
    place(mesh);
    mesh.bakeCurrentTransformIntoVertices();
    this.track(material, mesh);
    place(CreateBox(`COL_ramp_${id}`, options, this.scene));
  }

  finish(): void {
    for (const [material, meshes] of this.batches) {
      const merged = Mesh.MergeMeshes(meshes, true, true);
      if (!merged) continue;
      merged.name = `env_${material.name}`;
      merged.material = material;
      merged.isPickable = false;
      merged.freezeWorldMatrix();
      merged.doNotSyncBoundingInfo = true;
    }
  }
}

function addWindows(build: StreetBuilder, material: StandardMaterial, faceX: number, minZ: number, maxZ: number, floors: number): void {
  const direction = Math.sign(faceX);
  for (let floor = 0; floor < floors; floor++) {
    for (let z = minZ + 1.5; z < maxZ - 1; z += 3) {
      const y = 3.6 + floor * 3;
      build.box(material, Math.min(faceX, faceX - direction * 0.04), y, z, Math.max(faceX, faceX - direction * 0.04), y + 1.6, z + 1, false);
    }
  }
}

function addLamps(scene: Scene): void {
  const post = CreateCylinder('env_lamp_post', { height: 3.4, diameterTop: 0.08, diameterBottom: 0.16, tessellation: 6 }, scene);
  post.material = flatMaterial(scene, 'mat_iron', PALETTE.iron);
  const head = CreateBox('env_lamp_head', { width: 0.3, height: 0.4, depth: 0.3 }, scene);
  const glow = flatMaterial(scene, 'mat_gaslight', PALETTE.gaslight);
  glow.emissiveColor = Color3.FromHexString(PALETTE.gaslight);
  glow.disableLighting = true;
  head.material = glow;

  for (const x of [-4.7, 4.7]) {
    for (const z of LAMP_Z) {
      const key = `${x}_${z}`;
      post.createInstance(`lamp_post_${key}`).position.set(x, KERB + 1.7, z);
      head.createInstance(`lamp_head_${key}`).position.set(x, KERB + 3.6, z);
      CreateBox(`COL_lamp_${key}`, { width: 0.22, height: 3.6, depth: 0.22 }, scene).position.set(x, KERB + 1.8, z);
    }
  }
  post.isVisible = false;
  head.isVisible = false;
}

/**
 * M1 test scene, a cobblestone street from primitives. It also holds the shapes that stress the
 * controller and camera: a kerb, stairs, a ramp with a ledge, a dead-end alley, a low arch, and
 * a small room behind the door.
 */
export function buildTestStreet(scene: Scene): LocationContent {
  scene.clearColor = Color3.FromHexString(PALETTE.fog).toColor4();
  scene.fogMode = Scene.FOGMODE_EXP2;
  scene.fogColor = Color3.FromHexString(PALETTE.fog);
  scene.fogDensity = 0.032;

  const ambient = new HemisphericLight('light_sky', new Vector3(0.2, 1, 0.1), scene);
  ambient.diffuse = Color3.FromHexString('#8c97a3');
  ambient.groundColor = Color3.FromHexString('#2b2f36');
  ambient.intensity = 0.95;
  for (const [x, z] of [[-4.7, -8], [4.7, 8]] as const) {
    const lamp = new PointLight(`light_gas_${z}`, new Vector3(x, KERB + 3.6, z), scene);
    lamp.diffuse = Color3.FromHexString(PALETTE.gaslight);
    lamp.intensity = 0.9;
    lamp.range = 14;
  }

  const half = STREET_LENGTH / 2;
  const cobble = cobbleMaterial(scene);
  const flagstone = flatMaterial(scene, 'mat_flagstone', PALETTE.flagstone);
  const brick = flatMaterial(scene, 'mat_brick', PALETTE.brick);
  const clapboard = flatMaterial(scene, 'mat_clapboard', PALETTE.clapboard);
  const dark = flatMaterial(scene, 'mat_mourning', PALETTE.mourning);
  const glass = flatMaterial(scene, 'mat_window', PALETTE.window);

  const road = CreateGround('env_road', { width: ROAD_HALF_WIDTH * 2, height: STREET_LENGTH }, scene);
  road.material = cobble;
  (cobble.diffuseTexture as DynamicTexture).uScale = 4;
  (cobble.diffuseTexture as DynamicTexture).vScale = STREET_LENGTH / 2;
  road.isPickable = false;
  road.freezeWorldMatrix();

  const build = new StreetBuilder(scene);
  CreateBox('COL_road', { width: 40, height: 1, depth: STREET_LENGTH + 4 }, scene).position.y = -0.5;

  // Pavements either side, with a kerb the controller has to step.
  build.box(flagstone, -WALK_EDGE, 0, -half, -ROAD_HALF_WIDTH, KERB, half);
  build.box(flagstone, ROAD_HALF_WIDTH, 0, -half, WALK_EDGE, KERB, half);

  // Left terrace, split by a 1.6 m dead-end alley.
  const back = -12.5;
  build.box(brick, back, 0, -half, -WALK_EDGE, 10, -16);
  build.box(clapboard, back, 0, -16, -WALK_EDGE, 12, 4.2);
  build.box(brick, back, 0, 5.8, -WALK_EDGE, 9, half);
  build.box(flagstone, back, 0, 4.2, -WALK_EDGE, KERB, 5.8);
  build.box(dark, back - 0.5, 0, 4.2, back, 9, 5.8);
  addWindows(build, glass, -WALK_EDGE, -half, -16, 2);
  addWindows(build, glass, -WALK_EDGE, -16, 4.2, 3);
  addWindows(build, glass, -WALK_EDGE, 5.8, half, 2);

  // Right terrace, with a building whose door leads up steps into a room.
  const face = WALK_EDGE;
  const far = 12;
  const floorY = 0.6;
  const doorMinZ = -8.7;
  const doorMaxZ = -7.3;
  const doorTop = floorY + 2.15;
  const ceiling = floorY + 2.4;
  build.box(brick, face, 0, -half, far, 11, -12);
  build.box(clapboard, face, 0, -12, 7, 10, doorMinZ);
  build.box(clapboard, face, 0, doorMaxZ, 7, 10, -4);
  build.box(clapboard, face, doorTop, doorMinZ, 7, 10, doorMaxZ);
  build.box(dark, face, 0, doorMinZ, 7, floorY, doorMaxZ);
  build.box(dark, 7, 0, -12, far, floorY, -4);
  build.box(clapboard, 7, 0, -12, far, 10, -10);
  build.box(clapboard, 7, 0, -6, far, 10, -4);
  build.box(clapboard, 11, 0, -10, far, 10, -6);
  build.box(dark, 7, ceiling, -10, 11, 10, -6);
  build.box(brick, face, 0, -4, far, 10, half);
  addWindows(build, glass, face, -half, -12, 2);
  addWindows(build, glass, face, -4, half, 2);

  const stepCount = 3;
  for (let i = 0; i < stepCount; i++) {
    const riser = (floorY - KERB) / stepCount;
    build.box(flagstone, face - 0.3 * (stepCount - i), KERB, doorMinZ - 0.4, face, KERB + riser * (i + 1), doorMaxZ + 0.4);
  }

  // Loading dock on the right pavement: a ramp up, and a drop off every open side.
  const dockTop = 1.2;
  build.ramp(flagstone, ROAD_HALF_WIDTH, WALK_EDGE, 14, KERB, 20, dockTop);
  build.box(dark, ROAD_HALF_WIDTH, 0, 20, WALK_EDGE, dockTop, 28);

  // A low arch across the road for the camera to fight with.
  build.box(dark, -ROAD_HALF_WIDTH - 1, 0, -19, -ROAD_HALF_WIDTH, 2.6, -17.5);
  build.box(dark, ROAD_HALF_WIDTH, 0, -19, ROAD_HALF_WIDTH + 1, 2.6, -17.5);
  build.box(dark, -ROAD_HALF_WIDTH - 1, 2.6, -19, ROAD_HALF_WIDTH + 1, 3.4, -17.5);

  // Fog hides where the street ends, but it does end.
  build.box(dark, -WALK_EDGE, 0, -half - 1, WALK_EDGE, 8, -half);
  build.box(dark, -WALK_EDGE, 0, half, WALK_EDGE, 8, half + 1);
  build.finish();

  addLamps(scene);

  const hinge = new TransformNode('door_hinge', scene);
  hinge.position.set(6.75, floorY, doorMinZ);
  const doorSize = { width: 0.06, height: doorTop - floorY, depth: doorMaxZ - doorMinZ };
  const panel = CreateBox('prop_door', doorSize, scene);
  panel.material = flatMaterial(scene, 'mat_door', '#3a2a1e');
  const collider = CreateBox('COL_door', doorSize, scene);
  for (const part of [panel, collider]) {
    part.parent = hinge;
    part.position.set(0, doorSize.height / 2, doorSize.depth / 2);
  }

  const crate = CreateBox('prop_crate', { size: 0.9 }, scene);
  crate.material = flatMaterial(scene, 'mat_crate', PALETTE.crate);
  crate.position.set(2.2, 2.5, 2.5);
  crate.rotation.set(0.4, 0.5, 0.2);

  const world = buildCollision(scene, new Set(['COL_door']));
  new PhysicsAggregate(crate, PhysicsShapeType.BOX, { mass: 30, friction: 0.7, restitution: 0.1 }, scene);

  const door = new Door('test_street_door', hinge, collider, world, { x: 6.6, y: floorY, z: (doorMinZ + doorMaxZ) / 2 });
  scene.metadata = { door };

  return {
    spawn: { x: 1, y: 0, z: -1, yaw: 2.4 },
    world,
    systems: [door, new PropCollider('crate', crate, world)],
    surface: 'stone',
    ambience: 'amb_street',
  };
}
