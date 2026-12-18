import React from 'react';
import { Camera, Download, Trash2, X } from 'lucide-react';
import { SCENE_THEMES } from '../game/catalog';
import type { SavedPostcard } from '../game/types';

interface AlbumModalProps {
  isOpen: boolean;
  onClose: () => void;
  postcards: SavedPostcard[];
  onSnapNew: () => void;
  onDeletePostcard: (id: string) => void;
}

export const AlbumModal: React.FC<AlbumModalProps> = ({
  isOpen,
  onClose,
  postcards,
  onSnapNew,
  onDeletePostcard,
}) => {
  if (!isOpen) return null;

  const handleDownload = (pc: SavedPostcard) => {
    const link = document.createElement('a');
    link.href = pc.dataUrl;
    link.download = `星星娃娃屋-${pc.title}.png`;
    link.click();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#2D1D25]/60 p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-label="我的穿搭相册"
        className="w-full max-w-3xl max-h-[88vh] rounded-[32px] bg-[#FFFDF9] border-2 border-[#FFD6E0] shadow-2xl flex flex-col overflow-hidden"
      >
        <div className="flex items-center justify-between px-6 py-4 bg-[#FFF2F6] border-b border-[#FFE0E9] shrink-0">
          <div>
            <h2 className="text-xl font-extrabold text-[#5C2D42]">我的穿搭明信片</h2>
            <p className="text-xs font-semibold text-[#8A6273]">
              保存了 {postcards.length} 张漂亮造型，随时都能下载珍藏
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onSnapNew}
              className="min-h-[44px] px-4 py-2 rounded-2xl bg-[#FF7597] text-white font-bold text-sm flex items-center gap-1.5 cursor-pointer"
            >
              <Camera className="w-4 h-4" />
              <span>再拍一张</span>
            </button>
            <button
              type="button"
              onClick={onClose}
              aria-label="关闭相册"
              className="min-h-[44px] min-w-[44px] rounded-2xl bg-white border border-[#FFD6E0] flex items-center justify-center text-[#7A4458] cursor-pointer"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto dollhouse-scroll p-5">
          {postcards.length === 0 ? (
            <div className="py-16 flex flex-col items-center justify-center text-center gap-3">
              <div className="w-16 h-16 rounded-3xl bg-[#FFF0F4] flex items-center justify-center text-3xl">
                📸
              </div>
              <p className="text-base font-bold text-[#5C2D42]">相册还是空的哦</p>
              <p className="text-xs font-medium text-[#8A6273]">
                给娃娃换好喜欢的衣服，点一下“拍照”按钮，就会生成明信片啦！
              </p>
              <button
                type="button"
                onClick={onSnapNew}
                className="mt-2 min-h-[48px] px-6 py-2.5 rounded-2xl bg-[#FF7597] text-white font-bold text-sm cursor-pointer"
              >
                拍下第一张照片
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
              {postcards.map((pc) => {
                const sceneMeta = SCENE_THEMES.find((s) => s.id === pc.scene);
                return (
                  <div
                    key={pc.id}
                    className="rounded-3xl bg-white border-2 border-[#F2E2E7] overflow-hidden shadow-sm flex flex-col"
                  >
                    <div className="aspect-[4/3] bg-[#FFF6F0] overflow-hidden">
                      <img
                        src={pc.dataUrl}
                        alt={pc.title}
                        className="w-full h-full object-cover"
                      />
                    </div>
                    <div className="p-3 flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <p className="text-sm font-extrabold text-[#4A323D] truncate">
                          {pc.title}
                        </p>
                        <p className="text-[11px] font-medium text-[#8A6273]">
                          {sceneMeta?.icon} {sceneMeta?.name}
                        </p>
                      </div>
                      <div className="flex items-center gap-1 shrink-0">
                        <button
                          type="button"
                          aria-label={`下载 ${pc.title}`}
                          onClick={() => handleDownload(pc)}
                          className="min-h-[40px] min-w-[40px] rounded-xl bg-[#FFF0F4] text-[#7A4458] flex items-center justify-center cursor-pointer"
                        >
                          <Download className="w-4 h-4" />
                        </button>
                        <button
                          type="button"
                          aria-label={`删除 ${pc.title}`}
                          onClick={() => onDeletePostcard(pc.id)}
                          className="min-h-[40px] min-w-[40px] rounded-xl bg-[#F8F3F5] text-[#8A6273] hover:text-[#D32F2F] flex items-center justify-center cursor-pointer"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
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
