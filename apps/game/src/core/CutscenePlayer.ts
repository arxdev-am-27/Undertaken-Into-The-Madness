import { FreeCamera } from '@babylonjs/core/Cameras/freeCamera';
import { PointLight } from '@babylonjs/core/Lights/pointLight';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder';
import type { Mesh } from '@babylonjs/core/Meshes/mesh';
import type { Scene } from '@babylonjs/core/scene';
import type { CutsceneOverlay } from '../ui/CutsceneOverlay';
import type { CharacterModel } from '../world/CharacterModel';
import { evaluateShot } from './Cutscene';
import type { Cutscene, Shot } from './Cutscene';

export interface Stage {
  scene: Scene;
  cast: Map<string, CharacterModel>;
  surface: string;
}

const STEP_SECONDS = 0.52;

/** Plays a cutscene shot by shot, moving between locations only while the screen is black. */
export class CutscenePlayer {
  private stage: Stage | null = null;
  private location: string | null = null;
  private camera: FreeCamera | null = null;
  private valise: Mesh | null = null;
  private shot: Shot | null = null;
  private time = 0;
  private finishShot: (() => void) | null = null;
  private skipped = false;
  private jumpTo: number | null = null;
  private soundsPlayed = 0;
  private stepIn = 0;

  private crowd: string | undefined;

  /** `populate` fills a freshly loaded stage with a named crowd, if the cutscene has one. */
  constructor(
    private readonly loadStage: (location: string) => Promise<Stage>,
    private readonly overlay: CutsceneOverlay,
    private readonly playSound: (id: string, volume?: number) => void = () => {},
    private readonly populate: (crowd: string, location: string, scene: Scene) => Promise<void> = async () => {},
  ) {}

  async play(cutscene: Cutscene): Promise<void> {
    this.crowd = cutscene.crowd;
    this.overlay.show(() => this.skip());
    let index = 0;
    while (index < cutscene.shots.length && !this.skipped) {
      await this.runShot(cutscene.shots[index]!);
      if (this.jumpTo !== null) {
        index = this.jumpTo;
        this.jumpTo = null;
      } else {
        index++;
      }
    }
    this.overlay.setCredit(null);
    this.overlay.hide();
    this.shot = null;
  }

  private async runShot(shot: Shot): Promise<void> {
    if (shot.location !== this.location) {
      this.overlay.setFade(1);
      this.shot = null;
      this.stage = await this.loadStage(shot.location);
      this.location = shot.location;
      if (this.crowd) await this.populate(this.crowd, shot.location, this.stage.scene);
      this.camera = new FreeCamera('cutscene_camera', Vector3.Zero(), this.stage.scene);
      this.camera.fov = 0.82;
      this.camera.minZ = 0.1;
      this.camera.maxZ = 500;
      this.stage.scene.activeCamera = this.camera;
      // A soft light from the lens keeps faces readable. The sets are baked, so it only touches the actors.
      const fill = new PointLight('light_fill', Vector3.Zero(), this.stage.scene);
      fill.parent = this.camera;
      fill.diffuse = Color3.FromHexString('#e6d6c0');
      fill.intensity = 4;
      fill.range = 13;
      this.valise = this.buildValise(this.stage);
    }
    // Unused actors wait below the floor. Disabling a skinned model before its first frame leaves it undrawn.
    for (const [id, model] of this.stage!.cast) {
      if (!(id in shot.actors)) model.place(0, -50, 0, 0);
    }
    if (this.valise) this.valise.setEnabled(shot.actors['anselm']?.valise === true);

    this.time = 0;
    this.soundsPlayed = 0;
    this.stepIn = 0;
    this.shot = shot;
    this.overlay.setCard(shot.card ?? null);
    this.apply(0);
    return new Promise((resolve) => {
      this.finishShot = resolve;
    });
  }

  /** A travelling case, kept simple until the Blender prop exists. */
  private buildValise(stage: Stage): Mesh | null {
    const anselm = stage.cast.get('anselm');
    const hand = anselm?.bone('hand_R');
    if (!hand) return null;
    const material = new StandardMaterial('mat_valise', stage.scene);
    // Flat colours take the full strength of the scene's lights, so they have to start well below how they should look.
    material.diffuseColor = Color3.FromHexString('#1a100a');
    material.specularColor = Color3.Black();
    const mesh = CreateBox('prop_valise', { width: 0.12, height: 0.42, depth: 0.5 }, stage.scene);
    mesh.material = material;
    mesh.parent = hand;
    mesh.position.set(0, 0.28, 0);
    return mesh;
  }

  private apply(time: number): void {
    const { shot, stage, camera } = this;
    if (!shot || !stage || !camera) return;
    const state = evaluateShot(shot, time);
    camera.position.set(...state.position);
    camera.setTarget(new Vector3(...state.target));
    for (const [id, actor] of Object.entries(state.actors)) {
      const model = stage.cast.get(id);
      if (!model) throw new Error(`Cutscene needs "${id}", who isn't in ${shot.location}`);
      model.place(actor.position[0], actor.position[1], actor.position[2], actor.heading);
      model.play(actor.clip, actor.loop);
    }
    this.overlay.setLine(state.line);
    this.overlay.setCredit(shot.credits.find(({ at, until }) => time >= at && time < until) ?? null);
    this.overlay.setFade(state.fade);
  }

  update(dt: number): void {
    if (!this.shot) return;
    this.time += dt;
    this.apply(this.time);
    this.sounds(dt);
    if (this.time >= this.shot.duration) this.advance();
  }

  private sounds(dt: number): void {
    const { shot, time, stage } = this;
    if (!shot || !stage) return;
    while (this.soundsPlayed < shot.sounds.length && shot.sounds[this.soundsPlayed]!.at <= time) {
      const { id, volume } = shot.sounds[this.soundsPlayed]!;
      this.playSound(id, volume);
      this.soundsPlayed++;
    }
    const walking = Object.values(shot.actors).some((actor) => actor.to && time >= actor.moveStart && time <= (actor.moveEnd ?? shot.duration));
    this.stepIn -= dt;
    if (walking && this.stepIn <= 0) {
      this.stepIn = STEP_SECONDS;
      this.playSound(`step_${stage.surface}`, 0.4);
    }
  }

  private advance(): void {
    this.shot = null;
    const finish = this.finishShot;
    this.finishShot = null;
    finish?.();
  }

  skip(): void {
    this.skipped = true;
    this.advance();
  }

  /** Test hook: jumps to a point in a shot. */
  jump(index: number): void {
    this.jumpTo = index;
    this.advance();
  }

  seek(time: number): void {
    this.time = time;
    this.apply(time);
  }
}
