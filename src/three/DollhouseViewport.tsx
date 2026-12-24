import React, { forwardRef, useEffect, useImperativeHandle, useRef } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import type { DollOutfit, DollPoseId, SceneThemeId } from '../game/types';
import { resolveProceduralFallbackOutfit } from '../game/sakuraWardrobe';
import { applyOutfitToRig, createDollRig, type DollRig } from './dollBuilder';
import { createDollhouseStage, type StageBundle } from './sceneStage';
import { loadSakuraCharacter, type SakuraCharacter } from './sakuraCharacter';

export type CharacterMode = 'sakura' | 'procedural';

export interface DollhouseViewportHandle {
  triggerCelebrationBurst: (pose?: DollPoseId) => void;
  captureSnapshot: () => string | null;
  resetCamera: () => void;
}

interface DollhouseViewportProps {
  outfit: DollOutfit;
  sceneTheme: SceneThemeId;
  activePose: DollPoseId;
  onDollTapped?: () => void;
  onCharacterMode?: (mode: CharacterMode) => void;
}

const CONFETTI_COUNT = 56;
const _dummy = new THREE.Object3D();
const _pointer = new THREE.Vector2();

interface ParticleState {
  active: boolean;
  life: number;
  maxLife: number;
  px: number;
  py: number;
  pz: number;
  vx: number;
  vy: number;
  vz: number;
  rx: number;
  ry: number;
  spin: number;
}

export const DollhouseViewport = forwardRef<DollhouseViewportHandle, DollhouseViewportProps>(
  function DollhouseViewport({ outfit, sceneTheme, activePose, onDollTapped, onCharacterMode }, ref) {
    const mountRef = useRef<HTMLDivElement | null>(null);
    const outfitRef = useRef(outfit);
    const themeRef = useRef(sceneTheme);
    const poseRef = useRef<DollPoseId>(activePose);
    const poseTimerRef = useRef(0);
    const onTappedRef = useRef(onDollTapped);
    const onCharacterModeRef = useRef(onCharacterMode);

    outfitRef.current = outfit;
    themeRef.current = sceneTheme;
    poseRef.current = activePose;
    onTappedRef.current = onDollTapped;
    onCharacterModeRef.current = onCharacterMode;

    const internalsRef = useRef<{
      renderer: THREE.WebGLRenderer;
      scene: THREE.Scene;
      camera: THREE.PerspectiveCamera;
      controls: OrbitControls;
      rig: DollRig | null;
      sakura: SakuraCharacter | null;
      stage: StageBundle;
      maxAnisotropy: number;
      triggerBurst: (pose?: DollPoseId) => void;
    } | null>(null);

    useImperativeHandle(
      ref,
      () => ({
        triggerCelebrationBurst: (pose = 'jump') => {
          internalsRef.current?.triggerBurst(pose);
        },
        captureSnapshot: () => {
          const inst = internalsRef.current;
          if (!inst) return null;
          inst.controls.update();
          inst.renderer.render(inst.scene, inst.camera);
          return inst.renderer.domElement.toDataURL('image/png');
        },
        resetCamera: () => {
          const inst = internalsRef.current;
          if (!inst) return;
          const isPortrait = inst.camera.aspect < 0.9;
          inst.camera.position.set(0, isPortrait ? 1.32 : 1.34, isPortrait ? 4.65 : 4.05);
          inst.controls.target.set(0, isPortrait ? 1.06 : 1.04, 0);
          inst.controls.update();
        },
      }),
      []
    );

    // Sync outfit updates without recreating WebGL context
    useEffect(() => {
      const inst = internalsRef.current;
      if (!inst) return;
      if (inst.sakura) {
        inst.sakura.applyOutfit(outfit);
        inst.sakura.root.scale.set(1.04, 0.96, 1.04);
      } else if (inst.rig) {
        applyOutfitToRig(inst.rig, resolveProceduralFallbackOutfit(outfit), inst.maxAnisotropy);
        inst.rig.root.scale.set(1.04, 0.96, 1.04);
      }
    }, [outfit]);

    // Sync scene theme updates
    useEffect(() => {
      const inst = internalsRef.current;
      if (!inst) return;
      inst.stage.applyTheme(sceneTheme, inst.scene);
    }, [sceneTheme]);

    // Sync requested pose
    useEffect(() => {
      poseTimerRef.current = activePose === 'idle' ? 0 : 2.2;
    }, [activePose]);

    useEffect(() => {
      const container = mountRef.current;
      if (!container) return;

      const isSoftwareGl = (() => {
        const probeCanvas = document.createElement('canvas');
        const gl = probeCanvas.getContext('webgl2');
        if (!gl) return true;
        const ext = gl.getExtension('WEBGL_debug_renderer_info');
        const param = ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER;
        const gpu = String(gl.getParameter(param));
        gl.getExtension('WEBGL_lose_context')?.loseContext();
        return /SwiftShader|llvmpipe|softpipe|Software|Basic Render/i.test(gpu);
      })();

      const width = Math.max(container.clientWidth, 320);
      const height = Math.max(container.clientHeight, 320);

      const renderer = new THREE.WebGLRenderer({
        antialias: !isSoftwareGl,
        powerPreference: 'high-performance',
        preserveDrawingBuffer: false,
      });
      renderer.setSize(width, height);
      renderer.setPixelRatio(isSoftwareGl ? 1 : Math.min(window.devicePixelRatio, 2));
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.04;
      renderer.shadowMap.enabled = !isSoftwareGl;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      renderer.domElement.style.display = 'block';
      renderer.domElement.style.width = '100%';
      renderer.domElement.style.height = '100%';
      renderer.domElement.style.touchAction = 'none';

      container.innerHTML = '';
      container.appendChild(renderer.domElement);

      const scene = new THREE.Scene();
      const pmrem = new THREE.PMREMGenerator(renderer);
      scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
      scene.environmentIntensity = 0.48;
      pmrem.dispose();

      const aspect = width / height;
      const isPortrait = aspect < 0.9;
      const camera = new THREE.PerspectiveCamera(35, aspect, 0.1, 45);
      camera.position.set(0, isPortrait ? 1.32 : 1.34, isPortrait ? 4.65 : 4.05);

      const controls = new OrbitControls(camera, renderer.domElement);
      controls.target.set(0, isPortrait ? 1.06 : 1.04, 0);
      controls.enablePan = false;
      controls.enableDamping = !isSoftwareGl;
      controls.dampingFactor = 0.08;
      controls.minDistance = 2.1;
      controls.maxDistance = 5.8;
      controls.minPolarAngle = Math.PI * 0.22;
      controls.maxPolarAngle = Math.PI * 0.56;
      controls.update();

      // Luminous pastel Miracle Nikki studio lighting
      const hemi = new THREE.HemisphereLight('#FFFDF9', '#EADCF0', 0.86);
      scene.add(hemi);

      const keyLight = new THREE.DirectionalLight('#FFF8F2', 1.06);
      keyLight.position.set(2.4, 4.6, 4.4);
      if (!isSoftwareGl) {
        keyLight.castShadow = true;
        keyLight.shadow.mapSize.set(1024, 1024);
        keyLight.shadow.camera.near = 0.5;
        keyLight.shadow.camera.far = 15;
        keyLight.shadow.camera.left = -2.5;
        keyLight.shadow.camera.right = 2.5;
        keyLight.shadow.camera.top = 3;
        keyLight.shadow.camera.bottom = -1;
        keyLight.shadow.bias = -0.0005;
        keyLight.shadow.normalBias = 0.02;
      }
      scene.add(keyLight);

      const fillLight = new THREE.DirectionalLight('#FFEAF2', 0.38);
      fillLight.position.set(-2.6, 2.2, 3.4);
      scene.add(fillLight);

      const rimLight = new THREE.DirectionalLight('#DCF0FF', 0.48);
      rimLight.position.set(-2.8, 3.4, -3.6);
      scene.add(rimLight);

      const maxAnisotropy = Math.min(renderer.capabilities.getMaxAnisotropy(), 4);
      const stage = createDollhouseStage();
      scene.add(stage.group);
      stage.applyTheme(themeRef.current, scene);

      let rig: DollRig | null = null;
      let sakura: SakuraCharacter | null = null;

      // Pooled 3D confetti InstancedMesh (zero GC)
      const confettiGeo = new THREE.BoxGeometry(0.08, 0.08, 0.015);
      const confettiMat = new THREE.MeshStandardMaterial({
        color: '#FFFFFF',
        roughness: 0.35,
        metalness: 0.15,
      });
      const confettiMesh = new THREE.InstancedMesh(confettiGeo, confettiMat, CONFETTI_COUNT);
      confettiMesh.frustumCulled = false;
      const palette = ['#FF85A1', '#FFE082', '#8CE0C5', '#7CC6FE', '#C3A6FF', '#FF9E6D'];
      const colorHelper = new THREE.Color();
      for (let i = 0; i < CONFETTI_COUNT; i++) {
        colorHelper.set(palette[i % palette.length]);
        confettiMesh.setColorAt(i, colorHelper);
        _dummy.scale.setScalar(0);
        _dummy.updateMatrix();
        confettiMesh.setMatrixAt(i, _dummy.matrix);
      }
      if (confettiMesh.instanceColor) confettiMesh.instanceColor.needsUpdate = true;
      confettiMesh.instanceMatrix.needsUpdate = true;
      scene.add(confettiMesh);

      const particles: ParticleState[] = Array.from({ length: CONFETTI_COUNT }, () => ({
        active: false,
        life: 0,
        maxLife: 1.6,
        px: 0,
        py: 0,
        pz: 0,
        vx: 0,
        vy: 0,
        vz: 0,
        rx: 0,
        ry: 0,
        spin: 0,
      }));

      const triggerBurst = (pose: DollPoseId = 'jump') => {
        poseRef.current = pose;
        poseTimerRef.current = 2.4;
        for (let i = 0; i < CONFETTI_COUNT; i++) {
          const p = particles[i];
          const angle = Math.random() * Math.PI * 2;
          const speed = 1.1 + Math.random() * 1.9;
          p.active = true;
          p.life = 0;
          p.maxLife = 1.3 + Math.random() * 0.7;
          p.px = (Math.random() - 0.5) * 0.35;
          p.py = 1.3 + Math.random() * 0.55;
          p.pz = (Math.random() - 0.5) * 0.35;
          p.vx = Math.cos(angle) * speed;
          p.vy = 1.6 + Math.random() * 2.2;
          p.vz = Math.sin(angle) * speed;
          p.rx = Math.random() * Math.PI;
          p.ry = Math.random() * Math.PI;
          p.spin = (Math.random() - 0.5) * 10;
        }
      };

      internalsRef.current = {
        renderer,
        scene,
        camera,
        controls,
        rig,
        sakura,
        stage,
        maxAnisotropy,
        triggerBurst,
      };

      if (!isSoftwareGl) {
        renderer.compile(scene, camera);
      }

      // Raycast tap on doll
      const raycaster = new THREE.Raycaster();
      let downX = 0;
      let downY = 0;

      const onPointerDown = (e: PointerEvent) => {
        downX = e.clientX;
        downY = e.clientY;
      };

      const onPointerUp = (e: PointerEvent) => {
        const dist = Math.hypot(e.clientX - downX, e.clientY - downY);
        if (dist > 8) return;
        const rect = renderer.domElement.getBoundingClientRect();
        _pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
        _pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
        raycaster.setFromCamera(_pointer, camera);
        const hits = raycaster.intersectObjects(sakura?.hitMeshes ?? rig?.hitMeshes ?? [], false);
        if (hits.length > 0) {
          const quickPoses: DollPoseId[] = ['wave', 'twirl', 'jump', 'dance'];
          const nextPose = quickPoses[Math.floor(Math.random() * quickPoses.length)];
          triggerBurst(nextPose);
          onTappedRef.current?.();
        }
      };

      renderer.domElement.addEventListener('pointerdown', onPointerDown);
      renderer.domElement.addEventListener('pointerup', onPointerUp);

      // Resize observer for iPad / mobile orientation & wardrobe hide/show
      const resizeObserver = new ResizeObserver((entries) => {
        const entry = entries[0];
        if (!entry) return;
        const w = Math.max(entry.contentRect.width, 100);
        const h = Math.max(entry.contentRect.height, 100);
        const nextAspect = w / h;
        const portrait = nextAspect < 0.9;
        camera.aspect = nextAspect;
        camera.updateProjectionMatrix();
        if (portrait && camera.position.z < 4.35) {
          camera.position.set(0, 1.32, 4.65);
          controls.target.set(0, 1.06, 0);
          controls.update();
        } else if (!portrait && camera.position.z > 4.4) {
          camera.position.set(0, 1.34, 4.05);
          controls.target.set(0, 1.04, 0);
          controls.update();
        }
        renderer.setSize(w, h);
      });
      resizeObserver.observe(container);

      let disposed = false;
      let frameId = 0;
      let lastTime = performance.now();
      let elapsed = 0;

      const afterDraw = (cb: () => void) => {
        const gl = renderer.getContext() as WebGL2RenderingContext;
        const sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
        gl.flush();
        const poll = () => {
          if (disposed) {
            if (sync) gl.deleteSync(sync);
            return;
          }
          const state = sync && gl.getSyncParameter(sync, gl.SYNC_STATUS);
          if (state === gl.UNSIGNALED) {
            frameId = window.setTimeout(poll, 5);
          } else {
            if (sync) gl.deleteSync(sync);
            frameId = window.setTimeout(cb, 80);
          }
        };
        frameId = window.setTimeout(poll, 5);
      };

      const tick = () => {
        if (disposed) return;
        const now = performance.now();
        const dt = Math.min((now - lastTime) / 1000, 0.05);
        lastTime = now;
        elapsed += dt;

        const actorRoot = sakura?.root ?? rig?.root;
        if (actorRoot) {
          actorRoot.scale.x = THREE.MathUtils.damp(actorRoot.scale.x, 1, 10, dt);
          actorRoot.scale.y = THREE.MathUtils.damp(actorRoot.scale.y, 1, 10, dt);
          actorRoot.scale.z = THREE.MathUtils.damp(actorRoot.scale.z, 1, 10, dt);
        }

        if (poseTimerRef.current > 0) {
          poseTimerRef.current = Math.max(0, poseTimerRef.current - dt);
          if (poseTimerRef.current === 0) {
            poseRef.current = 'idle';
          }
        }

        const p = poseRef.current;
        if (sakura) {
          sakura.update(elapsed, p);
        } else if (rig) {
        // Graceful anime fashion-doll idle posture
        let rootY = Math.sin(elapsed * 2.1) * 0.01;
        let rootRotY = 0.08 + Math.sin(elapsed * 0.75) * 0.06;
        let headTiltZ = 0.04 + Math.sin(elapsed * 1.3) * 0.04;
        let headNodX = Math.sin(elapsed * 1.9) * 0.02;
        let leftArmZ = -0.39 - Math.sin(elapsed * 2.1) * 0.025;
        let rightArmZ = 0.39 + Math.sin(elapsed * 2.1) * 0.025;
        let leftElbowX = -0.26 - Math.sin(elapsed * 1.7) * 0.04;
        let rightElbowX = -0.42 - Math.cos(elapsed * 1.7) * 0.05;
        let leftLegX = 0;
        let rightLegX = 0;

        if (p === 'wave') {
          rightArmZ = 2.15 + Math.sin(elapsed * 11) * 0.26;
          rightElbowX = -0.35 + Math.cos(elapsed * 11) * 0.15;
          headTiltZ = 0.14;
        } else if (p === 'twirl') {
          rootRotY = elapsed * 5.2;
          leftArmZ = -0.95;
          rightArmZ = 0.95;
          leftElbowX = -0.5;
          rightElbowX = -0.5;
        } else if (p === 'jump') {
          rootY = Math.abs(Math.sin(elapsed * 5.5)) * 0.34;
          leftArmZ = -1.25 - Math.sin(elapsed * 5.5) * 0.35;
          rightArmZ = 1.25 + Math.sin(elapsed * 5.5) * 0.35;
          leftElbowX = -0.3;
          rightElbowX = -0.3;
        } else if (p === 'dance') {
          rootY = Math.abs(Math.sin(elapsed * 6.5)) * 0.14;
          rootRotY = Math.sin(elapsed * 3.25) * 0.42;
          leftArmZ = -0.75 - Math.sin(elapsed * 6.5) * 0.52;
          rightArmZ = 0.75 - Math.sin(elapsed * 6.5) * 0.52;
          leftElbowX = -0.45 + Math.sin(elapsed * 6.5) * 0.25;
          rightElbowX = -0.45 - Math.sin(elapsed * 6.5) * 0.25;
          leftLegX = Math.sin(elapsed * 6.5) * 0.22;
          rightLegX = -Math.sin(elapsed * 6.5) * 0.22;
        }

        // Natural periodic eye blinking every ~3.4 seconds
        const blinkPhase = elapsed % 3.4;
        const isBlinking = blinkPhase > 3.22 && blinkPhase < 3.36;
        for (const lid of rig.blinkLids) {
          lid.visible = isBlinking;
          if (isBlinking) {
            const t = Math.sin(((blinkPhase - 3.22) / 0.14) * Math.PI);
            lid.scale.y = 0.2 + t * 0.95;
          }
        }

        rig.root.position.y = THREE.MathUtils.damp(rig.root.position.y, rootY, 10, dt);
        if (p === 'twirl') {
          rig.root.rotation.y += dt * 6.2;
        } else {
          rig.root.rotation.y = THREE.MathUtils.damp(rig.root.rotation.y, rootRotY, 8, dt);
        }
        rig.headGroup.rotation.z = THREE.MathUtils.damp(rig.headGroup.rotation.z, headTiltZ, 8, dt);
        rig.headGroup.rotation.x = THREE.MathUtils.damp(rig.headGroup.rotation.x, headNodX, 8, dt);
        rig.leftArmPivot.rotation.z = THREE.MathUtils.damp(rig.leftArmPivot.rotation.z, leftArmZ, 10, dt);
        rig.rightArmPivot.rotation.z = THREE.MathUtils.damp(rig.rightArmPivot.rotation.z, rightArmZ, 10, dt);
        rig.leftElbowPivot.rotation.x = THREE.MathUtils.damp(rig.leftElbowPivot.rotation.x, leftElbowX, 10, dt);
        rig.rightElbowPivot.rotation.x = THREE.MathUtils.damp(rig.rightElbowPivot.rotation.x, rightElbowX, 10, dt);
        rig.leftLegPivot.rotation.x = THREE.MathUtils.damp(rig.leftLegPivot.rotation.x, leftLegX, 10, dt);
        rig.rightLegPivot.rotation.x = THREE.MathUtils.damp(rig.rightLegPivot.rotation.x, rightLegX, 10, dt);
        }

        // Update pooled confetti particles
        let anyParticleUpdated = false;
        for (let i = 0; i < CONFETTI_COUNT; i++) {
          const pt = particles[i];
          if (!pt.active) continue;
          anyParticleUpdated = true;
          pt.life += dt;
          if (pt.life >= pt.maxLife) {
            pt.active = false;
            _dummy.scale.setScalar(0);
          } else {
            pt.vy -= 4.2 * dt;
            pt.px += pt.vx * dt;
            pt.py += pt.vy * dt;
            pt.pz += pt.vz * dt;
            pt.rx += pt.spin * dt;
            pt.ry += pt.spin * 0.7 * dt;
            const fade = 1 - pt.life / pt.maxLife;
            _dummy.position.set(pt.px, Math.max(0.02, pt.py), pt.pz);
            _dummy.rotation.set(pt.rx, pt.ry, 0);
            _dummy.scale.setScalar(fade);
          }
          _dummy.updateMatrix();
          confettiMesh.setMatrixAt(i, _dummy.matrix);
        }
        if (anyParticleUpdated) {
          confettiMesh.instanceMatrix.needsUpdate = true;
        }

        controls.update();
        renderer.render(scene, camera);

        if (isSoftwareGl) {
          afterDraw(tick);
        } else {
          frameId = requestAnimationFrame(tick);
        }
      };

      const mountCharacter = async () => {
        const forceFallback = new URLSearchParams(window.location.search).get('sakuraFallback') === '1';
        if (!forceFallback) {
          try {
            const loaded = await loadSakuraCharacter(outfitRef.current, !isSoftwareGl);
            if (disposed) {
              loaded.dispose();
              return;
            }
            sakura = loaded;
            loaded.applyOutfit(outfitRef.current);
            scene.add(loaded.root);
            if (internalsRef.current) internalsRef.current.sakura = loaded;
            onCharacterModeRef.current?.('sakura');
            return;
          } catch (error) {
            console.error('[sakura] 模型加载失败，回到程序化角色', error);
          }
        }
        if (disposed) return;
        const fallback = createDollRig(resolveProceduralFallbackOutfit(outfitRef.current), maxAnisotropy);
        rig = fallback;
        scene.add(fallback.root);
        if (internalsRef.current) internalsRef.current.rig = fallback;
        onCharacterModeRef.current?.('procedural');
      };
      void mountCharacter();

      if (isSoftwareGl) {
        renderer.render(scene, camera);
        afterDraw(tick);
      } else {
        frameId = requestAnimationFrame(tick);
      }

      return () => {
        disposed = true;
        cancelAnimationFrame(frameId);
        clearTimeout(frameId);
        resizeObserver.disconnect();
        renderer.domElement.removeEventListener('pointerdown', onPointerDown);
        renderer.domElement.removeEventListener('pointerup', onPointerUp);
        controls.dispose();
        confettiGeo.dispose();
        confettiMat.dispose();
        renderer.dispose();
        sakura?.dispose();
        internalsRef.current = null;
      };
    }, []);

    return (
      <div
        ref={mountRef}
        data-testid="dollhouse-3d-canvas"
        className="w-full h-full relative select-none"
      />
    );
  }
);
