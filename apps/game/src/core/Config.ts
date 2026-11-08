/** Engine-side tuning. Game content (weapons, specimens, buyers) lives in packages/shared/data. */
export const Config = {
  startLocation: 'old_quarter',
  /** The site's version file, once the site has a home. Empty means no update prompt. */
  updateUrl: '',
  /** Longest simulation step. A slower frame runs the game slower rather than tunnelling. */
  maxDt: 1 / 15,

  player: {
    walkSpeed: 3.0,
    sprintSpeed: 5.6,
    acceleration: 26,
    deceleration: 34,
    turnRate: 12,
    dodge: {
      bufferSeconds: 0.15,
      forward: { duration: 0.85, distance: 3, iFrames: [0.06, 0.52] },
      back: { duration: 0.62, distance: 2.7, iFrames: [0.04, 0.42] },
    },
    /** Metres per footstep. */
    stride: { walk: 1.5, run: 2.1 },
    health: 100,
    poise: 70,
    /** Share of normal speed while holding a guard. */
    guardSpeed: 0.45,
  },

  motor: {
    radius: 0.35,
    height: 1.8,
    stepHeight: 0.35,
    maxSlopeDegrees: 48,
    gravity: 20,
    maxFallSpeed: 30,
    snapDown: 0.4,
  },

  camera: {
    pivotHeight: 1.55,
    shoulderOffset: 0.42,
    distance: 3.0,
    /** Keeps the near plane clear of geometry at aspect ratios up to about 21:9. */
    collisionRadius: 0.25,
    /** The player fades between these camera distances so the view stays clear. */
    fadeStart: 1.0,
    fadeEnd: 0.35,
    pitchUp: -0.6,
    pitchDown: 1.0,
    defaultPitch: 0.2,
    pivotRiseRate: 14,
    easeOutRate: 5,
    fovRadians: 1.15,
    nearPlane: 0.1,
    /** How fast the camera swings to follow sideways movement when not steered by hand. */
    autoFollowRate: 1.5,
    autoFollowDelay: 0.6,
    /** How fast the camera swings onto a locked target. */
    lockRate: 7,
  },

  input: {
    mouseSensitivity: 0.0024,
    touchSensitivity: 0.0052,
    /** Radians a frame at full stick. */
    padLookSpeed: 0.05,
  },

  touch: {
    stickRadius: 62,
    deadZone: 0.14,
    /** Pushing the stick to its rim sprints, so movement needs only one thumb. */
    sprintThreshold: 0.92,
  },

  clock: {
    /** Real seconds for the hands to cross one phase of the day. Only an action ends the phase. */
    secondsPerPhase: 420,
  },

  interaction: {
    range: 2.1,
    /** Half-angle of the cone in front of the player, in radians. */
    facingCone: 1.75,
  },
} as const;
