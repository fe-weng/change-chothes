import * as THREE from 'three';
import type { FabricPattern } from '../game/types';
import { attachCelOutline, createTailoredBow } from './hairMeshes';
import { adjustHex, getFabricTexture, getToonGradientMap } from './proceduralTextures';

export interface OutfitMeshBundle {
  torsoGroup: THREE.Group;
  leftUpperSleeve?: THREE.Group;
  rightUpperSleeve?: THREE.Group;
  leftForearmSleeve?: THREE.Group;
  rightForearmSleeve?: THREE.Group;
}

function makeToonFabricMat(
  color: string,
  pattern: FabricPattern,
  maxAnisotropy: number,
  options: { transparent?: boolean; opacity?: number } = {}
): THREE.MeshToonMaterial {
  const map = getFabricTexture(pattern, color, maxAnisotropy);
  return new THREE.MeshToonMaterial({
    color: 0xffffff,
    map,
    gradientMap: getToonGradientMap(),
    transparent: options.transparent ?? false,
    opacity: options.opacity ?? 1,
    side: THREE.DoubleSide,
  });
}

function makeLaceMat(color = '#FFFDF9'): THREE.MeshToonMaterial {
  return new THREE.MeshToonMaterial({
    color,
    gradientMap: getToonGradientMap(),
    side: THREE.DoubleSide,
  });
}

function createPleatedSkirtGeometry(
  topR: number,
  bottomR: number,
  height: number,
  pleats = 20,
  pleatDepth = 0.018,
  scallopAmp = 0.01,
  radialSegs = 96,
  heightSegs = 12
): THREE.BufferGeometry {
  const positions: number[] = [];
  const uvs: number[] = [];
  const indices: number[] = [];

  for (let iy = 0; iy <= heightSegs; iy++) {
    const v = iy / heightSegs;
    const baseR = THREE.MathUtils.lerp(topR, bottomR, Math.pow(v, 0.82));
    const flare = Math.sin(v * Math.PI * 0.5);
    const yBase = -v * height;

    for (let ix = 0; ix <= radialSegs; ix++) {
      const u = ix / radialSegs;
      const theta = u * Math.PI * 2;
      const pleatWave = Math.sin(theta * pleats);
      const r = baseR + pleatWave * pleatDepth * (0.25 + 0.75 * v);
      const y = yBase - Math.cos(theta * pleats) * scallopAmp * flare;

      positions.push(Math.sin(theta) * r, y, Math.cos(theta) * r);
      uvs.push(u * 2, 1 - v);
    }
  }

  for (let iy = 0; iy < heightSegs; iy++) {
    for (let ix = 0; ix < radialSegs; ix++) {
      const a = (radialSegs + 1) * iy + ix;
      const b = (radialSegs + 1) * (iy + 1) + ix;
      const c = (radialSegs + 1) * (iy + 1) + (ix + 1);
      const d = (radialSegs + 1) * iy + (ix + 1);
      indices.push(a, b, d);
      indices.push(b, c, d);
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

function createRuffledRing(
  radius: number,
  tubeR: number,
  waves: number,
  waveAmp: number,
  mat: THREE.Material
): THREE.Mesh {
  const pts: THREE.Vector3[] = [];
  const count = 48;
  for (let i = 0; i < count; i++) {
    const a = (i / count) * Math.PI * 2;
    const r = radius + Math.sin(a * waves) * waveAmp * 0.6;
    const y = Math.cos(a * waves) * waveAmp;
    pts.push(new THREE.Vector3(Math.sin(a) * r, y, Math.cos(a) * r));
  }
  const curve = new THREE.CatmullRomCurve3(pts, true);
  const mesh = new THREE.Mesh(new THREE.TubeGeometry(curve, 64, tubeR, 8, true), mat);
  mesh.castShadow = true;
  return mesh;
}

/**
 * Slim-waisted Miracle Nikki bodice fitting torso (waist ~0.118, chest ~0.138, neck ~0.048).
 */
function createAnimeBodice(mat: THREE.Material, lowCut = false): THREE.Mesh {
  const pts = lowCut
    ? [
        new THREE.Vector2(0.0, 0.04),
        new THREE.Vector2(0.138, 0.04),
        new THREE.Vector2(0.125, 0.13), // slim waist!
        new THREE.Vector2(0.144, 0.29), // chest flare
        new THREE.Vector2(0.118, 0.35),
        new THREE.Vector2(0.0, 0.35),
      ]
    : [
        new THREE.Vector2(0.0, 0.04),
        new THREE.Vector2(0.14, 0.04),
        new THREE.Vector2(0.125, 0.13),
        new THREE.Vector2(0.146, 0.31),
        new THREE.Vector2(0.132, 0.4),
        new THREE.Vector2(0.068, 0.455),
      ];
  const mesh = new THREE.Mesh(new THREE.LatheGeometry(pts, 32), mat);
  mesh.castShadow = true;
  return mesh;
}

function createPuffSleeve(mat: THREE.Material, cuffMat?: THREE.Material): THREE.Group {
  const g = new THREE.Group();
  const puff = new THREE.Mesh(new THREE.SphereGeometry(0.068, 16, 14), mat);
  puff.scale.set(1.06, 1.16, 1.06);
  puff.position.set(0, -0.042, 0);
  puff.castShadow = true;
  g.add(puff);

  if (cuffMat) {
    const cuff = new THREE.Mesh(new THREE.TorusGeometry(0.046, 0.011, 10, 18), cuffMat);
    cuff.rotation.x = Math.PI / 2;
    cuff.position.set(0, -0.112, 0);
    g.add(cuff);
  }
  return g;
}

function createShortSleeve(mat: THREE.Material, trimMat?: THREE.Material): THREE.Group {
  const g = new THREE.Group();
  const sleeve = new THREE.Mesh(new THREE.CylinderGeometry(0.052, 0.058, 0.11, 16), mat);
  sleeve.position.set(0, -0.05, 0);
  sleeve.castShadow = true;
  g.add(sleeve);

  const shoulder = new THREE.Mesh(new THREE.SphereGeometry(0.052, 14, 12), mat);
  shoulder.position.set(0, 0.004, 0);
  g.add(shoulder);

  if (trimMat) {
    const cuff = new THREE.Mesh(new THREE.CylinderGeometry(0.059, 0.06, 0.018, 16), trimMat);
    cuff.position.set(0, -0.1, 0);
    g.add(cuff);
  }
  return g;
}

function createLongSleeveSegments(
  mat: THREE.Material,
  cuffMat?: THREE.Material
): { upper: THREE.Group; forearm: THREE.Group } {
  const upper = new THREE.Group();
  const uCap = new THREE.Mesh(new THREE.SphereGeometry(0.052, 14, 12), mat);
  uCap.position.set(0, 0.004, 0);
  upper.add(uCap);

  const uCyl = new THREE.Mesh(new THREE.CylinderGeometry(0.051, 0.046, 0.225, 16), mat);
  uCyl.position.set(0, -0.11, 0);
  uCyl.castShadow = true;
  upper.add(uCyl);

  const elbowSphere = new THREE.Mesh(new THREE.SphereGeometry(0.046, 12, 10), mat);
  elbowSphere.position.set(0, -0.22, 0);
  upper.add(elbowSphere);

  const forearm = new THREE.Group();
  const fCyl = new THREE.Mesh(new THREE.CylinderGeometry(0.046, 0.039, 0.185, 16), mat);
  fCyl.position.set(0, -0.092, 0);
  fCyl.castShadow = true;
  forearm.add(fCyl);

  if (cuffMat) {
    const cuff = new THREE.Mesh(new THREE.TorusGeometry(0.04, 0.012, 10, 18), cuffMat);
    cuff.rotation.x = Math.PI / 2;
    cuff.position.set(0, -0.178, 0);
    forearm.add(cuff);
  }

  return { upper, forearm };
}

function makeStarShape(outerR: number, innerR: number, points = 5): THREE.Shape {
  const shape = new THREE.Shape();
  for (let i = 0; i < points * 2; i++) {
    const r = i % 2 === 0 ? outerR : innerR;
    const a = (i * Math.PI) / points - Math.PI / 2;
    const x = Math.cos(a) * r;
    const y = Math.sin(a) * r;
    if (i === 0) shape.moveTo(x, y);
    else shape.lineTo(x, y);
  }
  shape.closePath();
  return shape;
}

function makeHeartShape(scale = 0.06): THREE.Shape {
  const s = new THREE.Shape();
  s.moveTo(0, 0.25 * scale);
  s.bezierCurveTo(0, 0.9 * scale, -0.95 * scale, 0.9 * scale, -0.95 * scale, 0.25 * scale);
  s.bezierCurveTo(-0.95 * scale, -0.35 * scale, 0, -0.65 * scale, 0, -1.0 * scale);
  s.bezierCurveTo(0, -0.65 * scale, 0.95 * scale, -0.35 * scale, 0.95 * scale, 0.25 * scale);
  s.bezierCurveTo(0.95 * scale, 0.9 * scale, 0, 0.9 * scale, 0, 0.25 * scale);
  return s;
}

export function buildDressMesh(
  id: string,
  color: string,
  pattern: FabricPattern,
  maxAnisotropy: number
): OutfitMeshBundle {
  const torsoGroup = new THREE.Group();
  const isVinyl = id === 'dress-raincoat';
  const mat: THREE.Material = isVinyl
    ? new THREE.MeshPhysicalMaterial({
        color: 0xffffff,
        map: getFabricTexture(pattern, color, maxAnisotropy),
        roughness: 0.16,
        clearcoat: 0.95,
        side: THREE.DoubleSide,
      })
    : makeToonFabricMat(color, pattern, maxAnisotropy);
  const laceMat = makeLaceMat('#FFFDF8');
  const accentMat = new THREE.MeshToonMaterial({
    color: adjustHex(color, -0.18),
    gradientMap: getToonGradientMap(),
    side: THREE.DoubleSide,
  });
  const outlineCol = adjustHex(color, -0.36);

  const bundle: OutfitMeshBundle = { torsoGroup };

  if (id === 'dress-tutu') {
    // Miracle Nikki Swan Ballet Tutu: sweetheart corset + sheer off-shoulder pufflets + 3-tier tulle!
    const bodice = createAnimeBodice(mat, true);
    attachCelOutline(bodice, 1.022, outlineCol);
    torsoGroup.add(bodice);

    const tulleMat = makeToonFabricMat(color, pattern, maxAnisotropy, {
      transparent: true,
      opacity: 0.86,
    });
    bundle.leftUpperSleeve = createPuffSleeve(tulleMat, laceMat);
    bundle.rightUpperSleeve = createPuffSleeve(tulleMat, laceMat);

    const frontBow = createTailoredBow('#FFFDF8', 0.56, true);
    frontBow.position.set(0, 0.29, 0.148);
    torsoGroup.add(frontBow);

    for (let t = 0; t < 3; t++) {
      const skirtGeo = createPleatedSkirtGeometry(
        0.13 + t * 0.018,
        0.29 + t * 0.068,
        0.18 + t * 0.045,
        22,
        0.022,
        0.012
      );
      const tier = new THREE.Mesh(skirtGeo, t === 0 ? mat : tulleMat);
      tier.position.set(0, 0.11 - t * 0.035, 0);
      tier.castShadow = true;
      torsoGroup.add(tier);
    }

    const sash = new THREE.Mesh(new THREE.TorusGeometry(0.134, 0.017, 10, 28), laceMat);
    sash.rotation.x = Math.PI / 2;
    sash.position.set(0, 0.12, 0);
    torsoGroup.add(sash);

    const backBow = createTailoredBow(adjustHex(color, 0.14), 0.95, true);
    backBow.position.set(0, 0.11, -0.15);
    backBow.rotation.y = Math.PI;
    torsoGroup.add(backBow);
  } else if (id === 'dress-pinafore') {
    const blouseMat = makeLaceMat('#FFFDF9');
    torsoGroup.add(createAnimeBodice(blouseMat, false));

    bundle.leftUpperSleeve = createPuffSleeve(blouseMat, laceMat);
    bundle.rightUpperSleeve = createPuffSleeve(blouseMat, laceMat);

    const collar = createRuffledRing(0.095, 0.019, 12, 0.008, blouseMat);
    collar.position.set(0, 0.425, 0.008);
    torsoGroup.add(collar);

    const skirt = new THREE.Mesh(
      createPleatedSkirtGeometry(0.136, 0.34, 0.38, 18, 0.02, 0.012),
      mat
    );
    skirt.position.set(0, 0.12, 0);
    skirt.castShadow = true;
    attachCelOutline(skirt, 1.015, outlineCol);
    torsoGroup.add(skirt);

    const laceHem = createRuffledRing(0.34, 0.015, 24, 0.01, blouseMat);
    laceHem.position.set(0, -0.26, 0);
    torsoGroup.add(laceHem);

    const bib = new THREE.Mesh(new THREE.BoxGeometry(0.155, 0.16, 0.036), mat);
    bib.position.set(0, 0.23, 0.138);
    bib.rotation.x = -0.06;
    torsoGroup.add(bib);

    const berry = new THREE.Mesh(
      new THREE.ConeGeometry(0.025, 0.04, 12),
      new THREE.MeshToonMaterial({ color: '#FF4F78', gradientMap: getToonGradientMap() })
    );
    berry.rotation.x = Math.PI;
    berry.position.set(0, 0.22, 0.165);
    torsoGroup.add(berry);

    const leaf = new THREE.Mesh(
      new THREE.ConeGeometry(0.018, 0.016, 5),
      new THREE.MeshToonMaterial({ color: '#5EC47D', gradientMap: getToonGradientMap() })
    );
    leaf.position.set(0, 0.242, 0.165);
    torsoGroup.add(leaf);

    const btnMat = new THREE.MeshStandardMaterial({ color: '#FFE082', roughness: 0.25, metalness: 0.65 });
    for (const side of [-1, 1]) {
      const strapCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(side * 0.065, 0.3, 0.142),
        new THREE.Vector3(side * 0.078, 0.44, 0.04),
        new THREE.Vector3(side * 0.072, 0.34, -0.115),
        new THREE.Vector3(side * 0.06, 0.13, -0.14),
      ]);
      torsoGroup.add(new THREE.Mesh(new THREE.TubeGeometry(strapCurve, 18, 0.015, 8, false), mat));

      const btn = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 0.01, 14), btnMat);
      btn.rotation.x = Math.PI / 2;
      btn.position.set(side * 0.065, 0.29, 0.162);
      torsoGroup.add(btn);
    }
  } else if (id === 'dress-sailor') {
    const whiteMat = makeLaceMat('#FFFDFB');
    torsoGroup.add(createAnimeBodice(whiteMat, false));

    bundle.leftUpperSleeve = createShortSleeve(whiteMat, mat);
    bundle.rightUpperSleeve = createShortSleeve(whiteMat, mat);

    const collarMat = makeLaceMat(adjustHex(color, -0.04));
    const backFlap = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.15, 0.036), collarMat);
    backFlap.position.set(0, 0.38, -0.14);
    backFlap.rotation.x = 0.16;
    backFlap.castShadow = true;
    torsoGroup.add(backFlap);

    const stripeStrip = new THREE.Mesh(new THREE.BoxGeometry(0.21, 0.018, 0.04), whiteMat);
    stripeStrip.position.set(0, 0.33, -0.145);
    stripeStrip.rotation.x = 0.16;
    torsoGroup.add(stripeStrip);

    for (const side of [-1, 1]) {
      const lapel = new THREE.Mesh(new THREE.BoxGeometry(0.085, 0.15, 0.03), collarMat);
      lapel.position.set(side * 0.056, 0.37, 0.13);
      lapel.rotation.set(-0.22, side * 0.25, side * -0.45);
      torsoGroup.add(lapel);
    }

    const sailorBow = createTailoredBow('#FF5C7C', 0.78, true);
    sailorBow.position.set(0, 0.31, 0.16);
    torsoGroup.add(sailorBow);

    const skirt = new THREE.Mesh(
      createPleatedSkirtGeometry(0.136, 0.33, 0.36, 22, 0.022, 0.007),
      mat
    );
    skirt.position.set(0, 0.11, 0);
    skirt.castShadow = true;
    attachCelOutline(skirt, 1.015, outlineCol);
    torsoGroup.add(skirt);

    const belt = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.142, 0.036, 28), mat);
    belt.position.set(0, 0.115, 0);
    torsoGroup.add(belt);
  } else if (id === 'dress-puff') {
    torsoGroup.add(createAnimeBodice(mat, false));
    bundle.leftUpperSleeve = createPuffSleeve(mat, laceMat);
    bundle.rightUpperSleeve = createPuffSleeve(mat, laceMat);

    const bib = new THREE.Mesh(new THREE.BoxGeometry(0.095, 0.22, 0.024), laceMat);
    bib.position.set(0, 0.25, 0.14);
    torsoGroup.add(bib);

    for (let i = 0; i < 3; i++) {
      const miniBow = createTailoredBow(adjustHex(color, -0.2), 0.36, false);
      miniBow.position.set(0, 0.32 - i * 0.068, 0.162);
      torsoGroup.add(miniBow);
    }

    for (let t = 0; t < 3; t++) {
      const isCream = t % 2 === 1;
      const tierGeo = createPleatedSkirtGeometry(
        0.13 + t * 0.034,
        0.26 + t * 0.075,
        0.17,
        20,
        0.02,
        0.012
      );
      const tier = new THREE.Mesh(tierGeo, isCream ? laceMat : mat);
      tier.position.set(0, 0.12 - t * 0.12, 0);
      tier.castShadow = true;
      torsoGroup.add(tier);

      const trim = createRuffledRing(
        0.26 + t * 0.075,
        0.012,
        20,
        0.01,
        isCream ? accentMat : laceMat
      );
      trim.position.set(0, -0.05 - t * 0.12, 0);
      torsoGroup.add(trim);
    }

    const bustleBow = createTailoredBow(adjustHex(color, -0.15), 1.0, true);
    bustleBow.position.set(0, 0.1, -0.16);
    bustleBow.rotation.y = Math.PI;
    torsoGroup.add(bustleBow);
  } else if (id === 'dress-raincoat') {
    const coatGeo = new THREE.LatheGeometry(
      [
        new THREE.Vector2(0.3, -0.25),
        new THREE.Vector2(0.325, -0.23),
        new THREE.Vector2(0.25, -0.02),
        new THREE.Vector2(0.155, 0.2),
        new THREE.Vector2(0.15, 0.4),
        new THREE.Vector2(0.08, 0.45),
      ],
      32
    );
    const coat = new THREE.Mesh(coatGeo, mat);
    coat.castShadow = true;
    torsoGroup.add(coat);

    const sleeves = createLongSleeveSegments(mat, accentMat);
    bundle.leftUpperSleeve = sleeves.upper;
    bundle.leftForearmSleeve = sleeves.forearm;
    const sleevesR = createLongSleeveSegments(mat, accentMat);
    bundle.rightUpperSleeve = sleevesR.upper;
    bundle.rightForearmSleeve = sleevesR.forearm;

    const hood = new THREE.Mesh(
      new THREE.SphereGeometry(0.145, 20, 16, 0, Math.PI * 2, 0, Math.PI * 0.65),
      mat
    );
    hood.scale.set(1.15, 0.85, 0.95);
    hood.position.set(0, 0.38, -0.11);
    hood.rotation.x = 1.15;
    torsoGroup.add(hood);

    const collar = new THREE.Mesh(new THREE.TorusGeometry(0.105, 0.03, 12, 24), mat);
    collar.rotation.x = Math.PI / 2;
    collar.position.set(0, 0.425, 0.008);
    torsoGroup.add(collar);

    const toggleMat = new THREE.MeshStandardMaterial({ color: '#8D5B3C', roughness: 0.45 });
    for (let b = 0; b < 3; b++) {
      const y = 0.29 - b * 0.11;
      const z = 0.158 + b * 0.024;
      const bar = new THREE.Mesh(new THREE.CapsuleGeometry(0.011, 0.032, 6, 10), toggleMat);
      bar.rotation.z = Math.PI / 2;
      bar.position.set(0, y, z);
      torsoGroup.add(bar);
    }

    for (const side of [-1, 1]) {
      const pocket = new THREE.Mesh(new THREE.BoxGeometry(0.085, 0.085, 0.024), accentMat);
      pocket.position.set(side * 0.105, -0.02, 0.195);
      pocket.rotation.set(-0.25, side * 0.42, 0);
      torsoGroup.add(pocket);
    }
  } else if (id === 'dress-fairy') {
    torsoGroup.add(createAnimeBodice(mat, true));

    const goldMat = new THREE.MeshStandardMaterial({ color: '#FFE082', roughness: 0.25, metalness: 0.65 });
    const vineBelt = createRuffledRing(0.136, 0.014, 8, 0.012, goldMat);
    vineBelt.position.set(0, 0.12, 0);
    torsoGroup.add(vineBelt);

    const petalMat = makeToonFabricMat(color, pattern, maxAnisotropy, {
      transparent: true,
      opacity: 0.9,
    });
    const innerPetalMat = makeToonFabricMat(adjustHex(color, 0.14), pattern, maxAnisotropy, {
      transparent: true,
      opacity: 0.86,
    });

    const petalShape = new THREE.Shape();
    petalShape.moveTo(0, 0);
    petalShape.bezierCurveTo(0.09, -0.05, 0.13, -0.24, 0, -0.44);
    petalShape.bezierCurveTo(-0.13, -0.24, -0.09, -0.05, 0, 0);

    const petalGeo = new THREE.ExtrudeGeometry(petalShape, {
      depth: 0.012,
      bevelEnabled: true,
      bevelSegments: 2,
      bevelSize: 0.005,
      bevelThickness: 0.005,
    });

    for (let layer = 0; layer < 2; layer++) {
      const count = 8;
      for (let i = 0; i < count; i++) {
        const a = ((i + layer * 0.5) / count) * Math.PI * 2;
        const pPivot = new THREE.Group();
        pPivot.position.set(Math.sin(a) * 0.125, 0.12 - layer * 0.025, Math.cos(a) * 0.125);
        pPivot.rotation.y = a;

        const petal = new THREE.Mesh(petalGeo, layer === 0 ? petalMat : innerPetalMat);
        petal.rotation.x = -0.58 - layer * 0.18;
        petal.scale.setScalar(layer === 0 ? 1.0 : 0.84);
        petal.castShadow = true;
        pPivot.add(petal);
        torsoGroup.add(pPivot);
      }
    }
  } else if (id === 'dress-starprincess') {
    torsoGroup.add(createAnimeBodice(mat, true));

    const sheerMat = makeToonFabricMat(adjustHex(color, 0.16), 'stars', maxAnisotropy, {
      transparent: true,
      opacity: 0.8,
    });
    bundle.leftUpperSleeve = createPuffSleeve(sheerMat, laceMat);
    bundle.rightUpperSleeve = createPuffSleeve(sheerMat, laceMat);

    // Sweeping Shining Nikki ballgown reaching nearly down to ankle!
    const gown = new THREE.Mesh(
      createPleatedSkirtGeometry(0.135, 0.52, 0.72, 24, 0.028, 0.014),
      mat
    );
    gown.position.set(0, 0.12, 0);
    gown.castShadow = true;
    attachCelOutline(gown, 1.012, outlineCol);
    torsoGroup.add(gown);

    const peplum = new THREE.Mesh(
      createPleatedSkirtGeometry(0.136, 0.36, 0.25, 14, 0.022, 0.024),
      sheerMat
    );
    peplum.position.set(0, 0.13, 0);
    torsoGroup.add(peplum);

    const goldMat = new THREE.MeshStandardMaterial({
      color: '#FFE082',
      roughness: 0.18,
      metalness: 0.78,
    });
    const starGeo = new THREE.ExtrudeGeometry(makeStarShape(0.052, 0.022), {
      depth: 0.018,
      bevelEnabled: true,
      bevelThickness: 0.005,
      bevelSize: 0.005,
    });
    starGeo.center();
    const brooch = new THREE.Mesh(starGeo, goldMat);
    brooch.position.set(0, 0.28, 0.158);
    torsoGroup.add(brooch);

    const waistRing = new THREE.Mesh(new THREE.TorusGeometry(0.14, 0.015, 10, 28), goldMat);
    waistRing.rotation.x = Math.PI / 2;
    waistRing.position.set(0, 0.12, 0);
    torsoGroup.add(waistRing);
  }

  return bundle;
}

export function buildTopMesh(
  id: string,
  color: string,
  pattern: FabricPattern,
  maxAnisotropy: number
): OutfitMeshBundle {
  const torsoGroup = new THREE.Group();
  const mat = makeToonFabricMat(color, pattern, maxAnisotropy);
  const trimMat = makeLaceMat('#FFFDF8');
  const outlineCol = adjustHex(color, -0.36);
  const bundle: OutfitMeshBundle = { torsoGroup };

  const bodice = createAnimeBodice(mat, false);
  attachCelOutline(bodice, 1.022, outlineCol);
  torsoGroup.add(bodice);

  if (id === 'top-tee') {
    bundle.leftUpperSleeve = createShortSleeve(mat, trimMat);
    bundle.rightUpperSleeve = createShortSleeve(mat, trimMat);

    const neckTrim = new THREE.Mesh(new THREE.TorusGeometry(0.088, 0.014, 10, 24), trimMat);
    neckTrim.rotation.x = Math.PI / 2;
    neckTrim.position.set(0, 0.435, 0);
    torsoGroup.add(neckTrim);

    const heartGeo = new THREE.ExtrudeGeometry(makeHeartShape(0.048), {
      depth: 0.012,
      bevelEnabled: true,
      bevelSize: 0.003,
      bevelThickness: 0.003,
    });
    heartGeo.center();
    const badge = new THREE.Mesh(
      heartGeo,
      new THREE.MeshToonMaterial({ color: '#FF6B95', gradientMap: getToonGradientMap() })
    );
    badge.position.set(0, 0.25, 0.155);
    torsoGroup.add(badge);
  } else if (id === 'top-cardigan') {
    const sleeves = createLongSleeveSegments(mat, trimMat);
    bundle.leftUpperSleeve = sleeves.upper;
    bundle.leftForearmSleeve = sleeves.forearm;
    const sleevesR = createLongSleeveSegments(mat, trimMat);
    bundle.rightUpperSleeve = sleevesR.upper;
    bundle.rightForearmSleeve = sleevesR.forearm;

    const innerShirt = new THREE.Mesh(new THREE.BoxGeometry(0.082, 0.3, 0.04), trimMat);
    innerShirt.position.set(0, 0.22, 0.138);
    torsoGroup.add(innerShirt);

    const collar = createRuffledRing(0.095, 0.015, 10, 0.006, trimMat);
    collar.position.set(0, 0.43, 0);
    torsoGroup.add(collar);

    for (let i = 0; i < 3; i++) {
      const btn = new THREE.Mesh(
        new THREE.SphereGeometry(0.014, 10, 10),
        new THREE.MeshStandardMaterial({ color: '#FFE082', roughness: 0.25, metalness: 0.6 })
      );
      btn.position.set(0.018, 0.3 - i * 0.085, 0.162);
      torsoGroup.add(btn);
    }
  } else if (id === 'top-hoodie') {
    const sleeves = createLongSleeveSegments(mat, trimMat);
    bundle.leftUpperSleeve = sleeves.upper;
    bundle.leftForearmSleeve = sleeves.forearm;
    const sleevesR = createLongSleeveSegments(mat, trimMat);
    bundle.rightUpperSleeve = sleevesR.upper;
    bundle.rightForearmSleeve = sleevesR.forearm;

    const pocket = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.095, 0.036), trimMat);
    pocket.position.set(0, 0.12, 0.145);
    torsoGroup.add(pocket);

    const hood = new THREE.Mesh(
      new THREE.SphereGeometry(0.138, 20, 16, 0, Math.PI * 2, 0, Math.PI * 0.65),
      mat
    );
    hood.scale.set(1.15, 0.85, 0.92);
    hood.position.set(0, 0.36, -0.11);
    hood.rotation.x = 1.1;
    torsoGroup.add(hood);

    for (const side of [-1, 1]) {
      const cord = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.006, 0.11, 8), trimMat);
      cord.position.set(side * 0.03, 0.33, 0.155);
      torsoGroup.add(cord);
      const pom = new THREE.Mesh(new THREE.SphereGeometry(0.014, 10, 10), trimMat);
      pom.position.set(side * 0.03, 0.27, 0.158);
      torsoGroup.add(pom);
    }
  } else if (id === 'top-blouse') {
    bundle.leftUpperSleeve = createPuffSleeve(mat, trimMat);
    bundle.rightUpperSleeve = createPuffSleeve(mat, trimMat);

    const laceCollar = createRuffledRing(0.105, 0.018, 14, 0.008, trimMat);
    laceCollar.position.set(0, 0.425, 0);
    torsoGroup.add(laceCollar);

    const bow = createTailoredBow(adjustHex(color, -0.22), 0.62, true);
    bow.position.set(0, 0.34, 0.148);
    torsoGroup.add(bow);
  } else if (id === 'top-pajama') {
    bundle.leftUpperSleeve = createShortSleeve(mat, trimMat);
    bundle.rightUpperSleeve = createShortSleeve(mat, trimMat);

    for (const side of [-1, 1]) {
      const lapel = new THREE.Mesh(new THREE.BoxGeometry(0.072, 0.1, 0.024), trimMat);
      lapel.position.set(side * 0.045, 0.38, 0.13);
      lapel.rotation.z = side * -0.45;
      torsoGroup.add(lapel);
    }
    const pocket = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.075, 0.022), trimMat);
    pocket.position.set(0.065, 0.24, 0.146);
    torsoGroup.add(pocket);
  } else if (id === 'top-astronaut') {
    const sleeves = createLongSleeveSegments(mat, trimMat);
    bundle.leftUpperSleeve = sleeves.upper;
    bundle.leftForearmSleeve = sleeves.forearm;
    const sleevesR = createLongSleeveSegments(mat, trimMat);
    bundle.rightUpperSleeve = sleevesR.upper;
    bundle.rightForearmSleeve = sleevesR.forearm;

    const silverMat = new THREE.MeshStandardMaterial({
      color: '#CFD8DC',
      roughness: 0.22,
      metalness: 0.72,
    });
    const collarRing = new THREE.Mesh(new THREE.TorusGeometry(0.105, 0.02, 12, 24), silverMat);
    collarRing.rotation.x = Math.PI / 2;
    collarRing.position.set(0, 0.435, 0);
    torsoGroup.add(collarRing);

    const belt = new THREE.Mesh(new THREE.CylinderGeometry(0.145, 0.148, 0.045, 28), silverMat);
    belt.position.set(0, 0.07, 0);
    torsoGroup.add(belt);

    const starGeo = new THREE.ExtrudeGeometry(makeStarShape(0.036, 0.016), { depth: 0.012 });
    starGeo.center();
    const badge = new THREE.Mesh(
      starGeo,
      new THREE.MeshStandardMaterial({ color: '#FF9E6D', emissive: '#FF7043', emissiveIntensity: 0.25 })
    );
    badge.position.set(-0.056, 0.27, 0.158);
    torsoGroup.add(badge);
  }

  return bundle;
}

export function buildBottomMesh(
  id: string,
  color: string,
  pattern: FabricPattern,
  maxAnisotropy: number
): THREE.Group {
  const group = new THREE.Group();
  const isTulle = id === 'bot-tulle';
  const mat = makeToonFabricMat(color, pattern, maxAnisotropy, {
    transparent: isTulle,
    opacity: isTulle ? 0.85 : 1,
  });
  const trimMat = makeLaceMat('#FFFDF8');
  const outlineCol = adjustHex(color, -0.36);

  if (id === 'bot-pleated' || id === 'bot-tulle') {
    const waistband = new THREE.Mesh(new THREE.CylinderGeometry(0.136, 0.14, 0.042, 28), trimMat);
    waistband.position.set(0, 0.045, 0);
    group.add(waistband);

    const skirt = new THREE.Mesh(
      createPleatedSkirtGeometry(0.138, isTulle ? 0.36 : 0.31, isTulle ? 0.36 : 0.32, 22, 0.022, 0.01),
      mat
    );
    skirt.position.set(0, 0.04, 0);
    skirt.castShadow = true;
    if (!isTulle) attachCelOutline(skirt, 1.015, outlineCol);
    group.add(skirt);

    if (isTulle) {
      const inner = new THREE.Mesh(
        createPleatedSkirtGeometry(0.134, 0.29, 0.28, 14, 0.012, 0.008),
        new THREE.MeshToonMaterial({ color, gradientMap: getToonGradientMap(), side: THREE.DoubleSide })
      );
      inner.position.set(0, 0.035, 0);
      group.add(inner);

      const goldMat = new THREE.MeshStandardMaterial({ color: '#FFE082', roughness: 0.2, metalness: 0.75 });
      const starGeo = new THREE.ExtrudeGeometry(makeStarShape(0.02, 0.008), { depth: 0.006 });
      starGeo.center();
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * Math.PI * 2;
        const st = new THREE.Mesh(starGeo, goldMat);
        st.position.set(Math.sin(a) * 0.26, -0.17, Math.cos(a) * 0.26);
        st.rotation.y = a;
        group.add(st);
      }
    } else {
      const bow = createTailoredBow(adjustHex(color, -0.2), 0.45, true);
      bow.position.set(0, 0.038, 0.145);
      group.add(bow);
    }
  } else if (id === 'bot-shorts') {
    const waist = new THREE.Mesh(new THREE.CylinderGeometry(0.138, 0.146, 0.1, 24), mat);
    waist.position.set(0, 0.02, 0);
    group.add(waist);
    for (const side of [-1, 1]) {
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.082, 0.095, 0.19, 18), mat);
      leg.position.set(side * 0.072, -0.09, 0);
      leg.castShadow = true;
      group.add(leg);

      const cuff = new THREE.Mesh(new THREE.TorusGeometry(0.095, 0.013, 10, 18), trimMat);
      cuff.rotation.x = Math.PI / 2;
      cuff.position.set(side * 0.072, -0.175, 0);
      group.add(cuff);
    }
  } else {
    const waist = new THREE.Mesh(new THREE.CylinderGeometry(0.138, 0.146, 0.11, 24), mat);
    waist.position.set(0, 0.02, 0);
    group.add(waist);
    const r = id === 'bot-pajama' ? 0.082 : 0.068;
    for (const side of [-1, 1]) {
      const pantLeg = new THREE.Mesh(new THREE.CylinderGeometry(r, r * 0.85, 0.6, 18), mat);
      pantLeg.position.set(side * 0.072, -0.32, 0);
      pantLeg.castShadow = true;
      group.add(pantLeg);

      if (id === 'bot-overalls' || id === 'bot-pajama') {
        const cuff = new THREE.Mesh(new THREE.TorusGeometry(r * 0.86, 0.013, 10, 18), trimMat);
        cuff.rotation.x = Math.PI / 2;
        cuff.position.set(side * 0.072, -0.61, 0);
        group.add(cuff);
      }
    }

    if (id === 'bot-overalls') {
      const bib = new THREE.Mesh(new THREE.BoxGeometry(0.145, 0.15, 0.034), mat);
      bib.position.set(0, 0.14, 0.138);
      group.add(bib);

      const goldMat = new THREE.MeshStandardMaterial({ color: '#FFE082', roughness: 0.25, metalness: 0.7 });
      for (const side of [-1, 1]) {
        const strapCurve = new THREE.CatmullRomCurve3([
          new THREE.Vector3(side * 0.056, 0.21, 0.142),
          new THREE.Vector3(side * 0.075, 0.44, 0.035),
          new THREE.Vector3(side * 0.068, 0.22, -0.135),
          new THREE.Vector3(side * 0.06, 0.05, -0.14),
        ]);
        group.add(new THREE.Mesh(new THREE.TubeGeometry(strapCurve, 18, 0.014, 8, false), mat));

        const buckle = new THREE.Mesh(new THREE.BoxGeometry(0.024, 0.024, 0.012), goldMat);
        buckle.position.set(side * 0.056, 0.2, 0.158);
        group.add(buckle);
      }
    }
  }

  return group;
}

export function buildShoeMesh(
  id: string,
  color: string,
  _side: 'left' | 'right'
): THREE.Group {
  const group = new THREE.Group();
  const isGlass = id === 'shoe-crystal';
  const mat: THREE.Material = isGlass
    ? new THREE.MeshPhysicalMaterial({
        color,
        roughness: 0.06,
        metalness: 0.05,
        clearcoat: 1,
        transparent: true,
        opacity: 0.78,
        iridescence: 0.9,
      })
    : new THREE.MeshToonMaterial({
        color,
        gradientMap: getToonGradientMap(),
      });

  const soleMat = makeLaceMat('#FFFDF8');
  const sockMat = makeLaceMat('#FFFFFF');

  // Cute anime socks on Mary Janes, Sneakers, & Ballet shoes (classic Miracle Nikki detail!)
  if (id === 'shoe-maryjane' || id === 'shoe-sneaker' || id === 'shoe-ballet') {
    const sock = new THREE.Mesh(new THREE.CylinderGeometry(0.049, 0.04, 0.18, 18), sockMat);
    sock.position.set(0, 0.05, -0.015);
    group.add(sock);

    const laceTop = createRuffledRing(0.051, 0.009, 12, 0.004, sockMat);
    laceTop.position.set(0, 0.14, -0.015);
    group.add(laceTop);
  }

  // Dainty anime shoe resting flush at y = -0.14
  const sole = new THREE.Mesh(new THREE.CapsuleGeometry(0.048, 0.08, 8, 16), soleMat);
  sole.rotation.x = Math.PI / 2;
  sole.scale.set(1.04, 1, 0.4);
  sole.position.set(0, -0.118, 0.025);
  group.add(sole);

  const upper = new THREE.Mesh(new THREE.CapsuleGeometry(0.052, 0.072, 8, 16), mat);
  upper.rotation.x = Math.PI / 2;
  upper.scale.set(1, 1, 0.66);
  upper.position.set(0, -0.086, 0.025);
  upper.castShadow = true;
  group.add(upper);

  if (id === 'shoe-sneaker') {
    const toeCap = new THREE.Mesh(new THREE.SphereGeometry(0.048, 14, 12), soleMat);
    toeCap.scale.set(1, 0.6, 0.92);
    toeCap.position.set(0, -0.094, 0.068);
    group.add(toeCap);

    for (let l = 0; l < 2; l++) {
      const lace = new THREE.Mesh(new THREE.CapsuleGeometry(0.006, 0.042, 6, 8), soleMat);
      lace.rotation.z = Math.PI / 2;
      lace.position.set(0, -0.05, 0.018 + l * 0.02);
      group.add(lace);
    }
  } else if (id === 'shoe-rainboot') {
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.066, 0.056, 0.24, 18), mat);
    shaft.position.set(0, 0.035, -0.012);
    shaft.castShadow = true;
    group.add(shaft);

    const collar = new THREE.Mesh(new THREE.TorusGeometry(0.065, 0.012, 10, 18), soleMat);
    collar.rotation.x = Math.PI / 2;
    collar.position.set(0, 0.15, -0.012);
    group.add(collar);
  } else if (id === 'shoe-slipper') {
    const innerMat = new THREE.MeshToonMaterial({ color: '#FF9EB5', gradientMap: getToonGradientMap() });
    for (const earSide of [-1, 1]) {
      const ear = new THREE.Mesh(new THREE.CapsuleGeometry(0.014, 0.042, 6, 10), mat);
      ear.position.set(earSide * 0.02, -0.022, 0.058);
      ear.rotation.set(0.55, 0, earSide * -0.15);
      group.add(ear);
    }
    const nose = new THREE.Mesh(new THREE.SphereGeometry(0.012, 8, 8), innerMat);
    nose.position.set(0, -0.068, 0.085);
    group.add(nose);
  } else if (id === 'shoe-ballet') {
    const bow = createTailoredBow(adjustHex(color, -0.16), 0.28, false);
    bow.position.set(0, -0.055, 0.065);
    group.add(bow);

    for (let r = 0; r < 2; r++) {
      const ribbon = new THREE.Mesh(new THREE.TorusGeometry(0.05, 0.008, 8, 18), mat);
      ribbon.rotation.set(Math.PI / 2 + (r === 0 ? 0.25 : -0.25), 0, 0);
      ribbon.position.set(0, 0.0 + r * 0.032, -0.012);
      group.add(ribbon);
    }
  } else if (id === 'shoe-maryjane') {
    const strap = new THREE.Mesh(new THREE.TorusGeometry(0.052, 0.01, 10, 18), mat);
    strap.rotation.x = Math.PI / 2;
    strap.position.set(0, -0.038, -0.005);
    group.add(strap);

    const bow = createTailoredBow('#FFFDF8', 0.28, false);
    bow.position.set(0, -0.045, 0.056);
    group.add(bow);
  } else if (id === 'shoe-sandal') {
    const pMat = new THREE.MeshToonMaterial({ color: '#FFE082', gradientMap: getToonGradientMap() });
    const fl = new THREE.Group();
    fl.position.set(0, -0.048, 0.06);
    for (let p = 0; p < 5; p++) {
      const a = (p / 5) * Math.PI * 2;
      const pet = new THREE.Mesh(new THREE.SphereGeometry(0.012, 8, 8), pMat);
      pet.position.set(Math.cos(a) * 0.014, Math.sin(a) * 0.008, Math.sin(a) * 0.012);
      fl.add(pet);
    }
    group.add(fl);
  } else if (id === 'shoe-crystal') {
    const gem = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.02, 0),
      new THREE.MeshPhysicalMaterial({ color: '#FFFFFF', roughness: 0.05, clearcoat: 1 })
    );
    gem.position.set(0, -0.05, 0.072);
    group.add(gem);
  }

  return group;
}

export function buildBackMesh(id: string, color: string): THREE.Group {
  const group = new THREE.Group();
  const mat = new THREE.MeshToonMaterial({
    color,
    gradientMap: getToonGradientMap(),
  });

  if (id === 'back-bearpack') {
    const bag = new THREE.Mesh(new THREE.SphereGeometry(0.135, 22, 18), mat);
    bag.scale.set(1, 1.15, 0.68);
    bag.position.set(0, 0, -0.065);
    bag.castShadow = true;
    group.add(bag);

    for (const side of [-1, 1]) {
      const ear = new THREE.Mesh(new THREE.SphereGeometry(0.046, 14, 12), mat);
      ear.position.set(side * 0.09, 0.12, -0.065);
      group.add(ear);
    }
    const muzzle = new THREE.Mesh(
      new THREE.SphereGeometry(0.045, 14, 12),
      makeLaceMat('#FFF3E0')
    );
    muzzle.scale.set(1.1, 0.82, 0.52);
    muzzle.position.set(0, -0.015, -0.15);
    group.add(muzzle);

    const nose = new THREE.Mesh(
      new THREE.SphereGeometry(0.013, 8, 8),
      new THREE.MeshBasicMaterial({ color: '#5D4037' })
    );
    nose.position.set(0, -0.008, -0.175);
    group.add(nose);
  } else if (id === 'back-ribbon') {
    const bow = createTailoredBow(color, 1.85, true);
    bow.position.set(0, -0.02, -0.06);
    group.add(bow);
  } else if (id === 'back-jetpack') {
    const silverMat = new THREE.MeshStandardMaterial({
      color: '#ECEFF1',
      roughness: 0.25,
      metalness: 0.65,
    });
    const flameMat = new THREE.MeshBasicMaterial({ color: '#FF9E6D' });
    for (const side of [-1, 1]) {
      const tank = new THREE.Mesh(new THREE.CapsuleGeometry(0.056, 0.19, 8, 16), mat);
      tank.position.set(side * 0.072, 0.02, -0.065);
      tank.castShadow = true;
      group.add(tank);

      const cap = new THREE.Mesh(new THREE.ConeGeometry(0.056, 0.075, 16), silverMat);
      cap.position.set(side * 0.072, 0.16, -0.065);
      group.add(cap);

      const flame = new THREE.Mesh(new THREE.ConeGeometry(0.04, 0.1, 12), flameMat);
      flame.rotation.x = Math.PI;
      flame.position.set(side * 0.072, -0.13, -0.065);
      group.add(flame);
    }
  } else if (id === 'back-angelwings') {
    const featherMat = new THREE.MeshToonMaterial({
      color,
      gradientMap: getToonGradientMap(),
    });
    for (const side of [-1, 1]) {
      const wingGroup = new THREE.Group();
      wingGroup.position.set(side * 0.05, 0.05, -0.04);
      wingGroup.rotation.y = side * -0.42;

      const featherCount = 6;
      for (let f = 0; f < featherCount; f++) {
        const frac = f / (featherCount - 1);
        const len = 0.36 - frac * 0.14;
        const feather = new THREE.Mesh(
          new THREE.CapsuleGeometry(0.038 - frac * 0.008, len, 6, 12),
          featherMat
        );
        feather.scale.set(0.7, 1, 0.35);
        feather.position.set(side * (0.12 + (1 - frac) * 0.07), 0.12 - frac * 0.24, -0.008 * f);
        feather.rotation.z = side * (-1.1 + frac * 0.55);
        feather.castShadow = true;
        wingGroup.add(feather);
      }
      group.add(wingGroup);
    }
  } else if (id === 'back-butterfly') {
    const wingMat = new THREE.MeshPhysicalMaterial({
      color,
      roughness: 0.16,
      metalness: 0.12,
      clearcoat: 1,
      iridescence: 0.85,
      transparent: true,
      opacity: 0.82,
      side: THREE.DoubleSide,
    });
    const veinMat = new THREE.MeshStandardMaterial({ color: '#FFE082', roughness: 0.25, metalness: 0.65 });

    for (const side of [-1, 1]) {
      const wingPivot = new THREE.Group();
      wingPivot.position.set(side * 0.035, 0.035, -0.04);
      wingPivot.rotation.y = side * -0.44;

      const upperShape = new THREE.Shape();
      upperShape.moveTo(0, 0);
      upperShape.bezierCurveTo(0.24, 0.36, 0.52, 0.24, 0.41, -0.02);
      upperShape.bezierCurveTo(0.24, -0.08, 0.1, -0.05, 0, 0);

      const lowerShape = new THREE.Shape();
      lowerShape.moveTo(0, -0.02);
      lowerShape.bezierCurveTo(0.28, -0.07, 0.38, -0.3, 0.15, -0.34);
      lowerShape.bezierCurveTo(0.05, -0.26, 0.02, -0.13, 0, -0.02);

      for (const sh of [upperShape, lowerShape]) {
        const geo = new THREE.ExtrudeGeometry(sh, {
          depth: 0.012,
          bevelEnabled: true,
          bevelThickness: 0.006,
          bevelSize: 0.006,
        });
        const wMesh = new THREE.Mesh(geo, wingMat);
        wMesh.scale.x = side;
        wMesh.castShadow = true;
        wingPivot.add(wMesh);
      }

      const gem = new THREE.Mesh(new THREE.SphereGeometry(0.026, 10, 10), veinMat);
      gem.position.set(side * 0.24, 0.12, 0.012);
      wingPivot.add(gem);

      group.add(wingPivot);
    }
  }

  return group;
}

export function buildHandMesh(id: string, color: string): THREE.Group {
  const group = new THREE.Group();
  const mat = new THREE.MeshToonMaterial({ color, gradientMap: getToonGradientMap() });

  if (id === 'hand-wand') {
    const stick = new THREE.Mesh(
      new THREE.CylinderGeometry(0.011, 0.013, 0.38, 12),
      makeLaceMat('#FFFDF8')
    );
    stick.position.set(0, 0.13, 0.07);
    stick.rotation.x = 0.52;
    group.add(stick);

    const starGeo = new THREE.ExtrudeGeometry(makeStarShape(0.082, 0.036), {
      depth: 0.022,
      bevelEnabled: true,
      bevelThickness: 0.006,
      bevelSize: 0.006,
    });
    starGeo.center();
    const star = new THREE.Mesh(
      starGeo,
      new THREE.MeshStandardMaterial({
        color,
        roughness: 0.18,
        metalness: 0.65,
        emissive: color,
        emissiveIntensity: 0.2,
      })
    );
    star.position.set(0, 0.29, 0.16);
    group.add(star);

    const wandBow = createTailoredBow('#FF85A1', 0.4, true);
    wandBow.position.set(0, 0.21, 0.115);
    group.add(wandBow);
  } else if (id === 'hand-plush') {
    const bear = new THREE.Group();
    const body = new THREE.Mesh(new THREE.SphereGeometry(0.09, 16, 14), mat);
    bear.add(body);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.075, 16, 14), mat);
    head.position.set(0, 0.11, 0);
    bear.add(head);
    for (const s of [-1, 1]) {
      const ear = new THREE.Mesh(new THREE.SphereGeometry(0.028, 10, 10), mat);
      ear.position.set(s * 0.056, 0.165, 0);
      bear.add(ear);
    }
    const bow = createTailoredBow('#FF7EA1', 0.3, false);
    bow.position.set(0, 0.064, 0.065);
    bear.add(bow);
    bear.position.set(-0.03, 0.035, 0.08);
    group.add(bear);
  } else if (id === 'hand-bouquet') {
    const wrap = new THREE.Mesh(
      new THREE.ConeGeometry(0.082, 0.19, 16),
      makeLaceMat('#FFF3E0')
    );
    wrap.rotation.x = Math.PI + 0.35;
    wrap.position.set(0, 0.07, 0.07);
    group.add(wrap);
    const petalColors = [color, '#FFE082', '#C3A6FF'];
    for (let i = 0; i < 3; i++) {
      const a = (i / 3) * Math.PI * 2;
      const fl = new THREE.Mesh(
        new THREE.SphereGeometry(0.04, 12, 12),
        new THREE.MeshToonMaterial({ color: petalColors[i], gradientMap: getToonGradientMap() })
      );
      fl.position.set(Math.cos(a) * 0.038, 0.165, 0.105 + Math.sin(a) * 0.038);
      group.add(fl);
    }
  } else if (id === 'hand-camera') {
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.11, 0.068), mat);
    body.position.set(0, 0.018, 0.06);
    group.add(body);
    const lens = new THREE.Mesh(
      new THREE.CylinderGeometry(0.035, 0.038, 0.042, 16),
      new THREE.MeshStandardMaterial({ color: '#37474F', roughness: 0.18, metalness: 0.72 })
    );
    lens.rotation.x = Math.PI / 2;
    lens.position.set(0, 0.018, 0.105);
    group.add(lens);
  } else if (id === 'hand-lollipop') {
    const stick = new THREE.Mesh(
      new THREE.CylinderGeometry(0.01, 0.01, 0.28, 10),
      makeLaceMat('#FFFFFF')
    );
    stick.position.set(0, 0.1, 0.05);
    stick.rotation.x = 0.3;
    group.add(stick);
    const candy = new THREE.Mesh(
      new THREE.CylinderGeometry(0.092, 0.092, 0.03, 24),
      new THREE.MeshPhysicalMaterial({ color, roughness: 0.15, clearcoat: 0.95 })
    );
    candy.rotation.x = Math.PI / 2;
    candy.position.set(0, 0.24, 0.095);
    group.add(candy);
  } else if (id === 'hand-lantern') {
    const frameMat = new THREE.MeshStandardMaterial({ color: '#B87D5B', roughness: 0.4 });
    const glowMat = new THREE.MeshStandardMaterial({
      color: '#FFF59D',
      emissive: '#FFD54F',
      emissiveIntensity: 0.95,
      roughness: 0.2,
    });
    const lantern = new THREE.Mesh(new THREE.SphereGeometry(0.072, 16, 14), glowMat);
    lantern.scale.set(1, 1.25, 1);
    lantern.position.set(0, -0.085, 0.05);
    group.add(lantern);
    const cap = new THREE.Mesh(new THREE.ConeGeometry(0.08, 0.052, 14), frameMat);
    cap.position.set(0, 0.008, 0.05);
    group.add(cap);
  } else if (id === 'hand-scepter') {
    const goldMat = new THREE.MeshStandardMaterial({ color: '#FFE082', roughness: 0.18, metalness: 0.8 });
    const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.013, 0.013, 0.54, 12), goldMat);
    rod.position.set(0, 0.14, 0.07);
    rod.rotation.x = 0.25;
    group.add(rod);

    const orb = new THREE.Mesh(
      new THREE.SphereGeometry(0.072, 20, 18),
      new THREE.MeshPhysicalMaterial({
        color,
        roughness: 0.06,
        clearcoat: 1,
        emissive: color,
        emissiveIntensity: 0.22,
      })
    );
    orb.position.set(0, 0.42, 0.14);
    group.add(orb);

    const heartGeo = new THREE.ExtrudeGeometry(makeHeartShape(0.045), {
      depth: 0.015,
      bevelEnabled: true,
      bevelSize: 0.004,
      bevelThickness: 0.004,
    });
    heartGeo.center();
    const crest = new THREE.Mesh(heartGeo, goldMat);
    crest.position.set(0, 0.52, 0.155);
    group.add(crest);
  }

  return group;
}
