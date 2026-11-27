/** What a fallen man has on him, and whose bodies the law cares about most. Pure, so it can be tested. */

export interface Loot {
  money: number;
  shots: number;
  line: string;
}

/** Men of the watch and the police: leave one in the open and Hale comes for Anselm by morning. */
export const GUARDS = new Set(['watchman', 'constable']);

export function lootFor(kind: string, random: () => number): Loot {
  const between = (low: number, high: number) => low + Math.floor(random() * (high - low + 1));
  switch (kind) {
    case 'watchman': {
      const money = between(1, 2);
      return { money, shots: 0, line: `A ring of gate keys, a twist of tobacco, and $${money} in coppers and a silver half.` };
    }
    case 'constable': {
      const money = between(2, 3);
      return { money, shots: 0, line: `His whistle, his notebook with your description half written, and $${money}.` };
    }
    case 'rival': {
      const money = between(4, 8);
      const shots = random() < 0.4 ? 2 : 0;
      return { money, shots, line: shots ? `$${money} from a night's work that wasn't his, and two loads for a pepperbox.` : `$${money}, folded small, from a night's work that wasn't his.` };
    }
    case 'bruiser': {
      const money = between(2, 5);
      return { money, shots: 0, line: `Brass knuckles he never got to use, and $${money}.` };
    }
    default:
      return { money: 0, shots: 0, line: 'Nothing worth the taking.' };
  }
}
