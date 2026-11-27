/** Serializable game state. This is the only thing that gets saved. */
export interface Specimen {
  /** The obituary this came from. */
  id: string;
  name: string;
  type: string;
  freshness: number;
  condition: number;
  age: number;
  cause: string;
  traits: string[];
  /** Embalmed at the parlor, so it stops spoiling. */
  preserved?: boolean;
}

export type Phase = 'morning' | 'afternoon' | 'evening' | 'night';

export interface Calendar {
  day: number;
  phase: Phase;
  term: number;
}

export type SkillTrack = 'body' | 'steel' | 'mind';

export type District = 'old_quarter' | 'st_ambrose' | 'college_hill' | 'docks';

/** What Hale could prove. Only destroying or recovering it makes it go away. */
export interface EvidenceItem {
  id: string;
  type: string;
  district: District;
  discovered: boolean;
  /** Left while the hood was on, so a description points at a hooded figure. */
  hooded: boolean;
  /** For a body: whose. A watchman's or constable's left in the open brings the police to Kovar & Sons. */
  kind?: string;
  /** For a body: dragged out of sight. Found later, it's a mystery, not a charge. */
  concealed?: boolean;
}

export type MissionStatus = 'locked' | 'active' | 'done';

export interface GameState {
  contentVersion: string;
  location: string;
  calendar: Calendar;
  money: number;
  grades: number;
  standing: number;
  insight: number;
  /** Experience in what Anselm does with his hands, gained by doing it (`systems/Practice.ts`). */
  practice?: { melee: number; digging: number; carrying: number; agility: number };
  skills: Record<SkillTrack, number>;
  /** The current term's bill is settled. */
  tuitionPaid: boolean;
  /** Attended a lecture today. */
  attended: boolean;
  /** Out all night and hasn't slept since. */
  tired: boolean;
  madness: { value: number; floor: number };
  /** Bought goods, by id. Repeats mean more than one. */
  inventory: string[];
  /** Loaded and spare rounds for the pepperbox. */
  shots: number;
  /** Every night comes from this, so reloading a save doesn't reroll the night. */
  nightSeed: number;
  /** Notices already robbed, so the same grave isn't offered twice. */
  robbed: string[];
  /** The obituary chosen as tonight's job, by id. */
  target: string | null;
  /** The body in the sack, if any. */
  carrying: Specimen | null;
  /** Bodies brought out and waiting for a buyer. */
  specimens: Specimen[];
  /** The hooded cloak is on. */
  hooded: boolean;
  /** The job Anselm has taken on. `loaded`: a pickup is aboard the hearse. */
  job?: { id: string; loaded: boolean } | null;
  /** When each job was last done, by day. */
  jobsDone?: Record<string, number>;
  /** Studied since the last paper. */
  studied?: boolean;
  /** The hour on the clock face. It moves the sky, never the calendar. */
  hour?: number;
  /** Graves left open tonight. Each becomes Evidence when the night ends. */
  openGraves: number[];
  suspicion: Record<District, number>;
  /** Share of each district's Suspicion that describes a hooded figure. */
  hoodedSuspicion: Record<District, number>;
  evidence: EvidenceItem[];
  missions: Record<string, MissionStatus>;
  /** The mission under way, and how far into it. Null once the story so far is finished. */
  story: { mission: string; step: number } | null;
  /** Story flags: choices made, scenes seen. */
  flags: string[];
  hearse: {
    charge: number;
    /** The false floor is shut over the cargo. */
    hidden: boolean;
    /** A body is aboard. */
    cargo: boolean;
    /** Where it stands: `home`, `st_ambrose`, `college`, `docks`, or `street` (anywhere else it was left; see `spot`). */
    at: string;
    /** On the dynamo's leads in the garage: only then does it charge. */
    plugged?: boolean;
    /** Where it was left, when it's out: a district's street and the spot on it. */
    spot?: { location: string; x: number; z: number; heading: number };
  };
  /** Which vehicle goes out of the yard. */
  vehicle: 'hearse' | 'runabout';
  /** Garage upgrades fitted, by id. */
  garage: string[];
  /** What's on his clothes: 0 clean, 1 grave dirt, 2 blood. */
  soiled: number;
  /** The last day his clothes caused talk, so one suit is one scandal. */
  scandalDay: number;
  /** How a person or faction stands toward him. */
  relations: { clara: number; moll: number; masque: number };
  /** Terms whose exam has been sat. */
  examsSat: number[];
}
