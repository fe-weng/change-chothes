import test from 'node:test';
import assert from 'node:assert/strict';
import { DEFAULT_OUTFIT, ITEM_CATALOG_MAP, MISSIONS } from './catalog';
import {
  isSakuraWearable,
  resolveProceduralFallbackOutfit,
  resolveSakuraDisplayOutfit,
} from './sakuraWardrobe';
import {
  addSavedPostcard,
  completeMissionReward,
  createInitialProgress,
  equipClothingItem,
  evaluateMission,
  randomizeOutfit,
  unlockHiddenItem,
  updateSlotColor,
  updateSlotPattern,
} from './wardrobeLogic';

test('equipping a top or bottom clears dress so two-piece outfits render cleanly', () => {
  const dressed = { ...DEFAULT_OUTFIT, dress: 'dress-tutu' };
  const afterTop = equipClothingItem(dressed, ITEM_CATALOG_MAP['top-hoodie'], []);
  assert.equal(afterTop.dress, 'dress-none');
  assert.equal(afterTop.top, 'top-hoodie');

  const afterBottom = equipClothingItem(dressed, ITEM_CATALOG_MAP['bot-shorts'], []);
  assert.equal(afterBottom.dress, 'dress-none');
  assert.equal(afterBottom.bottom, 'bot-shorts');
});

test('locked hidden item cannot be equipped before unlocking', () => {
  const crown = ITEM_CATALOG_MAP['head-crown'];
  const attempt = equipClothingItem(DEFAULT_OUTFIT, crown, []);
  assert.equal(attempt.headwear, DEFAULT_OUTFIT.headwear);

  const unlockedAttempt = equipClothingItem(DEFAULT_OUTFIT, crown, ['head-crown']);
  assert.equal(unlockedAttempt.headwear, 'head-crown');
});

test('unlockHiddenItem checks star points, deducts cost, and awards collector sticker', () => {
  const crown = ITEM_CATALOG_MAP['head-crown']; // cost: 30
  const initial = { ...createInitialProgress(), starPoints: 20 };

  const fail = unlockHiddenItem(initial, crown);
  assert.equal(fail.success, false);
  assert.equal(fail.reason, 'insufficient_stars');
  assert.equal(fail.progress.starPoints, 20);

  const rich = { ...initial, starPoints: 45 };
  const ok = unlockHiddenItem(rich, crown);
  assert.equal(ok.success, true);
  assert.equal(ok.progress.starPoints, 15);
  assert.ok(ok.progress.unlockedItemIds.includes('head-crown'));
  assert.equal(ok.newStickerId, 'stk-collector');
});

test('mission evaluation validates outfit + scene requirements accurately', () => {
  const picnic = MISSIONS.find((m) => m.id === 'mission-picnic')!;
  const partialEval = evaluateMission(picnic, DEFAULT_OUTFIT, 'bedroom');
  assert.equal(partialEval.passed, false);
  assert.ok(partialEval.missingLabels.length >= 1);

  const readyOutfit = {
    ...DEFAULT_OUTFIT,
    headwear: 'head-strawhat',
    hand: 'hand-bouquet',
  };
  const passEval = evaluateMission(picnic, readyOutfit, 'garden');
  assert.equal(passEval.passed, true);
  assert.equal(passEval.matchedCount, passEval.totalCount);
});

test('completeMissionReward gives full reward first time and repeat reward afterwards', () => {
  const picnic = MISSIONS.find((m) => m.id === 'mission-picnic')!;
  const p0 = createInitialProgress();
  const first = completeMissionReward(p0, picnic);
  assert.equal(first.firstTimeClear, true);
  assert.equal(first.starsEarned, picnic.rewardStars);
  assert.equal(first.newStickerId, picnic.stickerId);
  assert.equal(first.progress.starPoints, p0.starPoints + picnic.rewardStars);

  const second = completeMissionReward(first.progress, picnic);
  assert.equal(second.firstTimeClear, false);
  assert.equal(second.starsEarned, picnic.repeatStars);
  assert.equal(second.newStickerId, null);
});

test('color, pattern, postcard sticker, and randomization behave deterministically', () => {
  const colored = updateSlotColor(DEFAULT_OUTFIT, 'dress', '#8CE0C5');
  assert.equal(colored.dressColor, '#8CE0C5');

  const patterned = updateSlotPattern(colored, 'dress', 'stars');
  assert.equal(patterned.dressPattern, 'stars');

  const p0 = createInitialProgress();
  const postRes = addSavedPostcard(p0, {
    id: 'pc-1',
    dataUrl: 'data:image/png;base64,test',
    createdAt: 1000,
    scene: 'bedroom',
    title: '测试造型',
  });
  assert.equal(postRes.newStickerId, 'stk-photo');
  assert.equal(postRes.progress.savedPostcards.length, 1);

  let seed = 0.25;
  const rng = () => {
    seed = (seed + 0.37) % 1;
    return seed;
  };
  const rand = randomizeOutfit([], rng);
  assert.equal(ITEM_CATALOG_MAP[rand.hair]?.isHidden ?? false, false);
  assert.equal(ITEM_CATALOG_MAP[rand.headwear]?.isHidden ?? false, false);
  assert.equal(ITEM_CATALOG_MAP[rand.shoes]?.isHidden ?? false, false);

  const sakuraRand = randomizeOutfit([], rng, 'sakura');
  for (const id of [
    sakuraRand.hair,
    sakuraRand.headwear,
    sakuraRand.dress,
    sakuraRand.top,
    sakuraRand.bottom,
    sakuraRand.shoes,
    sakuraRand.back,
    sakuraRand.hand,
  ]) {
    assert.equal(isSakuraWearable(id), true);
  }
});

test('sakura display keeps saved ids and only substitutes clothes the model can wear', () => {
  const saved = {
    ...DEFAULT_OUTFIT,
    hair: 'hair-princess',
    headwear: 'head-strawhat',
    dress: 'dress-raincoat',
    shoes: 'shoe-rainboot',
    back: 'back-jetpack',
    hand: 'hand-wand',
  };
  const shown = resolveSakuraDisplayOutfit(saved);
  assert.equal(shown.hair, 'hair-pigtails');
  assert.equal(shown.headwear, 'head-strawhat');
  assert.equal(shown.dress, 'dress-raincoat');
  assert.equal(shown.shoes, 'shoe-rainboot');
  assert.equal(shown.back, 'back-jetpack');
  assert.equal(shown.hand, 'hand-wand');
  assert.equal(saved.dress, 'dress-raincoat');

  const worn = resolveSakuraDisplayOutfit({
    ...saved,
    hair: 'hair-bob',
    headwear: 'head-none',
    dress: 'dress-mint',
    shoes: 'shoe-plain',
    hand: 'hand-bouquet',
  });
  assert.equal(worn.hair, 'hair-bob');
  assert.equal(worn.headwear, 'head-none');
  assert.equal(worn.dress, 'dress-mint');
  assert.equal(worn.shoes, 'shoe-plain');
  assert.equal(worn.hand, 'hand-bouquet');

  const pajamas = resolveSakuraDisplayOutfit({
    ...DEFAULT_OUTFIT,
    dress: 'dress-none',
    top: 'top-tee',
    bottom: 'bot-pleated',
    shoes: 'shoe-slipper',
    hand: 'hand-plush',
  });
  assert.equal(pajamas.dress, 'dress-none');
  assert.equal(pajamas.top, 'top-pajama');
  assert.equal(pajamas.bottom, 'bot-pajama');
  assert.equal(pajamas.shoes, 'shoe-slipper');
  assert.equal(pajamas.hand, 'hand-plush');
});

test('sakura batch-2 mission clothes can satisfy every wish except party pattern', () => {
  const picnic = MISSIONS.find((m) => m.id === 'mission-picnic')!;
  const princess = MISSIONS.find((m) => m.id === 'mission-princess')!;
  const rainy = MISSIONS.find((m) => m.id === 'mission-rainy')!;
  const space = MISSIONS.find((m) => m.id === 'mission-space')!;
  const sleepy = MISSIONS.find((m) => m.id === 'mission-sleepy')!;
  const party = MISSIONS.find((m) => m.id === 'mission-party')!;

  assert.equal(evaluateMission(picnic, resolveSakuraDisplayOutfit({
    ...DEFAULT_OUTFIT,
    headwear: 'head-strawhat',
    hand: 'hand-bouquet',
  }), 'garden').passed, true);

  assert.equal(evaluateMission(princess, resolveSakuraDisplayOutfit({
    ...DEFAULT_OUTFIT,
    dress: 'dress-sakura',
    hand: 'hand-wand',
  }), 'party').passed, true);

  assert.equal(evaluateMission(rainy, resolveSakuraDisplayOutfit({
    ...DEFAULT_OUTFIT,
    dress: 'dress-raincoat',
    shoes: 'shoe-rainboot',
  }), 'garden').passed, true);

  assert.equal(evaluateMission(space, resolveSakuraDisplayOutfit({
    ...DEFAULT_OUTFIT,
    back: 'back-jetpack',
    shoes: 'shoe-sneaker',
  }), 'starry').passed, true);

  assert.equal(evaluateMission(sleepy, resolveSakuraDisplayOutfit({
    ...DEFAULT_OUTFIT,
    dress: 'dress-none',
    top: 'top-pajama',
    bottom: 'bot-pajama',
    shoes: 'shoe-slipper',
    hand: 'hand-plush',
  }), 'bedroom').passed, true);

  const partyShown = resolveSakuraDisplayOutfit({
    ...DEFAULT_OUTFIT,
    hand: 'hand-lollipop',
    dressPattern: 'solid',
  });
  const partyEval = evaluateMission(party, partyShown, 'party');
  assert.equal(partyShown.hand, 'hand-lollipop');
  assert.equal(partyEval.passed, false);
  assert.equal(partyEval.details[0]?.met, true);
  assert.equal(partyEval.details[1]?.met, false);
});

test('procedural fallback maps sakura-only ids without rewriting the save', () => {
  const saved = {
    ...DEFAULT_OUTFIT,
    dress: 'dress-mint',
    headwear: 'head-sakura',
    shoes: 'shoe-plain',
  };
  const shown = resolveProceduralFallbackOutfit(saved);
  assert.equal(shown.dress, 'dress-pinafore');
  assert.equal(shown.headwear, 'head-bow');
  assert.equal(shown.shoes, 'shoe-sandal');
  assert.equal(saved.dress, 'dress-mint');
});
