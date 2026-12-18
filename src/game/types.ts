export type WardrobeCategory =
  | 'hair'
  | 'headwear'
  | 'dress'
  | 'top'
  | 'bottom'
  | 'shoes'
  | 'back'
  | 'hand'
  | 'face';

export type ClothingSlot = Exclude<WardrobeCategory, 'face'>;

export type FabricPattern = 'solid' | 'polka' | 'stripes' | 'stars' | 'gingham';

export type DollExpression = 'smile' | 'wink' | 'starry' | 'giggle' | 'shy' | 'sleepy';

export type SceneThemeId = 'bedroom' | 'garden' | 'party' | 'starry';

export type DollPoseId = 'idle' | 'wave' | 'twirl' | 'jump' | 'dance';

export type StyleTag =
  | 'sweet'
  | 'princess'
  | 'casual'
  | 'picnic'
  | 'rainy'
  | 'space'
  | 'sleepy'
  | 'party'
  | 'magic'
  | 'cute';

export interface WardrobeItem {
  id: string;
  category: ClothingSlot;
  name: string;
  icon: string;
  defaultColor: string;
  supportsColor: boolean;
  supportsPattern: boolean;
  isHidden?: boolean;
  unlockCost?: number;
  tags: StyleTag[];
  /** Visual accent color for card preview */
  accentColor: string;
  /** Short badge hint shown inside unlock modal */
  description: string;
}

export interface DollOutfit {
  hair: string;
  hairColor: string;
  headwear: string;
  headwearColor: string;
  dress: string;
  dressColor: string;
  dressPattern: FabricPattern;
  top: string;
  topColor: string;
  topPattern: FabricPattern;
  bottom: string;
  bottomColor: string;
  bottomPattern: FabricPattern;
  shoes: string;
  shoesColor: string;
  back: string;
  backColor: string;
  hand: string;
  handColor: string;
  skinTone: string;
  expression: DollExpression;
  blush: boolean;
}

export interface MissionRequirement {
  label: string;
  icon: string;
  check: (outfit: DollOutfit, scene: SceneThemeId, catalogMap: Record<string, WardrobeItem>) => boolean;
}

export interface DressUpMission {
  id: string;
  title: string;
  speechText: string;
  icon: string;
  rewardStars: number;
  repeatStars: number;
  stickerId: string;
  recommendedScene?: SceneThemeId;
  requirements: MissionRequirement[];
}

export interface StickerItem {
  id: string;
  name: string;
  icon: string;
  color: string;
  description: string;
}

export interface SavedPostcard {
  id: string;
  dataUrl: string;
  createdAt: number;
  scene: SceneThemeId;
  title: string;
}

export interface GameProgress {
  starPoints: number;
  unlockedItemIds: string[];
  completedMissionIds: string[];
  unlockedStickerIds: string[];
  savedPostcards: SavedPostcard[];
}
