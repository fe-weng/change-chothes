import React from 'react';
import { Check, Sparkles, Volume2, X } from 'lucide-react';
import { MISSIONS, STICKERS } from '../game/catalog';
import type { DollOutfit, DressUpMission, SceneThemeId } from '../game/types';
import { evaluateMission } from '../game/wardrobeLogic';

interface MissionsModalProps {
  isOpen: boolean;
  onClose: () => void;
  outfit: DollOutfit;
  sceneTheme: SceneThemeId;
  completedMissionIds: string[];
  activeMissionId: string | null;
  onSelectActiveMission: (mission: DressUpMission) => void;
  onCompleteMission: (mission: DressUpMission) => void;
  onSpeakText: (text: string) => void;
}

export const MissionsModal: React.FC<MissionsModalProps> = ({
  isOpen,
  onClose,
  outfit,
  sceneTheme,
  completedMissionIds,
  activeMissionId,
  onSelectActiveMission,
  onCompleteMission,
  onSpeakText,
}) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#2D1D25]/60 p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-label="魔法心愿任务"
        className="w-full max-w-3xl max-h-[88vh] rounded-[32px] bg-[#FFFDF9] border-2 border-[#FFD6E0] shadow-2xl flex flex-col overflow-hidden"
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 bg-[#FFF2F6] border-b border-[#FFE0E9] shrink-0">
          <div>
            <h2 className="text-xl font-extrabold text-[#5C2D42]">魔法心愿 · 赚星星拿贴纸</h2>
            <p className="text-xs font-semibold text-[#8A6273]">
              按照小心愿帮娃娃换好装，点击“去走秀”就能获得星星积分和闪亮贴纸哦
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="关闭心愿窗口"
            className="min-h-[44px] min-w-[44px] rounded-2xl bg-white border border-[#FFD6E0] flex items-center justify-center text-[#7A4458] cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Mission list */}
        <div className="flex-1 overflow-y-auto dollhouse-scroll p-5 grid grid-cols-1 md:grid-cols-2 gap-4">
          {MISSIONS.map((mission) => {
            const evalRes = evaluateMission(mission, outfit, sceneTheme);
            const alreadyDone = completedMissionIds.includes(mission.id);
            const isTracking = activeMissionId === mission.id;
            const sticker = STICKERS.find((s) => s.id === mission.stickerId);

            return (
              <div
                key={mission.id}
                className={`rounded-3xl p-4 border-2 flex flex-col justify-between gap-3 ${
                  isTracking
                    ? 'bg-[#FFF5F8] border-[#FF7597]'
                    : 'bg-white border-[#F2E2E7]'
                }`}
              >
                <div className="space-y-2.5">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2.5">
                      <span className="w-11 h-11 rounded-2xl bg-[#FFF0F4] flex items-center justify-center text-2xl shrink-0">
                        {mission.icon}
                      </span>
                      <div>
                        <h3 className="text-base font-extrabold text-[#4A323D]">
                          {mission.title}
                        </h3>
                        <p className="text-xs font-bold text-[#C87D18] tabular-nums">
                          {alreadyDone
                            ? `再次走秀 +${mission.repeatStars}★ · 已得贴纸`
                            : `首次完成 +${mission.rewardStars}★ · 赠${sticker?.icon ?? ''}贴纸`}
                        </p>
                      </div>
                    </div>

                    <button
                      type="button"
                      aria-label={`朗读${mission.title}`}
                      onClick={() => onSpeakText(mission.speechText)}
                      className="min-h-[44px] min-w-[44px] rounded-xl bg-[#FFF3EE] text-[#FF7597] flex items-center justify-center hover:bg-[#FFE3EA] cursor-pointer shrink-0"
                    >
                      <Volume2 className="w-5 h-5" />
                    </button>
                  </div>

                  <p className="text-xs font-medium text-[#6E5561] leading-relaxed">
                    {mission.speechText}
                  </p>

                  {/* Checklist */}
                  <ul className="space-y-1.5 pt-1">
                    {evalRes.details.map((d, idx) => (
                      <li
                        key={idx}
                        className={`flex items-center gap-2 text-xs font-bold px-2.5 py-1.5 rounded-xl ${
                          d.met
                            ? 'bg-[#E9F9EE] text-[#226B3A]'
                            : 'bg-[#F8F3F5] text-[#7A626D]'
                        }`}
                      >
                        <span aria-hidden="true">{d.icon}</span>
                        <span className="flex-1">{d.label}</span>
                        {d.met && <Check className="w-4 h-4 text-[#2E9E52] shrink-0" />}
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="flex items-center gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => onSelectActiveMission(mission)}
                    className="flex-1 min-h-[44px] rounded-2xl bg-[#FFF0F4] hover:bg-[#FFE0E9] text-[#7A4458] font-bold text-sm cursor-pointer whitespace-nowrap"
                  >
                    {isTracking ? '正在搭配中' : '去搭配'}
                  </button>

                  <button
                    type="button"
                    disabled={!evalRes.passed}
                    onClick={() => onCompleteMission(mission)}
                    className={`flex-1 min-h-[44px] rounded-2xl font-extrabold text-sm flex items-center justify-center gap-1.5 whitespace-nowrap transition-transform ${
                      evalRes.passed
                        ? 'bg-[#FF7597] hover:bg-[#F25C78] text-white shadow-sm active:scale-95 cursor-pointer'
                        : 'bg-[#EFE7EA] text-[#A28D97] cursor-not-allowed'
                    }`}
                  >
                    <Sparkles className="w-4 h-4" />
                    <span>{evalRes.passed ? '去走秀领奖!' : `还差 ${evalRes.totalCount - evalRes.matchedCount} 项`}</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
