import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import modelUrl from '../../assets/preview/sakura-c.glb?url';

const stage = document.querySelector<HTMLElement>('#stage')!;
const output = document.querySelector('output')!;
const reference = document.querySelector<HTMLElement>('#reference')!;
const image = document.querySelector('img')!;
const compare = document.querySelector<HTMLButtonElement>('#compare')!;
const accessoryButton = document.querySelector<HTMLButtonElement>('#accessory')!;
const blinkButton = document.querySelector<HTMLButtonElement>('#blink')!;
const views = document.querySelectorAll<HTMLButtonElement>('[data-view]');
const angles = { front: 0, side: Math.PI / 2, back: Math.PI, face: 0 };
let view: keyof typeof angles = 'front';

const clothingMaterials = new Set([
  '樱粉绸缎', '玫瑰缎带', '花瓣里衬', '香草蕾丝', '杏仁纱', '淡金绣线',
]);
const hairMaterials = new Set(['巧克力栗', '焦糖发束', '铜棕发丝']);

function tunePreviewMaterial(material: THREE.MeshStandardMaterial) {
  if (clothingMaterials.has(material.name)) {
    material.color.offsetHSL(0, 0.012, -0.012);
    if (material.name === '樱粉绸缎') material.roughness = 0.34;
    return;
  }
  if (hairMaterials.has(material.name)) {
    material.color.offsetHSL(0, -0.028, 0.006);
    material.roughness = Math.max(0.44, material.roughness - 0.035);
    material.envMapIntensity = 0.78;
  } else if (material.name === '覆盆子漆皮') {
    material.roughness = 0.3;
    material.envMapIntensity = 0.62;
  }
}

function createFlowerAccessory() {
  const mount = new THREE.Group();
  mount.name = 'sakuraAccessoryMount';
  // Palm center in the static GLB's skin mesh, not the flower head's origin.
  mount.position.set(0.372, 0.898, 0.052);
  mount.rotation.set(0.46, -0.24, -0.76);

  const stem = new THREE.Mesh(
    new THREE.CylinderGeometry(0.009, 0.011, 0.23, 12),
    new THREE.MeshStandardMaterial({ color: 0x78a86e, roughness: 0.7 }),
  );
  // Stop 0.02 below the grip; the skirt starts about 0.037 below it.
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
  mount.visible = false;
  return mount;
}

function setupBlink(face: THREE.MeshStandardMaterial) {
  const blink = { value: 0 };
  // Use the same 224 x 240 face UV layout as paint() in scripts/blender/sakura.py.
  // Change only the albedo: lighting, depth and hair occlusion stay on the face.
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
          // Sample the base mip so iris and blush dots cannot bleed into the lid at a distance.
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
      image.src = `/assets/blender/${view}.png`;
      image.alt = `Blender ${button.textContent}渲染`;
      reset();
    };
  });
  compare.onclick = () => {
    reference.hidden = !reference.hidden;
    compare.setAttribute('aria-pressed', String(!reference.hidden));
  };
  const observer = new ResizeObserver(resize);
  observer.observe(stage);
  reset();
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const model = await loader.loadAsync(modelUrl);
  const accessoryMount = createFlowerAccessory();
  let skin: THREE.Mesh | undefined;
  let blink: THREE.IUniform<number> | undefined;
  model.scene.traverse(object => {
    if (!(object instanceof THREE.Mesh)) return;
    const material = object.material as THREE.MeshStandardMaterial;
    tunePreviewMaterial(material);
    if (material.name === '手绘 · 莓果眼与腮红' && material.map) blink = setupBlink(material);
    if (material.name === '蜜桃瓷肌') skin = object;
    if (material.metalness > 0.4) material.envMapIntensity = 1.5;
  });
  skin?.add(accessoryMount);
  scene.add(model.scene);
  accessoryButton.disabled = !accessoryMount.parent;
  accessoryButton.onclick = () => {
    accessoryMount.visible = !accessoryMount.visible;
    accessoryButton.setAttribute('aria-pressed', String(accessoryMount.visible));
    render();
  };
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
      render();
      if (elapsed < 480) blinkFrame = requestAnimationFrame(animate);
    };
    blinkFrame = requestAnimationFrame(animate);
  };
  render();
  output.hidden = true;
}

preview().catch(error => {
  output.textContent = '模型加载失败，请检查浏览器的 WebGL 支持或刷新重试。';
  console.error(error);
});
