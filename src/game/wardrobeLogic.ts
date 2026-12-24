import {
  DEFAULT_OUTFIT,
  EXPRESSIONS,
  FABRIC_PATTERNS,
  HAIR_COLORS,
  ITEM_CATALOG_MAP,
  MACARON_COLORS,
  MISSIONS,
  SKIN_TONES,
  WARDROBE_ITEMS,
} from './catalog';
import { isSakuraWearable } from './sakuraWardrobe';
import type {
  ClothingSlot,
  DollOutfit,
  DressUpMission,
  FabricPattern,
  GameProgress,
  SavedPostcard,
  SceneThemeId,
  WardrobeItem,
} from './types';

export const STORAGE_OUTFIT_KEY = 'starlight_dollhouse_outfit_v1';
export const STORAGE_PROGRESS_KEY = 'starlight_dollhouse_progress_v1';
export const STORAGE_SCENE_KEY = 'starlight_dollhouse_scene_v1';

export function createInitialProgress(): GameProgress {
  return {
    starPoints: 20, // Friendly starter gift so kids feel welcomed
    unlockedItemIds: [],
    completedMissionIds: [],
    unlockedStickerIds: [],
    savedPostcards: [],
  };
}

export function isItemUnlocked(item: WardrobeItem, unlockedIds: string[]): boolean {
  if (!item.isHidden) return true;
  return unlockedIds.includes(item.id);
}

export function equipClothingItem(
  outfit: DollOutfit,
  item: WardrobeItem,
  unlockedIds: string[]
): DollOutfit {
  if (!isItemUnlocked(item, unlockedIds)) {
    return outfit;
  }

  const next = { ...outfit };
  switch (item.category) {
    case 'hair':
      next.hair = item.id;
      break;
    case 'headwear':
      next.headwear = item.id;
      if (item.supportsColor) next.headwearColor = item.defaultColor;
      break;
    case 'dress':
      next.dress = item.id;
      if (item.supportsColor) next.dressColor = item.defaultColor;
      break;
    case 'top':
      next.dress = 'dress-none';
      next.top = item.id;
      if (item.supportsColor) next.topColor = item.defaultColor;
      break;
    case 'bottom':
      next.dress = 'dress-none';
      next.bottom = item.id;
      if (item.supportsColor) next.bottomColor = item.defaultColor;
      break;
    case 'shoes':
      next.shoes = item.id;
      if (item.supportsColor) next.shoesColor = item.defaultColor;
      break;
    case 'back':
      next.back = item.id;
      if (item.supportsColor) next.backColor = item.defaultColor;
      break;
    case 'hand':
      next.hand = item.id;
      if (item.supportsColor) next.handColor = item.defaultColor;
      break;
  }
  return next;
}

export function updateSlotColor(
  outfit: DollOutfit,
  slot: ClothingSlot,
  hex: string
): DollOutfit {
  const next = { ...outfit };
  switch (slot) {
    case 'hair':
      next.hairColor = hex;
      break;
    case 'headwear':
      next.headwearColor = hex;
      break;
    case 'dress':
      next.dressColor = hex;
      break;
    case 'top':
      next.topColor = hex;
      break;
    case 'bottom':
      next.bottomColor = hex;
      break;
    case 'shoes':
      next.shoesColor = hex;
      break;
    case 'back':
      next.backColor = hex;
      break;
    case 'hand':
      next.handColor = hex;
      break;
  }
  return next;
}

export function updateSlotPattern(
  outfit: DollOutfit,
  slot: 'dress' | 'top' | 'bottom',
  pattern: FabricPattern
): DollOutfit {
  const next = { ...outfit };
  if (slot === 'dress') next.dressPattern = pattern;
  if (slot === 'top') next.topPattern = pattern;
  if (slot === 'bottom') next.bottomPattern = pattern;
  return next;
}

export interface MissionEvalResult {
  passed: boolean;
  matchedCount: number;
  totalCount: number;
  missingLabels: string[];
  details: { label: string; icon: string; met: boolean }[];
}

export function evaluateMission(
  mission: DressUpMission,
  outfit: DollOutfit,
  scene: SceneThemeId
): MissionEvalResult {
  const details = mission.requirements.map((req) => ({
    label: req.label,
    icon: req.icon,
    met: req.check(outfit, scene, ITEM_CATALOG_MAP),
  }));
  const matchedCount = details.filter((d) => d.met).length;
  const missingLabels = details.filter((d) => !d.met).map((d) => d.label);
  return {
    passed: matchedCount === details.length,
    matchedCount,
    totalCount: details.length,
    missingLabels,
    details,
  };
}

export interface MissionCompletionOutcome {
  progress: GameProgress;
  starsEarned: number;
  newStickerId: string | null;
  firstTimeClear: boolean;
}

export function completeMissionReward(
  progress: GameProgress,
  mission: DressUpMission
): MissionCompletionOutcome {
  const firstTimeClear = !progress.completedMissionIds.includes(mission.id);
  const starsEarned = firstTimeClear ? mission.rewardStars : mission.repeatStars;
  const completedMissionIds = firstTimeClear
    ? [...progress.completedMissionIds, mission.id]
    : progress.completedMissionIds;

  const stickerAlreadyUnlocked = progress.unlockedStickerIds.includes(mission.stickerId);
  const unlockedStickerIds = stickerAlreadyUnlocked
    ? progress.unlockedStickerIds
    : [...progress.unlockedStickerIds, mission.stickerId];

  return {
    progress: {
      ...progress,
      starPoints: progress.starPoints + starsEarned,
      completedMissionIds,
      unlockedStickerIds,
    },
    starsEarned,
    newStickerId: stickerAlreadyUnlocked ? null : mission.stickerId,
    firstTimeClear,
  };
}

export interface UnlockItemOutcome {
  success: boolean;
  reason?: 'already_unlocked' | 'not_hidden' | 'insufficient_stars';
  progress: GameProgress;
  newStickerId: string | null;
}

export function unlockHiddenItem(
  progress: GameProgress,
  item: WardrobeItem
): UnlockItemOutcome {
  if (!item.isHidden || typeof item.unlockCost !== 'number') {
    return { success: false, reason: 'not_hidden', progress, newStickerId: null };
  }
  if (progress.unlockedItemIds.includes(item.id)) {
    return { success: false, reason: 'already_unlocked', progress, newStickerId: null };
  }
  if (progress.starPoints < item.unlockCost) {
    return { success: false, reason: 'insufficient_stars', progress, newStickerId: null };
  }

  const nextUnlocked = [...progress.unlockedItemIds, item.id];
  const gotCollectorSticker = !progress.unlockedStickerIds.includes('stk-collector');
  const nextStickers = gotCollectorSticker
    ? [...progress.unlockedStickerIds, 'stk-collector']
    : progress.unlockedStickerIds;

  return {
    success: true,
    progress: {
      ...progress,
      starPoints: progress.starPoints - item.unlockCost,
      unlockedItemIds: nextUnlocked,
      unlockedStickerIds: nextStickers,
    },
    newStickerId: gotCollectorSticker ? 'stk-collector' : null,
  };
}

export function addSavedPostcard(
  progress: GameProgress,
  postcard: SavedPostcard
): { progress: GameProgress; newStickerId: string | null } {
  const gotPhotoSticker = !progress.unlockedStickerIds.includes('stk-photo');
  const unlockedStickerIds = gotPhotoSticker
    ? [...progress.unlockedStickerIds, 'stk-photo']
    : progress.unlockedStickerIds;
  // Keep latest 12 postcards so localStorage stays lean
  const savedPostcards = [postcard, ...progress.savedPostcards].slice(0, 12);

  return {
    progress: {
      ...progress,
      savedPostcards,
      unlockedStickerIds,
    },
    newStickerId: gotPhotoSticker ? 'stk-photo' : null,
  };
}

export function deleteSavedPostcard(progress: GameProgress, postcardId: string): GameProgress {
  return {
    ...progress,
    savedPostcards: progress.savedPostcards.filter((p) => p.id !== postcardId),
  };
}

export function randomizeOutfit(
  unlockedIds: string[],
  rng: () => number = Math.random,
  mode: 'full' | 'sakura' = 'full'
): DollOutfit {
  const pick = <T,>(arr: T[]): T => arr[Math.floor(rng() * arr.length)];
  const available = (cat: ClothingSlot, allowNone = true) =>
    WARDROBE_ITEMS.filter(
      (i) =>
        i.category === cat &&
        isItemUnlocked(i, unlockedIds) &&
        (allowNone || !i.id.endsWith('-none')) &&
        (mode === 'full' || isSakuraWearable(i.id))
    );

  const useDress = mode === 'sakura' ? rng() > 0.35 : rng() > 0.4;
  if (mode === 'sakura') {
    const dressItem = useDress
      ? pick(available('dress', false))
      : ITEM_CATALOG_MAP['dress-none'];
    return {
      ...DEFAULT_OUTFIT,
      hair: pick(available('hair', false)).id,
      headwear: pick(available('headwear', true)).id,
      dress: dressItem.id,
      top: pick(available('top', false)).id,
      bottom: pick(available('bottom', false)).id,
      shoes: pick(available('shoes', false)).id,
      back: pick(available('back', true)).id,
      hand: pick(available('hand', true)).id,
    };
  }
  const dressItem = useDress
    ? pick(available('dress', false))
    : ITEM_CATALOG_MAP['dress-none'];
  const topItem = pick(available('top', false));
  const bottomItem = pick(available('bottom', false));
  const hairItem = pick(available('hair', false));
  const headwearPool = available('headwear', true);
  const headwearItem = pick(headwearPool);
  const shoesItem = pick(available('shoes', false));
  const backItem = pick(available('back', true));
  const handItem = pick(available('hand', true));

  return {
    hair: hairItem.id,
    hairColor: pick(HAIR_COLORS).hex,
    headwear: headwearItem.id,
    headwearColor: pick(MACARON_COLORS).hex,
    dress: dressItem.id,
    dressColor: pick(MACARON_COLORS).hex,
    dressPattern: pick(FABRIC_PATTERNS).id,
    top: topItem.id,
    topColor: pick(MACARON_COLORS).hex,
    topPattern: pick(FABRIC_PATTERNS).id,
    bottom: bottomItem.id,
    bottomColor: pick(MACARON_COLORS).hex,
    bottomPattern: pick(FABRIC_PATTERNS).id,
    shoes: shoesItem.id,
    shoesColor: pick(MACARON_COLORS).hex,
    back: backItem.id,
    backColor: pick(MACARON_COLORS).hex,
    hand: handItem.id,
    handColor: pick(MACARON_COLORS).hex,
    skinTone: pick(SKIN_TONES).hex,
    expression: pick(EXPRESSIONS).id,
    blush: true,
  };
}

export function loadSavedOutfit(): DollOutfit {
  try {
    const raw = localStorage.getItem(STORAGE_OUTFIT_KEY);
    if (!raw) return DEFAULT_OUTFIT;
    const parsed = JSON.parse(raw) as Partial<DollOutfit>;
    return { ...DEFAULT_OUTFIT, ...parsed };
  } catch {
    return DEFAULT_OUTFIT;
  }
}

export function saveOutfit(outfit: DollOutfit): void {
  try {
    localStorage.setItem(STORAGE_OUTFIT_KEY, JSON.stringify(outfit));
  } catch {
    // Ignore storage quota errors gracefully
  }
}

export function loadSavedProgress(): GameProgress {
  try {
    const raw = localStorage.getItem(STORAGE_PROGRESS_KEY);
    if (!raw) return createInitialProgress();
    const parsed = JSON.parse(raw) as Partial<GameProgress>;
    return {
      ...createInitialProgress(),
      ...parsed,
    };
  } catch {
    return createInitialProgress();
  }
}

export function saveProgress(progress: GameProgress): void {
  try {
    localStorage.setItem(STORAGE_PROGRESS_KEY, JSON.stringify(progress));
  } catch {
    // Ignore storage quota errors gracefully
  }
}

export function loadSavedScene(): SceneThemeId {
  try {
    const raw = localStorage.getItem(STORAGE_SCENE_KEY);
    if (raw === 'bedroom' || raw === 'garden' || raw === 'party' || raw === 'starry') {
      return raw;
    }
    return 'bedroom';
  } catch {
    return 'bedroom';
  }
}

export function saveScene(scene: SceneThemeId): void {
  try {
    localStorage.setItem(STORAGE_SCENE_KEY, scene);
  } catch {
    // Ignore
  }
}

export function getMissionById(id: string): DressUpMission | undefined {
  return MISSIONS.find((m) => m.id === id);
}
