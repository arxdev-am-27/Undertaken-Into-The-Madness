import { FreeCamera } from '@babylonjs/core/Cameras/freeCamera';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder';
import type { Mesh } from '@babylonjs/core/Meshes/mesh';
import { trianglesOf } from '../world/collisionFromScene';
import type { AbstractMesh } from '@babylonjs/core/Meshes/abstractMesh';
import type { Scene } from '@babylonjs/core/scene';
import type { GameState } from '@undertaken/shared';
import { Config } from '../core/Config';
import { angleDelta, damp } from '../core/Vec3';
import type { Vec3 } from '../core/Vec3';
import type { EventBus } from '../core/EventBus';
import type { GameSystem } from '../core/GameSystem';
import type { InputManager } from '../input/InputManager';
import type { CollisionWorld } from '../world/CollisionWorld';
import { Hearse } from './Hearse';
import { Pursuit } from './Pursuit';
import { check, roadblockFor } from './Roadblock';
import type { Spur } from './Roadblock';
import { handlingFor, upgrade } from './Garage';
import { vehicleData } from './VehicleData';
import { jobData } from '../systems/Jobs';
import { buyFromMorgue } from '../systems/Morgue';
import { gait, strideStep } from '../world/traffic';
import { ROADS, edgePoint, stopDistrict, wayTo } from './Roads';
import type { District } from './Roads';

const BOOM = 8.2;
const CAMERA_HEIGHT = 3.3;
const RADIUS = 1.1;
const STOP_ID = 'hearse_stop';
const CHECK_ID = 'hearse_check';
const DOWN_ID = 'hearse_down';
const MOUNT_ID = 'mount_hearse';
const GROUP = 'The hearse';
const STOP_RANGE = 6;
/** Stops that are a door into somewhere: the hearse is left outside and Anselm goes in. */
const ARRIVALS: Record<string, string> = { college: 'ashcombe', st_ambrose: 'st_ambrose' };
/** The street names for the way out of one district toward another. */
const STREETS: Partial<Record<District, Partial<Record<District, string>>>> = {
  old_quarter: { merchants_row: 'south down High Street', blackwater_hill: 'east up Wharf Lane' },
  merchants_row: { old_quarter: 'north to High Street', college_hill: 'south to College Hill' },
  college_hill: { merchants_row: 'down to Merchants Row' },
  docks: { blackwater_hill: 'up to Blackwater Hill' },
  blackwater_hill: { old_quarter: 'down to the Old Quarter', docks: 'down Harbour Road', ashworth_grounds: 'up the asylum road' },
  ashworth_grounds: { blackwater_hill: 'back to Blackwater Hill' },
};
/** Anselm steps down on the kerb side. */
const STEP_DOWN = 1.8;
/** Clockwise from behind the hearse. */
const ARROWS = ['↓', '↙', '←', '↖', '↑', '↗', '→', '↘'];

export interface Stop {
  id: string;
  name: string;
  position: Vec3;
  /** Heading when the hearse sets off from here. */
  heading: number;
  prompt: string;
}

export interface HearseProps {
  root: TransformNode;
  wheels: { fl: AbstractMesh; fr: AbstractMesh; rl: AbstractMesh; rr: AbstractMesh };
}

export interface MountedProps {
  root: TransformNode;
  /** Front left, front right, hind left, hind right. */
  legs: TransformNode[];
  shins?: (TransformNode | null)[];
}

export interface Barriers {
  north: { mesh: AbstractMesh; at: Vec3 };
  south: { mesh: AbstractMesh; at: Vec3 };
}

/** The hearse in the street: steering, walls, stops, the constable behind and the trestle ahead. */
export class DrivingSystem implements GameSystem {
  readonly hearse = new Hearse();
  readonly pursuit = new Pursuit();
  readonly camera: FreeCamera;
  private bus!: EventBus;
  private state!: GameState;
  private unsubscribe: (() => void)[] = [];
  private yaw = 0;
  private spin = 0;
  private stride = 0;
  private hiding = 0;
  private stop: Stop | null = null;
  private block: Spur | null = null;
  private fogSight = 1;
  private checked = false;
  private arrived = false;
  private bumpCooldown = 0;
  private bearing = 0;
  /** At the reins. Otherwise the hearse stands where it was left, and Anselm walks. */
  mounted: boolean;
  private placedParked = false;
  /** Standing in the street, it's solid: Anselm walks round it, not through it. */
  private readonly solid: Mesh;

  constructor(
    scene: Scene,
    private readonly input: InputManager,
    private readonly world: CollisionWorld,
    private readonly model: HearseProps,
    private readonly horse: MountedProps,
    private readonly barriers: Barriers | null,
    private readonly stops: Stop[],
    private readonly start: Stop,
    private readonly fog: (x: number) => number,
    private readonly random: () => number = Math.random,
    readonly district: District = 'old_quarter',
    mounted = true,
  ) {
    this.mounted = mounted;
    this.solid = CreateBox('COL_street_hearse', { width: 2.0, height: 2.4, depth: 4.6 }, scene);
    this.solid.isVisible = false;
    this.solid.isPickable = false;
    this.camera = new FreeCamera('hearse_camera', Vector3.Zero(), scene);
    this.camera.fov = Config.camera.fovRadians;
    this.camera.minZ = Config.camera.nearPlane;
    this.camera.maxZ = 500;
  }

  init(state: GameState, bus: EventBus): void {
    this.state = state;
    this.bus = bus;
    const { position: { x, z }, heading } = this.start;
    this.hearse.stats = handlingFor(state);
    this.hearse.place(x, z, heading, state.hearse.charge);
    this.yaw = heading;
    this.block = this.barriers ? roadblockFor(state) : null;
    this.barriers?.north.mesh.setEnabled(this.block === 'north');
    this.barriers?.south.mesh.setEnabled(this.block === 'south');
    this.horse.root.setEnabled(false);
    this.unsubscribe.push(
      bus.on('interact:used', ({ id }) => {
        if (id === STOP_ID) this.getDown();
        if (id === DOWN_ID) this.leave();
        if (id === MOUNT_ID) bus.emit('hearse:mount', {});
        if (id === CHECK_ID) this.pullUp();
      }),
    );
    if (this.mounted) this.setOff();
    else this.park();
  }

  /** Taking the reins, at the start or after walking. */
  private setOff(): void {
    const { state, bus } = this;
    this.world.setDynamic('street_hearse', null);
    bus.emit('interactable:removed', { id: MOUNT_ID });
    this.yaw = this.hearse.heading;
    // Half the street turns to look at a gasoline engine.
    if (state.vehicle === 'runabout') bus.emit('law:raise', { reason: 'runabout' });
    // Leaving a churchyard with the bell still ringing has a rider on the road already.
    if (state.flags.includes('alarm_raised')) this.chase('The bell brought a rider. He has your track.');
    state.flags = state.flags.filter((flag) => flag !== 'alarm_raised');
  }

  /** Climbs up, from beside the hearse. */
  mount(): void {
    if (this.mounted) return;
    this.mounted = true;
    this.placedParked = false;
    this.setOff();
  }

  /** Climbs down to the kerb side and leaves it standing. Returns where Anselm stands. */
  dismount(): { x: number; z: number; heading: number } {
    const { hearse, bus } = this;
    this.mounted = false;
    hearse.place(hearse.x, hearse.z, hearse.heading, hearse.charge);
    for (const id of [STOP_ID, DOWN_ID, CHECK_ID]) bus.emit('interactable:removed', { id });
    this.stop = null;
    bus.emit('hearse:status', null);
    bus.emit('work:progress', { share: null });
    this.park();
    const right = { x: Math.cos(hearse.heading), z: -Math.sin(hearse.heading) };
    return { x: hearse.x + right.x * STEP_DOWN, z: hearse.z + right.z * STEP_DOWN, heading: hearse.heading };
  }

  /** Standing in the street: the offer to climb up waits at its side. */
  private park(): void {
    const { hearse, state } = this;
    this.save();
    const right = { x: Math.cos(hearse.heading), z: -Math.sin(hearse.heading) };
    const name = state.vehicle === 'runabout' ? 'runabout' : 'hearse';
    this.bus.emit('interactable:added', { id: MOUNT_ID, position: { x: hearse.x + right.x * 1.3, y: 0, z: hearse.z + right.z * 1.3 }, prompt: `Take the reins, ${Math.round(hearse.charge * 100)}% charged`, group: name === 'hearse' ? GROUP : 'The runabout' });
  }

  /** Down from the reins wherever it's stopped: it's left on this street. */
  private leave(): void {
    const { state, hearse } = this;
    if (this.pursuit.active) return;
    state.hearse.at = 'street';
    state.hearse.spot = { location: this.district, x: hearse.x, z: hearse.z, heading: hearse.heading };
    this.save();
    this.bus.emit('hearse:dismount', {});
  }

  private chase(line: string): void {
    const { hearse, pursuit } = this;
    if (pursuit.active) return;
    pursuit.start(hearse.x - Math.sin(hearse.heading) * 30, hearse.z - Math.cos(hearse.heading) * 30);
    this.horse.root.setEnabled(true);
    this.bus.emit('banner:show', { title: 'A whistle behind you', line });
    this.bus.emit('sound', { id: 'whistle', volume: 0.9 });
  }

  private get barrier() {
    return this.block && this.barriers ? this.barriers[this.block] : null;
  }

  /** Pulls up at the trestle. A clean hearse, or a false floor that holds, goes through. */
  private pullUp(): void {
    const { state, bus } = this;
    this.bus.emit('interactable:removed', { id: CHECK_ID });
    const result = check(state, this.random());
    this.checked = true;
    if (result === 'waved_through') {
      this.barrier?.mesh.setEnabled(false);
      this.block = null;
      bus.emit('banner:show', { title: 'Evening, sir', line: 'A lantern at the glass, a nod at the coffin, and the trestle swings aside. Nobody searches a hearse.' });
      return;
    }
    bus.emit('law:raise', { reason: 'failed_check' });
    this.barrier?.mesh.setEnabled(false);
    this.block = null;
    this.chase('The constable has seen what\'s in the bay. Go.');
  }

  private getDown(): void {
    const { stop, state, bus } = this;
    if (!stop || this.pursuit.active) return;
    if (stop.id === 'job') {
      this.collectJob();
      return;
    }
    if (stop.id === 'morgue') {
      // A deal at the back door: the body goes into the bay and the hearse stays at the reins.
      const result = buyFromMorgue(state, this.random);
      if (result.ok) {
        bus.emit('sound', { id: 'body_fall', volume: 0.5 });
        bus.emit('law:raise', { reason: 'morgue' });
        bus.emit('campaign:changed', {});
      }
      bus.emit('banner:show', { title: 'The City Morgue', line: result.line });
      return;
    }
    if (stop.id === 'st_ambrose' && state.calendar.phase !== 'night') {
      bus.emit('banner:show', { title: 'Not by daylight', line: 'A hearse at the side gate, with no funeral. Come back after dark.' });
      return;
    }
    state.hearse.at = stop.id;
    this.save();
    if (stop.id === 'home') {
      // Back in the yard, the bay is emptied into the cellar. The leads are Anselm's to put on.
      state.hearse.cargo = false;
      state.hearse.hidden = false;
      delete state.hearse.spot;
      if (state.job?.loaded) bus.emit('job:delivered', {});
      if (state.calendar.phase === 'night') bus.emit('night:ended', {});
      bus.emit('location:travel', { to: 'kovar_house', entry: 'carriage' });
      return;
    }
    state.hearse.spot = { location: this.district, x: stop.position.x, z: stop.position.z, heading: stop.heading };
    const door = ARRIVALS[stop.id];
    if (door) bus.emit('location:travel', { to: door, entry: 'hearse' });
    else bus.emit('hearse:dismount', {});
  }

  /** The body goes aboard, and the job stays open until she's parked. */
  private collectJob(): void {
    const { state, bus } = this;
    if (!state.job) return;
    state.job.loaded = true;
    bus.emit('sound', { id: 'body_fall', volume: 0.5 });
    bus.emit('screen:fade', {});
    bus.emit('banner:show', { title: 'Aboard', line: jobData.jobs[state.job.id]!.loaded ?? '' });
    bus.emit('interactable:removed', { id: STOP_ID });
    this.stops.splice(this.stops.findIndex(({ id }) => id === 'job'), 1);
    this.stop = null;
  }

  private save(): void {
    const { state, hearse } = this;
    state.hearse.charge = hearse.charge;
    if (this.mounted && state.hearse.at === 'street') state.hearse.spot = { location: this.district, x: hearse.x, z: hearse.z, heading: hearse.heading };
  }

  /** Crossing into the next district at the reins: it goes too. */
  carryTo(location: District): void {
    this.save();
    this.state.hearse.at = 'street';
    this.state.hearse.spot = { location, x: 0, z: 0, heading: 0 };
  }

  private drive(dt: number): void {
    const { hearse, input, world } = this;
    const { frame } = input;
    const hidingNow = this.hiding > 0;
    hearse.update(dt, hidingNow ? { throttle: 0, steer: 0, brake: true } : { throttle: frame.moveY, steer: frame.moveX, brake: frame.dodge || frame.block });

    // Walls: a sphere ahead of the nose, along the way it's moving.
    this.bumpCooldown = Math.max(0, this.bumpCooldown - dt);
    const direction = hearse.speed >= 0 ? 1 : -1;
    const dx = Math.sin(hearse.heading) * direction;
    const dz = Math.cos(hearse.heading) * direction;
    const reach = 2.3 + Math.abs(hearse.speed) * dt;
    const hit = world.sphereCast(hearse.x, 1.2, hearse.z, dx, 0, dz, reach, RADIUS);
    if (hit < reach && this.bumpCooldown === 0) {
      if (Math.abs(hearse.speed) > 4) {
        this.bus.emit('sound', { id: 'impact_stone', volume: 0.8 });
        this.bus.emit('combat:impact', { seconds: 0.12 });
      }
      hearse.bump();
      this.bumpCooldown = 0.25;
    }
  }

  /** The trestle: stop for it, or go through it. */
  private roadblock(): void {
    const { barrier, hearse, bus } = this;
    if (!barrier) return;
    const distance = Math.hypot(barrier.at.x - hearse.x, barrier.at.z - hearse.z);
    const { stopDistance } = vehicleData.roadblock;
    const breakSpeed = vehicleData.roadblock.breakSpeed * upgrade(this.state, 'breakFactor');
    if (distance < 3.6) {
      if (Math.abs(hearse.speed) >= breakSpeed) {
        bus.emit('sound', { id: 'impact_stone' });
        bus.emit('combat:impact', { seconds: 0.2 });
        bus.emit('law:raise', { reason: 'ran_roadblock' });
        barrier.mesh.setEnabled(false);
        this.block = null;
        this.chase('You went through the trestle. Every lamp on the Hill saw it.');
      } else {
        hearse.bump();
      }
    }
    if (!this.checked && distance < stopDistance && Math.abs(hearse.speed) < 1.5) {
      bus.emit('interactable:added', { id: CHECK_ID, position: { x: hearse.x, y: 0, z: hearse.z }, prompt: 'Pull up for the constable' });
    } else if (distance >= stopDistance) {
      bus.emit('interactable:removed', { id: CHECK_ID });
    }
  }

  private hideCargo(dt: number): void {
    const { state, bus, hearse, input } = this;
    if (input.frame.hood && hearse.stats.hideSeconds > 0 && state.hearse.cargo && !state.hearse.hidden && this.hiding === 0 && Math.abs(hearse.speed) < 1.5) {
      this.hiding = hearse.stats.hideSeconds;
      bus.emit('sound', { id: 'door_creak', volume: 0.6 });
    }
    if (this.hiding === 0) return;
    this.hiding = Math.max(0, this.hiding - dt);
    bus.emit('work:progress', { share: this.hiding === 0 ? null : 1 - this.hiding / hearse.stats.hideSeconds });
    if (this.hiding === 0) {
      state.hearse.hidden = true;
      bus.emit('banner:show', { title: 'False floor shut', line: 'One coffin in the bay, empty, and nothing under it to see.' });
    }
  }

  private stops_(): void {
    const { hearse, bus } = this;
    const near = this.stops.find(({ position }) => Math.hypot(position.x - hearse.x, position.z - hearse.z) < STOP_RANGE) ?? null;
    const halted = Math.abs(hearse.speed) < 2 && !this.pursuit.active;
    const next = near && halted ? near : null;
    if (next !== this.stop) {
      this.stop = next;
      if (!next) bus.emit('interactable:removed', { id: STOP_ID });
    }
    // The offers ride just ahead of the hearse, so anywhere in range of a stop will do, not one exact spot.
    const ahead = { x: hearse.x + Math.sin(hearse.heading), y: 0, z: hearse.z + Math.cos(hearse.heading) };
    if (next) bus.emit('interactable:added', { id: STOP_ID, position: ahead, prompt: next.prompt, group: GROUP });
    const still = Math.abs(hearse.speed) < 0.6 && !this.pursuit.active;
    if (still) bus.emit('interactable:added', { id: DOWN_ID, position: ahead, prompt: 'Get down', group: GROUP });
    else bus.emit('interactable:removed', { id: DOWN_ID });
    if (!this.arrived && !near) this.arrived = true;
  }

  private chasing(dt: number): void {
    const { pursuit, hearse, horse, bus } = this;
    if (!pursuit.active) return;
    const result = pursuit.update(dt, hearse, this.fogSight * upgrade(this.state, 'sightFactor'));
    horse.root.position.set(pursuit.x, 0, pursuit.z);
    // The model is built facing -z; heading 0 is +z.
    horse.root.rotation.y = pursuit.heading + Math.PI;
    const speed = vehicleData.pursuit.speed;
    const before = Math.floor(this.stride * 2);
    this.stride = (this.stride + strideStep(speed, dt)) % 1;
    if (Math.floor(this.stride * 2) !== before) bus.emit('sound', { id: 'hoof', volume: 0.8, at: { x: pursuit.x, z: pursuit.z } });
    const pose = gait(this.stride, speed);
    horse.legs.forEach((leg, index) => {
      leg.rotation.x = pose.upper[index]!;
    });
    horse.shins?.forEach((shin, index) => {
      if (shin) shin.rotation.x = pose.lower[index]!;
    });
    bus.emit('stealth:awareness', { level: Math.max(pursuit.caught, 0.6) });
    if (result === 'caught') {
      pursuit.stop();
      bus.emit('stealth:awareness', { level: 0 });
      bus.emit('game:over', { reason: 'arrested', detail: 'caught' });
    } else if (result === 'escaped') {
      horse.root.setEnabled(false);
      bus.emit('stealth:awareness', { level: 0 });
      bus.emit('banner:show', { title: 'Lost him', line: 'The fog closes behind you. Nothing but your own wheels.' });
    }
  }

  /** There's no map, so the driver is told where the night's business lies, and which way. */
  private get destination(): string | null {
    if (this.state.job) {
      const pickup = jobData.jobs[this.state.job.id]!.kind === 'pickup';
      if (pickup) return this.state.job.loaded ? 'home' : 'job';
    }
    return this.state.story?.mission === 'sack_em_up' ? 'docks' : null;
  }

  private guide(): string {
    const { hearse, state, stops } = this;
    const { phase } = state.calendar;
    const wanted = this.destination ?? (state.hearse.cargo ? (phase === 'night' ? 'home' : 'college') : phase === 'night' && !state.specimens.length ? 'st_ambrose' : 'home');
    const here = stops.find(({ id }) => id === wanted);
    let target: { x: number; z: number };
    let name: string;
    if (here) {
      target = here.position;
      name = here.name;
    } else {
      // Somewhere else in the city: point at the street that leads there.
      const job = wanted === 'job' && state.job ? jobData.jobs[state.job.id] : undefined;
      const district = (job?.stop?.location as District | undefined) ?? stopDistrict(wanted as 'home');
      const edge = wayTo(this.district, district);
      const stop = ROADS[district].stops.find(({ id }) => id === wanted);
      name = `${stop?.name ?? job?.title ?? 'Home'}, ${edge ? STREETS[this.district]?.[edge.to] ?? '' : ''}`;
      target = edge ? edgePoint(edge) : { x: hearse.x, z: hearse.z };
    }
    const dx = target.x - hearse.x;
    const dz = target.z - hearse.z;
    const turn = angleDelta(hearse.heading, Math.atan2(dx, dz));
    this.bearing = turn;
    const arrow = ARROWS[Math.round((turn + Math.PI) / (Math.PI / 4)) % 8]!;
    return `${name} ${arrow} ${Math.round(Math.hypot(dx, dz) / 5) * 5} m`;
  }

  private place(dt: number): void {
    const { hearse, model, camera, world, bus } = this;
    model.root.position.set(hearse.x, 0, hearse.z);
    model.root.rotation.y = hearse.heading + Math.PI;
    this.spin += (hearse.speed * dt) / 0.5;
    for (const wheel of [model.wheels.rl, model.wheels.rr]) wheel.rotation.x = this.spin;
    const steer = this.input.frame.moveX * 0.32;
    for (const wheel of [model.wheels.fl, model.wheels.fr]) {
      wheel.rotation.x = this.spin * 1.27;
      wheel.rotation.y = steer;
    }

    const follow = hearse.speed < -0.5 ? hearse.heading + Math.PI : hearse.heading;
    this.yaw += angleDelta(this.yaw, follow) * damp(2.8, dt);
    const backX = -Math.sin(this.yaw);
    const backZ = -Math.cos(this.yaw);
    const clear = Math.min(BOOM, world.sphereCast(hearse.x, CAMERA_HEIGHT, hearse.z, backX, 0, backZ, BOOM, 0.3) - 0.3);
    camera.position.set(hearse.x + backX * clear, CAMERA_HEIGHT, hearse.z + backZ * clear);
    camera.rotation.set(0.14, this.yaw, 0);

    bus.emit('player:moved', { position: { x: hearse.x, y: 0, z: hearse.z }, heading: hearse.heading });
    this.fogSight = this.fog(hearse.x);
    const { cargo, hidden } = this.state.hearse;
    bus.emit('hearse:status', { charge: hearse.charge, speed: Math.abs(hearse.speed), cargo, hidden, chased: this.pursuit.active, guide: this.guide(), bearing: this.bearing });
  }

  /** A gasoline engine dies when it likes. */
  private sputter(dt: number): void {
    const { hearse, bus } = this;
    if (hearse.stalled > 0 || Math.abs(hearse.speed) < 3 || this.random() >= hearse.stats.stallPerSecond * dt) return;
    hearse.stalled = hearse.stats.stallSeconds;
    bus.emit('banner:show', { title: 'The engine dies', line: 'It coughs, thinks about it, and catches again.' });
  }

  /** Left standing: drawn once where it is, and nothing moves. */
  private standing(): void {
    if (this.placedParked) return;
    const { hearse, model, solid } = this;
    model.root.position.set(hearse.x, 0, hearse.z);
    model.root.rotation.y = hearse.heading + Math.PI;
    solid.position.set(hearse.x, 1.2, hearse.z);
    solid.rotation.y = hearse.heading;
    solid.computeWorldMatrix(true);
    this.world.setDynamic('street_hearse', trianglesOf(solid));
    this.placedParked = true;
  }

  update(dt: number): void {
    if (!this.mounted) {
      this.standing();
      return;
    }
    this.sputter(dt);
    this.drive(dt);
    this.hideCargo(dt);
    this.roadblock();
    this.stops_();
    this.chasing(dt);
    this.place(dt);
  }

  dispose(): void {
    this.save();
    this.unsubscribe.forEach((off) => off());
    this.unsubscribe = [];
    for (const id of [STOP_ID, CHECK_ID, DOWN_ID, MOUNT_ID]) this.bus.emit('interactable:removed', { id });
    this.world.setDynamic('street_hearse', null);
    this.bus.emit('hearse:status', null);
    this.bus.emit('stealth:awareness', { level: 0 });
    this.bus.emit('work:progress', { share: null });
  }
}
