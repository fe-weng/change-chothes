import type { DollOutfit, WardrobeCategory } from './types';

export const SAKURA_WEARABLE_IDS = [
  'hair-pigtails',
  'hair-bob',
  'head-sakura',
  'head-none',
  'dress-sakura',
  'dress-mint',
  'shoe-maryjane',
  'shoe-plain',
  'hand-none',
  'hand-bouquet',
] as const;

const wearable = new Set<string>(SAKURA_WEARABLE_IDS);

export const SAKURA_CATEGORIES: WardrobeCategory[] = [
  'hair',
  'headwear',
  'dress',
  'shoes',
  'hand',
];

const PROCEDURAL_STAND_INS: Record<string, string> = {
  'dress-sakura': 'dress-tutu',
  'dress-mint': 'dress-pinafore',
  'head-sakura': 'head-bow',
  'shoe-plain': 'shoe-sandal',
};

export function isSakuraWearable(id: string): boolean {
  return wearable.has(id);
}

function slotOrDefault(id: string, allowed: string[], fallback: string): string {
  return allowed.includes(id) ? id : fallback;
}

/** Clothes the child can actually see on the Sakura model. The saved outfit stays unchanged. */
export function resolveSakuraDisplayOutfit(outfit: DollOutfit): DollOutfit {
  return {
    ...outfit,
    hair: slotOrDefault(outfit.hair, ['hair-pigtails', 'hair-bob'], 'hair-pigtails'),
    headwear: slotOrDefault(outfit.headwear, ['head-sakura', 'head-none'], 'head-sakura'),
    dress: slotOrDefault(outfit.dress, ['dress-sakura', 'dress-mint'], 'dress-sakura'),
    shoes: slotOrDefault(outfit.shoes, ['shoe-maryjane', 'shoe-plain'], 'shoe-maryjane'),
    back: 'back-none',
    hand: slotOrDefault(outfit.hand, ['hand-none', 'hand-bouquet'], 'hand-none'),
  };
}

/** Procedural meshes used only when the Sakura model fails to load. */
export function resolveProceduralFallbackOutfit(outfit: DollOutfit): DollOutfit {
  return {
    ...outfit,
    dress: PROCEDURAL_STAND_INS[outfit.dress] ?? outfit.dress,
    headwear: PROCEDURAL_STAND_INS[outfit.headwear] ?? outfit.headwear,
    shoes: PROCEDURAL_STAND_INS[outfit.shoes] ?? outfit.shoes,
  };
}

