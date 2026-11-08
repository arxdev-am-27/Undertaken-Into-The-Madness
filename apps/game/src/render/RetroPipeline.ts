import { settings } from '../core/Settings';
import '@babylonjs/core/Shaders/postprocess.vertex';
import type { Camera } from '@babylonjs/core/Cameras/camera';
import { Constants } from '@babylonjs/core/Engines/constants';
import type { Engine } from '@babylonjs/core/Engines/engine';
import { Effect } from '@babylonjs/core/Materials/effect';
import { RawTexture } from '@babylonjs/core/Materials/Textures/rawTexture';
import { Texture } from '@babylonjs/core/Materials/Textures/texture';
import { PostProcess } from '@babylonjs/core/PostProcesses/postProcess';
import { buildLut } from './grade';
import type { Quality } from './Quality';

const LUT_SIZE = 16;
const GRAIN_FPS = 24;

Effect.ShadersStore['retroFragmentShader'] = /* glsl */ `
precision highp float;
varying vec2 vUV;
uniform sampler2D textureSampler;
uniform sampler2D lut;
uniform float grain;
uniform float vignette;
uniform float seed;
uniform float madness;

const float SIZE = ${LUT_SIZE}.0;

vec3 slice(vec3 colour, float index) {
  return texture2D(lut, vec2(
    (index + (colour.r * (SIZE - 1.0) + 0.5) / SIZE) / SIZE,
    (colour.g * (SIZE - 1.0) + 0.5) / SIZE
  )).rgb;
}

float noise(vec2 at) {
  return fract(sin(dot(at, vec2(12.9898, 78.233)) + seed) * 43758.5453);
}

void main() {
  // Madness splits the image at its edges, then pushes colour toward red.
  vec2 split = (vUV - 0.5) * madness * 0.012;
  vec3 colour = clamp(vec3(
    texture2D(textureSampler, vUV + split).r,
    texture2D(textureSampler, vUV).g,
    texture2D(textureSampler, vUV - split).b
  ), 0.0, 1.0);
  float blue = colour.b * (SIZE - 1.0);
  float below = floor(blue);
  colour = mix(slice(colour, below), slice(colour, min(below + 1.0, SIZE - 1.0)), blue - below);

  vec2 centred = vUV - 0.5;
  colour *= 1.0 - vignette * smoothstep(0.12, 0.62, dot(centred, centred) * 2.0);

  // Film grain shows most in the mid-tones and leaves black alone.
  float level = dot(colour, vec3(0.299, 0.587, 0.114));
  colour += (noise(gl_FragCoord.xy) - 0.5) * grain * smoothstep(0.0, 0.25, level);
  float grey = dot(colour, vec3(0.299, 0.587, 0.114));
  colour = mix(colour, vec3(grey * 1.28, grey * 0.72, grey * 0.68), madness * 0.55);
  gl_FragColor = vec4(colour, 1.0);
}
`;

/** One pass for the grade, vignette and grain, so a phone pays for a single extra full-screen draw. */
export class RetroPipeline {
  private readonly lut: RawTexture;
  private camera: Camera | null = null;
  private pass: PostProcess | null = null;
  private time = 0;
  /** 0 until Agitated, then rising to 1, with a nervous flicker on top. */
  madness = 0;

  constructor(engine: Engine, private readonly quality: Quality) {
    this.lut = new RawTexture(buildLut(LUT_SIZE), LUT_SIZE * LUT_SIZE, LUT_SIZE, Constants.TEXTUREFORMAT_RGBA, engine, false, false, Constants.TEXTURE_BILINEAR_SAMPLINGMODE);
    this.lut.wrapU = Texture.CLAMP_ADDRESSMODE;
    this.lut.wrapV = Texture.CLAMP_ADDRESSMODE;
    // Neighbouring pixels can land in different slices. Anisotropic filtering reads that jump as a steep
    // surface and smears across the strip, which shows up as red speckles.
    this.lut.anisotropicFilteringLevel = 1;
  }

  /** Cameras go with their scene, so the pass is added to each new one. */
  attach(camera: Camera): void {
    if (camera === this.camera) return;
    this.camera = camera;
    const pass = new PostProcess('retro', 'retro', ['grain', 'vignette', 'seed', 'madness'], ['lut'], 1, camera, Constants.TEXTURE_NEAREST_SAMPLINGMODE);
    this.pass = pass;
    pass.samples = this.quality.preset.samples;
    pass.onApply = (effect) => {
      const { grain, vignette } = this.quality.preset;
      effect.setTexture('lut', this.lut);
      effect.setFloat('grain', grain);
      effect.setFloat('vignette', vignette);
      effect.setFloat('seed', Math.floor(this.time * GRAIN_FPS) % 97);
      effect.setFloat('madness', settings.reduceFlashes ? this.madness * 0.5 : this.madness * (0.85 + 0.15 * Math.sin(this.time * 19) * Math.sin(this.time * 7)));
    };
  }

  update(dt: number): void {
    this.time += dt;
    // The player can change preset in Settings, on a camera that already has its pass.
    const { samples } = this.quality.preset;
    if (this.pass && this.pass.samples !== samples) this.pass.samples = samples;
  }
}
