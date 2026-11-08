import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Effect } from '@babylonjs/core/Materials/effect';
import { ShaderMaterial } from '@babylonjs/core/Materials/shaderMaterial';
import { Texture } from '@babylonjs/core/Materials/Textures/texture';
import type { BaseTexture } from '@babylonjs/core/Materials/Textures/baseTexture';
import { Constants } from '@babylonjs/core/Engines/constants';
import { Matrix, Vector3 } from '@babylonjs/core/Maths/math.vector';
import { Mesh } from '@babylonjs/core/Meshes/mesh';
import { CreateCylinder } from '@babylonjs/core/Meshes/Builders/cylinderBuilder';
import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder';
import { CreatePlane } from '@babylonjs/core/Meshes/Builders/planeBuilder';
import { CreateSphere } from '@babylonjs/core/Meshes/Builders/sphereBuilder';
import '@babylonjs/core/Meshes/thinInstanceMesh';
import { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import { damp } from '../core/Vec3';
import type { GameSystem } from '../core/GameSystem';
import { skyAt } from '../render/skyAt';
import { phaseStart } from '../systems/DayClock';

const SKY = `${import.meta.env.BASE_URL}sky`;
const SKY_RADIUS = 240;
/** Rings of distant city, nearest last. */
const RINGS = [
  { radius: 210, height: 52, shade: 0.45, repeat: 2, spin: 0 },
  { radius: 165, height: 40, shade: 0.72, repeat: 3, spin: 1.1 },
];
const HALO_SIZE = 5;

Effect.ShadersStore.skyVertexShader = `precision highp float;
attribute vec3 position;
uniform mat4 worldViewProjection;
varying vec3 vDir;
void main() { vDir = position; gl_Position = (worldViewProjection * vec4(position, 1.0)).xyww; }`;
Effect.ShadersStore.skyFragmentShader = `precision mediump float;
varying vec3 vDir;
uniform vec3 zenith; uniform vec3 horizon; uniform vec3 moonDir; uniform float moonUp; uniform float drift;
uniform sampler2D clouds;
void main() {
  vec3 dir = normalize(vDir);
  float up = clamp(dir.y, 0.0, 1.0);
  vec3 colour = mix(horizon, zenith, pow(up, 0.55));
  vec2 sheet = dir.xz / (dir.y + 0.28);
  float broad = texture2D(clouds, sheet * 0.09 + vec2(drift, drift * 0.4)).r;
  float wisp = texture2D(clouds, sheet * 0.31 - vec2(drift * 1.7, 0.0)).g;
  float cloud = smoothstep(0.34, 0.68, broad + (wisp - 0.5) * 0.3);
  float near = max(dot(dir, moonDir), 0.0);
  float disc = smoothstep(0.99905, 0.99935, near);
  float mottle = 0.78 + 0.32 * texture2D(clouds, (dir.xy - moonDir.xy) * 3.2 + 0.3).r;
  float glow = pow(near, 90.0) * 0.5 + pow(near, 12.0) * 0.14;
  vec3 moonLight = vec3(0.86, 0.88, 0.92);
  colour += moonLight * glow * moonUp;
  colour = mix(colour, moonLight * mottle, disc * moonUp);
  colour = mix(colour, mix(horizon, zenith, 0.55) * 0.82 + moonLight * glow * moonUp * 0.6, cloud * (0.82 - disc * moonUp * 0.42));
  gl_FragColor = vec4(colour, 1.0);
}`;
Effect.ShadersStore.skylineVertexShader = `precision highp float;
attribute vec3 position; attribute vec2 uv;
uniform mat4 worldViewProjection; uniform float repeat; uniform float spin;
varying vec2 vUv;
void main() { vUv = vec2(uv.x * repeat + spin, uv.y); gl_Position = worldViewProjection * vec4(position, 1.0); }`;
Effect.ShadersStore.skylineFragmentShader = `precision mediump float;
varying vec2 vUv; uniform sampler2D skyline; uniform vec3 colour;
void main() { float a = texture2D(skyline, vUv).a; if (a < 0.4) discard; gl_FragColor = vec4(colour, 1.0); }`;
Effect.ShadersStore.haloVertexShader = `precision highp float;
attribute vec3 position; attribute vec2 uv;
attribute vec4 world0; attribute vec4 world1; attribute vec4 world2; attribute vec4 world3;
uniform mat4 view; uniform mat4 projection; uniform float size;
varying vec2 vUv;
void main() {
  vec4 centre = view * vec4(world3.xyz, 1.0);
  vUv = uv;
  gl_Position = projection * (centre + vec4(position.xy * size, 0.0, 0.0));
}`;
Effect.ShadersStore.haloFragmentShader = `precision mediump float;
varying vec2 vUv; uniform float glow;
void main() {
  float d = length(vUv - 0.5) * 2.0;
  float core = pow(clamp(1.0 - d, 0.0, 1.0), 2.4);
  gl_FragColor = vec4(vec3(1.0, 0.7, 0.36) * core * glow, 1.0);
}`;
Effect.ShadersStore.mistVertexShader = `precision highp float;
attribute vec3 position; attribute vec2 uv;
uniform mat4 worldViewProjection; uniform mat4 world;
varying vec2 vUv; varying vec2 vWorld;
void main() { vUv = uv; vWorld = (world * vec4(position, 1.0)).xz; gl_Position = worldViewProjection * vec4(position, 1.0); }`;
Effect.ShadersStore.mistFragmentShader = `precision mediump float;
varying vec2 vUv; varying vec2 vWorld;
uniform sampler2D clouds; uniform float drift; uniform vec3 colour; uniform float amount;
void main() {
  float a = texture2D(clouds, vWorld * 0.021 + vec2(drift, 0.0)).r;
  float b = texture2D(clouds, vWorld * 0.057 - vec2(drift * 1.4, drift)).r;
  float edge = clamp(1.0 - length(vUv - 0.5) * 2.0, 0.0, 1.0);
  gl_FragColor = vec4(colour, smoothstep(0.34, 0.74, a * 0.7 + b * 0.3) * edge * amount);
}`;

export interface AtmosphereSettings {
  /** Fog per metre at the height of the day. Nights thicken it. */
  density: number | (() => number);
  /** The lamps' places, for their halos. */
  lamps?: readonly { x: number; y: number; z: number }[];
  /** The location colours the fog itself, as the Docks do. */
  ownFogColour?: boolean;
  /** Low mist on the ground, 0 to 1. */
  mist?: number;
  /** Where the rings of distant city are centred. */
  centre?: { x: number; z: number };
}

/** The open air: sky, moon, a skyline to give the fog something to swallow, lamp halos and ground mist. Six draw calls at most. */
export class Atmosphere implements GameSystem {
  private readonly sky: ShaderMaterial;
  private readonly rings: ShaderMaterial[] = [];
  private readonly halo: ShaderMaterial | null = null;
  private readonly mist: ShaderMaterial | null = null;
  private readonly mistMesh: Mesh | null = null;
  private readonly clouds: Texture;
  private readonly skyline: Texture;
  private readonly lightmaps: { texture: BaseTexture; gain: number }[] = [];
  private drift = 0;
  private fogNow: Color3 | null = null;

  constructor(private readonly scene: Scene, private readonly state: GameState, private readonly settings: AtmosphereSettings) {
    this.clouds = new Texture(`${SKY}/clouds.png`, scene, false, true, Texture.BILINEAR_SAMPLINGMODE);
    this.skyline = new Texture(`${SKY}/skyline.png`, scene, false, true, Texture.BILINEAR_SAMPLINGMODE);
    this.skyline.hasAlpha = true;
    const { x, z } = settings.centre ?? { x: 0, z: 0 };

    const dome = CreateSphere('sky_dome', { diameter: SKY_RADIUS * 2, segments: 10, sideOrientation: Mesh.BACKSIDE }, scene);
    dome.isPickable = false;
    dome.applyFog = false;
    dome.infiniteDistance = true;
    this.sky = new ShaderMaterial('mat_sky', scene, 'sky', { attributes: ['position'], uniforms: ['worldViewProjection', 'zenith', 'horizon', 'moonDir', 'moonUp', 'drift'], samplers: ['clouds'] });
    this.sky.setTexture('clouds', this.clouds);
    this.sky.setVector3('moonDir', new Vector3(0.28, 0.46, -0.84).normalize());
    this.sky.backFaceCulling = false;
    dome.material = this.sky;
    dome.alwaysSelectAsActiveMesh = true;

    for (const ring of RINGS) {
      const mesh = CreateCylinder(`sky_ring_${ring.radius}`, { height: ring.height, diameter: ring.radius * 2, tessellation: 20, cap: Mesh.NO_CAP, sideOrientation: Mesh.BACKSIDE }, scene);
      mesh.position.set(x, ring.height / 2 - 3, z);
      mesh.isPickable = false;
      mesh.applyFog = false;
      const material = new ShaderMaterial(`mat_skyline_${ring.radius}`, scene, 'skyline', { attributes: ['position', 'uv'], uniforms: ['worldViewProjection', 'repeat', 'spin', 'colour'], samplers: ['skyline'] });
      material.setTexture('skyline', this.skyline);
      material.setFloat('repeat', ring.repeat);
      material.setFloat('spin', ring.spin);
      material.backFaceCulling = false;
      mesh.material = material;
      this.rings.push(material);
    }

    if (settings.lamps?.length) {
      const halo = CreatePlane('sky_halos', { size: 1 }, scene);
      halo.isPickable = false;
      halo.applyFog = false;
      halo.alwaysSelectAsActiveMesh = true;
      const matrices = new Float32Array(settings.lamps.length * 16);
      settings.lamps.forEach((lamp, index) => Matrix.Translation(lamp.x, lamp.y, lamp.z).copyToArray(matrices, index * 16));
      halo.thinInstanceSetBuffer('matrix', matrices, 16, true);
      this.halo = new ShaderMaterial('mat_halo', scene, 'halo', { attributes: ['position', 'uv', 'world0', 'world1', 'world2', 'world3'], uniforms: ['view', 'projection', 'size', 'glow'] });
      this.halo.setFloat('size', HALO_SIZE);
      this.halo.alphaMode = Constants.ALPHA_ADD;
      this.halo.needAlphaBlending = () => true;
      this.halo.disableDepthWrite = true;
      this.halo.backFaceCulling = false;
      halo.material = this.halo;
    }

    if (settings.mist) {
      const plane = CreateGround('sky_mist', { width: 90, height: 90 }, scene);
      plane.position.y = 0.42;
      plane.isPickable = false;
      plane.applyFog = false;
      this.mist = new ShaderMaterial('mat_mist', scene, 'mist', { attributes: ['position', 'uv'], uniforms: ['worldViewProjection', 'world', 'drift', 'colour', 'amount'], samplers: ['clouds'] });
      this.mist.setTexture('clouds', this.clouds);
      this.mist.needAlphaBlending = () => true;
      this.mist.alphaMode = Constants.ALPHA_COMBINE;
      this.mist.disableDepthWrite = true;
      plane.material = this.mist;
      this.mistMesh = plane;
    }
    scene.fogMode = Scene.FOGMODE_EXP;
    for (const material of scene.materials) {
      const lightmap = (material as { lightmapTexture?: BaseTexture | null }).lightmapTexture;
      if (lightmap) this.lightmaps.push({ texture: lightmap, gain: lightmap.level });
    }
    // Set now, because a cutscene shows the place without ever starting its systems.
    this.apply(1);
  }

  init(): void {}

  private apply(blend: number): void {
    const { scene, state, settings } = this;
    const look = skyAt(state.hour ?? phaseStart(state.calendar.phase));
    const horizon = new Color3(...look.horizon);
    this.fogNow = this.fogNow ? Color3.Lerp(this.fogNow, horizon, blend) : horizon;
    const now = settings.ownFogColour ? scene.fogColor : this.fogNow;
    if (!settings.ownFogColour) scene.fogColor = now;
    scene.clearColor = now.toColor4();
    const density = typeof settings.density === 'function' ? settings.density() : settings.density;
    scene.fogDensity += (density * look.fog - scene.fogDensity) * blend;
    this.sky.setColor3('zenith', new Color3(...look.zenith));
    this.sky.setColor3('horizon', now);
    this.sky.setFloat('moonUp', look.moon);
    this.rings.forEach((ring, index) => {
      const depth = RINGS[index]!.shade * look.silhouette;
      ring.setColor3('colour', now.scale(1 - depth));
    });
    this.halo?.setFloat('glow', look.lamps * 0.85);
    if (this.mist) {
      this.mist.setColor3('colour', now);
      this.mist.setFloat('amount', (settings.mist ?? 0) * (0.35 + look.lamps * 0.65));
    }
    for (const { texture, gain } of this.lightmaps) texture.level = gain * look.light;
  }

  update(dt: number): void {
    this.drift += dt * 0.0024;
    this.sky.setFloat('drift', this.drift);
    this.mist?.setFloat('drift', this.drift * 3);
    const camera = this.scene.activeCamera;
    if (camera && this.mistMesh) this.mistMesh.position.set(camera.position.x, 0.42, camera.position.z);
    this.apply(damp(1, dt));
  }

  dispose(): void {
    this.clouds.dispose();
    this.skyline.dispose();
  }
}
