import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import wardrobeModelUrl from '../../assets/preview/wardrobe/sakura-dress.glb?url';

type DressId = 'sakura' | 'alt' | 'none';
type HairId = 'default' | 'alt' | 'none';
type ShoesId = 'default' | 'alt' | 'none';
type PoseId = 'breath' | 'wave' | 'twirl' | 'jump';

const clothingMaterials = new Set([
  '樱粉绸缎', '樱粉丝绸', '玫瑰缎带', '花瓣里衬', '香草蕾丝', '杏仁纱', '淡金绣线',
  '换装试穿 · 薄荷', '换装试穿 · 奶油', '换装试穿 · 薄荷结',
]);
const hairMaterials = new Set(['巧克力栗', '巧克力栗素发', '焦糖发束', '铜棕发丝', '栗色卷尾', '栗色绞束', '心愿 · 短发丝', '心愿 · 短发亮']);
const stage = document.querySelector<HTMLElement>('#stage')!;
const output = document.querySelector('output')!;
const status = document.querySelector<HTMLElement>('#status')!;
const blinkButton = document.querySelector<HTMLButtonElement>('#blink')!;
const flowerButton = document.querySelector<HTMLButtonElement>('#flower')!;
const headwearButton = document.querySelector<HTMLButtonElement>('#headwear')!;
const restoreButton = document.querySelector<HTMLButtonElement>('#restore')!;
const views = document.querySelectorAll<HTMLButtonElement>('[data-view]');
const poses = document.querySelectorAll<HTMLButtonElement>('[data-pose]');
const angles = { front: 0, side: Math.PI / 2, back: Math.PI, face: 0 };
let view: keyof typeof angles = 'front';
let pose: PoseId = 'breath';
let poseStarted = 0;

const outfit = {
  dress: 'sakura' as DressId,
  hair: 'default' as HairId,
  shoes: 'default' as ShoesId,
  headwear: true,
  flower: false,
};

function materialsOf(object: THREE.Mesh) {
  return (Array.isArray(object.material) ? object.material : [object.material]) as THREE.MeshStandardMaterial[];
}

function tunePreviewMaterial(material: THREE.MeshStandardMaterial) {
  if (clothingMaterials.has(material.name)) {
    if (material.name === '樱粉绸缎' || material.name === '樱粉丝绸') material.roughness = 0.34;
    return;
  }
  if (hairMaterials.has(material.name)) {
    material.roughness = Math.max(0.44, material.roughness - 0.035);
    material.envMapIntensity = 0.78;
  } else if (material.name === '覆盆子漆皮' || material.name === '换装试穿 · 便鞋') {
    material.roughness = 0.3;
    material.envMapIntensity = 0.62;
  }
}

function createFlowerAccessory() {
  const mount = new THREE.Group();
  mount.name = 'sakuraDressFlower';
  const stem = new THREE.Mesh(
    new THREE.CylinderGeometry(0.009, 0.011, 0.23, 12),
    new THREE.MeshStandardMaterial({ color: 0x78a86e, roughness: 0.7 }),
  );
  stem.position.y = 0.095;
  mount.add(stem);
  const flower = new THREE.Group();
  flower.position.y = 0.21;
  flower.rotation.x = -0.5;
  flower.scale.setScalar(0.8);
  mount.add(flower);
  for (let index = 0; index < 5; index += 1) {
    const petal = new THREE.Mesh(
      new THREE.SphereGeometry(0.075, 16, 10),
      new THREE.MeshStandardMaterial({ color: 0xffb7c9, roughness: 0.55 }),
    );
    const angle = index * Math.PI * 2 / 5;
    petal.position.set(Math.cos(angle) * 0.075, Math.sin(angle) * 0.075, 0);
    petal.scale.set(1, 0.76, 0.38);
    flower.add(petal);
  }
  const center = new THREE.Mesh(
    new THREE.SphereGeometry(0.035, 12, 8),
    new THREE.MeshStandardMaterial({ color: 0xffc45e, roughness: 0.35, metalness: 0.15 }),
  );
  flower.add(center);
  return mount;
}

function setupBlink(face: THREE.MeshStandardMaterial) {
  const blink = { value: 0 };
  face.onBeforeCompile = shader => {
    shader.uniforms.sakuraBlink = blink;
    shader.fragmentShader = `uniform float sakuraBlink;\n${shader.fragmentShader}`.replace(
      '#include <map_fragment>',
      `#include <map_fragment>
      if (sakuraBlink > 0.0) {
        float x = abs(vMapUv.x * 224.0 - 112.0);
        float y = vMapUv.y * 240.0;
        float aa = max(0.35, fwidth(y)*0.55);
        if (x > 15.0 && x < 80.0 && y > 121.0 && y < 179.0) {
          vec3 topSkin = textureLod(map, vec2(vMapUv.x, 121.0 / 240.0), 0.0).rgb;
          vec3 bottomSkin = textureLod(map, vec2(vMapUv.x, 176.75 / 240.0), 0.0).rgb;
          vec3 skin = mix(topSkin, bottomSkin, smoothstep(121.0, 178.0, y));
          float u = (x - 44.0) / 22.0;
          float arch = sqrt(max(0.0, 1.0 - u*u));
          float mid = 156.0 - 3.0*u;
          float shut = mid + 6.0 - 6.0*u*u;
          float upper = mix(mid - 22.0*arch, shut, sakuraBlink);
          float lower = mix(mid + 19.0*arch, shut, sakuraBlink);
          float opening = min(min(y-upper, lower-y), 22.0-abs(x-44.0));
          float eye = smoothstep(-aa, aa, opening) * (1.0-smoothstep(0.92, 1.0, sakuraBlink));
          float edge = min(min(x-15.0, 80.0-x), min(y-121.0, 179.0-y));
          float mask = smoothstep(0.0, 3.0, edge) * smoothstep(0.0, 0.14, sakuraBlink);
          vec3 lid = mix(skin, diffuseColor.rgb, eye);
          float lash = min(0.65 + 1.35*arch - abs(y-upper), 22.0-abs(x-44.0));
          for (int i = 0; i < 3; i++) {
            float start = 0.56 + float(i)*0.18;
            float t = clamp((u-start)/0.34, 0.0, 1.0);
            float base = 156.0-3.0*start + mix(-22.0*sqrt(1.0-start*start), 6.0-6.0*start*start, sakuraBlink);
            float flick = 1.35*(1.0-t) - abs(y-base+7.0*t*t);
            lash = max(lash, min(flick, 22.0*min(u-start, start+0.34-u)));
          }
          lid = mix(lid, vec3(0.056, 0.010, 0.019), smoothstep(-aa, aa, lash));
          diffuseColor.rgb = mix(diffuseColor.rgb, lid, mask);
        }
      }`,
    );
  };
  return blink;
}

function requireNode(root: THREE.Object3D, name: string) {
  const node = root.getObjectByName(name);
  if (!node) throw new Error(`缺少节点 ${name}`);
  return node;
}

function hasSkinnedMesh(root: THREE.Object3D) {
  let found = false;
  root.traverse(object => {
    if (object instanceof THREE.SkinnedMesh) found = true;
  });
  return found;
}

function setPressed(selector: string, value: string) {
  document.querySelectorAll<HTMLButtonElement>(selector).forEach(button => {
    const key = selector.includes('dress') ? button.dataset.dress
      : selector.includes('hair') ? button.dataset.hair
        : button.dataset.shoes;
    button.setAttribute('aria-pressed', String(key === value));
  });
}

function describeOutfit() {
  const dress = outfit.dress === 'sakura' ? '樱花裙' : outfit.dress === 'alt' ? '薄荷裙' : '未穿裙子';
  const hair = outfit.hair === 'default' ? '双马尾' : outfit.hair === 'alt' ? '短发' : '未戴头发';
  const shoes = outfit.shoes === 'default' ? '玛丽珍' : outfit.shoes === 'alt' ? '便鞋' : '未穿鞋子';
  const crown = outfit.headwear ? '花冠' : '无花冠';
  const hand = outfit.flower ? '花束' : '空手';
  const action = pose === 'breath' ? '呼吸' : pose === 'wave' ? '挥手' : pose === 'twirl' ? '转圈' : '跳跃';
  return `当前：${dress} · ${hair} · ${crown} · ${shoes} · ${hand} · ${action}`;
}

const animatedBones = ['hips', 'torso', 'head', 'leftArm', 'rightArm', 'leftElbow', 'rightElbow'] as const;
const worldX = new THREE.Vector3(1, 0, 0);
const worldY = new THREE.Vector3(0, 1, 0);
const worldZ = new THREE.Vector3(0, 0, 1);

type BoneRest = {
  position: THREE.Vector3;
  quaternion: THREE.Quaternion;
  scale: THREE.Vector3;
};

function requireBone(root: THREE.Object3D, name: string) {
  const node = requireNode(root, name);
  if (!(node instanceof THREE.Bone)) throw new Error(`节点 ${name} 不是骨骼`);
  return node;
}

function captureRest(bones: Record<(typeof animatedBones)[number], THREE.Bone>) {
  const rest = new Map<string, BoneRest>();
  for (const name of animatedBones) {
    const bone = bones[name];
    rest.set(name, {
      position: bone.position.clone(),
      quaternion: bone.quaternion.clone(),
      scale: bone.scale.clone(),
    });
  }
  return rest;
}

function restoreRest(bones: Record<(typeof animatedBones)[number], THREE.Bone>, rest: Map<string, BoneRest>) {
  for (const name of animatedBones) {
    const bone = bones[name];
    const saved = rest.get(name);
    if (!saved) continue;
    bone.position.copy(saved.position);
    bone.quaternion.copy(saved.quaternion);
    bone.scale.copy(saved.scale);
  }
}

function rotateWorld(bone: THREE.Bone, axis: THREE.Vector3, angle: number) {
  bone.updateWorldMatrix(true, false);
  bone.rotateOnWorldAxis(axis, angle);
}

async function preview() {
  const renderer = new THREE.WebGLRenderer({ canvas: document.querySelector('canvas')!, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setClearColor(0xdef3ea);
  renderer.toneMapping = THREE.NeutralToneMapping;
  const scene = new THREE.Scene();
  const studio = new RoomEnvironment();
  const generator = new THREE.PMREMGenerator(renderer);
  const environment = generator.fromScene(studio, 0.06);
  scene.environment = environment.texture;
  scene.environmentIntensity = 0.72;
  generator.dispose();
  studio.dispose();
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.01, 20);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enablePan = false;
  controls.minZoom = 0.65;
  controls.maxZoom = 5;
  controls.minPolarAngle = Math.PI / 4;
  controls.maxPolarAngle = 3 * Math.PI / 4;
  const render = () => renderer.render(scene, camera);
  controls.addEventListener('change', render);

  scene.add(new THREE.HemisphereLight(0xfff6ff, 0xffe6ec, 1.05));
  scene.add(new THREE.AmbientLight(0xfff7f1, 0.16));
  function softbox(color: number, intensity: number, position: [number, number, number]) {
    const light = new THREE.DirectionalLight(color, intensity);
    light.position.set(...position);
    scene.add(light);
  }
  softbox(0xfff1df, 2.08, [-3, 5, 5]);
  softbox(0xffedf5, 0.75, [4, 1, 4]);
  softbox(0xffdebe, 2.35, [3, 3, -4]);
  softbox(0xffefe9, 1.65, [-4, 1, -3]);

  function resize() {
    const width = stage.clientWidth;
    const height = stage.clientHeight;
    if (!width || !height) return;
    const aspect = width / height;
    const close = view === 'face';
    const frame = (close ? 0.768 : 2.144) * Math.max(1, (close ? 1 : 2 / 3) / aspect);
    camera.right = frame * aspect / 2;
    camera.left = -camera.right;
    camera.top = frame / 2;
    camera.bottom = -camera.top;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
    render();
  }

  function reset() {
    const angle = angles[view];
    const center = view === 'face' ? 1.632 : 0.988;
    controls.target.set(0, center, 0);
    camera.position.set(5 * Math.sin(angle), center, 5 * Math.cos(angle));
    camera.zoom = 1;
    controls.update();
    resize();
  }

  views.forEach(button => {
    button.onclick = () => {
      view = button.dataset.view as keyof typeof angles;
      views.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
      reset();
    };
  });
  const observer = new ResizeObserver(resize);
  observer.observe(stage);
  reset();

  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const loadStarted = performance.now();
  const model = await loader.loadAsync(wardrobeModelUrl);
  const loadMs = performance.now() - loadStarted;
  const nodes = {
    dressSakura: requireNode(model.scene, 'DressSakura'),
    dressAlt: requireNode(model.scene, 'DressAlt'),
    hair: requireNode(model.scene, 'Hair'),
    hairAlt: requireNode(model.scene, 'HairAlt'),
    headwear: requireNode(model.scene, 'Headwear'),
    shoes: requireNode(model.scene, 'Shoes'),
    shoesAlt: requireNode(model.scene, 'ShoesAlt'),
    handMount: requireNode(model.scene, 'HandMount'),
    handR: requireBone(model.scene, 'handR'),
    hips: requireBone(model.scene, 'hips'),
    torso: requireBone(model.scene, 'torso'),
    head: requireBone(model.scene, 'head'),
    leftArm: requireBone(model.scene, 'leftArm'),
    rightArm: requireBone(model.scene, 'rightArm'),
    leftElbow: requireBone(model.scene, 'leftElbow'),
    rightElbow: requireBone(model.scene, 'rightElbow'),
    body: requireNode(model.scene, 'Body'),
    face: requireNode(model.scene, 'Face'),
  };
  if (!hasSkinnedMesh(nodes.body) || !hasSkinnedMesh(nodes.dressSakura) || !hasSkinnedMesh(nodes.hair)) {
    throw new Error('换装模型还没有蒙皮');
  }
  const rest = captureRest(nodes);

  let blink: THREE.IUniform<number> | undefined;
  model.scene.traverse(object => {
    if (!(object instanceof THREE.Mesh)) return;
    for (const material of materialsOf(object)) {
      tunePreviewMaterial(material);
      if (material.name === '手绘 · 莓果眼与腮红' && material.map) blink = setupBlink(material);
      if (material.metalness > 0.4) material.envMapIntensity = 1.5;
    }
  });

  const flower = createFlowerAccessory();
  nodes.handR.add(flower);
  nodes.handR.updateWorldMatrix(true, false);
  const palm = nodes.handMount.getWorldPosition(new THREE.Vector3());
  flower.position.copy(nodes.handR.worldToLocal(palm));
  flower.quaternion.copy(nodes.handR.getWorldQuaternion(new THREE.Quaternion()).invert());
  scene.add(model.scene);

  function applyPose(now: number) {
    restoreRest(nodes, rest);
    const elapsed = now / 1000;
    const breath = Math.sin(elapsed * 2.1);
    nodes.torso.scale.set(1 + breath * 0.012, 1 + breath * 0.028, 1 + breath * 0.012);
    nodes.head.position.y += breath * 0.004;
    rotateWorld(nodes.head, worldZ, 0.03 + Math.sin(elapsed * 1.3) * 0.03);

    if (pose === 'wave') {
      const wave = Math.sin(elapsed * 10);
      rotateWorld(nodes.rightArm, worldX, -0.42);
      rotateWorld(nodes.rightArm, worldZ, 0.16);
      rotateWorld(nodes.rightElbow, worldX, -1.18 + wave * 0.22);
      rotateWorld(nodes.rightElbow, worldZ, wave * 0.28);
      rotateWorld(nodes.head, worldZ, 0.12);
    } else if (pose === 'twirl') {
      rotateWorld(nodes.hips, worldY, elapsed * 5.2);
      rotateWorld(nodes.leftArm, worldZ, -0.72);
      rotateWorld(nodes.rightArm, worldZ, 0.72);
      rotateWorld(nodes.leftElbow, worldX, -0.35);
      rotateWorld(nodes.rightElbow, worldX, -0.35);
    } else if (pose === 'jump') {
      nodes.hips.position.y += Math.abs(Math.sin(elapsed * 5.5)) * 0.16;
      rotateWorld(nodes.leftArm, worldZ, -0.85);
      rotateWorld(nodes.rightArm, worldZ, 0.85);
    }

    if (pose !== 'breath' && now - poseStarted > (pose === 'jump' ? 2400 : 2200)) {
      pose = 'breath';
      poses.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.pose === 'breath')));
      status.textContent = describeOutfit();
    }
  }

  function applyOutfit() {
    nodes.dressSakura.visible = outfit.dress === 'sakura';
    nodes.dressAlt.visible = outfit.dress === 'alt';
    nodes.hair.visible = outfit.hair === 'default';
    nodes.hairAlt.visible = outfit.hair === 'alt';
    nodes.headwear.visible = outfit.headwear;
    nodes.shoes.visible = outfit.shoes === 'default';
    nodes.shoesAlt.visible = outfit.shoes === 'alt';
    flower.visible = outfit.flower;
    setPressed('[data-dress]', outfit.dress);
    setPressed('[data-hair]', outfit.hair);
    setPressed('[data-shoes]', outfit.shoes);
    headwearButton.setAttribute('aria-pressed', String(outfit.headwear));
    flowerButton.setAttribute('aria-pressed', String(outfit.flower));
    status.textContent = describeOutfit();
  }

  document.querySelectorAll<HTMLButtonElement>('[data-dress]').forEach(button => {
    button.onclick = () => {
      outfit.dress = button.dataset.dress as DressId;
      applyOutfit();
    };
  });
  document.querySelectorAll<HTMLButtonElement>('[data-hair]').forEach(button => {
    button.onclick = () => {
      outfit.hair = button.dataset.hair as HairId;
      applyOutfit();
    };
  });
  document.querySelectorAll<HTMLButtonElement>('[data-shoes]').forEach(button => {
    button.onclick = () => {
      outfit.shoes = button.dataset.shoes as ShoesId;
      applyOutfit();
    };
  });
  headwearButton.onclick = () => {
    outfit.headwear = !outfit.headwear;
    applyOutfit();
  };
  flowerButton.onclick = () => {
    outfit.flower = !outfit.flower;
    applyOutfit();
  };
  restoreButton.onclick = () => {
    outfit.dress = 'sakura';
    outfit.hair = 'default';
    outfit.shoes = 'default';
    outfit.headwear = true;
    outfit.flower = false;
    pose = 'breath';
    poses.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.pose === 'breath')));
    applyOutfit();
  };
  poses.forEach(button => {
    button.onclick = () => {
      pose = button.dataset.pose as PoseId;
      poseStarted = performance.now();
      poses.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
      status.textContent = describeOutfit();
    };
  });

  blinkButton.disabled = !blink;
  let blinkFrame = 0;
  blinkButton.onclick = () => {
    if (!blink) return;
    const amount = blink;
    cancelAnimationFrame(blinkFrame);
    const start = performance.now();
    const animate = (now: number) => {
      const elapsed = now - start;
      amount.value = THREE.MathUtils.smoothstep(elapsed, 0, 145)
        - THREE.MathUtils.smoothstep(elapsed, 275, 480);
      if (elapsed >= 480) amount.value = 0;
      if (elapsed < 480) blinkFrame = requestAnimationFrame(animate);
    };
    blinkFrame = requestAnimationFrame(animate);
  };

  applyOutfit();
  output.hidden = true;
  poseStarted = performance.now();
  const tick = (now: number) => {
    applyPose(now);
    renderer.render(scene, camera);
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  const info = renderer.info.render;
  console.info('[sakura-dress]', {
    model: wardrobeModelUrl,
    loadMs: Math.round(loadMs),
    calls: info.calls,
    triangles: info.triangles,
    geometries: renderer.info.memory.geometries,
    textures: renderer.info.memory.textures,
    nodes: Object.keys(nodes),
    skinned: hasSkinnedMesh(nodes.body) && hasSkinnedMesh(nodes.dressSakura),
    flowerParent: flower.parent?.name,
  });
}

preview().catch(error => {
  output.textContent = '模型加载失败，请检查浏览器的 WebGL 支持或刷新重试。';
  console.error(error);
});
