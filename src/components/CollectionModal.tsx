import React, { useEffect, useState } from 'react';
import { Check, Lock, Sparkles, X } from 'lucide-react';
import { STICKERS, WARDROBE_ITEMS } from '../game/catalog';
import type { WardrobeItem } from '../game/types';

interface CollectionModalProps {
  isOpen: boolean;
  initialTab?: 'stickers' | 'hidden';
  onClose: () => void;
  starPoints: number;
  unlockedStickerIds: string[];
  unlockedItemIds: string[];
  onUnlockAndEquip: (item: WardrobeItem) => void;
  onEquipHidden: (item: WardrobeItem) => void;
  hiddenItemIds?: readonly string[];
}

export const CollectionModal: React.FC<CollectionModalProps> = ({
  isOpen,
  initialTab = 'stickers',
  onClose,
  starPoints,
  unlockedStickerIds,
  unlockedItemIds,
  onUnlockAndEquip,
  onEquipHidden,
  hiddenItemIds,
}) => {
  const [tab, setTab] = useState<'stickers' | 'hidden'>(initialTab);

  useEffect(() => {
    if (isOpen) {
      setTab(initialTab);
    }
  }, [isOpen, initialTab]);

  if (!isOpen) return null;

  const hiddenItems = WARDROBE_ITEMS.filter((i) =>
    i.isHidden && (hiddenItemIds === undefined || hiddenItemIds.includes(i.id))
  );

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#2D1D25]/60 p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-label="贴纸册与隐藏款宝库"
        className="w-full max-w-3xl max-h-[88vh] rounded-[32px] bg-[#FFFDF9] border-2 border-[#FFD6E0] shadow-2xl flex flex-col overflow-hidden"
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 bg-[#FFF2F6] border-b border-[#FFE0E9] shrink-0 gap-3">
          <div className="flex items-center gap-3 flex-wrap">
            <h2 className="text-xl font-extrabold text-[#5C2D42]">魔法收藏册</h2>
            <span className="text-sm font-extrabold text-[#B86E00] tabular-nums">
              ★ {starPoints} 颗星星
            </span>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="关闭收藏册"
            className="min-h-[44px] min-w-[44px] rounded-2xl bg-white border border-[#FFD6E0] flex items-center justify-center text-[#7A4458] cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Segmented tabs */}
        <div className="px-6 pt-4 pb-2 flex items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={() => setTab('stickers')}
            className={`min-h-[44px] px-5 py-2 rounded-2xl font-bold text-sm cursor-pointer whitespace-nowrap ${
              tab === 'stickers'
                ? 'bg-[#FF7597] text-white shadow-sm'
                : 'bg-[#FFF0F4] text-[#7A4458]'
            }`}
          >
            贴纸纪念册 ({unlockedStickerIds.length}/{STICKERS.length})
          </button>
          <button
            type="button"
            onClick={() => setTab('hidden')}
            className={`min-h-[44px] px-5 py-2 rounded-2xl font-bold text-sm cursor-pointer whitespace-nowrap ${
              tab === 'hidden'
                ? 'bg-[#FF7597] text-white shadow-sm'
                : 'bg-[#FFF0F4] text-[#7A4458]'
            }`}
          >
            隐藏款宝库 ({unlockedItemIds.length}/{hiddenItems.length})
          </button>
        </div>

        <div className="flex-1 overflow-y-auto dollhouse-scroll p-5">
          {tab === 'stickers' ? (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3.5">
              {STICKERS.map((stk) => {
                const owned = unlockedStickerIds.includes(stk.id);
                return (
                  <div
                    key={stk.id}
                    className={`rounded-3xl p-4 border-2 flex flex-col items-center text-center gap-2 ${
                      owned
                        ? 'bg-white border-[#FFD6E0] shadow-sm'
                        : 'bg-[#FBF6F8] border-dashed border-[#E2CCD4] opacity-75'
                    }`}
                  >
                    <div
                      className="w-16 h-16 rounded-2xl flex items-center justify-center text-4xl"
                      style={{ backgroundColor: owned ? stk.color : '#EFE5E9' }}
                    >
                      {owned ? stk.icon : '❓'}
                    </div>
                    <h3 className="text-sm font-extrabold text-[#4A323D]">{stk.name}</h3>
                    <p className="text-[11px] font-medium text-[#856774] leading-snug">
                      {stk.description}
                    </p>
                  </div>
                );
              })}
            </div>
          ) : hiddenItems.length === 0 ? (
            <p className="px-2 py-8 text-center text-sm font-bold text-[#7A626D]">
              隐藏款稍后会回到衣橱里，已经解锁的记录都会保留。
            </p>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3.5">
              {hiddenItems.map((item) => {
                const unlocked = unlockedItemIds.includes(item.id);
                const cost = item.unlockCost ?? 30;
                const canAfford = starPoints >= cost;

                return (
                  <div
                    key={item.id}
                    className={`rounded-3xl p-4 border-2 flex flex-col justify-between gap-3 ${
                      unlocked
                        ? 'bg-white border-[#C8E6C9]'
                        : 'bg-[#FFFDF5] border-[#F5DFA6]'
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <div
                        className="w-14 h-14 rounded-2xl flex items-center justify-center text-3xl shrink-0"
                        style={{ backgroundColor: item.accentColor }}
                      >
                        {item.icon}
                      </div>
                      <div className="min-w-0">
                        <h3 className="text-sm font-extrabold text-[#4A323D] truncate">
                          {item.name}
                        </h3>
                        <p className="text-xs font-medium text-[#7A626D] line-clamp-2">
                          {item.description}
                        </p>
                      </div>
                    </div>

                    {unlocked ? (
                      <button
                        type="button"
                        onClick={() => onEquipHidden(item)}
                        className="w-full min-h-[44px] rounded-2xl bg-[#E8F8EE] hover:bg-[#D4F3DF] text-[#216E39] font-bold text-sm flex items-center justify-center gap-1.5 cursor-pointer"
                      >
                        <Check className="w-4 h-4" />
                        <span>已拥有 · 立即穿上</span>
                      </button>
                    ) : (
                      <button
                        type="button"
                        disabled={!canAfford}
                        onClick={() => onUnlockAndEquip(item)}
                        className={`w-full min-h-[44px] rounded-2xl font-extrabold text-sm flex items-center justify-center gap-1.5 tabular-nums ${
                          canAfford
                            ? 'bg-[#FFB74D] hover:bg-[#FFA726] text-[#4A2C00] cursor-pointer shadow-sm'
                            : 'bg-[#EFE8DA] text-[#8E7B5E] cursor-not-allowed'
                        }`}
                      >
                        {canAfford ? (
                          <>
                            <Sparkles className="w-4 h-4" />
                            <span>用 {cost}★ 解锁并穿上</span>
                          </>
                        ) : (
                          <>
                            <Lock className="w-4 h-4" />
                            <span>还差 {cost - starPoints}★</span>
                          </>
                        )}
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
