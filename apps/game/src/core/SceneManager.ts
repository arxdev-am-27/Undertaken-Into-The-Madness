import { buildBlackwaterHill } from '../world/Locations/BlackwaterHill';
import { buildAshworthGrounds } from '../world/Locations/AshworthGrounds';
import type { Engine } from '@babylonjs/core/Engines/engine';
import type { GameState } from '@undertaken/shared';
import { Scene } from '@babylonjs/core/scene';
import type { InputManager } from '../input/InputManager';
import type { LocationManifest } from '../world/LocationManifest';
import type { LocationContent } from '../world/Locations/Location';
import { buildAshcombe } from '../world/Locations/Ashcombe';
import { buildAshcombeMansion } from '../world/Locations/AshcombeMansion';
import { buildCollegeHill } from '../world/Locations/CollegeHill';
import { buildDocks } from '../world/Locations/Docks';
import { buildMerchantsRow } from '../world/Locations/MerchantsRow';
import { buildMollWarehouse } from '../world/Locations/MollWarehouse';
import { buildKovarHouse } from '../world/Locations/KovarHouse';
import { buildKovarParlor } from '../world/Locations/KovarParlor';
import { buildOldQuarter } from '../world/Locations/OldQuarter';
import { buildStAmbrose } from '../world/Locations/StAmbrose';
import { buildTestStreet } from '../world/Locations/TestStreet';
import { AssetManager } from './AssetManager';
import { enablePhysics } from './Physics';

type LocationBuilder = (scene: Scene, assets: AssetManager, manifest: LocationManifest, arrivingFrom: string | null, input: InputManager, state: GameState) => LocationContent | Promise<LocationContent>;

const builders: Record<string, LocationBuilder> = {
  test_street: buildTestStreet,
  old_quarter: buildOldQuarter,
  kovar_parlor: buildKovarParlor,
  kovar_house: buildKovarHouse,
  ashcombe: buildAshcombe,
  college_hill: buildCollegeHill,
  ashcombe_mansion: buildAshcombeMansion,
  merchants_row: buildMerchantsRow,
  blackwater_hill: buildBlackwaterHill,
  ashworth_grounds: buildAshworthGrounds,
  docks: buildDocks,
  moll_warehouse: buildMollWarehouse,
  st_ambrose: buildStAmbrose,
};

export interface LoadedLocation {
  scene: Scene;
  manifest: LocationManifest;
  content: LocationContent;
}

/** Holds one location at a time. There is never a continuous world. */
export class SceneManager {
  readonly assets = new AssetManager();
  private scene: Scene | null = null;

  constructor(private readonly engine: Engine, private readonly input: InputManager, private readonly state: GameState) {}

  async load(locationId: string, arrivingFrom: string | null = null): Promise<LoadedLocation> {
    const build = builders[locationId];
    if (!build) throw new Error(`Unknown location "${locationId}"`);

    const manifest = await this.assets.loadManifest(locationId);
    this.unload();

    const scene = new Scene(this.engine);
    this.scene = scene;
    scene.skipPointerMovePicking = true;
    await enablePhysics(scene);
    const content = await build(scene, this.assets, manifest, arrivingFrom, this.input, this.state);
    await scene.whenReadyAsync();
    return { scene, manifest, content };
  }

  unload(): void {
    this.scene?.dispose();
    this.scene = null;
  }
}
