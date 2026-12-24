import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import type { DollOutfit, DollPoseId } from '../game/types';
import { resolveSakuraDisplayOutfit } from '../game/sakuraWardrobe';
import wardrobeModelUrl from '../../assets/preview/wardrobe/sakura-dress.glb?url';

const clothingMaterials = new Set([
  '樱粉绸缎', '樱粉丝绸', '玫瑰缎带', '花瓣里衬', '香草蕾丝', '杏仁纱', '淡金绣线',
  '换装试穿 · 薄荷', '换装试穿 · 奶油', '换装试穿 · 薄荷结',
  '心愿 · 草帽', '心愿 · 草帽丝带', '心愿 · 草帽结', '心愿 · 奶油滚边',
  '心愿 · 雨衣', '心愿 · 雨衣领', '心愿 · 睡衣', '心愿 · 睡衣边',
  '心愿 · 运动鞋', '心愿 · 鞋底', '心愿 · 鞋带', '心愿 · 鞋侧条',
  '心愿 · 雨靴', '心愿 · 雨靴口', '心愿 · 拖鞋', '心愿 · 兔鼻',
  '心愿 · 火箭包', '心愿 · 火箭带', '心愿 · 魔法棒', '心愿 · 魔法结',
  '心愿 · 泰迪', '心愿 · 泰迪内衬', '心愿 · 泰迪结', '心愿 · 糖杆', '心愿 · 棒棒糖',
  '心愿 · 雨靴底', '心愿 · 火箭金属', '心愿 · 火箭焰', '心愿 · 魔法星',
  '换装试穿 · 便鞋底', '换装试穿 · 便鞋结',
]);
const hairMaterials = new Set(['巧克力栗', '巧克力栗素发', '焦糖发束', '铜棕发丝', '栗色卷尾', '栗色绞束', '心愿 · 短发丝', '心愿 · 短发亮']);
const animatedBones = ['hips', 'torso', 'head', 'leftArm', 'rightArm', 'leftElbow', 'rightElbow'] as const;
const worldX = new THREE.Vector3(1, 0, 0);
const worldY = new THREE.Vector3(0, 1, 0);
const worldZ = new THREE.Vector3(0, 0, 1);

type BoneName = (typeof animatedBones)[number];
type BoneRest = {
  position: THREE.Vector3;
  quaternion: THREE.Quaternion;
  scale: THREE.Vector3;
};

export interface SakuraCharacter {
  kind: 'sakura';
  root: THREE.Object3D;
  hitMeshes: THREE.Object3D[];
  applyOutfit: (outfit: DollOutfit) => void;
  update: (elapsed: number, pose: DollPoseId) => void;
  dispose: () => void;
}

function materialsOf(object: THREE.Mesh) {
  return (Array.isArray(object.material) ? object.material : [object.material]) as THREE.MeshStandardMaterial[];
}

function tuneMaterial(material: THREE.MeshStandardMaterial) {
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

function setupBlink(face: THREE.MeshStandardMaterial) {
  const blink = { value: 0 };
  face.onBeforeCompile = (shader) => {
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
  if (node === undefined) throw new Error(`缺少节点 ${name}`);
  return node;
}

function requireBone(root: THREE.Object3D, name: string) {
  const node = requireNode(root, name);
  if (!(node instanceof THREE.Bone)) throw new Error(`节点 ${name} 不是骨骼`);
  return node;
}

function createFlower() {
  const mount = new THREE.Group();
  mount.name = 'sakuraFlower';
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
  flower.add(new THREE.Mesh(
    new THREE.SphereGeometry(0.035, 12, 8),
    new THREE.MeshStandardMaterial({ color: 0xffc45e, roughness: 0.35, metalness: 0.15 }),
  ));
  return mount;
}

function rotateWorld(bone: THREE.Bone, axis: THREE.Vector3, angle: number) {
  bone.updateWorldMatrix(true, false);
  bone.rotateOnWorldAxis(axis, angle);
}

export async function loadSakuraCharacter(
  outfit: DollOutfit,
  castShadow: boolean,
): Promise<SakuraCharacter> {
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const model = await loader.loadAsync(wardrobeModelUrl);
  const scene = model.scene;
  const nodes = {
    dressSakura: requireNode(scene, 'DressSakura'),
    dressAlt: requireNode(scene, 'DressAlt'),
    dressRaincoat: requireNode(scene, 'DressRaincoat'),
    topPajama: requireNode(scene, 'TopPajama'),
    bottomPajama: requireNode(scene, 'BottomPajama'),
    hair: requireNode(scene, 'Hair'),
    hairAlt: requireNode(scene, 'HairAlt'),
    headwear: requireNode(scene, 'Headwear'),
    headwearStrawhat: requireNode(scene, 'HeadwearStrawhat'),
    shoes: requireNode(scene, 'Shoes'),
    shoesAlt: requireNode(scene, 'ShoesAlt'),
    shoesSneaker: requireNode(scene, 'ShoesSneaker'),
    shoesRainboot: requireNode(scene, 'ShoesRainboot'),
    shoesSlipper: requireNode(scene, 'ShoesSlipper'),
    backJetpack: requireNode(scene, 'BackJetpack'),
    handWand: requireNode(scene, 'HandWand'),
    handPlush: requireNode(scene, 'HandPlush'),
    handLollipop: requireNode(scene, 'HandLollipop'),
    handMount: requireNode(scene, 'HandMount'),
    handR: requireBone(scene, 'handR'),
    hips: requireBone(scene, 'hips'),
    torso: requireBone(scene, 'torso'),
    head: requireBone(scene, 'head'),
    leftArm: requireBone(scene, 'leftArm'),
    rightArm: requireBone(scene, 'rightArm'),
    leftElbow: requireBone(scene, 'leftElbow'),
    rightElbow: requireBone(scene, 'rightElbow'),
    body: requireNode(scene, 'Body'),
    face: requireNode(scene, 'Face'),
  };
  const bones: Record<BoneName, THREE.Bone> = {
    hips: nodes.hips,
    torso: nodes.torso,
    head: nodes.head,
    leftArm: nodes.leftArm,
    rightArm: nodes.rightArm,
    leftElbow: nodes.leftElbow,
    rightElbow: nodes.rightElbow,
  };
  const rest = new Map<BoneName, BoneRest>();
  for (const name of animatedBones) {
    const bone = bones[name];
    rest.set(name, {
      position: bone.position.clone(),
      quaternion: bone.quaternion.clone(),
      scale: bone.scale.clone(),
    });
  }

  let blink: { value: number } | undefined;
  const hitMeshes: THREE.Object3D[] = [];
  const collectHits = (root: THREE.Object3D) => {
    root.traverse((object) => {
      if (object instanceof THREE.Mesh) hitMeshes.push(object);
    });
  };
  collectHits(nodes.body);
  collectHits(nodes.face);
  scene.traverse((object) => {
    if (!(object instanceof THREE.Mesh)) return;
    object.castShadow = castShadow;
    object.receiveShadow = castShadow;
    object.frustumCulled = false;
    for (const material of materialsOf(object)) {
      tuneMaterial(material);
      if (material.name === '手绘 · 莓果眼与腮红' && material.map) blink = setupBlink(material);
    }
  });

  const flower = createFlower();
  nodes.handR.add(flower);
  nodes.handR.updateWorldMatrix(true, false);
  const palm = nodes.handMount.getWorldPosition(new THREE.Vector3());
  flower.position.copy(nodes.handR.worldToLocal(palm));
  flower.quaternion.copy(nodes.handR.getWorldQuaternion(new THREE.Quaternion()).invert());

  const applyOutfit = (next: DollOutfit) => {
    const shown = resolveSakuraDisplayOutfit(next);
    const twoPiece = shown.dress === 'dress-none';
    nodes.dressSakura.visible = shown.dress === 'dress-sakura';
    nodes.dressAlt.visible = shown.dress === 'dress-mint';
    nodes.dressRaincoat.visible = shown.dress === 'dress-raincoat';
    nodes.topPajama.visible = twoPiece && shown.top === 'top-pajama';
    nodes.bottomPajama.visible = twoPiece && shown.bottom === 'bot-pajama';
    nodes.hair.visible = shown.hair === 'hair-pigtails';
    nodes.hairAlt.visible = shown.hair === 'hair-bob';
    nodes.headwear.visible = shown.headwear === 'head-sakura';
    nodes.headwearStrawhat.visible = shown.headwear === 'head-strawhat';
    nodes.shoes.visible = shown.shoes === 'shoe-maryjane';
    nodes.shoesAlt.visible = shown.shoes === 'shoe-plain';
    nodes.shoesSneaker.visible = shown.shoes === 'shoe-sneaker';
    nodes.shoesRainboot.visible = shown.shoes === 'shoe-rainboot';
    nodes.shoesSlipper.visible = shown.shoes === 'shoe-slipper';
    nodes.backJetpack.visible = shown.back === 'back-jetpack';
    flower.visible = shown.hand === 'hand-bouquet';
    nodes.handWand.visible = shown.hand === 'hand-wand';
    nodes.handPlush.visible = shown.hand === 'hand-plush';
    nodes.handLollipop.visible = shown.hand === 'hand-lollipop';
  };
  applyOutfit(outfit);

  const update = (elapsed: number, pose: DollPoseId) => {
    for (const name of animatedBones) {
      const saved = rest.get(name);
      if (saved === undefined) continue;
      bones[name].position.copy(saved.position);
      bones[name].quaternion.copy(saved.quaternion);
      bones[name].scale.copy(saved.scale);
    }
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
    } else if (pose === 'dance') {
      const beat = Math.sin(elapsed * 6.5);
      nodes.hips.position.y += Math.abs(beat) * 0.06;
      rotateWorld(nodes.hips, worldY, beat * 0.28);
      rotateWorld(nodes.leftArm, worldZ, -0.55 - beat * 0.28);
      rotateWorld(nodes.rightArm, worldZ, 0.55 - beat * 0.28);
      rotateWorld(nodes.leftElbow, worldX, -0.35);
      rotateWorld(nodes.rightElbow, worldX, -0.35);
    }

    const blinkPhase = elapsed % 3.4;
    const blinking = blinkPhase > 3.22 && blinkPhase < 3.36;
    if (blink !== undefined) {
      blink.value = blinking ? Math.sin(((blinkPhase - 3.22) / 0.14) * Math.PI) : 0;
    }
  };

  const dispose = () => {
    scene.traverse((object) => {
      if (!(object instanceof THREE.Mesh)) return;
      object.geometry.dispose();
      for (const material of materialsOf(object)) {
        material.map?.dispose();
        material.dispose();
      }
    });
  };

  return { kind: 'sakura', root: scene, hitMeshes, applyOutfit, update, dispose };
}
