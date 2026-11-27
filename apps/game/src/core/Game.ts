import { PracticeSystem } from '../systems/PracticeSystem';
import { LAWFUL, takenByTheWatch } from '../systems/Law';
import { factors as practiceFactors } from '../systems/Practice';
import { Capacitor } from '@capacitor/core';
import { Engine } from '@babylonjs/core/Engines/engine';
import { PointLight } from '@babylonjs/core/Lights/pointLight';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import { AudioManager } from '../audio/AudioManager';
import { AudioSystem } from '../audio/AudioSystem';
import { CombatSystem } from '../combat/CombatSystem';
import type { EnemySpawn } from '../combat/CombatSystem';
import { Gamepad } from '../input/Gamepad';
import { KeyboardMouse } from '../input/KeyboardMouse';
import { InputManager } from '../input/InputManager';
import { Touch } from '../input/Touch';
import { PlayerCamera } from '../player/PlayerCamera';
import { PlayerController } from '../player/PlayerController';
import { Quality } from '../render/Quality';
import type { SaveFile } from '../save/SaveSchema';
import { RetroPipeline } from '../render/RetroPipeline';
import { CapacitorStore } from '../save/CapacitorStore';
import { IndexedDbStore } from '../save/IndexedDbStore';
import { SaveManager } from '../save/SaveManager';
import { MemoryStore } from '../save/SaveStore';
import { Guides } from '../story/Guides';
import { StorySystem } from '../story/StorySystem';
import { Campaign } from '../systems/Campaign';
import { SocietySystem } from '../systems/SocietySystem';
import { DayClock } from '../systems/DayClock';
import { JobSystem } from '../systems/JobSystem';
import { LawSystem } from '../systems/LawSystem';
import { MadnessSystem } from '../systems/MadnessSystem';
import { modifiers } from '../systems/Skills';
import { DebugOverlay } from '../ui/DebugOverlay';
import { GarageScreen } from '../ui/GarageScreen';
import { JobsScreen } from '../ui/JobsScreen';
import { ControlsScreen } from '../ui/ControlsScreen';
import { GameOverOverlay } from '../ui/GameOverOverlay';
import { DialogueOverlay } from '../ui/DialogueOverlay';
import { Clock, Ledger } from '../ui/Ledger';
import { ObituaryPaper } from '../ui/ObituaryPaper';
import { ShopScreen, TradeScreen } from '../ui/TradeScreen';
import { EndCard } from '../ui/EndCard';
import { playLogoSting } from '../ui/LogoSting';
import { playCredits } from '../ui/CreditsRoll';
import { SettingsScreen } from '../ui/SettingsScreen';
import { showStartScreen } from '../ui/StartScreen';
import { Hud } from '../ui/HUD';
import { LoadingScreen } from '../ui/LoadingScreen';
import type { DrivingSystem } from '../vehicles/DrivingSystem';
import { MobileControls } from '../ui/MobileControls';
import { padMenu } from '../ui/padMenu';
import { CharacterModel } from '../world/CharacterModel';
import { Armoury } from '../world/weaponProps';
import { InteractionSystem } from '../world/InteractionSystem';
import type { Extra, LocationContent, Spawn } from '../world/Locations/Location';
import { crowdFor } from '../world/crowds';
import { sceneFor } from '../story/scenes';
import aPoorWelcome from '@undertaken/shared/data/cutscenes/a_poor_welcome.json';
import { CutsceneOverlay } from '../ui/CutsceneOverlay';
import { Config } from './Config';
import { keyFor, settings } from './Settings';
import { parseCutscene } from './Cutscene';
import type { Cutscene } from './Cutscene';
import { CutscenePlayer } from './CutscenePlayer';
import type { Stage } from './CutscenePlayer';
import { EventBus } from './EventBus';
import type { GameEvents } from './EventBus';
import type { GameSystem } from './GameSystem';
import { SceneManager } from './SceneManager';
import { isNewer, latestVersion } from './Version';
import { newGameState } from './State';

const HIT_STOP_SPEED = 0.08;
const COMMON_SOUNDS = [
  'step_stone_1', 'step_stone_2', 'step_stone_3', 'step_wood_1', 'step_wood_2', 'step_earth_1', 'step_earth_2',
  'swing_light', 'swing_heavy', 'roll', 'hit_flesh_1', 'hit_flesh_2', 'hit_block', 'parry', 'body_fall', 'impact_stone',
  'glass_knock', 'glass_crack', 'glass_shatter', 'bubbles', 'logo_stinger',
  'door_creak', 'door_shut', 'gate_creak', 'paper', 'heartbeat', 'whisper_1', 'whisper_2', 'bell_alarm', 'bell_toll', 'foghorn', 'sting_low', 'music_box', 'gunshot', 'hearse_hum', 'whistle', 'hoof',
] as const;

export class Game {
  readonly engine: Engine;
  readonly bus = new EventBus();
  readonly state: GameState = newGameState(__APP_VERSION__, Math.floor(Math.random() * 2 ** 31));
  readonly input = new InputManager(this.bus);
  readonly quality: Quality;
  private readonly retro: RetroPipeline;
  private readonly scenes: SceneManager;
  private readonly debug: DebugOverlay;
  private readonly touchDevice = navigator.maxTouchPoints > 0;
  private systems: GameSystem[] = [];
  private hitStop = 0;
  private autosaveDue = false;
  private readonly settingsScreen: SettingsScreen;
  private loading = false;
  private readonly cover = new LoadingScreen(document.body);
  readonly audio = new AudioManager();
  readonly madness = new MadnessSystem();
  readonly campaign = new Campaign();
  readonly law = new LawSystem();
  readonly clock = new DayClock();
  readonly dialogue: DialogueOverlay;
  readonly story: StorySystem;
  readonly saves = new SaveManager(Capacitor.isNativePlatform() ? new CapacitorStore() : typeof indexedDB === 'undefined' ? new MemoryStore() : new IndexedDbStore());
  private modals = 0;
  private readonly sessionSystems: GameSystem[];
  combat: CombatSystem | null = null;
  drive: DrivingSystem | null = null;
  /** Who last landed a blow on Anselm. */
  private lastBlow: string | null = null;
  /** At the reins of the hearse in the street: the player and camera wait. */
  mounted = false;
  scene: Scene | null = null;
  player: PlayerController | null = null;
  camera: PlayerCamera | null = null;
  cutscene: CutscenePlayer | null = null;

  constructor(canvas: HTMLCanvasElement, private readonly ui: HTMLElement) {
    this.engine = new Engine(canvas, false, { stencil: false, powerPreference: 'high-performance' });
    this.scenes = new SceneManager(this.engine, this.input, this.state);
    this.quality = new Quality(this.engine, canvas);
    this.retro = new RetroPipeline(this.engine, this.quality);

    this.input.add(new KeyboardMouse(canvas, () => this.input.interact(), (action) => this.input.press(action)));
    new Hud(ui, this.bus, this.touchDevice, this.state, (now) => Math.max(...Object.values(now.suspicion)) / 100);
    this.debug = new DebugOverlay(ui, this.engine, () => this.scene, () => this.player, this.quality);
    if (this.touchDevice) {
      const controls = new MobileControls(ui, this.bus, this.input, () => this.input.interact());
      this.input.add(new Touch(canvas, controls));
    }

    this.bus.on('input:device', ({ source }) => document.body.classList.toggle('touch-ui', source === 'touch'));
    window.addEventListener('keydown', () => this.input.useDevice('keyboardMouse'), { capture: true });
    window.addEventListener('pointerdown', (event) => this.input.useDevice(event.pointerType === 'touch' ? 'touch' : 'keyboardMouse'), { capture: true });
    if (matchMedia('(pointer: coarse)').matches) this.input.useDevice('touch');
    this.bus.on('hearse:status', (status) => {
      this.input.driving = status !== null;
      document.body.classList.toggle('driving', status !== null);
    });

    this.dialogue = new DialogueOverlay(ui, this.bus, this.state);
    this.story = new StorySystem(this.dialogue);
    this.sessionSystems = [this.clock, this.madness, this.campaign, this.law, this.story, new SocietySystem(), new JobSystem(), new AudioSystem(this.audio), new Guides(this.dialogue, () => this.loading), new PracticeSystem()];
    for (const system of this.sessionSystems) system.init(this.state, this.bus);
    new GameOverOverlay(ui, this.bus);
    new ObituaryPaper(ui, this.bus, this.state, this.campaign);
    new Clock(ui, this.bus, this.state);
    const ledger = new Ledger(ui, this.bus, this.state, this.saves, (slot) => void this.loadSlot(slot));
    this.settingsScreen = new SettingsScreen(document.body, this.bus, this.quality, () => this.applySettings());
    this.applySettings();
    this.bus.on('settings:open', () => this.settingsScreen.open());
    this.input.add(new Gamepad(this.input, () => this.input.interact(), padMenu(this.input), () => ledger.toggle(), () => this.settingsScreen.open()));
    new TradeScreen(ui, this.bus, this.state, this.campaign);
    new ShopScreen(ui, this.bus, this.state);
    new GarageScreen(ui, this.bus, this.state);
    new JobsScreen(ui, this.bus, this.state);
    new ControlsScreen(ui, this.bus, this.input);

    this.bus.on('location:travel', ({ to, entry, quiet }) => void this.enterLocation(to, entry, quiet));
    this.bus.on('cutscene:play', (request) => void this.playScene(request));
    this.bus.on('practice:changed', () => this.applyPractice());
    // Beaten down by the watch is a fine and a night in the cells; by anyone else, it's the end.
    this.bus.on('combat:hit', ({ attacker, target }) => {
      if (target === 'player') this.lastBlow = attacker;
    });
    this.bus.on('player:fell', () => {
      if (!LAWFUL.has(this.lastBlow ?? '')) {
        this.bus.emit('game:over', { reason: 'mission_failed', detail: 'death' });
        return;
      }
      const paid = takenByTheWatch(this.state);
      this.bus.emit('night:ended', {});
      this.bus.emit('time:spend', { action: 'sleep' });
      void this.enterLocation('kovar_house').then(() => {
        this.bus.emit('banner:show', { title: 'Taken by the watch', line: `A night in the cells at the station house, and $${paid} to the magistrate for curfew and trespass. Tobias paid nothing and said less.` });
        this.bus.emit('campaign:changed', {});
      });
    });
    this.bus.on('hearse:mount', () => this.mount());
    this.bus.on('hearse:dismount', () => this.dismount());
    this.bus.on('player:pushBack', ({ x, z }) => {
      if (this.mounted && this.drive) {
        const { hearse } = this.drive;
        hearse.place(hearse.x + x, hearse.z + z, hearse.heading, hearse.charge);
      }
      else if (this.player) {
        this.player.motor.x += x;
        this.player.motor.z += z;
      }
    });
    this.bus.on('interact:offer', ({ title, options, question }) => this.dialogue.offer(title, options, (id) => {
      if (id) this.bus.emit('interact:used', { id });
    }, question));
    this.bus.on('dialogue:play', ({ id, then, opens }) => this.dialogue.play(id, () => {
      this.bus.emit('campaign:changed', {});
      if (then) this.bus.emit('time:spend', { action: then });
      if (opens) this.bus.emit('screen:open', { id: opens });
    }));
    this.bus.on('hood:changed', ({ on }) => {
      this.state.hooded = on;
    });
    this.bus.on('game:retry', () => void this.reload());
    this.bus.on('story:finished', () => new EndCard(ui, this.bus));
    this.bus.on('combat:alarm', () => {
      if (!this.state.flags.includes('alarm_raised')) this.state.flags.push('alarm_raised');
    });
    this.bus.on('save:auto', () => {
      this.autosaveDue = true;
    });
    this.bus.on('ui:modal', ({ open }) => {
      this.modals = Math.max(0, this.modals + (open ? 1 : -1));
      this.input.locked = this.modals > 0;
      document.body.classList.toggle('modal', this.modals > 0);
    });
    this.bus.on('combat:impact', ({ seconds }) => {
      this.hitStop = Math.max(this.hitStop, seconds);
    });
    this.bus.on('madness:changed', ({ value }) => {
      this.retro.madness = Math.max(0, value - 50) / 50;
    });
    window.addEventListener('resize', () => {
      this.quality.apply();
      this.engine.resize();
    });
    window.addEventListener('keydown', (event) => {
      if (event.code === 'Backquote') this.debug.toggle();
      if (event.code === keyFor('ledger') && this.scene && !this.cutscene && !this.dialogue.active) ledger.toggle();
    });
  }

  async start(): Promise<void> {
    const params = new URLSearchParams(location.search);
    const requested = params.get('location');
    const seed = params.get('seed');
    if (seed) this.state.nightSeed = Number(seed);
    this.engine.runRenderLoop(() => this.frame());
    await this.audio.load(COMMON_SOUNDS);
    if (requested) {
      // Debug entry starts past the story, with what the fights expect to find.
      this.state.inventory.push('saw');
      this.state.flags.push('wren_offer', 'cellar_key', 'first_night_done');
      this.state.story = null;
      await this.enterLocation(requested);
      return;
    }
    // Browsers keep audio silent until the player has touched something.
    if (!params.has('test') || params.has('sting')) {
      const newest = await this.saves.newest().catch(() => null);
      const update = latestVersion(Config.updateUrl).then((latest) => (latest && isNewer(latest, __APP_VERSION__) ? latest : null));
      const choice = await showStartScreen(document.body, newest !== null, update, { settings: () => this.settingsScreen.open(), credits: () => void playCredits(document.body) });
      if (choice === 'continue' && newest) {
        await this.restore(newest.file);
        return;
      }
      if (!settings.reduceFlashes) await playLogoSting(document.body, (id, volume) => this.bus.emit('sound', { id, volume }));
    }
    if (!params.has('story')) await this.playIntro();
    // He arrived at dusk, and the scene above took what was left of the day.
    this.state.calendar.phase = 'evening';
    this.state.attended = true;
    await this.enterLocation('kovar_parlor');
    this.story.begin();
    this.autosaveDue = true;
  }

  private applySettings(): void {
    this.audio.setVolumes(settings.sfx, settings.ambience);
    document.documentElement.style.setProperty('--text-scale', String(settings.textScale));
  }

  private async restore(file: SaveFile): Promise<void> {
    this.modals = 0;
    this.input.locked = false;
    document.body.classList.remove('modal');
    Object.assign(this.state, structuredClone(file.state));
    this.madness.restore();
    this.law.restore();
    this.clock.restore();
    this.bus.emit('campaign:changed', {});
    await this.enterLocation(this.state.location);
  }

  private async loadSlot(slot: string): Promise<void> {
    const file = await this.saves.load(slot);
    if (file) await this.restore(file);
  }

  /** The newest good save, or the start of this location if nothing was ever saved. */
  private async reload(): Promise<void> {
    const newest = await this.saves.newest().catch(() => null);
    if (newest) {
      await this.restore(newest.file);
      return;
    }
    Object.assign(this.state, { carrying: null, openGraves: [] });
    await this.enterLocation(this.state.location);
  }

  private flushAutosave(): void {
    if (!this.autosaveDue || !this.scene || this.loading) return;
    this.autosaveDue = false;
    // Saving must never get in the way of playing.
    this.saves.autosave(this.state).catch((error: unknown) => console.warn('Autosave failed', error));
  }

  private async playIntro(): Promise<void> {
    await this.playCutscene(parseCutscene(aPoorWelcome));
  }

  private async playCutscene(cutscene: Cutscene): Promise<void> {
    const player = new CutscenePlayer(
      (locationId) => this.loadStage(locationId),
      new CutsceneOverlay(this.ui),
      (id, volume) => this.bus.emit('sound', { id, volume }),
      (crowd, locationId, scene) => this.placeExtras(crowdFor(crowd, locationId), scene),
    );
    this.cutscene = player;
    await player.play(cutscene);
    this.cutscene = null;
  }

  /** A cutscene in the middle of play: it takes the screen, then puts Anselm back where the world wants him. */
  private async playScene({ id, then, signal, dialogue, banner, at }: GameEvents['cutscene:play']): Promise<void> {
    const back = this.state.location;
    const params = new URLSearchParams(location.search);
    // Browser tests drive the game by script and skip these unless they ask.
    if (!params.has('test') || params.has('cutscenes')) {
      this.modals = 0;
      await this.playCutscene(sceneFor(id, this.state));
      await this.enterLocation(back, undefined, true, at);
    }
    if (then) this.bus.emit('time:spend', { action: then });
    if (signal) this.bus.emit('story:signal', { id: signal });
    if (dialogue) this.bus.emit('dialogue:play', { id: dialogue });
    if (banner) this.bus.emit('banner:show', banner);
  }

  /** Background people: copies of a model, each placed and set going at a different point in its clip. */
  private async placeExtras(extras: Extra[], scene: Scene): Promise<void> {
    for (const [i, extra] of extras.entries()) {
      const model = await CharacterModel.load(extra.file, `extra_${i}`, scene, this.scenes.assets);
      if (extra.tint && extra.tint.some((value) => value !== 1)) {
        for (const mesh of model.root.getChildMeshes()) {
          if (mesh.name !== 'blob_shadow' && mesh.material instanceof StandardMaterial) mesh.material.diffuseColor = new Color3(...extra.tint);
        }
      }
      model.place(extra.x, extra.y, extra.z, extra.heading);
      model.play(extra.clip, true, 0.9 + ((i * 0.13) % 0.2));
      model.desync(extra.phase ?? (i * 0.29) % 1);
    }
  }

  /** Loads a location with its cast but no player, for cutscenes. */
  private async loadStage(locationId: string): Promise<Stage> {
    this.leaveLocation();
    const { scene, manifest, content } = await this.scenes.load(locationId);
    await this.audio.load(manifest.assets.audio);
    this.bus.emit('location:entered', { id: locationId, ambience: content.ambience });
    this.scene = scene;
    return { scene, cast: await this.loadCast(manifest.shared, scene), surface: content.surface };
  }

  private async loadCast(shared: string[], scene: Scene): Promise<Map<string, CharacterModel>> {
    const cast = new Map<string, CharacterModel>();
    for (const file of shared) {
      const id = /^chr_(\w+)\.glb$/.exec(file)?.[1];
      if (id) cast.set(id, await CharacterModel.load(file, id, scene, this.scenes.assets));
    }
    return cast;
  }

  /** `entry` names the door used, when the previous location alone wouldn't say. */
  async enterLocation(locationId: string, entry?: string, quiet = false, at?: Spawn): Promise<void> {
    const arrivingFrom = entry ?? this.state.location;
    this.loading = true;
    this.cover.show(quiet);
    this.audio.hush(true);
    this.leaveLocation();
    const { scene, content, manifest } = await this.scenes.load(locationId, arrivingFrom);
    await this.audio.load(manifest.assets.audio);
    // Only the people standing here. Enemies load one by one, as copies of their own.
    const wanted = new Set(['anselm', ...(content.residents ?? []).map(({ id }) => id)]);
    const cast = await this.loadCast(manifest.shared.filter((file) => wanted.has(/^chr_(\w+)\.glb$/.exec(file)?.[1] ?? '')), scene);

    for (const resident of content.residents ?? []) {
      const model = cast.get(resident.id);
      model?.place(resident.x, resident.y, resident.z, resident.heading);
      model?.play(resident.clip);
    }
    await this.placeExtras(content.extras ?? [], scene);
    if (at) content.spawn = at;

    document.body.classList.toggle('armed', content.armed ?? false);

    const anselm = cast.get('anselm') ?? null;
    this.player = new PlayerController(scene, this.input, content.world, content.spawn, anselm, content.surface, content.armed ?? false, content.armed ? this.weapons() : ['shovel']);
    this.player.carrying = this.state.carrying !== null;
    this.player.setHood(this.state.hooded);
    const skills = modifiers(this.state.skills);
    this.player.applySkills(skills);
    this.applyPractice();
    this.madness.madness.gainFactor = skills.madnessGain;
    content.followPlayer?.(() => this.player);
    if (content.fill && anselm) {
      const fill = new PointLight('light_fill', new Vector3(0, 2.4, 0), scene);
      fill.parent = anselm.root;
      fill.diffuse = Color3.FromHexString('#c9a877');
      fill.intensity = 4;
      fill.range = 12;
    }
    const armoury = content.armed ? await Armoury.load(scene, this.scenes.assets) : null;
    if (armoury && anselm) armoury.arm(anselm);
    this.camera = new PlayerCamera(scene, this.input, content.world, content.spawn.yaw);
    this.combat = content.enemies && armoury ? await this.loadCombat(content, scene, armoury) : null;
    this.drive = content.drive ?? null;
    this.systems = [new InteractionSystem(), ...content.systems, this.player, ...(this.combat ? [this.combat] : []), this.camera];
    for (const system of this.systems) system.init(this.state, this.bus);
    scene.activeCamera = this.camera.camera;
    this.mounted = false;

    this.arrive(locationId, content, scene);
    if (this.drive?.mounted) this.mount(true);
  }

  /** What practice has made of him: harder blows are read in the fight, the rest are set on the controller. */
  private applyPractice(): void {
    if (!this.player) return;
    const practised = practiceFactors(this.state);
    this.player.carryFactor = practised.carry;
    this.player.actor.dodgeCostFactor = practised.dodgeCost;
  }

  /** Up onto the box: the hearse's camera and controls, and Anselm out of sight. */
  private mount(arriving = false): void {
    const { drive, player, scene } = this;
    if (!drive || !player || !scene) return;
    if (!arriving) drive.mount();
    this.mounted = true;
    player.model?.root.setEnabled(false);
    scene.activeCamera = drive.camera;
    this.bus.emit('interact:focus', { id: null, prompt: null });
  }

  /** Down to the kerb: Anselm walks again, and the hearse stands where it stopped. */
  private dismount(): void {
    const { drive, player, scene, camera } = this;
    if (!drive || !player || !scene || !camera || !this.mounted) return;
    const at = drive.dismount();
    this.mounted = false;
    player.motor.x = at.x;
    player.motor.z = at.z;
    player.motor.verticalSpeed = 0;
    player.heading = at.heading;
    player.model?.root.setEnabled(true);
    scene.activeCamera = camera.camera;
    this.bus.emit('player:moved', { position: { x: at.x, y: player.motor.y, z: at.z }, heading: at.heading });
  }

  private arrive(locationId: string, content: LocationContent, scene: Scene): void {
    this.state.location = locationId;
    this.bus.emit('location:entered', { id: locationId, ambience: content.ambience });
    this.bus.emit('campaign:changed', {});
    this.scene = scene;
    this.loading = false;
    this.cover.hide();
    this.audio.hush(false);
  }

  private weapons(): string[] {
    return ['shovel', ...this.state.inventory.filter((item) => item === 'saw' || item === 'pepperbox')];
  }

  private async loadCombat(content: LocationContent, scene: Scene, armoury: Armoury): Promise<CombatSystem> {
    const spawns: EnemySpawn[] = [];
    for (const enemy of content.enemies ?? []) {
      const model = await CharacterModel.load(`chr_${enemy.kind}.glb`, enemy.id, scene, this.scenes.assets);
      if (enemy.route) model.addLantern();
      armoury.equip(model, enemy.kind, enemy.id);
      spawns.push({ ...enemy, model });
    }
    const ghost = await CharacterModel.load('chr_anselm.glb', 'ghost', scene, this.scenes.assets);
    return new CombatSystem(scene, this.input, content.world, this.player!, spawns, this.madness.madness, content.bell ?? null, ghost, content.fog);
  }

  private leaveLocation(): void {
    this.combat = null;
    this.drive = null;
    this.mounted = false;
    this.scene = null;
    this.systems.forEach((system) => system.dispose());
    this.systems = [];
    this.player = null;
    this.camera = null;
    this.bus.emit('interact:focus', { id: null, prompt: null });
  }

  private frame(): void {
    const { scene } = this;
    if (!scene) return;
    const elapsed = this.engine.getDeltaTime() / 1000;
    let dt = Math.min(elapsed, Config.maxDt);
    this.input.update();
    this.cutscene?.update(Math.min(elapsed, .25));
    this.flushAutosave();
    if (this.modals > 0) dt = 0;
    if (this.hitStop > 0) {
      // A landed blow holds for a few frames, which is most of what makes it feel heavy.
      this.hitStop -= dt;
      dt *= HIT_STOP_SPEED;
    }
    scene.animationTimeScale = this.hitStop > 0 ? HIT_STOP_SPEED : 1;
    for (const system of this.systems) {
      if (this.mounted && (system === this.player || system === this.camera || system === this.combat)) continue;
      system.update(dt);
    }
    for (const system of this.sessionSystems) system.update(dt);
    this.quality.update(elapsed);
    this.retro.update(dt);
    if (scene.activeCamera) this.retro.attach(scene.activeCamera);
    if (scene.activeCamera?.isReady()) scene.render();
    this.debug.update(dt);
  }
}
