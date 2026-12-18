import * as THREE from 'three';
import type { SceneThemeId } from '../game/types';
import { getContactShadowTexture } from './proceduralTextures';

export interface StageBundle {
  group: THREE.Group;
  themePropsGroup: THREE.Group;
  pedestalGroup: THREE.Group;
  applyTheme: (theme: SceneThemeId, scene: THREE.Scene) => void;
}

export function createDollhouseStage(): StageBundle {
  const group = new THREE.Group();
  const pedestalGroup = new THREE.Group();
  const themePropsGroup = new THREE.Group();

  group.add(pedestalGroup);
  group.add(themePropsGroup);

  // Extended floor horizon plane so nothing floats in a void
  const floorMat = new THREE.MeshStandardMaterial({
    color: '#FFEFE5',
    roughness: 0.92,
    metalness: 0.0,
  });
  const floor = new THREE.Mesh(new THREE.CircleGeometry(14, 48), floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -0.18;
  floor.receiveShadow = true;
  group.add(floor);

  // Tiered scalloped macaron pedestal (top surface sits cleanly at y = 0.0)
  const baseMat = new THREE.MeshStandardMaterial({ color: '#FFF8F0', roughness: 0.65 });
  const trimMat = new THREE.MeshStandardMaterial({ color: '#FFB5C8', roughness: 0.45 });

  const tierLower = new THREE.Mesh(new THREE.CylinderGeometry(1.18, 1.28, 0.16, 40), trimMat);
  tierLower.position.y = -0.1;
  tierLower.receiveShadow = true;
  pedestalGroup.add(tierLower);

  const tierTop = new THREE.Mesh(new THREE.CylinderGeometry(1.02, 1.08, 0.08, 40), baseMat);
  tierTop.position.y = -0.04;
  tierTop.receiveShadow = true;
  pedestalGroup.add(tierTop);

  // Soft contact shadow directly under doll's feet (y = 0.008 avoids Z-fighting)
  const shadowPlane = new THREE.Mesh(
    new THREE.PlaneGeometry(0.95, 0.95),
    new THREE.MeshBasicMaterial({
      map: getContactShadowTexture(),
      transparent: true,
      depthWrite: false,
      opacity: 0.55,
    })
  );
  shadowPlane.rotation.x = -Math.PI / 2;
  shadowPlane.position.y = 0.008;
  pedestalGroup.add(shadowPlane);

  const clearThemeProps = () => {
    while (themePropsGroup.children.length > 0) {
      const child = themePropsGroup.children[0];
      themePropsGroup.remove(child);
      child.traverse((obj) => {
        if ((obj as THREE.Mesh).isMesh) {
          const m = obj as THREE.Mesh;
          m.geometry?.dispose();
          if (Array.isArray(m.material)) m.material.forEach((x) => x.dispose());
          else m.material?.dispose();
        }
      });
    }
  };

  const applyTheme = (theme: SceneThemeId, scene: THREE.Scene) => {
    clearThemeProps();

    if (theme === 'bedroom') {
      const bg = new THREE.Color('#FFF3E8');
      scene.background = bg;
      scene.fog = new THREE.Fog(bg, 8, 22);
      floorMat.color.set('#FBE4D8');
      trimMat.color.set('#FFB5C8');

      // Soft pastel rug ring
      const rug = new THREE.Mesh(
        new THREE.CylinderGeometry(1.65, 1.68, 0.03, 36),
        new THREE.MeshStandardMaterial({ color: '#FFE0EA', roughness: 0.95 })
      );
      rug.position.set(0, -0.16, 0);
      rug.receiveShadow = true;
      themePropsGroup.add(rug);

      // Cute bedside lamp prop
      const lamp = new THREE.Group();
      lamp.position.set(-1.65, -0.18, -1.1);
      const stand = new THREE.Mesh(
        new THREE.CylinderGeometry(0.06, 0.14, 0.72, 16),
        new THREE.MeshStandardMaterial({ color: '#FFE082', roughness: 0.4 })
      );
      stand.position.y = 0.36;
      lamp.add(stand);
      const shade = new THREE.Mesh(
        new THREE.CylinderGeometry(0.18, 0.3, 0.28, 20),
        new THREE.MeshStandardMaterial({
          color: '#FFF8F0',
          emissive: '#FFD59A',
          emissiveIntensity: 0.35,
          roughness: 0.6,
        })
      );
      shade.position.y = 0.78;
      lamp.add(shade);
      themePropsGroup.add(lamp);

      // Plush cloud cushion
      const cloud = new THREE.Group();
      cloud.position.set(1.55, -0.02, -0.85);
      const cMat = new THREE.MeshStandardMaterial({ color: '#FFFFFF', roughness: 0.85 });
      for (const [cx, cy, r] of [
        [-0.18, 0, 0.16],
        [0, 0.08, 0.22],
        [0.2, 0, 0.16],
      ]) {
        const puff = new THREE.Mesh(new THREE.SphereGeometry(r, 16, 14), cMat);
        puff.position.set(cx, cy, 0);
        cloud.add(puff);
      }
      themePropsGroup.add(cloud);
    } else if (theme === 'garden') {
      const bg = new THREE.Color('#EAF9EE');
      scene.background = bg;
      scene.fog = new THREE.Fog(bg, 8, 22);
      floorMat.color.set('#B7E4B4');
      trimMat.color.set('#81C784');

      // White picket fence arc in background
      const fenceMat = new THREE.MeshStandardMaterial({ color: '#FFFDF8', roughness: 0.75 });
      for (let i = -5; i <= 5; i++) {
        const a = (i / 6) * 1.15;
        const post = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.75, 0.05), fenceMat);
        post.position.set(Math.sin(a) * 2.55, 0.18, -Math.cos(a) * 2.55);
        post.rotation.y = -a;
        themePropsGroup.add(post);
      }

      // Multi-part flowers & spotted mushrooms
      const flowerSpots = [
        [-1.45, -0.5, '#FF85A1'],
        [1.5, -0.45, '#FFE082'],
        [-1.2, 0.65, '#C3A6FF'],
        [1.35, 0.75, '#FF9E6D'],
      ] as const;

      for (const [fx, fz, col] of flowerSpots) {
        const flower = new THREE.Group();
        flower.position.set(fx, -0.18, fz);
        const stem = new THREE.Mesh(
          new THREE.CylinderGeometry(0.025, 0.03, 0.42, 8),
          new THREE.MeshStandardMaterial({ color: '#66BB6A', roughness: 0.7 })
        );
        stem.position.y = 0.21;
        flower.add(stem);
        const center = new THREE.Mesh(
          new THREE.SphereGeometry(0.06, 12, 12),
          new THREE.MeshStandardMaterial({ color: '#FFD54F', roughness: 0.5 })
        );
        center.position.y = 0.44;
        flower.add(center);
        const pMat = new THREE.MeshStandardMaterial({ color: col, roughness: 0.5 });
        for (let p = 0; p < 5; p++) {
          const pa = (p / 5) * Math.PI * 2;
          const petal = new THREE.Mesh(new THREE.SphereGeometry(0.052, 10, 10), pMat);
          petal.scale.set(1, 0.45, 1);
          petal.position.set(Math.cos(pa) * 0.08, 0.44, Math.sin(pa) * 0.08);
          flower.add(petal);
        }
        themePropsGroup.add(flower);
      }

      // Spotted toadstool mushroom
      const shroom = new THREE.Group();
      shroom.position.set(-1.6, -0.18, -1.2);
      const stalk = new THREE.Mesh(
        new THREE.CylinderGeometry(0.09, 0.12, 0.32, 14),
        new THREE.MeshStandardMaterial({ color: '#FFF8F0', roughness: 0.7 })
      );
      stalk.position.y = 0.16;
      shroom.add(stalk);
      const cap = new THREE.Mesh(
        new THREE.SphereGeometry(0.26, 20, 14, 0, Math.PI * 2, 0, Math.PI / 2),
        new THREE.MeshStandardMaterial({ color: '#FF758F', roughness: 0.45 })
      );
      cap.position.y = 0.31;
      shroom.add(cap);
      themePropsGroup.add(shroom);
    } else if (theme === 'party') {
      const bg = new THREE.Color('#FFF0F7');
      scene.background = bg;
      scene.fog = new THREE.Fog(bg, 8, 22);
      floorMat.color.set('#FCE4EC');
      trimMat.color.set('#FF85A1');

      // Pastel rainbow arch behind stage
      const rainbowColors = ['#FF85A1', '#FFB36B', '#FFE082', '#8CE0C5', '#7CC6FE', '#C3A6FF'];
      rainbowColors.forEach((col, idx) => {
        const arc = new THREE.Mesh(
          new THREE.TorusGeometry(2.1 - idx * 0.13, 0.065, 12, 40, Math.PI),
          new THREE.MeshStandardMaterial({ color: col, roughness: 0.4 })
        );
        arc.position.set(0, -0.18, -1.65);
        themePropsGroup.add(arc);
      });

      // Floating balloons
      const balloonSpots = [
        [-1.65, 1.35, -0.9, '#FF85A1'],
        [-1.35, 1.65, -1.1, '#FFE082'],
        [1.55, 1.4, -0.85, '#7CC6FE'],
        [1.25, 1.75, -1.05, '#C3A6FF'],
      ] as const;
      for (const [bx, by, bz, col] of balloonSpots) {
        const balloon = new THREE.Mesh(
          new THREE.SphereGeometry(0.2, 18, 16),
          new THREE.MeshPhysicalMaterial({ color: col, roughness: 0.18, clearcoat: 1 })
        );
        balloon.scale.set(1, 1.18, 1);
        balloon.position.set(bx, by, bz);
        themePropsGroup.add(balloon);
      }
    } else {
      // Starry night terrace
      const bg = new THREE.Color('#23294D');
      scene.background = bg;
      scene.fog = new THREE.Fog(bg, 9, 24);
      floorMat.color.set('#313966');
      trimMat.color.set('#FFD54F');

      // Crescent moon & glowing floating stars
      const moon = new THREE.Mesh(
        new THREE.TorusGeometry(0.42, 0.12, 14, 28, Math.PI * 1.35),
        new THREE.MeshStandardMaterial({
          color: '#FFE082',
          emissive: '#FFD54F',
          emissiveIntensity: 0.45,
          roughness: 0.35,
        })
      );
      moon.position.set(1.5, 2.15, -1.6);
      moon.rotation.z = 0.65;
      themePropsGroup.add(moon);

      const starMat = new THREE.MeshStandardMaterial({
        color: '#FFF59D',
        emissive: '#FFE082',
        emissiveIntensity: 0.7,
        roughness: 0.25,
      });
      const starCoords = [
        [-1.8, 2.1, -1.5, 0.08],
        [-1.2, 1.45, -1.8, 0.06],
        [0.4, 2.45, -1.9, 0.07],
        [-1.7, 0.65, -0.9, 0.06],
        [1.75, 0.85, -0.9, 0.065],
      ];
      for (const [sx, sy, sz, r] of starCoords) {
        const star = new THREE.Mesh(new THREE.OctahedronGeometry(r, 0), starMat);
        star.position.set(sx, sy, sz);
        themePropsGroup.add(star);
      }
    }
  };

  return { group, themePropsGroup, pedestalGroup, applyTheme };
}
