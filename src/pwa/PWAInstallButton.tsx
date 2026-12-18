import React, { useState } from 'react';
import { Download, Share, X } from 'lucide-react';
import { usePWAInstall } from './usePWAInstall';

export const PWAInstallButton: React.FC = () => {
  const { isInstallable, isInstalled, isIOS, install } = usePWAInstall();
  const [showIOSGuide, setShowIOSGuide] = useState(false);

  if (isInstalled) {
    return null;
  }

  if (isInstallable) {
    return (
      <button
        type="button"
        onClick={() => void install()}
        aria-label="安装到桌面"
        className="min-h-[44px] px-3.5 py-2 rounded-2xl bg-[#FF85A1] text-white font-bold text-sm shadow-sm hover:bg-[#F25C78] active:scale-95 transition-transform flex items-center gap-1.5 whitespace-nowrap shrink-0 cursor-pointer"
      >
        <Download className="w-4 h-4 shrink-0" />
        <span>放到桌面</span>
      </button>
    );
  }

  if (isIOS) {
    return (
      <>
        <button
          type="button"
          onClick={() => setShowIOSGuide(true)}
          aria-label="添加到iPad主屏幕"
          className="min-h-[44px] px-3.5 py-2 rounded-2xl bg-[#FFFDF9] border-2 border-[#FFD6E0] text-[#7A4458] font-bold text-sm shadow-sm hover:bg-[#FFF0F4] active:scale-95 transition-transform flex items-center gap-1.5 whitespace-nowrap shrink-0 cursor-pointer"
        >
          <Download className="w-4 h-4 shrink-0 text-[#FF85A1]" />
          <span>放到iPad桌面</span>
        </button>

        {showIOSGuide && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#2D1D25]/60 p-4">
            <div
              role="dialog"
              aria-modal="true"
              aria-label="添加到iPad主屏幕指引"
              className="w-full max-w-md rounded-3xl bg-[#FFFBF8] border-2 border-[#FFD6E0] p-6 shadow-2xl text-[#3D2C35]"
            >
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-xl font-bold">放到 iPad 主屏幕</h3>
                <button
                  type="button"
                  onClick={() => setShowIOSGuide(false)}
                  aria-label="关闭安装指引"
                  className="min-h-[44px] min-w-[44px] rounded-2xl bg-[#FFF0F4] flex items-center justify-center text-[#7A4458] cursor-pointer"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
              <p className="text-sm text-[#6E5561] mb-4">
                添加到桌面后就像小游戏 App 一样全屏打开，没有网络也能玩哦：
              </p>
              <ol className="space-y-3 text-base font-medium">
                <li className="flex items-center gap-3 p-3 rounded-2xl bg-[#FFF3EE]">
                  <span className="w-8 h-8 rounded-xl bg-[#FF85A1] text-white flex items-center justify-center font-bold shrink-0">
                    1
                  </span>
                  <span>
                    点击 Safari 顶部的 <Share className="inline w-4 h-4 mx-1 text-[#2196F3]" /> <strong>分享</strong> 按钮
                  </span>
                </li>
                <li className="flex items-center gap-3 p-3 rounded-2xl bg-[#FFF3EE]">
                  <span className="w-8 h-8 rounded-xl bg-[#FF85A1] text-white flex items-center justify-center font-bold shrink-0">
                    2
                  </span>
                  <span>
                    往下滑找到并点击 <strong>添加到主屏幕</strong>
                  </span>
                </li>
              </ol>
              <button
                type="button"
                onClick={() => setShowIOSGuide(false)}
                className="mt-5 w-full min-h-[48px] rounded-2xl bg-[#FF85A1] text-white font-bold text-base hover:bg-[#F25C78] cursor-pointer"
              >
                我知道啦
              </button>
            </div>
          </div>
        )}
      </>
    );
  }

  return null;
};
