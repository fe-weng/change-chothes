import * as THREE from 'three';
import type { DollExpression, FabricPattern } from '../game/types';

const patternCache = new Map<string, THREE.CanvasTexture>();
const faceCache = new Map<string, THREE.CanvasTexture>();
const hairCache = new Map<string, THREE.CanvasTexture>();
let shadowTexture: THREE.CanvasTexture | null = null;
let toonGradientTexture: THREE.DataTexture | null = null;

export function adjustHex(hex: string, amount: number): string {
  const c = new THREE.Color(hex);
  const hsl = { h: 0, s: 0, l: 0 };
  c.getHSL(hsl);
  hsl.l = THREE.MathUtils.clamp(hsl.l + amount, 0.04, 0.98);
  c.setHSL(hsl.h, hsl.s, hsl.l);
  return `#${c.getHexString()}`;
}

/**
 * 4-step smooth-edged cel-shading gradient map for Miracle Nikki / anime 2.5D style.
 */
export function getToonGradientMap(): THREE.DataTexture {
  if (toonGradientTexture) return toonGradientTexture;
  // Bright luminous Miracle Nikki anime cel ramp (warm porcelain shadows, zero muddy grey)
  const steps = new Uint8Array([
    210, 198, 214, 255, // soft warm lavender-rose shadow
    234, 228, 238, 255, // luminous pastel midtone
    249, 247, 250, 255, // sunlit primary color
    255, 255, 255, 255, // crisp anime highlight
  ]);
  const tex = new THREE.DataTexture(steps, 4, 1, THREE.RGBAFormat);
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  toonGradientTexture = tex;
  return tex;
}

export function getFabricTexture(
  pattern: FabricPattern,
  baseHex: string,
  maxAnisotropy = 4
): THREE.CanvasTexture {
  const key = `${pattern}:${baseHex}`;
  const cached = patternCache.get(key);
  if (cached) return cached;

  const size = 512;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d')!;

  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, size, size);

  // Subtle silk/cotton anime shading weave
  ctx.fillStyle = 'rgba(255, 255, 255, 0.04)';
  for (let y = 0; y < size; y += 6) {
    ctx.fillRect(0, y, size, 2);
  }

  const lightTint = adjustHex(baseHex, 0.24);
  const softDark = adjustHex(baseHex, -0.14);

  if (pattern === 'polka') {
    const step = 128;
    for (let y = 0; y < size; y += step) {
      for (let x = 0; x < size; x += step) {
        const offset = (y / step) % 2 === 0 ? 0 : step / 2;
        const px = (x + offset) % size;
        const py = y + step / 2;
        ctx.fillStyle = 'rgba(255, 255, 255, 0.34)';
        ctx.beginPath();
        ctx.arc(px, py, 20, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = 'rgba(255, 255, 255, 0.9)';
        ctx.beginPath();
        ctx.arc(px, py, 14, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  } else if (pattern === 'stripes') {
    const stripeW = 48;
    for (let x = 0; x < size; x += stripeW * 2) {
      ctx.fillStyle = lightTint;
      ctx.fillRect(x, 0, stripeW, size);
      ctx.fillStyle = 'rgba(255,255,255,0.4)';
      ctx.fillRect(x + stripeW - 6, 0, 4, size);
    }
  } else if (pattern === 'gingham') {
    ctx.fillStyle = 'rgba(255, 255, 255, 0.48)';
    const cell = 64;
    for (let x = 0; x < size; x += cell * 2) {
      ctx.fillRect(x, 0, cell, size);
    }
    for (let y = 0; y < size; y += cell * 2) {
      ctx.fillRect(0, y, size, cell);
    }
    ctx.fillStyle = softDark;
    ctx.globalAlpha = 0.2;
    for (let y = 0; y < size; y += cell * 2) {
      for (let x = 0; x < size; x += cell * 2) {
        ctx.fillRect(x, y, cell, cell);
      }
    }
    ctx.globalAlpha = 1;
  } else if (pattern === 'stars') {
    const positions = [
      [78, 84, 22],
      [272, 114, 16],
      [420, 232, 24],
      [164, 318, 20],
      [352, 412, 22],
      [68, 434, 15],
    ];
    for (const [cx, cy, r] of positions) {
      ctx.fillStyle = 'rgba(255, 242, 175, 0.45)';
      drawStar(ctx, cx, cy, 4, r * 1.25, r * 0.4);
      ctx.fillStyle = 'rgba(255, 252, 226, 0.95)';
      drawStar(ctx, cx, cy, 4, r, r * 0.34);
    }
    ctx.fillStyle = 'rgba(255, 255, 255, 0.78)';
    for (const [dx, dy] of [
      [195, 70],
      [460, 96],
      [60, 238],
      [295, 275],
      [124, 465],
      [455, 365],
    ]) {
      ctx.beginPath();
      ctx.arc(dx, dy, 4, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.wrapS = THREE.RepeatWrapping;
  texture.wrapT = THREE.RepeatWrapping;
  texture.repeat.set(3, 1.5);
  texture.anisotropy = maxAnisotropy;
  texture.needsUpdate = true;

  patternCache.set(key, texture);
  return texture;
}

export function getHairTexture(baseHex: string, maxAnisotropy = 4): THREE.CanvasTexture {
  const cached = hairCache.get(baseHex);
  if (cached) return cached;

  const w = 256;
  const h = 256;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d')!;

  const grad = ctx.createLinearGradient(0, 0, 0, h);
  grad.addColorStop(0, adjustHex(baseHex, 0.02));
  grad.addColorStop(0.32, adjustHex(baseHex, 0.08));
  grad.addColorStop(0.55, adjustHex(baseHex, 0.14));
  grad.addColorStop(1, baseHex);
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, w, h);

  // Silky subtle anime strand shimmer (avoid harsh dark vertical striping)
  for (let x = 0; x < w; x += 4) {
    const shade = (Math.sin(x * 0.36) + Math.cos(x * 0.17)) * 0.5;
    ctx.fillStyle =
      shade > 0
        ? `rgba(255, 255, 255, ${0.03 + shade * 0.04})`
        : `rgba(45, 20, 32, ${0.015 - shade * 0.025})`;
    ctx.fillRect(x, 0, 2, h);
  }

  // Iconic anime "angel ring" hair shine band
  const halo = ctx.createLinearGradient(0, h * 0.25, 0, h * 0.45);
  halo.addColorStop(0, 'rgba(255,255,255,0)');
  halo.addColorStop(0.5, 'rgba(255,255,255,0.22)');
  halo.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = halo;
  ctx.fillRect(0, h * 0.25, w, h * 0.2);

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.wrapS = THREE.RepeatWrapping;
  texture.wrapT = THREE.RepeatWrapping;
  texture.anisotropy = maxAnisotropy;
  texture.needsUpdate = true;

  hairCache.set(baseHex, texture);
  return texture;
}

/**
 * 1024x1024 Illustrated Anime / Miracle Nikki style face texture
 * aligned precisely to SphereGeometry(..., -Math.PI/2, Math.PI*2).
 * Remember on UV sphere: horizontal angular scale is 0.5x vertical scale,
 * so drawing ellipses with ry ≈ 2.0 * rx produces clean, well-proportioned eyes.
 */
export function getAnimeFaceTexture(
  expression: DollExpression,
  skinTone: string,
  blush: boolean,
  maxAnisotropy = 4
): THREE.CanvasTexture {
  const key = `anime3:${expression}:${skinTone}:${blush ? 1 : 0}`;
  const cached = faceCache.get(key);
  if (cached) return cached;

  const w = 1024;
  const h = 1024;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d')!;

  ctx.fillStyle = skinTone;
  ctx.fillRect(0, 0, w, h);

  const cx = w / 2; // 512 = +Z front
  const eyeY = 552;
  const eyeOffsetX = 60;

  // Soft luminous 2D anime facial highlight across cheeks and forehead
  const glowGrad = ctx.createRadialGradient(cx, 560, 20, cx, 560, 175);
  glowGrad.addColorStop(0, 'rgba(255, 248, 244, 0.28)');
  glowGrad.addColorStop(0.65, 'rgba(255, 236, 230, 0.1)');
  glowGrad.addColorStop(1, 'rgba(255, 236, 230, 0)');
  ctx.fillStyle = glowGrad;
  ctx.fillRect(cx - 220, 340, 440, 460);

  // Soft anime cheek blush & cute highlight dots right under eyes
  if (blush || expression === 'shy') {
    const alpha = expression === 'shy' ? 0.58 : 0.42;
    for (const side of [-1, 1]) {
      const bx = cx + side * 76;
      const by = 632;
      const grad = ctx.createRadialGradient(0, 0, 3, 0, 0, 44);
      grad.addColorStop(0, `rgba(255, 114, 152, ${alpha})`);
      grad.addColorStop(0.55, `rgba(255, 152, 182, ${alpha * 0.48})`);
      grad.addColorStop(1, 'rgba(255, 114, 152, 0)');
      ctx.save();
      ctx.translate(bx, by);
      ctx.scale(1.1, 1.45);
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(0, 0, 44, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      // Glossy anime cheek highlight dots
      ctx.fillStyle = 'rgba(255, 255, 255, 0.65)';
      ctx.beginPath();
      ctx.ellipse(bx - side * 6, by - 10, 3.2, 6, 0, 0, Math.PI * 2);
      ctx.fill();

      if (expression === 'shy') {
        ctx.strokeStyle = 'rgba(255, 86, 128, 0.64)';
        ctx.lineWidth = 3.4;
        ctx.lineCap = 'round';
        for (let i = -1; i <= 1; i++) {
          ctx.beginPath();
          ctx.moveTo(bx + i * 11 - 3, by + 12);
          ctx.lineTo(bx + i * 11 + 4, by - 9);
          ctx.stroke();
        }
      }
    }
  }

  // Delicate anime eyebrows
  ctx.strokeStyle = '#6E453B';
  ctx.lineWidth = 5;
  ctx.lineCap = 'round';
  for (const side of [-1, 1]) {
    const ex = cx + side * eyeOffsetX;
    ctx.beginPath();
    if (expression === 'shy') {
      ctx.moveTo(ex - side * 19, eyeY - 82);
      ctx.quadraticCurveTo(ex, eyeY - 94, ex + side * 18, eyeY - 96);
    } else {
      ctx.moveTo(ex - side * 19, eyeY - 90);
      ctx.quadraticCurveTo(ex, eyeY - 108, ex + side * 19, eyeY - 84);
    }
    ctx.stroke();
  }

  const drawAnimeOpenEye = (ex: number, ey: number, side: -1 | 1, starry = false) => {
    // Subtle soft rose-peach upper eyelid crease
    ctx.strokeStyle = 'rgba(210, 124, 140, 0.56)';
    ctx.lineWidth = 3.2;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(ex - side * 25, ey - 66);
    ctx.quadraticCurveTo(ex, ey - 82, ex + side * 26, ey - 58);
    ctx.stroke();

    // Large dreamy anime sclera oval
    ctx.save();
    ctx.beginPath();
    ctx.ellipse(ex, ey + 3, 33, 62, 0, 0, Math.PI * 2);
    ctx.clip();

    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(ex - 36, ey - 72, 72, 144);

    // Upper sclera soft periwinkle-lavender shadow
    const sclShadow = ctx.createLinearGradient(0, ey - 66, 0, ey - 10);
    sclShadow.addColorStop(0, 'rgba(178, 170, 218, 0.56)');
    sclShadow.addColorStop(1, 'rgba(178, 170, 218, 0)');
    ctx.fillStyle = sclShadow;
    ctx.fillRect(ex - 36, ey - 68, 72, 62);

    // Miracle Nikki Jewel Iris (warm berry-plum -> sakura-peach amber)
    const irisCx = ex - side * 1.5;
    const irisCy = ey + 4;
    const irisGrad = ctx.createLinearGradient(0, irisCy - 52, 0, irisCy + 52);
    irisGrad.addColorStop(0, '#36192A');
    irisGrad.addColorStop(0.38, '#722046');
    irisGrad.addColorStop(0.72, '#D84576');
    irisGrad.addColorStop(1, '#FFBE97');

    ctx.fillStyle = irisGrad;
    ctx.beginPath();
    ctx.ellipse(irisCx, irisCy, 27, 56, 0, 0, Math.PI * 2);
    ctx.fill();

    // Crisp outer iris rim
    ctx.strokeStyle = '#2B1320';
    ctx.lineWidth = 3.6;
    ctx.stroke();

    // Luminous warm crescent at lower iris
    ctx.save();
    ctx.translate(irisCx, irisCy);
    ctx.scale(1, 2);
    ctx.fillStyle = '#ffdeb4';
    for (let ray = -5; ray <= 5; ray++) {
      ctx.save();
      ctx.rotate(ray * 0.24);
      ctx.globalAlpha = ray % 2 ? 0.3 : 0.55;
      ctx.beginPath();
      ctx.ellipse(0, 20, 1.4, ray % 2 ? 3 : 5, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
    ctx.restore();

    // Deep glossy anime pupil
    ctx.fillStyle = '#210F1B';
    ctx.beginPath();
    ctx.ellipse(irisCx, irisCy - 7, 12, 27, 0, 0, Math.PI * 2);
    ctx.fill();

    if (starry) {
      ctx.fillStyle = '#FFE97D';
      ctx.save();
      ctx.translate(irisCx, irisCy + 2);
      ctx.scale(0.55, 1.15);
      drawStar(ctx, 0, 0, 4, 20, 7.5);
      ctx.fillStyle = '#FFFFFF';
      drawStar(ctx, 0, 0, 4, 11, 4.2);
      ctx.restore();
    }

    // Iconic large Miracle Nikki specular catchlights
    ctx.fillStyle = 'rgba(255, 255, 255, 0.98)';
    ctx.beginPath();
    ctx.ellipse(irisCx - 11, irisCy - 24, 6.6, 13, -0.12, 0, Math.PI * 2);
    ctx.fill();

    ctx.beginPath();
    ctx.ellipse(irisCx + 9, irisCy + 20, 4.2, 8.4, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.beginPath();
    ctx.ellipse(irisCx + 8, irisCy - 29, 2.8, 5.5, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();

    // Thick velvety upper eyelash arc + delicate winged outer tips
    ctx.strokeStyle = '#2E1722';
    ctx.lineWidth = 10;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(ex - side * 29, ey - 10);
    ctx.bezierCurveTo(
      ex - side * 14,
      ey - 77,
      ex + side * 16,
      ey - 85,
      ex + side * 31,
      ey - 13
    );
    ctx.stroke();

    ctx.fillStyle = '#401C2B';
    for (const [offset, height] of [[14, 53], [22, 41], [28, 26]]) {
      const start = ex + side * offset;
      const top = ey - height;
      ctx.beginPath();
      ctx.moveTo(start - side * 4, top);
      ctx.quadraticCurveTo(start + side * 5, top - 5, start + side * 10, top - 22);
      ctx.quadraticCurveTo(start + side * 8, top - 3, start + side * 2, top + 5);
      ctx.fill();
    }

    ctx.lineWidth = 3.4;
    ctx.beginPath();
    ctx.moveTo(ex + side * 29, ey - 11);
    ctx.lineTo(ex + side * 36, ey - 18);
    ctx.stroke();

    // Soft rose-brown lower lash accent
    ctx.strokeStyle = 'rgba(78, 42, 54, 0.56)';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(ex - side * 14, ey + 62);
    ctx.quadraticCurveTo(ex, ey + 66, ex + side * 15, ey + 60);
    ctx.stroke();
  };

  const drawHappyArcEye = (ex: number, ey: number, side: -1 | 1) => {
    ctx.strokeStyle = '#2E1722';
    ctx.lineWidth = 8.6;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(ex - side * 25, ey + 6);
    ctx.quadraticCurveTo(ex, ey - 34, ex + side * 26, ey + 8);
    ctx.stroke();

    ctx.lineWidth = 4.4;
    ctx.beginPath();
    ctx.moveTo(ex + side * 21, ey + 1);
    ctx.lineTo(ex + side * 31, ey - 11);
    ctx.stroke();
  };

  const drawSleepyEye = (ex: number, ey: number, side: -1 | 1) => {
    ctx.strokeStyle = '#3B222D';
    ctx.lineWidth = 7;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(ex - side * 24, ey + 2);
    ctx.quadraticCurveTo(ex, ey + 28, ex + side * 25, ey + 2);
    ctx.stroke();

    ctx.lineWidth = 3.2;
    for (const dx of [-10, 0, 10]) {
      ctx.beginPath();
      ctx.moveTo(ex + dx, ey + 15);
      ctx.lineTo(ex + dx + side * 2.5, ey + 28);
      ctx.stroke();
    }
  };

  if (expression === 'wink') {
    drawAnimeOpenEye(cx - eyeOffsetX, eyeY, -1);
    drawHappyArcEye(cx + eyeOffsetX, eyeY, 1);
  } else if (expression === 'giggle') {
    drawHappyArcEye(cx - eyeOffsetX, eyeY, -1);
    drawHappyArcEye(cx + eyeOffsetX, eyeY, 1);
  } else if (expression === 'sleepy') {
    drawSleepyEye(cx - eyeOffsetX, eyeY, -1);
    drawSleepyEye(cx + eyeOffsetX, eyeY, 1);
  } else if (expression === 'starry') {
    drawAnimeOpenEye(cx - eyeOffsetX, eyeY, -1, true);
    drawAnimeOpenEye(cx + eyeOffsetX, eyeY, 1, true);
  } else {
    drawAnimeOpenEye(cx - eyeOffsetX, eyeY, -1);
    drawAnimeOpenEye(cx + eyeOffsetX, eyeY, 1);
  }

  // Minimal delicate anime nose dot
  ctx.fillStyle = adjustHex(skinTone, -0.13);
  ctx.beginPath();
  ctx.ellipse(cx, 624, 2.3, 3.8, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#fff4dd';
  ctx.beginPath();
  ctx.ellipse(cx - 2, 616, 2.2, 4, 0, 0, Math.PI * 2);
  ctx.fill();

  // Sweet anime cherry lips
  ctx.strokeStyle = '#C8526E';
  ctx.lineWidth = 4.6;
  ctx.lineCap = 'round';
  if (expression === 'giggle' || expression === 'starry' || expression === 'smile') {
    const lips = ctx.createLinearGradient(0, 651, 0, 695);
    lips.addColorStop(0, '#762337');
    lips.addColorStop(0.55, '#DE5A62');
    lips.addColorStop(1, '#FFB39A');
    ctx.fillStyle = lips;
    ctx.strokeStyle = '#A83E47';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(cx - 20, 653);
    ctx.quadraticCurveTo(cx, 647, cx + 20, 653);
    const depth = expression === 'smile' ? 698 : 711;
    ctx.bezierCurveTo(cx + 14, depth, cx - 14, depth, cx - 20, 653);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = '#FFF7EA';
    ctx.beginPath();
    ctx.ellipse(cx, 653, 13, 5, 0, 0, Math.PI);
    ctx.fill();
  } else if (expression === 'sleepy') {
    ctx.fillStyle = '#E87A94';
    ctx.beginPath();
    ctx.ellipse(cx, 666, 5.2, 10, 0, 0, Math.PI * 2);
    ctx.fill();
  } else if (expression === 'shy') {
    ctx.beginPath();
    ctx.moveTo(cx - 13, 658);
    ctx.quadraticCurveTo(cx - 6, 672, cx, 658);
    ctx.quadraticCurveTo(cx + 6, 672, cx + 13, 658);
    ctx.stroke();
  } else {
    ctx.fillStyle = 'rgba(255, 134, 162, 0.42)';
    ctx.beginPath();
    ctx.ellipse(cx, 666, 8.5, 6, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.beginPath();
    ctx.moveTo(cx - 13, 656);
    ctx.quadraticCurveTo(cx, 673, cx + 13, 656);
    ctx.stroke();
  }

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = maxAnisotropy;
  texture.needsUpdate = true;
  faceCache.set(key, texture);
  return texture;
}

function drawStar(
  ctx: CanvasRenderingContext2D,
  cx: number,
  cy: number,
  spikes: number,
  outerRadius: number,
  innerRadius: number
) {
  let rot = (Math.PI / 2) * 3;
  const step = Math.PI / spikes;
  ctx.beginPath();
  ctx.moveTo(cx, cy - outerRadius);
  for (let i = 0; i < spikes; i++) {
    ctx.lineTo(cx + Math.cos(rot) * outerRadius, cy + Math.sin(rot) * outerRadius);
    rot += step;
    ctx.lineTo(cx + Math.cos(rot) * innerRadius, cy + Math.sin(rot) * innerRadius);
    rot += step;
  }
  ctx.lineTo(cx, cy - outerRadius);
  ctx.closePath();
  ctx.fill();
}

export function getContactShadowTexture(): THREE.CanvasTexture {
  if (shadowTexture) return shadowTexture;
  const size = 128;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d')!;
  const grad = ctx.createRadialGradient(size / 2, size / 2, 4, size / 2, size / 2, size / 2);
  grad.addColorStop(0, 'rgba(72, 52, 68, 0.45)');
  grad.addColorStop(0.55, 'rgba(72, 52, 68, 0.18)');
  grad.addColorStop(1, 'rgba(72, 52, 68, 0)');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, size, size);
  shadowTexture = new THREE.CanvasTexture(canvas);
  shadowTexture.colorSpace = THREE.SRGBColorSpace;
  return shadowTexture;
}
