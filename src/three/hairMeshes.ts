import * as THREE from 'three';
import { adjustHex, getHairTexture, getToonGradientMap } from './proceduralTextures';

/**
 * Adds a delicate warm plum-tinted inverted-hull cel outline around anime meshes.
 */
export function attachCelOutline(
  mesh: THREE.Mesh,
  scaleFactor = 1.028,
  outlineColor = '#6B4453'
): void {
  const outlineMat = new THREE.MeshBasicMaterial({
    color: outlineColor,
    side: THREE.BackSide,
  });
  const outline = new THREE.Mesh(mesh.geometry, outlineMat);
  outline.scale.setScalar(scaleFactor);
  mesh.add(outline);
}

/**
 * Sweeps a smooth variable-radius oval hair lock along a 3D curve
 * from thick silky root down to a sharp anime pointed tip.
 */
export function createTaperedLock(
  points: THREE.Vector3[],
  radii: number[],
  tubularSegments = 20,
  radialSegments = 12,
  flatness = 0.65
): THREE.BufferGeometry {
  const curve = new THREE.CatmullRomCurve3(points);
  const frames = curve.computeFrenetFrames(tubularSegments, false);

  const positions: number[] = [];
  const normals: number[] = [];
  const uvs: number[] = [];
  const indices: number[] = [];

  const p = new THREE.Vector3();
  const normal = new THREE.Vector3();
  const vertex = new THREE.Vector3();

  const sampleRadius = (t: number) => {
    const scaled = t * (radii.length - 1);
    const i0 = Math.floor(scaled);
    const i1 = Math.min(radii.length - 1, i0 + 1);
    const f = scaled - i0;
    return radii[i0] * (1 - f) + radii[i1] * f;
  };

  for (let i = 0; i <= tubularSegments; i++) {
    const t = i / tubularSegments;
    curve.getPointAt(t, p);
    const r = Math.max(0.0015, sampleRadius(t));
    const N = frames.normals[i];
    const B = frames.binormals[i];

    for (let j = 0; j <= radialSegments; j++) {
      const v = (j / radialSegments) * Math.PI * 2;
      const sin = Math.sin(v);
      const cos = -Math.cos(v);

      normal.x = cos * N.x + sin * B.x * flatness;
      normal.y = cos * N.y + sin * B.y * flatness;
      normal.z = cos * N.z + sin * B.z * flatness;
      normal.normalize();

      vertex.x = p.x + r * (cos * N.x + sin * B.x * flatness);
      vertex.y = p.y + r * (cos * N.y + sin * B.y * flatness);
      vertex.z = p.z + r * (cos * N.z + sin * B.z * flatness);

      positions.push(vertex.x, vertex.y, vertex.z);
      normals.push(normal.x, normal.y, normal.z);
      uvs.push(j / radialSegments, 1 - t);
    }
  }

  for (let i = 0; i < tubularSegments; i++) {
    for (let j = 0; j < radialSegments; j++) {
      const a = (radialSegments + 1) * i + j;
      const b = (radialSegments + 1) * (i + 1) + j;
      const c = (radialSegments + 1) * (i + 1) + (j + 1);
      const d = (radialSegments + 1) * i + (j + 1);
      indices.push(a, b, d);
      indices.push(b, c, d);
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

export function createTailoredBow(color: string, scale = 1, includeTails = true): THREE.Group {
  const g = new THREE.Group();
  const mat = new THREE.MeshToonMaterial({
    color,
    gradientMap: getToonGradientMap(),
  });

  const loopShape = new THREE.Shape();
  loopShape.moveTo(0, 0);
  loopShape.bezierCurveTo(0.042, 0.055, 0.12, 0.058, 0.125, 0);
  loopShape.bezierCurveTo(0.12, -0.058, 0.042, -0.055, 0, 0);

  const loopGeo = new THREE.ExtrudeGeometry(loopShape, {
    depth: 0.02,
    bevelEnabled: true,
    bevelSegments: 2,
    steps: 1,
    bevelSize: 0.008,
    bevelThickness: 0.008,
  });
  loopGeo.translate(0, 0, -0.01);

  const rightLoop = new THREE.Mesh(loopGeo, mat);
  rightLoop.position.set(0.008, 0, 0);
  rightLoop.rotation.set(0.15, -0.22, 0.14);
  rightLoop.castShadow = true;
  g.add(rightLoop);

  const leftLoop = new THREE.Mesh(loopGeo, mat);
  leftLoop.scale.x = -1;
  leftLoop.position.set(-0.008, 0, 0);
  leftLoop.rotation.set(0.15, 0.22, -0.14);
  leftLoop.castShadow = true;
  g.add(leftLoop);

  const knot = new THREE.Mesh(new THREE.SphereGeometry(0.026, 12, 10), mat);
  knot.scale.set(0.95, 1.1, 0.9);
  g.add(knot);

  if (includeTails) {
    for (const side of [-1, 1]) {
      const tailGeo = createTaperedLock(
        [
          new THREE.Vector3(side * 0.008, -0.008, 0),
          new THREE.Vector3(side * 0.045, -0.072, 0.008),
          new THREE.Vector3(side * 0.07, -0.13, -0.008),
        ],
        [0.018, 0.024, 0.028],
        10,
        8,
        0.35
      );
      const tail = new THREE.Mesh(tailGeo, mat);
      tail.castShadow = true;
      g.add(tail);
    }
  }

  g.scale.setScalar(scale);
  return g;
}

/**
 * Fits anime head radius R = 0.255 (x*0.96, y*1.02, z*0.93) with full continuous
 * silky anime bangs, framing hime/cheek locks, and zero forehead comb-gaps.
 */
function createAnimeHairBase(
  hairMat: THREE.Material,
  outlineColor: string,
  bangVariant: 'air' | 'parted' | 'hime' | 'side',
  addAhoge = false
): THREE.Group {
  const g = new THREE.Group();

  // Snug anime crown cap
  const capGeo = new THREE.SphereGeometry(0.268, 36, 26, 0, Math.PI * 2, 0, Math.PI * 0.48);
  const cap = new THREE.Mesh(capGeo, hairMat);
  cap.scale.set(0.98, 1.03, 0.95);
  cap.rotation.x = -0.56;
  cap.position.set(0, 0.015, -0.014);
  cap.castShadow = true;
  attachCelOutline(cap, 1.022, outlineColor);
  g.add(cap);

  // Smooth back-skull hair volume
  const backShellGeo = new THREE.SphereGeometry(
    0.27,
    32,
    24,
    Math.PI * 0.88,
    Math.PI * 1.24,
    0.16,
    Math.PI * 0.68
  );
  const backShell = new THREE.Mesh(backShellGeo, hairMat);
  backShell.scale.set(0.98, 1.03, 0.96);
  backShell.position.set(0, 0.008, -0.01);
  backShell.castShadow = true;
  attachCelOutline(backShell, 1.022, outlineColor);
  g.add(backShell);

  // Continuous silky inner fringe curtain (eliminates bald gaps between bangs)
  const fringeCurtainGeo = new THREE.SphereGeometry(
    0.264,
    28,
    18,
    -Math.PI * 0.34,
    Math.PI * 0.68,
    0.28,
    0.64
  );
  const fringeCurtain = new THREE.Mesh(fringeCurtainGeo, hairMat);
  fringeCurtain.scale.set(0.98, 1.02, 0.95);
  fringeCurtain.rotation.y = Math.PI / 2;
  fringeCurtain.position.set(0, 0.008, 0.006);
  fringeCurtain.castShadow = true;
  g.add(fringeCurtain);

  // Layered silky anime bangs & wispy tips above the eyes
  if (bangVariant === 'air' || bangVariant === 'hime') {
    const bangSpecs = [
      { x: -0.155, yTip: 0.048, zTip: 0.195, rBase: 0.046 },
      { x: -0.085, yTip: 0.056, zTip: 0.232, rBase: 0.052 },
      { x: -0.025, yTip: 0.06, zTip: 0.244, rBase: 0.052 },
      { x: 0.032, yTip: 0.06, zTip: 0.244, rBase: 0.052 },
      { x: 0.09, yTip: 0.056, zTip: 0.232, rBase: 0.052 },
      { x: 0.155, yTip: 0.048, zTip: 0.195, rBase: 0.046 },
    ];
    for (const b of bangSpecs) {
      const geo = createTaperedLock(
        [
          new THREE.Vector3(b.x * 0.32, 0.262, 0.015),
          new THREE.Vector3(b.x * 0.85, 0.185, 0.215),
          new THREE.Vector3(b.x, b.yTip, b.zTip),
        ],
        [b.rBase, b.rBase * 0.78, 0.008],
        14,
        10,
        0.38
      );
      const mesh = new THREE.Mesh(geo, hairMat);
      mesh.castShadow = true;
      g.add(mesh);
    }
  } else if (bangVariant === 'parted') {
    for (const side of [-1, 1]) {
      for (let i = 0; i < 3; i++) {
        const off = i * 0.048;
        const geo = createTaperedLock(
          [
            new THREE.Vector3(side * 0.012, 0.255, 0.082),
            new THREE.Vector3(side * (0.08 + off), 0.17, 0.215 - i * 0.02),
            new THREE.Vector3(side * (0.17 + off * 0.8), 0.015 - i * 0.022, 0.16 - i * 0.028),
          ],
          [0.044, 0.038, 0.008],
          14,
          10,
          0.42
        );
        const mesh = new THREE.Mesh(geo, hairMat);
        mesh.castShadow = true;
        g.add(mesh);
      }
    }
  } else {
    const sweeps = [-0.1, -0.02, 0.06, 0.135];
    sweeps.forEach((sx, idx) => {
      const geo = createTaperedLock(
        [
          new THREE.Vector3(-0.09 + idx * 0.036, 0.256, 0.072),
          new THREE.Vector3(sx, 0.172, 0.232 - Math.abs(sx) * 0.1),
          new THREE.Vector3(sx + 0.06, 0.048 - idx * 0.008, 0.198 - Math.abs(sx) * 0.12),
        ],
        [0.044, 0.036, 0.008],
        12,
        10,
        0.4
      );
      const mesh = new THREE.Mesh(geo, hairMat);
      mesh.castShadow = true;
      g.add(mesh);
    });
  }

  // Framing anime side-locks / hime cheek strands
  for (const side of [-1, 1]) {
    const tipY = bangVariant === 'hime' ? -0.21 : -0.1;
    const wispGeo = createTaperedLock(
      [
        new THREE.Vector3(side * 0.218, 0.135, 0.108),
        new THREE.Vector3(side * 0.254, 0.01, 0.1),
        new THREE.Vector3(side * 0.216, tipY, 0.12),
      ],
      [0.04, 0.034, 0.008],
      14,
      10,
      0.52
    );
    const wisp = new THREE.Mesh(wispGeo, hairMat);
    wisp.castShadow = true;
    attachCelOutline(wisp, 1.038, outlineColor);
    g.add(wisp);
  }

  // Playful anime ahoge (cute little top hair curl!)
  if (addAhoge) {
    const ahogeGeo = createTaperedLock(
      [
        new THREE.Vector3(0, 0.252, 0.0),
        new THREE.Vector3(0.032, 0.34, 0.02),
        new THREE.Vector3(0.082, 0.358, 0.03),
      ],
      [0.015, 0.013, 0.003],
      12,
      8,
      0.7
    );
    g.add(new THREE.Mesh(ahogeGeo, hairMat));
  }

  return g;
}

export function buildHairMesh(id: string, color: string, maxAnisotropy = 4): THREE.Group {
  const group = new THREE.Group();
  const hairTex = getHairTexture(color, maxAnisotropy);
  const hairMat = new THREE.MeshToonMaterial({
    color: 0xffffff,
    map: hairTex,
    gradientMap: getToonGradientMap(),
  });
  const outlineColor = adjustHex(color, -0.34);

  const clipMat = new THREE.MeshToonMaterial({
    color: '#FF7EA1',
    gradientMap: getToonGradientMap(),
  });

  if (id === 'hair-bob') {
    group.add(createAnimeHairBase(hairMat, outlineColor, 'air', true));

    const bobAngles = [-2.5, -2.05, -1.6, -1.15, 1.15, 1.6, 2.05, 2.5, Math.PI];
    for (const a of bobAngles) {
      const x = Math.sin(a) * 0.256;
      const z = Math.cos(a) * 0.246;
      const geo = createTaperedLock(
        [
          new THREE.Vector3(x * 0.85, 0.11, z * 0.85),
          new THREE.Vector3(x * 1.08, -0.04, z * 1.06),
          new THREE.Vector3(x * 0.9, -0.19, z * 0.88),
        ],
        [0.068, 0.065, 0.018],
        14,
        12,
        0.6
      );
      const lock = new THREE.Mesh(geo, hairMat);
      lock.castShadow = true;
      attachCelOutline(lock, 1.03, outlineColor);
      group.add(lock);
    }

    for (let k = 0; k < 2; k++) {
      const pin = new THREE.Mesh(new THREE.CapsuleGeometry(0.01, 0.054, 6, 10), clipMat);
      pin.position.set(0.165, 0.14 - k * 0.032, 0.188);
      pin.rotation.set(0.15, 0.55, Math.PI / 2 - 0.32);
      group.add(pin);
    }
  } else if (id === 'hair-pigtails') {
    group.add(createAnimeHairBase(hairMat, outlineColor, 'parted', false));

    for (const side of [-1, 1]) {
      const bow = createTailoredBow('#FF7EA1', 0.86, true);
      bow.position.set(side * 0.237, -0.137, 0.086);
      bow.rotation.set(0.1, side * 0.32, side * 0.17);
      group.add(bow);

      const offsets = [
        { dx: 0, dz: -0.085, len: 1, width: 1 },
        { dx: 0.044, dz: -0.025, len: 0.81, width: 0.75 },
        { dx: -0.027, dz: 0.018, len: 0.93, width: 0.64 },
        { dx: 0.073, dz: -0.056, len: 0.94, width: 0.34 },
      ];
      for (const off of offsets) {
        const curlPoint = (radius: number, drop: number, depth: number) =>
          new THREE.Vector3(side * (radius + off.dx * Math.min(drop * 7, 1)),
            -0.135 - drop * off.len, depth + off.dz);
        const tailGeo = createTaperedLock(
          [
            curlPoint(0.207, 0, 0.012),
            curlPoint(0.286, 0.092, 0.012),
            curlPoint(0.353, 0.208, -0.026),
            curlPoint(0.335, 0.296, -0.052),
            curlPoint(0.273, 0.388, -0.02),
            curlPoint(0.292, 0.475, 0.026),
            curlPoint(0.374, 0.493, 0.038),
            curlPoint(0.402, 0.43, 0.02),
            curlPoint(0.366, 0.41, 0),
          ],
          [0.04, 0.079, 0.084, 0.076, 0.059, 0.045, 0.031, 0.016, 0.002].map(radius => radius * off.width),
          42,
          12,
          0.72
        );
        const tail = new THREE.Mesh(tailGeo, hairMat);
        tail.castShadow = true;
        attachCelOutline(tail, 1.008, outlineColor);
        group.add(tail);
      }
    }
  } else if (id === 'hair-buns') {
    group.add(createAnimeHairBase(hairMat, outlineColor, 'air', false));

    const pearlMat = new THREE.MeshPhysicalMaterial({
      color: '#FFF9FC',
      roughness: 0.12,
      clearcoat: 1,
    });

    for (const side of [-1, 1]) {
      const bunGroup = new THREE.Group();
      bunGroup.position.set(side * 0.195, 0.255, -0.018);
      bunGroup.rotation.z = side * -0.45;

      const core = new THREE.Mesh(new THREE.SphereGeometry(0.088, 20, 16), hairMat);
      core.scale.set(1, 0.88, 1);
      core.castShadow = true;
      attachCelOutline(core, 1.035, outlineColor);
      bunGroup.add(core);

      const twistRing = new THREE.Mesh(
        new THREE.TorusKnotGeometry(0.06, 0.022, 48, 10, 2, 3),
        hairMat
      );
      twistRing.rotation.x = Math.PI / 2;
      twistRing.position.y = 0.014;
      bunGroup.add(twistRing);

      for (let p = 0; p < 8; p++) {
        const pa = (p / 8) * Math.PI * 2;
        const pearl = new THREE.Mesh(new THREE.SphereGeometry(0.016, 10, 10), pearlMat);
        pearl.position.set(Math.cos(pa) * 0.08, -0.042, Math.sin(pa) * 0.08);
        bunGroup.add(pearl);
      }

      group.add(bunGroup);

      const tendrilGeo = createTaperedLock(
        [
          new THREE.Vector3(side * 0.238, 0.03, 0.015),
          new THREE.Vector3(side * 0.275, -0.12, 0.045),
          new THREE.Vector3(side * 0.23, -0.23, 0.085),
        ],
        [0.03, 0.024, 0.007],
        14,
        10,
        0.7
      );
      group.add(new THREE.Mesh(tendrilGeo, hairMat));
    }
  } else if (id === 'hair-princess' || id === 'hair-mermaid') {
    const isMermaid = id === 'hair-mermaid';
    group.add(createAnimeHairBase(hairMat, outlineColor, isMermaid ? 'side' : 'hime', false));

    const len = isMermaid ? 1.25 : 1.0;
    const strandCount = 9;
    for (let i = 0; i < strandCount; i++) {
      const frac = i / (strandCount - 1) - 0.5;
      const x = frac * 0.48;
      const zCurve = -0.245 + Math.abs(frac) * 0.155;
      const waveAmp = isMermaid ? 0.064 : 0.036;
      const lockGeo = createTaperedLock(
        [
          new THREE.Vector3(x * 0.78, 0.08, zCurve * 0.78),
          new THREE.Vector3(x * 1.04, -0.18 * len, zCurve - 0.04),
          new THREE.Vector3(x * 1.12 + Math.sin(i * 1.4) * waveAmp, -0.48 * len, zCurve + 0.015),
          new THREE.Vector3(x * 1.05 - Math.sin(i * 1.4) * waveAmp, -0.78 * len, zCurve - 0.03),
          new THREE.Vector3(x * 0.96, -1.0 * len, zCurve + 0.04),
        ],
        [0.068, 0.072, 0.062, 0.045, 0.012],
        24,
        12,
        0.58
      );
      const lock = new THREE.Mesh(lockGeo, hairMat);
      lock.castShadow = true;
      attachCelOutline(lock, 1.028, outlineColor);
      group.add(lock);
    }

    if (isMermaid) {
      const pearlMat = new THREE.MeshPhysicalMaterial({
        color: '#FFF9FC',
        roughness: 0.1,
        clearcoat: 1,
        iridescence: 0.85,
      });
      for (let p = 0; p < 7; p++) {
        const pearl = new THREE.Mesh(new THREE.SphereGeometry(0.02 - p * 0.0014, 12, 12), pearlMat);
        const side = p % 2 === 0 ? -1 : 1;
        pearl.position.set(side * (0.215 + (p % 3) * 0.026), 0.09 - p * 0.11, 0.11 - p * 0.02);
        group.add(pearl);
      }
      const starShape = new THREE.Shape();
      for (let s = 0; s < 10; s++) {
        const r = s % 2 === 0 ? 0.038 : 0.016;
        const a = (s * Math.PI) / 5;
        if (s === 0) starShape.moveTo(Math.cos(a) * r, Math.sin(a) * r);
        else starShape.lineTo(Math.cos(a) * r, Math.sin(a) * r);
      }
      const starGeo = new THREE.ExtrudeGeometry(starShape, {
        depth: 0.012,
        bevelEnabled: true,
        bevelSize: 0.003,
        bevelThickness: 0.003,
      });
      const starfish = new THREE.Mesh(
        starGeo,
        new THREE.MeshToonMaterial({ color: '#FF9E6D', gradientMap: getToonGradientMap() })
      );
      starfish.position.set(-0.215, 0.145, 0.155);
      starfish.rotation.set(-0.2, -0.7, 0.25);
      group.add(starfish);
    } else {
      const bow = createTailoredBow('#FF85A1', 0.58, true);
      bow.position.set(0.195, 0.165, 0.14);
      bow.rotation.set(-0.15, 0.75, -0.2);
      group.add(bow);
    }
  } else if (id === 'hair-ponytail') {
    group.add(createAnimeHairBase(hairMat, outlineColor, 'side', true));

    const bow = createTailoredBow('#FF7EA1', 0.9, true);
    bow.position.set(0, 0.185, -0.245);
    bow.rotation.x = 0.25;
    group.add(bow);

    for (let i = -2; i <= 2; i++) {
      const sx = i * 0.048;
      const tailGeo = createTaperedLock(
        [
          new THREE.Vector3(0, 0.175, -0.232),
          new THREE.Vector3(sx * 0.7, 0.26, -0.37),
          new THREE.Vector3(sx * 1.35, 0.02, -0.42 - Math.abs(i) * 0.015),
          new THREE.Vector3(sx * 1.5, -0.31, -0.35),
          new THREE.Vector3(sx * 1.25, -0.52, -0.28),
        ],
        [0.048, 0.07, 0.062, 0.042, 0.01],
        22,
        12,
        0.64
      );
      const lock = new THREE.Mesh(tailGeo, hairMat);
      lock.castShadow = true;
      attachCelOutline(lock, 1.03, outlineColor);
      group.add(lock);
    }
  } else if (id === 'hair-braids') {
    group.add(createAnimeHairBase(hairMat, outlineColor, 'parted', false));

    for (const side of [-1, 1]) {
      const linkCount = 7;
      for (let b = 0; b < linkCount; b++) {
        const t = b / (linkCount - 1);
        const y = 0.055 - b * 0.08;
        const x = side * (0.238 + Math.sin(t * 1.4) * 0.018);
        const z = 0.055 + t * 0.062;
        const sizeScale = 1 - t * 0.3;

        for (const sub of [-1, 1]) {
          const lobe = new THREE.Mesh(new THREE.SphereGeometry(0.042 * sizeScale, 14, 12), hairMat);
          lobe.scale.set(0.85, 1.35, 0.75);
          lobe.position.set(x + sub * 0.016 * sizeScale, y - (sub > 0 ? 0.018 : 0), z);
          lobe.rotation.z = sub * 0.55;
          lobe.castShadow = true;
          group.add(lobe);
        }
      }

      const bow = createTailoredBow('#FF7EA1', 0.58, true);
      bow.position.set(side * 0.252, -0.45, 0.14);
      bow.rotation.y = side * 0.3;
      group.add(bow);

      const tipGeo = createTaperedLock(
        [
          new THREE.Vector3(side * 0.252, -0.45, 0.125),
          new THREE.Vector3(side * 0.26, -0.54, 0.14),
          new THREE.Vector3(side * 0.242, -0.61, 0.155),
        ],
        [0.036, 0.03, 0.008],
        10,
        10,
        0.72
      );
      group.add(new THREE.Mesh(tipGeo, hairMat));
    }
  }

  return group;
}

export function buildHeadwearMesh(id: string, color: string): THREE.Group {
  const group = new THREE.Group();
  const mainMat = new THREE.MeshToonMaterial({
    color,
    gradientMap: getToonGradientMap(),
  });
  const bandMat = new THREE.MeshToonMaterial({
    color: '#FFF8F0',
    gradientMap: getToonGradientMap(),
  });

  const makeHeadband = (mat: THREE.Material) => {
    const band = new THREE.Mesh(new THREE.TorusGeometry(0.268, 0.017, 12, 36, Math.PI * 1.12), mat);
    band.rotation.set(-0.22, 0, -Math.PI * 0.06);
    band.position.set(0, 0.025, 0.015);
    return band;
  };

  if (id === 'head-bow') {
    group.add(makeHeadband(mainMat));
    const bow = createTailoredBow(color, 1.08, true);
    bow.position.set(0.1, 0.275, 0.095);
    bow.rotation.set(-0.18, 0.25, -0.25);
    group.add(bow);
  } else if (id === 'head-catears') {
    group.add(makeHeadband(bandMat));
    const innerMat = new THREE.MeshToonMaterial({ color: '#FFB0C6', gradientMap: getToonGradientMap() });
    for (const side of [-1, 1]) {
      const earPivot = new THREE.Group();
      earPivot.position.set(side * 0.165, 0.275, 0.055);
      earPivot.rotation.z = side * -0.34;

      const outer = new THREE.Mesh(new THREE.ConeGeometry(0.078, 0.15, 20), mainMat);
      outer.scale.set(1.05, 1, 0.65);
      outer.castShadow = true;
      earPivot.add(outer);

      const inner = new THREE.Mesh(new THREE.ConeGeometry(0.045, 0.095, 16), innerMat);
      inner.scale.set(1, 1, 0.45);
      inner.position.set(0, -0.008, 0.024);
      earPivot.add(inner);

      const bell = new THREE.Mesh(
        new THREE.SphereGeometry(0.02, 12, 12),
        new THREE.MeshStandardMaterial({ color: '#FFE082', roughness: 0.2, metalness: 0.78 })
      );
      bell.position.set(side * -0.028, -0.065, 0.038);
      earPivot.add(bell);

      group.add(earPivot);
    }
  } else if (id === 'head-strawhat') {
    const strawMat = new THREE.MeshToonMaterial({ color, gradientMap: getToonGradientMap() });
    const pts = [
      new THREE.Vector2(0.0, 0.17),
      new THREE.Vector2(0.2, 0.165),
      new THREE.Vector2(0.245, 0.125),
      new THREE.Vector2(0.26, 0.022),
      new THREE.Vector2(0.47, -0.022),
      new THREE.Vector2(0.49, -0.006),
    ];
    const hat = new THREE.Mesh(new THREE.LatheGeometry(pts, 40), strawMat);
    hat.position.set(0, 0.215, -0.018);
    hat.rotation.x = -0.16;
    hat.castShadow = true;
    group.add(hat);

    const ribbon = new THREE.Mesh(
      new THREE.CylinderGeometry(0.258, 0.265, 0.044, 36, 1, true),
      new THREE.MeshToonMaterial({ color: '#FF7EA1', gradientMap: getToonGradientMap(), side: THREE.DoubleSide })
    );
    ribbon.position.set(0, 0.258, -0.016);
    ribbon.rotation.x = -0.16;
    group.add(ribbon);

    const hatBow = createTailoredBow('#FF7EA1', 0.65, true);
    hatBow.position.set(0.195, 0.252, 0.17);
    hatBow.rotation.set(-0.1, 0.75, -0.1);
    group.add(hatBow);
  } else if (id === 'head-beret') {
    const pts = [
      new THREE.Vector2(0.0, 0.125),
      new THREE.Vector2(0.155, 0.12),
      new THREE.Vector2(0.295, 0.068),
      new THREE.Vector2(0.3, 0.016),
      new THREE.Vector2(0.235, -0.016),
    ];
    const beret = new THREE.Mesh(new THREE.LatheGeometry(pts, 36), mainMat);
    beret.position.set(0.055, 0.23, -0.01);
    beret.rotation.set(-0.12, 0, -0.26);
    beret.castShadow = true;
    group.add(beret);

    const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.016, 0.048, 12), mainMat);
    stem.position.set(0.082, 0.36, -0.015);
    stem.rotation.z = -0.26;
    group.add(stem);

    const pearlPin = new THREE.Mesh(
      new THREE.SphereGeometry(0.023, 12, 12),
      new THREE.MeshPhysicalMaterial({ color: '#FFFDF8', roughness: 0.12, clearcoat: 1 })
    );
    pearlPin.position.set(0.225, 0.24, 0.18);
    group.add(pearlPin);
  } else if (id === 'head-bunny') {
    group.add(makeHeadband(mainMat));
    const innerMat = new THREE.MeshToonMaterial({ color: '#FFA5BE', gradientMap: getToonGradientMap() });
    for (const side of [-1, 1]) {
      const earPivot = new THREE.Group();
      earPivot.position.set(side * 0.115, 0.27, 0.015);
      earPivot.rotation.z = side * -0.18;
      if (side === 1) earPivot.rotation.x = 0.28;

      const earGeo = createTaperedLock(
        [
          new THREE.Vector3(0, 0, 0),
          new THREE.Vector3(side * 0.015, 0.12, 0.008),
          new THREE.Vector3(side * 0.008, 0.24, side === 1 ? 0.045 : 0),
        ],
        [0.04, 0.056, 0.016],
        14,
        12,
        0.55
      );
      const ear = new THREE.Mesh(earGeo, mainMat);
      ear.castShadow = true;
      earPivot.add(ear);

      const inner = new THREE.Mesh(new THREE.CapsuleGeometry(0.022, 0.125, 8, 12), innerMat);
      inner.position.set(side * 0.008, 0.115, 0.018);
      inner.scale.set(1, 1, 0.38);
      earPivot.add(inner);

      group.add(earPivot);
    }
  } else if (id === 'head-crown') {
    const goldMat = new THREE.MeshStandardMaterial({
      color,
      roughness: 0.18,
      metalness: 0.85,
    });
    const gemMat = new THREE.MeshPhysicalMaterial({
      color: '#FF5C8D',
      roughness: 0.05,
      metalness: 0.08,
      clearcoat: 1,
    });
    const pearlMat = new THREE.MeshPhysicalMaterial({
      color: '#FFFDF9',
      roughness: 0.12,
      clearcoat: 1,
    });

    const crownGroup = new THREE.Group();
    crownGroup.position.set(0, 0.268, 0.022);
    crownGroup.rotation.x = 0.12;

    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.13, 0.016, 12, 32), goldMat);
    ring.rotation.x = Math.PI / 2;
    crownGroup.add(ring);

    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      const archCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(Math.sin(a - 0.35) * 0.126, 0.0, Math.cos(a - 0.35) * 0.126),
        new THREE.Vector3(Math.sin(a) * 0.138, 0.095 + (i === 0 ? 0.03 : 0), Math.cos(a) * 0.138),
        new THREE.Vector3(Math.sin(a + 0.35) * 0.126, 0.0, Math.cos(a + 0.35) * 0.126),
      ]);
      const arch = new THREE.Mesh(new THREE.TubeGeometry(archCurve, 12, 0.009, 8, false), goldMat);
      crownGroup.add(arch);

      const tip = new THREE.Mesh(
        new THREE.SphereGeometry(i === 0 ? 0.02 : 0.015, 10, 10),
        i % 2 === 0 ? gemMat : pearlMat
      );
      tip.position.set(Math.sin(a) * 0.138, 0.108 + (i === 0 ? 0.03 : 0), Math.cos(a) * 0.138);
      crownGroup.add(tip);
    }

    const frontGem = new THREE.Mesh(new THREE.OctahedronGeometry(0.025, 0), gemMat);
    frontGem.position.set(0, 0.04, 0.138);
    crownGroup.add(frontGem);

    group.add(crownGroup);
  } else if (id === 'head-unicorn') {
    group.add(makeHeadband(mainMat));
    const hornMat = new THREE.MeshPhysicalMaterial({
      color: '#FFE680',
      roughness: 0.18,
      metalness: 0.52,
      clearcoat: 1,
    });
    const hornGeo = createTaperedLock(
      [
        new THREE.Vector3(0, 0.268, 0.08),
        new THREE.Vector3(0, 0.375, 0.118),
        new THREE.Vector3(0, 0.495, 0.155),
      ],
      [0.042, 0.024, 0.005],
      18,
      14,
      1
    );
    const horn = new THREE.Mesh(hornGeo, hornMat);
    horn.castShadow = true;
    group.add(horn);

    for (let r = 0; r < 4; r++) {
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.034 - r * 0.006, 0.006, 8, 16), hornMat);
      ring.position.set(0, 0.298 + r * 0.045, 0.092 + r * 0.014);
      ring.rotation.x = Math.PI / 2 - 0.32;
      group.add(ring);
    }

    for (const side of [-1, 1]) {
      const ear = new THREE.Mesh(new THREE.ConeGeometry(0.052, 0.118, 14), mainMat);
      ear.scale.set(1, 1, 0.55);
      ear.position.set(side * 0.145, 0.295, 0.045);
      ear.rotation.z = side * -0.45;
      group.add(ear);
    }

    const flowerColors = ['#FF85A1', '#FFE082', '#8CE0C5', '#C3A6FF'];
    for (let i = 0; i < 4; i++) {
      const fx = (i - 1.5) * 0.064;
      const flGroup = new THREE.Group();
      flGroup.position.set(fx, 0.278, 0.122 - Math.abs(fx) * 0.24);
      const pMat = new THREE.MeshToonMaterial({ color: flowerColors[i], gradientMap: getToonGradientMap() });
      for (let p = 0; p < 5; p++) {
        const pa = (p / 5) * Math.PI * 2;
        const pet = new THREE.Mesh(new THREE.SphereGeometry(0.016, 8, 8), pMat);
        pet.position.set(Math.cos(pa) * 0.018, Math.sin(pa) * 0.018, 0);
        flGroup.add(pet);
      }
      const center = new THREE.Mesh(
        new THREE.SphereGeometry(0.011, 8, 8),
        new THREE.MeshBasicMaterial({ color: '#FFF59D' })
      );
      center.position.z = 0.01;
      flGroup.add(center);
      group.add(flGroup);
    }
  }

  return group;
}
