import React from 'react';
import { Lock, Sparkles, X } from 'lucide-react';
import type { WardrobeItem } from '../game/types';

interface UnlockModalProps {
  item: WardrobeItem | null;
  starPoints: number;
  onClose: () => void;
  onConfirmUnlock: (item: WardrobeItem) => void;
  onOpenMissions: () => void;
}

export const UnlockModal: React.FC<UnlockModalProps> = ({
  item,
  starPoints,
  onClose,
  onConfirmUnlock,
  onOpenMissions,
}) => {
  if (!item) return null;

  const cost = item.unlockCost ?? 30;
  const canAfford = starPoints >= cost;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#2D1D25]/60 p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-label={`解锁隐藏款 ${item.name}`}
        className="w-full max-w-sm rounded-[32px] bg-[#FFFDF9] border-2 border-[#FFE082] shadow-2xl p-6 text-center"
      >
        <div className="flex justify-end">
          <button
            type="button"
            onClick={onClose}
            aria-label="关闭解锁窗口"
            className="min-h-[40px] min-w-[40px] rounded-xl bg-[#FFF3E0] flex items-center justify-center text-[#7A5912] cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div
          className="w-20 h-20 rounded-3xl mx-auto mb-3 flex items-center justify-center text-5xl border-2 border-[#FFE082]"
          style={{ backgroundColor: item.accentColor }}
        >
          {item.icon}
        </div>

        <h3 className="text-xl font-extrabold text-[#4A323D]">
          隐藏款 · {item.name}
        </h3>
        <p className="text-xs font-medium text-[#7A626D] mt-1 mb-4">
          {item.description}
        </p>

        <div className="rounded-2xl bg-[#FFF8E6] border border-[#FFE082] py-2.5 px-4 mb-5 text-sm font-bold text-[#7A5200] tabular-nums">
          需要 {cost} ★ · 你现在有 {starPoints} ★
        </div>

        {canAfford ? (
          <button
            type="button"
            onClick={() => onConfirmUnlock(item)}
            className="w-full min-h-[50px] rounded-2xl bg-[#FFB74D] hover:bg-[#FFA726] text-[#4A2C00] font-extrabold text-base flex items-center justify-center gap-2 shadow-md cursor-pointer"
          >
            <Sparkles className="w-5 h-5" />
            <span>立即解锁并穿上!</span>
          </button>
        ) : (
          <button
            type="button"
            onClick={() => {
              onClose();
              onOpenMissions();
            }}
            className="w-full min-h-[50px] rounded-2xl bg-[#FF7597] hover:bg-[#F25C78] text-white font-extrabold text-base flex items-center justify-center gap-2 shadow-md cursor-pointer"
          >
            <Lock className="w-4 h-4" />
            <span>去做心愿任务赚星星</span>
          </button>
        )}
      </div>
    </div>
  );
};
