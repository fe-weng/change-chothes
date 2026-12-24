import React from 'react';
import { Lock, Sparkles } from 'lucide-react';
import {
  EXPRESSIONS,
  FABRIC_PATTERNS,
  HAIR_COLORS,
  MACARON_COLORS,
  SKIN_TONES,
  WARDROBE_CATEGORIES,
  WARDROBE_ITEMS,
} from '../game/catalog';
import type {
  ClothingSlot,
  DollExpression,
  DollOutfit,
  FabricPattern,
  WardrobeCategory,
  WardrobeItem,
} from '../game/types';
import { isItemUnlocked } from '../game/wardrobeLogic';

interface WardrobePanelProps {
  activeCategory: WardrobeCategory;
  onSelectCategory: (cat: WardrobeCategory) => void;
  outfit: DollOutfit;
  unlockedItemIds: string[];
  starPoints: number;
  onEquipItem: (item: WardrobeItem) => void;
  onRequestUnlock: (item: WardrobeItem) => void;
  onChangeColor: (slot: ClothingSlot, hex: string) => void;
  onChangePattern: (slot: 'dress' | 'top' | 'bottom', pattern: FabricPattern) => void;
  onChangeSkinTone: (hex: string) => void;
  onChangeExpression: (exp: DollExpression) => void;
  onToggleBlush: () => void;
  categories?: typeof WARDROBE_CATEGORIES;
  itemIds?: readonly string[];
  showCustomization?: boolean;
}

export const WardrobePanel: React.FC<WardrobePanelProps> = ({
  activeCategory,
  onSelectCategory,
  outfit,
  unlockedItemIds,
  starPoints,
  onEquipItem,
  onRequestUnlock,
  onChangeColor,
  onChangePattern,
  onChangeSkinTone,
  onChangeExpression,
  onToggleBlush,
  categories = WARDROBE_CATEGORIES,
  itemIds,
  showCustomization = true,
}) => {
  const categoryItems =
    activeCategory === 'face'
      ? []
      : WARDROBE_ITEMS.filter((item) =>
        item.category === activeCategory && (itemIds === undefined || itemIds.includes(item.id))
      );

  const getActiveItemId = (cat: ClothingSlot): string => {
    switch (cat) {
      case 'hair':
        return outfit.hair;
      case 'headwear':
        return outfit.headwear;
      case 'dress':
        return outfit.dress;
      case 'top':
        return outfit.top;
      case 'bottom':
        return outfit.bottom;
      case 'shoes':
        return outfit.shoes;
      case 'back':
        return outfit.back;
      case 'hand':
        return outfit.hand;
    }
  };

  const getActiveColor = (cat: ClothingSlot): string => {
    switch (cat) {
      case 'hair':
        return outfit.hairColor;
      case 'headwear':
        return outfit.headwearColor;
      case 'dress':
        return outfit.dressColor;
      case 'top':
        return outfit.topColor;
      case 'bottom':
        return outfit.bottomColor;
      case 'shoes':
        return outfit.shoesColor;
      case 'back':
        return outfit.backColor;
      case 'hand':
        return outfit.handColor;
    }
  };

  const activeSlotItemId =
    activeCategory !== 'face' ? getActiveItemId(activeCategory) : '';
  const activeItemObj = categoryItems.find((i) => i.id === activeSlotItemId);
  const showColorPicker =
    showCustomization &&
    activeCategory !== 'face' &&
    activeItemObj &&
    activeItemObj.supportsColor;
  const showPatternPicker =
    showCustomization &&
    (activeCategory === 'dress' || activeCategory === 'top' || activeCategory === 'bottom') &&
    activeItemObj &&
    activeItemObj.supportsPattern;

  const currentPattern: FabricPattern =
    activeCategory === 'dress'
      ? outfit.dressPattern
      : activeCategory === 'top'
      ? outfit.topPattern
      : outfit.bottomPattern;

  const colorList = activeCategory === 'hair' ? HAIR_COLORS : MACARON_COLORS;

  return (
    <aside
      aria-label="娃娃屋衣橱"
      className="flex flex-col h-full bg-[#FFFDF9]/96 border-t-2 md:border-t-0 md:border-l-2 border-[#FFD6E0] shadow-xl overflow-hidden"
    >
      {/* Category Tabs - Horizontal scrollable strip on portrait, clean 2-row/scroll strip on iPad */}
      <div
        role="tablist"
        aria-label="换装分类"
        className="flex items-center gap-1.5 px-3 py-2.5 overflow-x-auto dollhouse-scroll bg-[#FFF4F7] border-b border-[#FFE0E9] shrink-0"
      >
        {categories.map((cat) => {
          const isActive = activeCategory === cat.id;
          return (
            <button
              key={cat.id}
              type="button"
              role="tab"
              aria-selected={isActive}
              aria-label={cat.label}
              onClick={() => onSelectCategory(cat.id)}
              className={`min-h-[46px] min-w-[64px] px-2.5 py-1.5 rounded-2xl flex flex-col items-center justify-center gap-0.5 transition-transform active:scale-95 shrink-0 cursor-pointer ${
                isActive
                  ? 'bg-[#FF7597] text-white shadow-sm'
                  : 'bg-[#FFFFFF] text-[#6B4B59] border border-[#FFE0E9] hover:bg-[#FFEBF1]'
              }`}
            >
              <span className="text-lg leading-none" aria-hidden="true">
                {cat.icon}
              </span>
              <span className="text-xs font-bold whitespace-nowrap">{cat.label}</span>
            </button>
          );
        })}
      </div>

      {/* Main Wardrobe Content Area */}
      <div className="flex-1 overflow-y-auto dollhouse-scroll p-3 md:p-4 space-y-4">
        {activeCategory === 'face' ? (
          <div className="space-y-4">
            {/* Expressions */}
            <div>
              <h3 className="text-sm font-bold text-[#7A4458] mb-2">选个可爱表情</h3>
              <div className="grid grid-cols-3 gap-2.5">
                {EXPRESSIONS.map((exp) => {
                  const active = outfit.expression === exp.id;
                  return (
                    <button
                      key={exp.id}
                      type="button"
                      onClick={() => onChangeExpression(exp.id)}
                      className={`min-h-[68px] rounded-2xl p-2 flex flex-col items-center justify-center gap-1 border-2 transition-transform active:scale-95 cursor-pointer ${
                        active
                          ? 'bg-[#FFEBF1] border-[#FF7597] text-[#5C2D42]'
                          : 'bg-white border-[#F5E6EB] text-[#6E5561] hover:border-[#FFB5C8]'
                      }`}
                    >
                      <span className="text-2xl leading-none" aria-hidden="true">
                        {exp.icon}
                      </span>
                      <span className="text-xs font-bold whitespace-nowrap">{exp.label}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Skin Tones */}
            <div>
              <h3 className="text-sm font-bold text-[#7A4458] mb-2">选择肤色</h3>
              <div className="flex flex-wrap gap-2.5">
                {SKIN_TONES.map((tone) => {
                  const active = outfit.skinTone === tone.hex;
                  return (
                    <button
                      key={tone.id}
                      type="button"
                      aria-label={tone.name}
                      onClick={() => onChangeSkinTone(tone.hex)}
                      className={`min-h-[48px] px-3 py-2 rounded-2xl flex items-center gap-2 border-2 transition-transform active:scale-95 cursor-pointer ${
                        active
                          ? 'border-[#FF7597] bg-[#FFEBF1]'
                          : 'border-[#F0E0E5] bg-white'
                      }`}
                    >
                      <span
                        className="w-6 h-6 rounded-full border border-black/15 shrink-0"
                        style={{ backgroundColor: tone.hex }}
                      />
                      <span className="text-xs font-bold text-[#5C2D42] whitespace-nowrap">
                        {tone.name}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Blush Toggle */}
            <div>
              <button
                type="button"
                onClick={onToggleBlush}
                className={`w-full min-h-[48px] rounded-2xl px-4 py-2.5 flex items-center justify-between border-2 font-bold text-sm cursor-pointer ${
                  outfit.blush
                    ? 'bg-[#FFEBF1] border-[#FF7597] text-[#5C2D42]'
                    : 'bg-white border-[#F0E0E5] text-[#6E5561]'
                }`}
              >
                <span>🌸 粉嫩小腮红</span>
                <span>{outfit.blush ? '已开启' : '已关闭'}</span>
              </button>
            </div>
          </div>
        ) : (
          <>
            {/* Notice when top/bottom selected while wearing a dress */}
            {(activeCategory === 'top' || activeCategory === 'bottom') &&
              outfit.dress !== 'dress-none' && (
                <div className="rounded-2xl bg-[#FFF6DC] border border-[#FFE082] px-3 py-2 text-xs font-bold text-[#7A5912]">
                  点选上衣或下装，会自动换下连衣裙哦
                </div>
              )}

            {/* Item Cards Grid */}
            <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-3 gap-2.5">
              {categoryItems.map((item) => {
                const unlocked = isItemUnlocked(item, unlockedItemIds);
                const isEquipped =
                  activeSlotItemId === item.id &&
                  !(
                    (activeCategory === 'top' || activeCategory === 'bottom') &&
                    outfit.dress !== 'dress-none'
                  );
                const canAfford = starPoints >= (item.unlockCost ?? 0);

                return (
                  <button
                    key={item.id}
                    type="button"
                    aria-label={
                      unlocked
                        ? item.name
                        : `${item.name} 隐藏款 需要${item.unlockCost}颗星星`
                    }
                    onClick={() => (unlocked ? onEquipItem(item) : onRequestUnlock(item))}
                    className={`relative min-h-[90px] rounded-2xl p-2 flex flex-col items-center justify-center gap-1.5 border-2 transition-transform active:scale-95 cursor-pointer ${
                      isEquipped
                        ? 'bg-[#FFEBF1] border-[#FF7597] shadow-sm'
                        : unlocked
                        ? 'bg-white border-[#F2E2E7] hover:border-[#FFB5C8]'
                        : 'bg-[#FFF9EE] border-[#F5DFA6]'
                    }`}
                  >
                    {/* Hidden item star cost badge */}
                    {!unlocked && (
                      <span
                        className={`absolute top-1.5 right-1.5 px-1.5 py-0.5 rounded-lg text-[10px] font-extrabold flex items-center gap-0.5 tabular-nums ${
                          canAfford
                            ? 'bg-[#FFD54F] text-[#5C3A00]'
                            : 'bg-[#EFE4CF] text-[#7A6340]'
                        }`}
                      >
                        <Lock className="w-2.5 h-2.5" />
                        {item.unlockCost}★
                      </span>
                    )}

                    {/* Unlocked hidden sparkle corner */}
                    {item.isHidden && unlocked && (
                      <span
                        className="absolute top-1.5 right-1.5 text-[#F59E0B]"
                        aria-hidden="true"
                      >
                        <Sparkles className="w-3.5 h-3.5" />
                      </span>
                    )}

                    <div
                      className="w-11 h-11 rounded-xl flex items-center justify-center text-2xl"
                      style={{ backgroundColor: item.accentColor }}
                      aria-hidden="true"
                    >
                      {item.icon}
                    </div>
                    <span className="text-xs font-bold text-[#4A323D] text-center leading-tight line-clamp-1">
                      {item.name}
                    </span>
                  </button>
                );
              })}
            </div>

            {/* Color Swatches */}
            {showColorPicker && (
              <div className="pt-2 border-t border-[#FFE4EC]">
                <h3 className="text-xs font-bold text-[#7A4458] mb-2">魔法染色盘</h3>
                <div className="flex flex-wrap gap-2">
                  {colorList.map((swatch) => {
                    const active =
                      getActiveColor(activeCategory).toLowerCase() ===
                      swatch.hex.toLowerCase();
                    return (
                      <button
                        key={swatch.id}
                        type="button"
                        aria-label={`颜色 ${swatch.name}`}
                        title={swatch.name}
                        onClick={() => onChangeColor(activeCategory, swatch.hex)}
                        className={`w-11 h-11 rounded-full border-3 transition-transform active:scale-90 cursor-pointer flex items-center justify-center ${
                          active
                            ? 'border-[#5C2D42] scale-105 shadow-md'
                            : 'border-white shadow-sm'
                        }`}
                        style={{ backgroundColor: swatch.hex }}
                      >
                        {active && (
                          <span className="w-2.5 h-2.5 rounded-full bg-white shadow" />
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Pattern Picker */}
            {showPatternPicker && (
              <div className="pt-2 border-t border-[#FFE4EC]">
                <h3 className="text-xs font-bold text-[#7A4458] mb-2">布料小花纹</h3>
                <div className="grid grid-cols-5 gap-1.5">
                  {FABRIC_PATTERNS.map((pat) => {
                    const active = currentPattern === pat.id;
                    return (
                      <button
                        key={pat.id}
                        type="button"
                        onClick={() =>
                          onChangePattern(
                            activeCategory as 'dress' | 'top' | 'bottom',
                            pat.id
                          )
                        }
                        className={`min-h-[44px] rounded-xl px-1 py-1.5 flex flex-col items-center justify-center gap-0.5 border-2 text-xs font-bold cursor-pointer ${
                          active
                            ? 'bg-[#FFEBF1] border-[#FF7597] text-[#5C2D42]'
                            : 'bg-white border-[#F2E2E7] text-[#6E5561]'
                        }`}
                      >
                        <span aria-hidden="true">{pat.icon}</span>
                        <span className="text-[11px] whitespace-nowrap">{pat.label}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </aside>
  );
};
