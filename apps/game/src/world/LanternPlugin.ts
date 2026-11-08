import { MaterialDefines } from '@babylonjs/core/Materials/materialDefines';
import { MaterialPluginBase } from '@babylonjs/core/Materials/materialPluginBase';
import type { UniformBuffer } from '@babylonjs/core/Materials/uniformBuffer';
import type { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';

class LanternDefines extends MaterialDefines {
  LANTERN = false;
}

/** The lantern's state, shared by every baked material in a location. */
export interface LanternLight {
  x: number;
  y: number;
  z: number;
  intensity: number;
  range: number;
}

/**
 * Baked sets ignore scene lights, so this adds the one moving light they must show: Anselm's lantern.
 * It lights the texture itself, which is why it reads in the dark where the lightmap would dim it.
 */
export class LanternPlugin extends MaterialPluginBase {
  constructor(material: StandardMaterial, private readonly light: LanternLight) {
    super(material, 'Lantern', 200, new LanternDefines());
    this._enable(true);
  }

  override prepareDefines(defines: LanternDefines): void {
    defines.LANTERN = this.light.intensity >= 0;
  }

  override getClassName(): string {
    return 'LanternPlugin';
  }

  override getUniforms() {
    return {
      ubo: [
        { name: 'lanternPosition', size: 3, type: 'vec3' },
        { name: 'lanternPower', size: 2, type: 'vec2' },
      ],
      fragment: 'uniform vec3 lanternPosition;\nuniform vec2 lanternPower;\n',
    };
  }

  override bindForSubMesh(buffer: UniformBuffer): void {
    const { x, y, z, intensity, range } = this.light;
    buffer.updateFloat3('lanternPosition', x, y, z);
    buffer.updateFloat2('lanternPower', intensity, range);
  }

  override getCustomCode(shaderType: string) {
    if (shaderType !== 'fragment') return null;
    return {
      CUSTOM_FRAGMENT_BEFORE_FOG: `
        #ifdef LANTERN
          float lanternFade = clamp(1.0 - distance(vPositionW, lanternPosition) / lanternPower.y, 0.0, 1.0);
          color.rgb += baseColor.rgb * vec3(0.85, 0.58, 0.26) * lanternPower.x * lanternFade * lanternFade;
        #endif
      `,
    };
  }
}
