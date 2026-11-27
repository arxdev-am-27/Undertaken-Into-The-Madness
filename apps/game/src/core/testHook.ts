import { SceneInstrumentation } from '@babylonjs/core/Instrumentation/sceneInstrumentation';
import type { Scene } from '@babylonjs/core/scene';
import { notices } from '../stealth/StealthData';
import { roadblockFor } from '../vehicles/Roadblock';
import type { Game } from './Game';
import type { Door } from '../world/Door';

declare global {
  interface Window {
    __undertaken?: ReturnType<typeof createHook>;
  }
}

function createHook(game: Game) {
  let instrumentation: SceneInstrumentation | null = null;
  let instrumented: Scene | null = null;

  return {
    stats() {
      const scene = game.scene!;
      if (scene !== instrumented) {
        // Babylon's draw counter is only per-frame while instrumentation is attached.
        instrumentation?.dispose();
        instrumentation = new SceneInstrumentation(scene);
        instrumented = scene;
      }
      return {
        fps: game.engine.getFps(),
        drawCalls: instrumentation!.drawCallsCounter.current,
        activeTriangles: scene.getActiveIndices() / 3,
        activeMeshes: scene.getActiveMeshes().length,
        meshes: scene.meshes.length,
        materials: scene.materials.length,
        textures: scene.textures.length,
        heapBytes: (performance as Performance & { memory?: { usedJSHeapSize: number } }).memory?.usedJSHeapSize ?? 0,
      };
    },
    player() {
      const { motor } = game.player!;
      return { x: motor.x, y: motor.y, z: motor.z, grounded: motor.grounded };
    },
    camera() {
      const { rig } = game.camera!;
      return { ...rig.position, yaw: rig.yaw, pitch: rig.pitch, boom: rig.boom };
    },
    /** Places the player, or swings the camera, without touching any game rule. */
    teleport(x: number, y: number, z: number) {
      Object.assign(game.player!.motor, { x, y, z, verticalSpeed: 0, grounded: false });
    },
    look(yaw: number, pitch: number) {
      Object.assign(game.camera!.rig, { yaw, pitch });
    },
    /** True when a sphere the size of the near plane, centred on the camera, touches a collider. */
    cameraClipping() {
      const { rig, world } = game.camera!;
      const { x, y, z } = rig.position;
      return world.sphereCast(x, y, z, 1, 0, 0, 0.001, 0.16) === 0;
    },
    door() {
      const door = game.scene!.metadata?.door as Door | undefined;
      return door?.angle ?? null;
    },
    state() {
      return game.scene ? game.state.location : undefined;
    },
    cutscene() {
      return game.cutscene;
    },
    jumpShot(index: number, time: number) {
      game.cutscene?.jump(index);
      return new Promise<void>((resolve) => setTimeout(() => {
        game.cutscene?.seek(time);
        resolve();
      }, 60));
    },
    scene() {
      return game.scene;
    },
    fight() {
      const actor = game.player?.actor;
      if (!actor) return null;
      return {
        state: actor.state,
        weapon: actor.weaponId,
        health: actor.health.value,
        stamina: actor.stamina.value,
        enemies: game.combat?.enemies.map((enemy) => ({ id: enemy.actor.id, state: enemy.actor.state, brain: enemy.brain.state, health: enemy.actor.health.value, x: enemy.actor.x, z: enemy.actor.z })) ?? [],
      };
    },
    hurtEnemy(id: string, amount: number) {
      const enemy = game.combat?.enemies.find((item) => item.actor.id === id);
      enemy?.actor.health.damage(amount);
    },
    staggerEnemy(id: string) {
      game.combat?.enemies.find((item) => item.actor.id === id)?.actor.staggerNow();
    },
    job() {
      const { target, carrying, specimens, openGraves } = game.state;
      return { target, carrying: carrying?.name ?? null, specimens: specimens.length, openGraves };
    },
    campaign() {
      return game.state;
    },
    night() {
      return game.campaign.night;
    },
    emit(type: 'time:spend', action: string) {
      game.bus.emit(type, { action });
    },
    openScreen(id: 'ledger' | 'trade' | 'shop' | 'desk' | 'exam' | 'garage' | 'jobs' | 'controls', detail?: string) {
      game.bus.emit('screen:open', { id, detail });
    },
    emitDrop() {
      game.player!.carrying = true;
      game.bus.emit('carry:drop', {});
    },
    signal(id: string) {
      game.bus.emit('story:signal', { id });
    },
    face(x: number, z: number) {
      game.player!.faceTowards(x, z);
    },
    /** The hearse at the reins, or null when Anselm is on foot or it isn't here. */
    hearse() {
      const hearse = game.mounted ? game.drive?.hearse : undefined;
      return hearse ? { x: hearse.x, z: hearse.z, heading: hearse.heading, speed: hearse.speed, charge: hearse.charge, chased: game.drive!.pursuit.active } : null;
    },
    /** The hearse standing in this street, on foot. */
    parkedHearse() {
      const hearse = !game.mounted ? game.drive?.hearse : undefined;
      return hearse ? { x: hearse.x, z: hearse.z, heading: hearse.heading } : null;
    },
    roadblock() {
      return game.drive ? roadblockFor(game.state) : null;
    },
    /** Tells everything the campaign changed, as a station does after altering it. */
    changed() {
      game.bus.emit('campaign:changed', {});
    },
    placeHearse(x: number, z: number, heading: number) {
      game.drive!.hearse.place(x, z, heading, 1);
    },
    saveNow() {
      return game.saves.autosave(game.state);
    },
    /** Skips the digging, which its own test covers. */
    takeBody(id: string) {
      const notice = notices.find((item) => item.id === id)!;
      const { type, freshness, condition, traits } = notice.specimen;
      game.state.carrying = { id, name: notice.name, type, freshness, condition, age: notice.age, cause: notice.cause, traits };
      game.state.target = id;
    },
    saves() {
      return game.saves.list();
    },
    setTarget(id: string | null) {
      game.state.target = id;
    },
    awareness() {
      return game.combat?.enemies.map((enemy) => ({ id: enemy.actor.id, brain: enemy.brain.state, level: enemy.brain.awareness.level })) ?? [];
    },
    stealth() {
      const player = game.player;
      return player ? { crouched: player.crouched, lantern: player.lanternOpen, hood: player.hooded, carrying: player.carrying, task: player.task } : null;
    },
    /** For capturing views: Anselm out of the picture. */
    hidePlayer() {
      game.player?.model?.root.setEnabled(false);
    },
    travel(to: string, entry?: string) {
      return game.enterLocation(to, entry);
    },
    clothSwing() {
      const model = game.player?.model;
      return model?.cloth?.swing ?? null;
    },
    clothStrays() {
      return game.player?.model?.cloth?.strays() ?? [];
    },
    cloakShown() {
      return game.scene?.meshes.some((mesh) => mesh.name.includes('cloak') && mesh.isEnabled() && mesh.isDescendantOf(game.scene!.getTransformNodeByName('anselm')!)) ?? false;
    },
    shovelShown() {
      return game.scene?.meshes.some((mesh) => mesh.name.includes('shovel') && mesh.isEnabled() && mesh.isDescendantOf(game.scene!.getTransformNodeByName('anselm')!)) ?? false;
    },
    alertEnemies() {
      for (const enemy of game.combat?.enemies ?? []) enemy.brain.alert();
    },
    sleepEnemies() {
      for (const enemy of game.combat?.enemies ?? []) enemy.brain.state = 'gone';
    },
    makeNoise(radius: number) {
      const { x, z } = game.player!.motor;
      game.bus.emit('noise:made', { x, z, radius });
    },
    summonVision() {
      game.bus.emit('madness:vision', {});
    },
    ghost() {
      return game.scene?.getTransformNodeByName('ghost')?.position.y ?? null;
    },
    killPlayer() {
      game.player!.actor.health.damage(1000);
    },
    pressCombat(action: 'attack' | 'heavy' | 'lockOn' | 'swapWeapon' | 'dodge') {
      game.input.press(action);
    },
    madness() {
      const { value, state, floor } = game.madness.madness;
      return { value, state, floor };
    },
    addMadness(amount: number) {
      game.madness.madness.add(amount);
    },
    audio() {
      return { loaded: game.audio.loaded, running: game.audio.running };
    },
    quality() {
      return { name: game.quality.name, lines: game.quality.lines };
    },
    cycleQuality() {
      game.quality.cycle();
    },
    clip() {
      return game.player?.clip ?? null;
    },
    dodge() {
      return game.player?.dodgeKind ?? null;
    },
    reenter() {
      return game.enterLocation(game.state.location);
    },
  };
}

/** Exposes read-outs for Playwright. Never installed in a normal player's session. */
export function installTestHook(game: Game): void {
  if (import.meta.env.DEV || new URLSearchParams(location.search).has('test')) {
    window.__undertaken = createHook(game);
  }
}
