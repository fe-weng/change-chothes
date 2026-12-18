import React from 'react';
import { Sparkles } from 'lucide-react';
import { PWAInstallButton } from '../pwa/PWAInstallButton';

interface TitleScreenProps {
  onStart: () => void;
  starPoints: number;
  unlockedStickersCount: number;
  totalStickersCount: number;
}

export const TitleScreen: React.FC<TitleScreenProps> = ({
  onStart,
  starPoints,
  unlockedStickersCount,
  totalStickersCount,
}) => {
  return (
    <div className="fixed inset-0 z-30 pointer-events-none flex flex-col justify-between p-5 md:p-10">
      {/* Top right optional install CTA */}
      <div className="flex justify-end pointer-events-auto">
        <PWAInstallButton />
      </div>

      {/* Title emblem anchored on the right/calm space on landscape iPad & desktop, or bottom on portrait */}
      <div className="flex flex-col md:flex-row items-center md:items-end justify-end md:justify-end w-full flex-1 pb-4 md:pb-8">
        <div className="pointer-events-auto w-full max-w-md rounded-[32px] bg-[#FFFDF9]/95 border-2 border-[#FFD6E0] shadow-xl p-6 md:p-8 flex flex-col items-center text-center">
          {/* Custom inline SVG Title Emblem */}
          <svg
            viewBox="0 0 320 96"
            className="w-64 md:w-72 h-auto mb-3"
            role="img"
            aria-label="星星娃娃屋"
          >
            <rect x="10" y="14" width="300" height="72" rx="36" fill="#FFEBF1" stroke="#FF9DB6" strokeWidth="4" />
            <path
              d="M46 28 L51 39 L63 40 L54 48 L57 60 L46 54 L35 60 L38 48 L29 40 L41 39 Z"
              fill="#FFD54F"
              stroke="#E6A100"
              strokeWidth="2.5"
              strokeLinejoin="round"
            />
            <path
              d="M274 28 L279 39 L291 40 L282 48 L285 60 L274 54 L263 60 L266 48 L257 40 L269 39 Z"
              fill="#FFD54F"
              stroke="#E6A100"
              strokeWidth="2.5"
              strokeLinejoin="round"
            />
            <text
              x="160"
              y="60"
              textAnchor="middle"
              fill="#5C2D42"
              fontSize="32"
              fontWeight="800"
              letterSpacing="2"
            >
              星星娃娃屋
            </text>
          </svg>

          <p className="text-sm md:text-base font-semibold text-[#7A5866] mb-5">
            自由换装 · 魔法配色 · 心愿走秀集贴纸
          </p>

          <div className="flex items-center justify-center gap-5 text-sm font-bold text-[#7A4458] mb-6 tabular-nums">
            <span>★ {starPoints} 颗星星</span>
            <span aria-hidden="true">·</span>
            <span>
              贴纸 {unlockedStickersCount}/{totalStickersCount}
            </span>
          </div>

          <button
            type="button"
            data-start="true"
            onClick={onStart}
            className="w-full min-h-[56px] rounded-2xl bg-[#FF7597] hover:bg-[#F25C78] active:scale-[0.98] transition-transform text-white text-xl font-extrabold shadow-lg flex items-center justify-center gap-2.5 cursor-pointer"
          >
            <Sparkles className="w-6 h-6" />
            <span>开始换装</span>
          </button>

          <p className="mt-4 text-xs font-medium text-[#9A7A88]">
            拖动娃娃可360°旋转 · 点击娃娃会跳舞比心
          </p>
        </div>
      </div>
    </div>
  );
};
