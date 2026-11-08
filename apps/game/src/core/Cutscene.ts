import { z } from 'zod';

const vec3 = z.tuple([z.number(), z.number(), z.number()]);
const point = z.tuple([z.number(), z.number()]);

const actorSchema = z.object({
  from: vec3,
  to: vec3.optional(),
  clip: z.string(),
  loop: z.boolean().default(true),
  then: z.string().optional(),
  thenLoop: z.boolean().default(true),
  moveStart: z.number().default(0),
  moveEnd: z.number().optional(),
  /** Where the actor looks once it isn't walking, as [x, z]. */
  faces: point.optional(),
  valise: z.boolean().default(false),
});

const shotSchema = z.object({
  location: z.string(),
  duration: z.number().positive(),
  fadeIn: z.number().default(0),
  fadeOut: z.number().default(0),
  card: z.object({ title: z.string(), subtitle: z.string().optional(), style: z.string().optional() }).optional(),
  camera: z.object({ from: vec3, to: vec3, lookFrom: vec3, lookTo: vec3 }),
  actors: z.record(z.string(), actorSchema).default({}),
  lines: z.array(z.object({ at: z.number(), until: z.number(), speaker: z.string().optional(), text: z.string() })).default([]),
  /** Opening credits, shown over the shot. */
  credits: z.array(z.object({ at: z.number(), until: z.number(), role: z.string().optional(), name: z.string() })).default([]),
  /** Must be listed in time order. */
  sounds: z.array(z.object({ at: z.number(), id: z.string(), volume: z.number().default(1) })).default([]),
});

/** `crowd` names background people to fill the location with, from `world/crowds.ts`. */
const cutsceneSchema = z.object({ id: z.string(), title: z.string(), crowd: z.string().optional(), shots: z.array(shotSchema).min(1) });

export type Cutscene = z.infer<typeof cutsceneSchema>;
export type Shot = z.infer<typeof shotSchema>;
export type Line = Shot['lines'][number];

export function parseCutscene(data: unknown): Cutscene {
  return cutsceneSchema.parse(data);
}

type Vec = [number, number, number];

const ease = (t: number) => t * t * (3 - 2 * t);
const lerp = (a: Vec, b: Vec, t: number): Vec => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];

export interface ActorState {
  position: Vec;
  heading: number;
  clip: string;
  loop: boolean;
}

export interface ShotState {
  position: Vec;
  target: Vec;
  actors: Record<string, ActorState>;
  line: Line | null;
  /** 1 is fully black. */
  fade: number;
}

/** Where everything is `time` seconds into a shot. Pure, so timing can be tested without the engine. */
export function evaluateShot(shot: Shot, time: number): ShotState {
  const t = Math.min(Math.max(time / shot.duration, 0), 1);
  const move = ease(t);
  const actors: Record<string, ActorState> = {};

  for (const [id, actor] of Object.entries(shot.actors)) {
    const to = actor.to ?? actor.from;
    const start = actor.moveStart;
    const end = actor.moveEnd ?? shot.duration;
    const progress = Math.min(Math.max((time - start) / (end - start), 0), 1);
    const moving = actor.to !== undefined && progress > 0 && progress < 1;
    const position = lerp(actor.from, to, progress);

    let heading = 0;
    if (moving || (actor.to && progress === 0 && !actor.faces)) heading = Math.atan2(to[0] - actor.from[0], to[2] - actor.from[2]);
    else if (actor.faces) heading = Math.atan2(actor.faces[0] - position[0], actor.faces[1] - position[2]);
    else if (actor.to) heading = Math.atan2(to[0] - actor.from[0], to[2] - actor.from[2]);

    const arrived = actor.to !== undefined && progress >= 1 && actor.then !== undefined;
    actors[id] = { position, heading, clip: arrived ? actor.then! : actor.clip, loop: arrived ? actor.thenLoop : actor.loop };
  }

  let fade = 0;
  if (shot.fadeIn > 0 && time < shot.fadeIn) fade = 1 - time / shot.fadeIn;
  if (shot.fadeOut > 0 && time > shot.duration - shot.fadeOut) fade = Math.max(fade, 1 - (shot.duration - time) / shot.fadeOut);

  return {
    position: lerp(shot.camera.from, shot.camera.to, move),
    target: lerp(shot.camera.lookFrom, shot.camera.lookTo, move),
    actors,
    line: shot.lines.find((line) => time >= line.at && time < line.until) ?? null,
    fade,
  };
}
