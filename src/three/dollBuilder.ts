import * as THREE from 'three';
import type { DollOutfit } from '../game/types';
import { attachCelOutline, buildHairMesh, buildHeadwearMesh } from './hairMeshes';
import {
  buildBackMesh,
  buildBottomMesh,
  buildDressMesh,
  buildHandMesh,
  buildShoeMesh,
  buildTopMesh,
} from './outfitMeshes';
import { adjustHex, getAnimeFaceTexture, getToonGradientMap } from './proceduralTextures';

export interface DollRig {
  root: THREE.Group;
  hips: THREE.Group;
  torso: THREE.Group;
  headGroup: THREE.Group;
  leftArmPivot: THREE.Group;
  rightArmPivot: THREE.Group;
  leftElbowPivot: THREE.Group;
  rightElbowPivot: THREE.Group;
  leftLegPivot: THREE.Group;
  rightLegPivot: THREE.Group;
  skinMaterials: THREE.MeshToonMaterial[];
  faceMaterial: THREE.MeshToonMaterial;
  blinkLidMaterial: THREE.MeshToonMaterial;
  blinkLids: THREE.Mesh[];
  hairMount: THREE.Group;
  headwearMount: THREE.Group;
  dressMount: THREE.Group;
  topMount: THREE.Group;
  bottomMount: THREE.Group;
  leftUpperSleeveMount: THREE.Group;
  rightUpperSleeveMount: THREE.Group;
  leftForearmSleeveMount: THREE.Group;
  rightForearmSleeveMount: THREE.Group;
  leftShoeMount: THREE.Group;
  rightShoeMount: THREE.Group;
  backMount: THREE.Group;
  handMount: THREE.Group;
  hitMeshes: THREE.Object3D[];
}

function createAnimeHeadGeometry(): THREE.BufferGeometry {
  const geo = new THREE.SphereGeometry(0.255, 48, 36, -Math.PI / 2, Math.PI * 2);
  const pos = geo.attributes.position;
  const v = new THREE.Vector3();

  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);

    v.x *= 0.96;
    v.y *= 1.02;
    v.z *= 0.93;

    const front = THREE.MathUtils.smoothstep(v.z, 0.04, 0.19);
    const jaw = THREE.MathUtils.smoothstep(-v.y, 0.075, 0.25);
    const cheeks = Math.exp(-(((Math.abs(v.x) - 0.115) / 0.08) ** 2 + ((v.y + 0.084) / 0.065) ** 2));
    const nose = Math.exp(-((v.x / 0.023) ** 2 + ((v.y + 0.082) / 0.026) ** 2));
    v.x *= 1 - 0.14 * jaw;
    v.z += front * (0.014 * cheeks + 0.016 * nose + 0.038 * jaw);
    v.y += jaw * 0.012;

    pos.setXYZ(i, v.x, v.y, v.z);
  }

  geo.computeVertexNormals();
  return geo;
}

function createAnimeLegMesh(mat: THREE.Material, outlineColor: string): THREE.Mesh {
  const pts = [
    new THREE.Vector2(0.0, 0.0),
    new THREE.Vector2(0.066, -0.02),
    new THREE.Vector2(0.068, -0.18), // thigh
    new THREE.Vector2(0.052, -0.35), // sculpted knee
    new THREE.Vector2(0.057, -0.47), // gentle anime calf
    new THREE.Vector2(0.038, -0.71), // dainty ankle
    new THREE.Vector2(0.034, -0.76),
    new THREE.Vector2(0.0, -0.77),
  ];
  const profile = new THREE.SplineCurve(pts.reverse()).getPoints(32);
  const lathe = new THREE.Mesh(new THREE.LatheGeometry(profile, 24), mat);
  lathe.castShadow = true;
  attachCelOutline(lathe, 1.032, outlineColor);
  return lathe;
}

function createAnimeUpperArm(mat: THREE.Material, outlineColor: string): THREE.Group {
  const g = new THREE.Group();
  const shoulder = new THREE.Mesh(new THREE.SphereGeometry(0.047, 16, 14), mat);
  shoulder.castShadow = true;
  g.add(shoulder);

  const pts = [
    new THREE.Vector2(0.0, -0.225),
    new THREE.Vector2(0.036, -0.22),
    new THREE.Vector2(0.042, -0.11),
    new THREE.Vector2(0.046, 0.0),
  ];
  const arm = new THREE.Mesh(new THREE.LatheGeometry(pts, 20), mat);
  arm.castShadow = true;
  attachCelOutline(arm, 1.035, outlineColor);
  g.add(arm);
  return g;
}

function createAnimeForearmAndHand(mat: THREE.Material, outlineColor: string, side: -1 | 1): THREE.Group {
  const g = new THREE.Group();

  const pts = [
    new THREE.Vector2(0.0, -0.19),
    new THREE.Vector2(0.028, -0.185),
    new THREE.Vector2(0.036, -0.095),
    new THREE.Vector2(0.038, -0.01),
    new THREE.Vector2(0.0, 0.01),
  ];
  const forearm = new THREE.Mesh(new THREE.LatheGeometry(pts, 20), mat);
  forearm.castShadow = true;
  attachCelOutline(forearm, 1.035, outlineColor);
  g.add(forearm);

  const elbow = new THREE.Mesh(new THREE.SphereGeometry(0.038, 14, 12), mat);
  g.add(elbow);

  const palm = new THREE.Mesh(new THREE.SphereGeometry(0.037, 16, 14), mat);
  palm.scale.set(0.86, 0.91, 0.59);
  palm.position.set(0, -0.205, 0.006);
  palm.castShadow = true;
  attachCelOutline(palm, 1.038, outlineColor);
  g.add(palm);

  const fingerLengths = [0.025, 0.032, 0.029, 0.019];
  fingerLengths.forEach((length, index) => {
    const finger = new THREE.Mesh(new THREE.CapsuleGeometry(0.0085, length, 4, 8), mat);
    finger.position.set(side * (index - 1.5) * 0.015, -0.221 - length / 2, 0.01);
    finger.rotation.set(-0.22, 0, side * (index - 1.5) * 0.11);
    g.add(finger);
  });
  const thumb = new THREE.Mesh(new THREE.CapsuleGeometry(0.011, 0.026, 5, 10), mat);
  thumb.position.set(-side * 0.031, -0.209, 0.016);
  thumb.rotation.set(-0.32, 0, -side * 0.7);
  g.add(thumb);

  return g;
}

export function createDollRig(initialOutfit: DollOutfit, maxAnisotropy: number): DollRig {
  const root = new THREE.Group();
  root.name = 'MiracleNikkiAnimeDoll';

  const gradientMap = getToonGradientMap();
  const outlineCol = '#7A4F5C';

  const skinMat = new THREE.MeshToonMaterial({
    toneMapped: false,
    color: initialOutfit.skinTone,
    gradientMap,
  });

  const faceMat = new THREE.MeshToonMaterial({
    toneMapped: false,
    color: 0xffffff,
    map: getAnimeFaceTexture(
      initialOutfit.expression,
      initialOutfit.skinTone,
      initialOutfit.blush,
      maxAnisotropy
    ),
    gradientMap,
  });

  const blinkLidMat = new THREE.MeshToonMaterial({
    toneMapped: false,
    color: adjustHex(initialOutfit.skinTone, -0.02),
    gradientMap,
  });

  const hips = new THREE.Group();
  hips.position.set(0, 0.88, 0);
  root.add(hips);

  const underMat = new THREE.MeshToonMaterial({ color: '#FFFFFF', gradientMap });
  const pelvis = new THREE.Mesh(new THREE.SphereGeometry(0.138, 22, 16), underMat);
  pelvis.scale.set(1.04, 0.82, 0.88);
  pelvis.position.set(0, 0.04, 0);
  pelvis.castShadow = true;
  hips.add(pelvis);

  // Graceful Anime Legs
  const leftLegPivot = new THREE.Group();
  leftLegPivot.position.set(-0.072, 0.0, 0);
  hips.add(leftLegPivot);

  const rightLegPivot = new THREE.Group();
  rightLegPivot.position.set(0.072, 0.0, 0);
  hips.add(rightLegPivot);

  leftLegPivot.add(createAnimeLegMesh(skinMat, outlineCol));
  rightLegPivot.add(createAnimeLegMesh(skinMat, outlineCol));

  const leftShoeMount = new THREE.Group();
  leftShoeMount.position.set(0, -0.74, 0.018);
  leftLegPivot.add(leftShoeMount);

  const rightShoeMount = new THREE.Group();
  rightShoeMount.position.set(0, -0.74, 0.018);
  rightLegPivot.add(rightShoeMount);

  const bottomMount = new THREE.Group();
  bottomMount.position.set(0, 0.04, 0);
  hips.add(bottomMount);

  // Slim-waisted Anime Fashion Torso
  const torso = new THREE.Group();
  torso.position.set(0, 0.04, 0);
  hips.add(torso);

  const torsoPts = [
    new THREE.Vector2(0.0, 0.0),
    new THREE.Vector2(0.136, 0.02),
    new THREE.Vector2(0.116, 0.12), // slim waist
    new THREE.Vector2(0.134, 0.28), // graceful rib/chest
    new THREE.Vector2(0.116, 0.39),
    new THREE.Vector2(0.046, 0.455),
    new THREE.Vector2(0.0, 0.47),
  ];
  const torsoMesh = new THREE.Mesh(new THREE.LatheGeometry(torsoPts, 30), skinMat);
  torsoMesh.castShadow = true;
  torsoMesh.receiveShadow = true;
  torso.add(torsoMesh);

  const camiGeo = new THREE.CylinderGeometry(0.124, 0.134, 0.26, 24);
  const camiMesh = new THREE.Mesh(camiGeo, underMat);
  camiMesh.position.set(0, 0.18, 0);
  torso.add(camiMesh);

  const topMount = new THREE.Group();
  torso.add(topMount);

  const dressMount = new THREE.Group();
  torso.add(dressMount);

  const backMount = new THREE.Group();
  backMount.position.set(0, 0.28, -0.13);
  torso.add(backMount);

  // Articulated Slender Anime Arms
  const leftArmPivot = new THREE.Group();
  leftArmPivot.position.set(-0.148, 0.39, 0.0);
  leftArmPivot.rotation.z = -0.22;
  torso.add(leftArmPivot);

  const rightArmPivot = new THREE.Group();
  rightArmPivot.position.set(0.148, 0.39, 0.0);
  rightArmPivot.rotation.z = 0.22;
  torso.add(rightArmPivot);

  leftArmPivot.add(createAnimeUpperArm(skinMat, outlineCol));
  rightArmPivot.add(createAnimeUpperArm(skinMat, outlineCol));

  const leftUpperSleeveMount = new THREE.Group();
  leftArmPivot.add(leftUpperSleeveMount);

  const rightUpperSleeveMount = new THREE.Group();
  rightArmPivot.add(rightUpperSleeveMount);

  const leftElbowPivot = new THREE.Group();
  leftElbowPivot.position.set(0, -0.22, 0);
  leftElbowPivot.rotation.x = -0.26;
  leftArmPivot.add(leftElbowPivot);

  const rightElbowPivot = new THREE.Group();
  rightElbowPivot.position.set(0, -0.22, 0);
  rightElbowPivot.rotation.x = -0.44;
  rightArmPivot.add(rightElbowPivot);

  leftElbowPivot.add(createAnimeForearmAndHand(skinMat, outlineCol, -1));
  rightElbowPivot.add(createAnimeForearmAndHand(skinMat, outlineCol, 1));

  const leftForearmSleeveMount = new THREE.Group();
  leftElbowPivot.add(leftForearmSleeveMount);

  const rightForearmSleeveMount = new THREE.Group();
  rightElbowPivot.add(rightForearmSleeveMount);

  const handMount = new THREE.Group();
  handMount.position.set(0, -0.2, 0.02);
  rightElbowPivot.add(handMount);

  // Slender Neck & Miracle Nikki Anime Head
  const headGroup = new THREE.Group();
  headGroup.position.set(0, 0.48, 0);
  torso.add(headGroup);

  const neckProfile = new THREE.SplineCurve([
    new THREE.Vector2(0.086, -0.056),
    new THREE.Vector2(0.057, -0.033),
    new THREE.Vector2(0.047, -0.01),
    new THREE.Vector2(0.045, 0.045),
    new THREE.Vector2(0.057, 0.086),
  ]);
  const neck = new THREE.Mesh(new THREE.LatheGeometry(neckProfile.getPoints(18), 28), skinMat);
  neck.position.copy(headGroup.position);
  attachCelOutline(neck, 1.018, outlineCol);
  torso.add(neck);

  const headMesh = new THREE.Mesh(createAnimeHeadGeometry(), faceMat);
  headMesh.position.set(0, 0.295, 0);
  headMesh.castShadow = true;
  attachCelOutline(headMesh, 1.016, outlineCol);
  headGroup.add(headMesh);

  // Delicate anime ears tucked at sides
  const earGeo = new THREE.SphereGeometry(0.042, 16, 14);
  for (const side of [-1, 1]) {
    const ear = new THREE.Mesh(earGeo, skinMat);
    ear.scale.set(0.48, 1, 0.72);
    ear.position.set(side * 0.244, 0.27, -0.015);
    headGroup.add(ear);
  }

  // Smooth curved anime blink eyelids sitting flush over eye arcs
  const blinkLids: THREE.Mesh[] = [];
  for (const side of [-1, 1]) {
    const lid = new THREE.Mesh(new THREE.SphereGeometry(0.052, 14, 10), blinkLidMat);
    lid.scale.set(1.12, 0.72, 0.2);
    lid.position.set(side * 0.082, 0.268, 0.228);
    lid.rotation.y = side * 0.34;
    lid.visible = false;
    headGroup.add(lid);
    blinkLids.push(lid);
  }

  const hairMount = new THREE.Group();
  hairMount.position.set(0, 0.295, 0);
  headGroup.add(hairMount);

  const headwearMount = new THREE.Group();
  headwearMount.position.set(0, 0.295, 0);
  headGroup.add(headwearMount);

  const hitMeshes: THREE.Object3D[] = [headMesh, torsoMesh, pelvis];

  const rig: DollRig = {
    root,
    hips,
    torso,
    headGroup,
    leftArmPivot,
    rightArmPivot,
    leftElbowPivot,
    rightElbowPivot,
    leftLegPivot,
    rightLegPivot,
    skinMaterials: [skinMat],
    faceMaterial: faceMat,
    blinkLidMaterial: blinkLidMat,
    blinkLids,
    hairMount,
    headwearMount,
    dressMount,
    topMount,
    bottomMount,
    leftUpperSleeveMount,
    rightUpperSleeveMount,
    leftForearmSleeveMount,
    rightForearmSleeveMount,
    leftShoeMount,
    rightShoeMount,
    backMount,
    handMount,
    hitMeshes,
  };

  applyOutfitToRig(rig, initialOutfit, maxAnisotropy);
  return rig;
}

function clearGroup(group: THREE.Group): void {
  while (group.children.length > 0) {
    const child = group.children[0];
    group.remove(child);
    child.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        const mesh = obj as THREE.Mesh;
        mesh.geometry?.dispose();
        if (Array.isArray(mesh.material)) {
          mesh.material.forEach((m) => m.dispose());
        } else if (mesh.material) {
          mesh.material.dispose();
        }
      }
    });
  }
}

export function applyOutfitToRig(
  rig: DollRig,
  outfit: DollOutfit,
  maxAnisotropy: number
): void {
  for (const m of rig.skinMaterials) {
    m.color.set(outfit.skinTone);
  }
  rig.blinkLidMaterial.color.set(adjustHex(outfit.skinTone, -0.02));

  const faceTex = getAnimeFaceTexture(
    outfit.expression,
    outfit.skinTone,
    outfit.blush,
    maxAnisotropy
  );
  if (rig.faceMaterial.map !== faceTex) {
    rig.faceMaterial.map = faceTex;
    rig.faceMaterial.needsUpdate = true;
  }

  clearGroup(rig.hairMount);
  rig.hairMount.add(buildHairMesh(outfit.hair, outfit.hairColor, maxAnisotropy));

  clearGroup(rig.headwearMount);
  if (outfit.headwear !== 'head-none') {
    rig.headwearMount.add(buildHeadwearMesh(outfit.headwear, outfit.headwearColor));
  }

  clearGroup(rig.dressMount);
  clearGroup(rig.topMount);
  clearGroup(rig.bottomMount);
  clearGroup(rig.leftUpperSleeveMount);
  clearGroup(rig.rightUpperSleeveMount);
  clearGroup(rig.leftForearmSleeveMount);
  clearGroup(rig.rightForearmSleeveMount);

  const attachSleeves = (bundle: ReturnType<typeof buildDressMesh>) => {
    if (bundle.leftUpperSleeve) rig.leftUpperSleeveMount.add(bundle.leftUpperSleeve);
    if (bundle.rightUpperSleeve) rig.rightUpperSleeveMount.add(bundle.rightUpperSleeve);
    if (bundle.leftForearmSleeve) rig.leftForearmSleeveMount.add(bundle.leftForearmSleeve);
    if (bundle.rightForearmSleeve) rig.rightForearmSleeveMount.add(bundle.rightForearmSleeve);
  };

  if (outfit.dress !== 'dress-none') {
    const bundle = buildDressMesh(
      outfit.dress,
      outfit.dressColor,
      outfit.dressPattern,
      maxAnisotropy
    );
    rig.dressMount.add(bundle.torsoGroup);
    attachSleeves(bundle);
  } else {
    const topBundle = buildTopMesh(
      outfit.top,
      outfit.topColor,
      outfit.topPattern,
      maxAnisotropy
    );
    rig.topMount.add(topBundle.torsoGroup);
    attachSleeves(topBundle);

    rig.bottomMount.add(
      buildBottomMesh(outfit.bottom, outfit.bottomColor, outfit.bottomPattern, maxAnisotropy)
    );
  }

  clearGroup(rig.leftShoeMount);
  clearGroup(rig.rightShoeMount);
  rig.leftShoeMount.add(buildShoeMesh(outfit.shoes, outfit.shoesColor, 'left'));
  rig.rightShoeMount.add(buildShoeMesh(outfit.shoes, outfit.shoesColor, 'right'));

  clearGroup(rig.backMount);
  if (outfit.back !== 'back-none') {
    rig.backMount.add(buildBackMesh(outfit.back, outfit.backColor));
  }

  clearGroup(rig.handMount);
  if (outfit.hand !== 'hand-none') {
    rig.handMount.add(buildHandMesh(outfit.hand, outfit.handColor));
  }
}
