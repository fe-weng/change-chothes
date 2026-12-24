import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Award,
  Camera,
  Check,
  Eye,
  EyeOff,
  Image as ImageIcon,
  RotateCcw,
  Sparkles,
  Volume2,
  VolumeX,
  Wand2,
} from 'lucide-react';
import { AlbumModal } from './components/AlbumModal';
import { CollectionModal } from './components/CollectionModal';
import { MissionsModal } from './components/MissionsModal';
import { TitleScreen } from './components/TitleScreen';
import { UnlockModal } from './components/UnlockModal';
import { WardrobePanel } from './components/WardrobePanel';
import {
  DEFAULT_OUTFIT,
  ITEM_CATALOG_MAP,
  MISSIONS,
  SCENE_THEMES,
  STICKERS,
  WARDROBE_CATEGORIES,
} from './game/catalog';
import type {
  ClothingSlot,
  DollExpression,
  DollOutfit,
  DollPoseId,
  DressUpMission,
  FabricPattern,
  GameProgress,
  SceneThemeId,
  WardrobeCategory,
  WardrobeItem,
} from './game/types';
import {
  addSavedPostcard,
  completeMissionReward,
  deleteSavedPostcard,
  equipClothingItem,
  evaluateMission,
  loadSavedOutfit,
  loadSavedProgress,
  loadSavedScene,
  randomizeOutfit,
  saveOutfit,
  saveProgress,
  saveScene,
  unlockHiddenItem,
  updateSlotColor,
  updateSlotPattern,
} from './game/wardrobeLogic';
import { OfflineIndicator } from './pwa/OfflineIndicator';
import { PWAInstallButton } from './pwa/PWAInstallButton';
import {
  isSakuraWearable,
  resolveProceduralFallbackOutfit,
  resolveSakuraDisplayOutfit,
  SAKURA_CATEGORIES,
  SAKURA_WEARABLE_IDS,
} from './game/sakuraWardrobe';
import { DollhouseViewport, type CharacterMode, type DollhouseViewportHandle } from './three/DollhouseViewport';
import { soundFX } from './utils/soundEffects';

export default function App() {
  const [gameState, setGameState] = useState<'title' | 'playing'>(() => {
    if (typeof window !== 'undefined') {
      const params = new URLSearchParams(window.location.search);
      if (params.get('autostart') === '1') return 'playing';
    }
    return 'title';
  });

  const [outfit, setOutfit] = useState<DollOutfit>(() => loadSavedOutfit());
  const [progress, setProgress] = useState<GameProgress>(() => loadSavedProgress());
  const [sceneTheme, setSceneTheme] = useState<SceneThemeId>(() => loadSavedScene());
  const [activeCategory, setActiveCategory] = useState<WardrobeCategory>('dress');
  const [activePose, setActivePose] = useState<DollPoseId>('idle');
  const [characterMode, setCharacterMode] = useState<CharacterMode>('sakura');
  const [wardrobeHidden, setWardrobeHidden] = useState(false);
  const [isMuted, setIsMuted] = useState(() => soundFX.isMuted());

  // Modals & active mission tracker
  const [missionsOpen, setMissionsOpen] = useState(false);
  const [collectionOpen, setCollectionOpen] = useState(false);
  const [collectionTab, setCollectionTab] = useState<'stickers' | 'hidden'>('stickers');
  const [albumOpen, setAlbumOpen] = useState(false);
  const [unlockCandidate, setUnlockCandidate] = useState<WardrobeItem | null>(null);
  const [activeMissionId, setActiveMissionId] = useState<string | null>(null);

  const [toastMsg, setToastMsg] = useState<string | null>(null);
  const toastTimerRef = useRef<number>(0);
  const viewportRef = useRef<DollhouseViewportHandle | null>(null);

  const showToast = useCallback((msg: string) => {
    setToastMsg(msg);
    window.clearTimeout(toastTimerRef.current);
    toastTimerRef.current = window.setTimeout(() => setToastMsg(null), 3400);
  }, []);

  // Sync body state attribute for accessibility & testability
  useEffect(() => {
    document.body.dataset.state = gameState;
  }, [gameState]);

  // Persist outfit, progress, and scene
  useEffect(() => {
    saveOutfit(outfit);
  }, [outfit]);

  useEffect(() => {
    saveProgress(progress);
  }, [progress]);

  useEffect(() => {
    saveScene(sceneTheme);
  }, [sceneTheme]);

  useEffect(() => {
    if (characterMode !== 'procedural' && !SAKURA_CATEGORIES.includes(activeCategory)) {
      setActiveCategory('dress');
    }
  }, [characterMode, activeCategory]);

  // Keyboard Enter/Space to start on Title Screen
  useEffect(() => {
    if (gameState !== 'title') return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        soundFX.playMagicSparkle();
        viewportRef.current?.triggerCelebrationBurst('wave');
        setGameState('playing');
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [gameState]);

  const handleStart = () => {
    soundFX.playMagicSparkle();
    viewportRef.current?.triggerCelebrationBurst('wave');
    setGameState('playing');
  };

  const sakuraMode = characterMode !== 'procedural';
  const visibleOutfit = sakuraMode
    ? resolveSakuraDisplayOutfit(outfit)
    : resolveProceduralFallbackOutfit(outfit);

  const handleEquipItem = (item: WardrobeItem) => {
    if (sakuraMode && !isSakuraWearable(item.id)) return;
    soundFX.playPop();
    setOutfit((prev) => equipClothingItem(prev, item, progress.unlockedItemIds));
  };

  const handleChangeColor = (slot: ClothingSlot, hex: string) => {
    soundFX.playColorTap();
    setOutfit((prev) => updateSlotColor(prev, slot, hex));
  };

  const handleChangePattern = (slot: 'dress' | 'top' | 'bottom', pattern: FabricPattern) => {
    soundFX.playColorTap();
    setOutfit((prev) => updateSlotPattern(prev, slot, pattern));
  };

  const handleChangeSkinTone = (hex: string) => {
    soundFX.playColorTap();
    setOutfit((prev) => ({ ...prev, skinTone: hex }));
  };

  const handleChangeExpression = (exp: DollExpression) => {
    soundFX.playPop();
    setOutfit((prev) => ({ ...prev, expression: exp }));
  };

  const handleToggleBlush = () => {
    soundFX.playColorTap();
    setOutfit((prev) => ({ ...prev, blush: !prev.blush }));
  };

  const handleRandomize = () => {
    soundFX.playMagicSparkle();
    setOutfit(randomizeOutfit(progress.unlockedItemIds, Math.random, sakuraMode ? 'sakura' : 'full'));
    viewportRef.current?.triggerCelebrationBurst('twirl');
    showToast('魔法棒变身完成！');
  };

  const handleResetOutfit = () => {
    soundFX.playPop();
    setOutfit(DEFAULT_OUTFIT);
    viewportRef.current?.resetCamera();
    showToast('已恢复默认小公主装扮');
  };

  const handleToggleMute = () => {
    const next = !isMuted;
    soundFX.setMuted(next);
    setIsMuted(next);
    if (!next) soundFX.playPop();
  };

  const handleUnlockHiddenItem = (item: WardrobeItem) => {
    if (sakuraMode && !isSakuraWearable(item.id)) return;
    const outcome = unlockHiddenItem(progress, item);
    if (!outcome.success) {
      showToast('星星还不够哦，先去做魔法心愿赚星星吧！');
      return;
    }
    soundFX.playCelebration();
    setProgress(outcome.progress);
    setOutfit((prev) => equipClothingItem(prev, item, outcome.progress.unlockedItemIds));
    setUnlockCandidate(null);
    viewportRef.current?.triggerCelebrationBurst('jump');
    if (outcome.newStickerId) {
      showToast(`解锁了【${item.name}】，还获得了“隐藏款收藏家”贴纸！`);
    } else {
      showToast(`成功解锁并穿上了【${item.name}】！`);
    }
  };

  const handleCompleteMission = (mission: DressUpMission) => {
    const evalRes = evaluateMission(mission, visibleOutfit, sceneTheme);
    if (!evalRes.passed) return;

    const outcome = completeMissionReward(progress, mission);
    setProgress(outcome.progress);
    setMissionsOpen(false);
    setActiveMissionId(null);
    soundFX.playCelebration();
    viewportRef.current?.triggerCelebrationBurst('dance');

    const sticker = outcome.newStickerId
      ? STICKERS.find((s) => s.id === outcome.newStickerId)
      : null;

    if (sticker) {
      showToast(`走秀太棒啦！获得 +${outcome.starsEarned}★ 和【${sticker.name}】贴纸！`);
    } else {
      showToast(`走秀大成功！获得 +${outcome.starsEarned}★！`);
    }
  };

  const handleTakePhoto = () => {
    const dataUrl = viewportRef.current?.captureSnapshot();
    if (!dataUrl) return;
    soundFX.playCameraShutter();

    const dressName =
      visibleOutfit.dress !== 'dress-none'
        ? ITEM_CATALOG_MAP[visibleOutfit.dress]?.name
        : ITEM_CATALOG_MAP[visibleOutfit.top]?.name;
    const title = dressName || '我的百变造型';

    const outcome = addSavedPostcard(progress, {
      id: `pc-${Date.now()}`,
      dataUrl,
      createdAt: Date.now(),
      scene: sceneTheme,
      title,
    });
    setProgress(outcome.progress);
    viewportRef.current?.triggerCelebrationBurst('wave');

    if (outcome.newStickerId) {
      showToast('明信片已保存！解锁【小小摄影师】贴纸！');
    } else {
      showToast('咔嚓！穿搭明信片已存进相册！');
    }
  };

  const activeMission = activeMissionId
    ? MISSIONS.find((m) => m.id === activeMissionId) ?? null
    : null;
  const activeMissionEval = activeMission
    ? evaluateMission(activeMission, visibleOutfit, sceneTheme)
    : null;

  return (
    <div className="relative w-full h-full flex flex-col md:flex-row overflow-hidden bg-[#FFF6F0]">
      {/* 3D Stage Viewport Container */}
      <main className="relative flex-1 min-h-0 h-full overflow-hidden">
        <DollhouseViewport
          ref={viewportRef}
          outfit={outfit}
          sceneTheme={sceneTheme}
          activePose={activePose}
          onDollTapped={() => soundFX.playDollGiggle()}
          onCharacterMode={setCharacterMode}
        />

        {/* Title Overlay */}
        {gameState === 'title' && (
          <TitleScreen
            onStart={handleStart}
            starPoints={progress.starPoints}
            unlockedStickersCount={progress.unlockedStickerIds.length}
            totalStickersCount={STICKERS.length}
          />
        )}

        {/* Active Playing Stage HUD */}
        {gameState === 'playing' && (
          <>
            {/* Top Utility Strip */}
            <div className="absolute top-2.5 left-2.5 right-2.5 z-20 pointer-events-none flex items-center justify-between gap-2">
              {/* Left group: Stars, Missions, Collection, Album */}
              <div className="pointer-events-auto flex items-center gap-1.5 overflow-x-auto dollhouse-scroll">
                <div
                  data-testid="star-balance"
                  className="min-h-[40px] sm:min-h-[44px] px-2.5 sm:px-3.5 py-1.5 rounded-2xl bg-[#FFFDF9]/95 border-2 border-[#FFE082] shadow-sm flex items-center gap-1 font-extrabold text-xs sm:text-sm text-[#7A5200] tabular-nums shrink-0"
                >
                  <span aria-hidden="true">⭐</span>
                  <span>{progress.starPoints}</span>
                </div>

                <button
                  type="button"
                  onClick={() => {
                    soundFX.playPop();
                    setMissionsOpen(true);
                  }}
                  className="min-h-[40px] sm:min-h-[44px] px-2.5 sm:px-3.5 py-1.5 rounded-2xl bg-[#FFFDF9]/95 border-2 border-[#FFD6E0] hover:bg-[#FFF0F4] text-[#5C2D42] font-bold text-xs sm:text-sm shadow-sm flex items-center gap-1 cursor-pointer whitespace-nowrap shrink-0"
                >
                  <Sparkles className="w-4 h-4 text-[#FF7597]" />
                  <span>心愿</span>
                  <span className="hidden sm:inline">任务</span>
                </button>

                <button
                  type="button"
                  aria-label="贴纸与隐藏款"
                  onClick={() => {
                    soundFX.playPop();
                    setCollectionTab('hidden');
                    setCollectionOpen(true);
                  }}
                  className="min-h-[40px] sm:min-h-[44px] px-2.5 sm:px-3.5 py-1.5 rounded-2xl bg-[#FFFDF9]/95 border-2 border-[#FFD6E0] hover:bg-[#FFF0F4] text-[#5C2D42] font-bold text-xs sm:text-sm shadow-sm flex items-center gap-1 cursor-pointer whitespace-nowrap shrink-0"
                >
                  <Award className="w-4 h-4 text-[#F59E0B]" />
                  <span>贴纸</span>
                  <span className="hidden sm:inline">与隐藏款</span>
                </button>

                <button
                  type="button"
                  onClick={() => {
                    soundFX.playPop();
                    setAlbumOpen(true);
                  }}
                  className="min-h-[40px] sm:min-h-[44px] px-2.5 sm:px-3.5 py-1.5 rounded-2xl bg-[#FFFDF9]/95 border-2 border-[#FFD6E0] hover:bg-[#FFF0F4] text-[#5C2D42] font-bold text-xs sm:text-sm shadow-sm flex items-center gap-1 cursor-pointer whitespace-nowrap shrink-0"
                >
                  <ImageIcon className="w-4 h-4 text-[#7CC6FE]" />
                  <span>相册 ({progress.savedPostcards.length})</span>
                </button>
              </div>

              {/* Right group: Magic wand, Reset, Sound, PWA Install */}
              <div className="pointer-events-auto flex items-center gap-1.5 shrink-0">
                <button
                  type="button"
                  aria-label="魔法棒随机换装"
                  onClick={handleRandomize}
                  className="min-h-[40px] sm:min-h-[44px] px-2.5 sm:px-3 py-1.5 rounded-2xl bg-[#C3A6FF] hover:bg-[#AD8AF7] text-white font-bold text-xs sm:text-sm shadow-sm flex items-center gap-1.5 cursor-pointer whitespace-nowrap"
                >
                  <Wand2 className="w-4 h-4" />
                  <span className="hidden sm:inline">随机变身</span>
                </button>

                <button
                  type="button"
                  aria-label="恢复默认造型"
                  onClick={handleResetOutfit}
                  className="min-h-[40px] min-w-[40px] sm:min-h-[44px] sm:min-w-[44px] rounded-2xl bg-[#FFFDF9]/95 border-2 border-[#FFD6E0] text-[#7A4458] flex items-center justify-center shadow-sm cursor-pointer"
                >
                  <RotateCcw className="w-4 h-4" />
                </button>

                <button
                  type="button"
                  aria-label={isMuted ? '开启声音' : '关闭声音'}
                  onClick={handleToggleMute}
                  className="min-h-[40px] min-w-[40px] sm:min-h-[44px] sm:min-w-[44px] rounded-2xl bg-[#FFFDF9]/95 border-2 border-[#FFD6E0] text-[#7A4458] flex items-center justify-center shadow-sm cursor-pointer"
                >
                  {isMuted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
                </button>

                <PWAInstallButton />
              </div>
            </div>

            {/* Active Mission Helper Strip */}
            {activeMission && activeMissionEval && (
              <div className="absolute top-14 sm:top-16 left-3 right-3 z-20 pointer-events-none flex justify-center">
                <div className="pointer-events-auto max-w-xl w-full rounded-2xl bg-[#FFFDF9]/95 border-2 border-[#FF85A1] shadow-md px-3.5 py-2 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="text-xl shrink-0">{activeMission.icon}</span>
                    <div className="min-w-0">
                      <p className="text-xs font-extrabold text-[#5C2D42] truncate">
                        心愿：{activeMission.title} ({activeMissionEval.matchedCount}/
                        {activeMissionEval.totalCount})
                      </p>
                      <p className="text-[11px] font-semibold text-[#7A5866] truncate">
                        {activeMissionEval.passed
                          ? '全部准备好啦，点击去走秀领星星吧！'
                          : `提示：${activeMissionEval.missingLabels[0]}`}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    {activeMissionEval.passed ? (
                      <button
                        type="button"
                        onClick={() => handleCompleteMission(activeMission)}
                        className="min-h-[40px] px-3.5 py-1.5 rounded-xl bg-[#FF7597] text-white font-extrabold text-xs flex items-center gap-1 shadow-sm cursor-pointer"
                      >
                        <Check className="w-4 h-4" />
                        <span>去走秀领奖!</span>
                      </button>
                    ) : (
                      <button
                        type="button"
                        onClick={() => soundFX.speakChinese(activeMission.speechText)}
                        className="min-h-[40px] px-3 py-1.5 rounded-xl bg-[#FFF0F4] text-[#7A4458] font-bold text-xs cursor-pointer"
                      >
                        再听一遍
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => setActiveMissionId(null)}
                      className="min-h-[40px] px-2.5 py-1.5 rounded-xl bg-[#F5EDF0] text-[#7A5866] font-bold text-xs cursor-pointer"
                    >
                      退出
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* Joyful Toast Notification */}
            {toastMsg && (
              <div className="absolute top-20 left-1/2 -translate-x-1/2 z-30 pointer-events-none">
                <div className="rounded-2xl bg-[#5C2D42] text-white px-4 py-2.5 text-sm font-bold shadow-lg whitespace-nowrap">
                  {toastMsg}
                </div>
              </div>
            )}

            {/* Bottom Stage Controls (Scenes, Poses, Camera, Hide Wardrobe) */}
            <div className="absolute bottom-2.5 left-2.5 right-2.5 z-20 pointer-events-none flex items-center justify-between gap-1.5">
              {/* Scene Switcher */}
              <div className="pointer-events-auto flex items-center gap-1 bg-[#FFFDF9]/95 border-2 border-[#FFD6E0] rounded-2xl p-1 shadow-sm overflow-x-auto dollhouse-scroll">
                {SCENE_THEMES.map((sc) => {
                  const active = sceneTheme === sc.id;
                  return (
                    <button
                      key={sc.id}
                      type="button"
                      aria-label={`场景 ${sc.name}`}
                      onClick={() => {
                        soundFX.playPop();
                        setSceneTheme(sc.id);
                      }}
                      className={`min-h-[36px] sm:min-h-[40px] px-2 sm:px-2.5 py-1 rounded-xl text-xs font-bold flex items-center gap-1 cursor-pointer whitespace-nowrap ${
                        active
                          ? 'bg-[#FF7597] text-white'
                          : 'text-[#6B4B59] hover:bg-[#FFF0F4]'
                      }`}
                    >
                      <span aria-hidden="true">{sc.icon}</span>
                      <span className="hidden sm:inline">{sc.name}</span>
                    </button>
                  );
                })}
              </div>

              {/* Poses, Photo & Zen Toggle */}
              <div className="pointer-events-auto flex items-center gap-1 shrink-0">
                <button
                  type="button"
                  aria-label="让娃娃跳舞"
                  onClick={() => {
                    soundFX.playDollGiggle();
                    setActivePose((prev) => (prev === 'dance' ? 'idle' : 'dance'));
                    viewportRef.current?.triggerCelebrationBurst('dance');
                  }}
                  className="min-h-[40px] sm:min-h-[44px] px-2.5 sm:px-3 py-1.5 rounded-2xl bg-[#FFFDF9]/95 border-2 border-[#FFD6E0] text-[#5C2D42] font-bold text-xs shadow-sm cursor-pointer whitespace-nowrap"
                >
                  💃 <span className="hidden sm:inline">跳舞</span>
                </button>

                <button
                  type="button"
                  aria-label="拍照存明信片"
                  onClick={handleTakePhoto}
                  className="min-h-[40px] sm:min-h-[44px] px-2.5 sm:px-3.5 py-1.5 rounded-2xl bg-[#FF7597] hover:bg-[#F25C78] text-white font-bold text-xs shadow-sm flex items-center gap-1 cursor-pointer whitespace-nowrap"
                >
                  <Camera className="w-4 h-4" />
                  <span className="hidden sm:inline">拍照</span>
                </button>

                <button
                  type="button"
                  aria-label={wardrobeHidden ? '展开衣橱' : '收起衣橱'}
                  onClick={() => {
                    soundFX.playPop();
                    setWardrobeHidden((v) => !v);
                  }}
                  className="min-h-[40px] sm:min-h-[44px] px-2.5 sm:px-3 py-1.5 rounded-2xl bg-[#FFFDF9]/95 border-2 border-[#FFD6E0] text-[#5C2D42] font-bold text-xs shadow-sm flex items-center gap-1 cursor-pointer whitespace-nowrap"
                >
                  {wardrobeHidden ? (
                    <>
                      <Eye className="w-4 h-4" />
                      <span>打开衣橱</span>
                    </>
                  ) : (
                    <>
                      <EyeOff className="w-4 h-4" />
                      <span className="hidden sm:inline">纯享展示</span>
                    </>
                  )}
                </button>
              </div>
            </div>
          </>
        )}
      </main>

      {/* Right/Bottom Toybox Wardrobe */}
      {gameState === 'playing' && !wardrobeHidden && (
        <div className="w-full md:w-[380px] lg:w-[440px] h-[47%] md:h-full shrink-0 z-20">
          <WardrobePanel
            activeCategory={activeCategory}
            onSelectCategory={(cat) => {
              soundFX.playPop();
              setActiveCategory(cat);
            }}
            outfit={visibleOutfit}
            unlockedItemIds={progress.unlockedItemIds}
            categories={sakuraMode ? WARDROBE_CATEGORIES.filter((cat) => SAKURA_CATEGORIES.includes(cat.id)) : undefined}
            itemIds={sakuraMode ? SAKURA_WEARABLE_IDS : undefined}
            showCustomization={!sakuraMode}
            starPoints={progress.starPoints}
            onEquipItem={handleEquipItem}
            onRequestUnlock={(item) => {
              soundFX.playPop();
              setUnlockCandidate(item);
            }}
            onChangeColor={handleChangeColor}
            onChangePattern={handleChangePattern}
            onChangeSkinTone={handleChangeSkinTone}
            onChangeExpression={handleChangeExpression}
            onToggleBlush={handleToggleBlush}
          />
        </div>
      )}

      {/* Dialogs */}
      <MissionsModal
        isOpen={missionsOpen}
        onClose={() => setMissionsOpen(false)}
        outfit={visibleOutfit}
        sceneTheme={sceneTheme}
        completedMissionIds={progress.completedMissionIds}
        activeMissionId={activeMissionId}
        onSelectActiveMission={(mission) => {
          soundFX.playPop();
          setActiveMissionId(mission.id);
          if (mission.recommendedScene) {
            setSceneTheme(mission.recommendedScene);
          }
          setMissionsOpen(false);
          soundFX.speakChinese(mission.speechText);
        }}
        onCompleteMission={handleCompleteMission}
        onSpeakText={(txt) => soundFX.speakChinese(txt)}
      />

      <CollectionModal
        isOpen={collectionOpen}
        initialTab={collectionTab}
        onClose={() => setCollectionOpen(false)}
        starPoints={progress.starPoints}
        unlockedStickerIds={progress.unlockedStickerIds}
        unlockedItemIds={progress.unlockedItemIds}
        onUnlockAndEquip={handleUnlockHiddenItem}
        hiddenItemIds={sakuraMode ? [] : undefined}
        onEquipHidden={(item) => {
          handleEquipItem(item);
          setCollectionOpen(false);
          setActiveCategory(item.category);
          viewportRef.current?.triggerCelebrationBurst('twirl');
        }}
      />

      <AlbumModal
        isOpen={albumOpen}
        onClose={() => setAlbumOpen(false)}
        postcards={progress.savedPostcards}
        onSnapNew={() => {
          setAlbumOpen(false);
          handleTakePhoto();
        }}
        onDeletePostcard={(id) => {
          soundFX.playPop();
          setProgress((prev) => deleteSavedPostcard(prev, id));
        }}
      />

      <UnlockModal
        item={unlockCandidate}
        starPoints={progress.starPoints}
        onClose={() => setUnlockCandidate(null)}
        onConfirmUnlock={handleUnlockHiddenItem}
        onOpenMissions={() => setMissionsOpen(true)}
      />

      <OfflineIndicator />
    </div>
  );
}
