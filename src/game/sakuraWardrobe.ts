import type { DollOutfit, WardrobeCategory } from './types';

export const SAKURA_WEARABLE_IDS = [
  'hair-pigtails',
  'hair-bob',
  'head-sakura',
  'head-none',
  'head-strawhat',
  'dress-sakura',
  'dress-mint',
  'dress-raincoat',
  'dress-none',
  'top-pajama',
  'bot-pajama',
  'shoe-maryjane',
  'shoe-plain',
  'shoe-sneaker',
  'shoe-rainboot',
  'shoe-slipper',
  'back-none',
  'back-jetpack',
  'hand-none',
  'hand-bouquet',
  'hand-wand',
  'hand-plush',
  'hand-lollipop',
] as const;

const wearable = new Set<string>(SAKURA_WEARABLE_IDS);

export const SAKURA_CATEGORIES: WardrobeCategory[] = [
  'hair',
  'headwear',
  'dress',
  'top',
  'bottom',
  'shoes',
  'back',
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

function slotOrDefault(id: string, allowed: readonly string[], fallback: string): string {
  return allowed.includes(id) ? id : fallback;
}

const SAKURA_HAIR = ['hair-pigtails', 'hair-bob'] as const;
const SAKURA_HEADWEAR = ['head-sakura', 'head-none', 'head-strawhat'] as const;
const SAKURA_DRESS = ['dress-sakura', 'dress-mint', 'dress-raincoat', 'dress-none'] as const;
const SAKURA_TOP = ['top-pajama'] as const;
const SAKURA_BOTTOM = ['bot-pajama'] as const;
const SAKURA_SHOES = ['shoe-maryjane', 'shoe-plain', 'shoe-sneaker', 'shoe-rainboot', 'shoe-slipper'] as const;
const SAKURA_BACK = ['back-none', 'back-jetpack'] as const;
const SAKURA_HAND = ['hand-none', 'hand-bouquet', 'hand-wand', 'hand-plush', 'hand-lollipop'] as const;

/** Clothes the child can actually see on the Sakura model. The saved outfit stays unchanged. */
export function resolveSakuraDisplayOutfit(outfit: DollOutfit): DollOutfit {
  const dress = slotOrDefault(outfit.dress, SAKURA_DRESS, 'dress-sakura');
  return {
    ...outfit,
    hair: slotOrDefault(outfit.hair, SAKURA_HAIR, 'hair-pigtails'),
    headwear: slotOrDefault(outfit.headwear, SAKURA_HEADWEAR, 'head-sakura'),
    dress,
    top: slotOrDefault(outfit.top, SAKURA_TOP, 'top-pajama'),
    bottom: slotOrDefault(outfit.bottom, SAKURA_BOTTOM, 'bot-pajama'),
    shoes: slotOrDefault(outfit.shoes, SAKURA_SHOES, 'shoe-maryjane'),
    back: slotOrDefault(outfit.back, SAKURA_BACK, 'back-none'),
    hand: slotOrDefault(outfit.hand, SAKURA_HAND, 'hand-none'),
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
