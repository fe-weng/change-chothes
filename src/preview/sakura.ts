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
  mount.position.set(0.72, 1.16, 0.18);
  mount.rotation.set(0.12, -0.2, -0.28);

  const stem = new THREE.Mesh(
    new THREE.CylinderGeometry(0.012, 0.018, 0.27, 12),
    new THREE.MeshStandardMaterial({ color: 0x78a86e, roughness: 0.7 }),
  );
  stem.position.y = -0.1;
  mount.add(stem);
  for (let index = 0; index < 5; index += 1) {
    const petal = new THREE.Mesh(
      new THREE.SphereGeometry(0.075, 16, 10),
      new THREE.MeshStandardMaterial({ color: 0xffb7c9, roughness: 0.55 }),
    );
    const angle = index * Math.PI * 2 / 5;
    petal.position.set(Math.cos(angle) * 0.075, Math.sin(angle) * 0.075, 0);
    petal.scale.set(1, 0.76, 0.38);
    mount.add(petal);
  }
  const center = new THREE.Mesh(
    new THREE.SphereGeometry(0.035, 12, 8),
    new THREE.MeshStandardMaterial({ color: 0xffc45e, roughness: 0.35, metalness: 0.15 }),
  );
  mount.add(center);
  mount.visible = false;
  return mount;
}

function createBlinkLids() {
  const material = new THREE.MeshBasicMaterial({ color: 0xffceb3, side: THREE.DoubleSide, depthTest: false });
  return [-1, 1].map(sign => {
    const lid = new THREE.Mesh(new THREE.CircleGeometry(1, 32), material.clone());
    lid.name = `sakuraBlinkLid${sign < 0 ? 'Left' : 'Right'}`;
    lid.position.set(sign * 0.164, 1.55, 0.185);
    lid.scale.set(0.078, 0.115, 1);
    lid.renderOrder = 10;
    lid.visible = false;
    return lid;
  });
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
  model.scene.traverse(object => {
    if (!(object instanceof THREE.Mesh)) return;
    const material = object.material as THREE.MeshStandardMaterial;
    tunePreviewMaterial(material);
    if (material.metalness > 0.4) material.envMapIntensity = 1.5;
  });
  const accessoryMount = createFlowerAccessory();
  model.scene.add(accessoryMount);
  const blinkLids = createBlinkLids();
  blinkLids.forEach(lid => scene.add(lid));
  scene.add(model.scene);
  accessoryButton.onclick = () => {
    accessoryMount.visible = !accessoryMount.visible;
    accessoryButton.setAttribute('aria-pressed', String(accessoryMount.visible));
  };
  let blinkStartedAt = -Infinity;
  blinkButton.onclick = () => {
    blinkStartedAt = performance.now();
    blinkLids.forEach(lid => { lid.visible = true; });
  };
  const animate = (now: number) => {
    const elapsed = now - blinkStartedAt;
    if (elapsed < 520) {
      const progress = elapsed / 520;
      const close = Math.sin(Math.min(progress, 1) * Math.PI);
      blinkLids.forEach(lid => { lid.scale.y = 0.115 * (1 - close * 0.96); });
    } else {
      blinkLids.forEach(lid => { lid.visible = false; lid.scale.y = 0.115; });
    }
    render();
    requestAnimationFrame(animate);
  };
  requestAnimationFrame(animate);
  render();
  output.hidden = true;
}

preview().catch(error => {
  output.textContent = '模型加载失败，请检查浏览器的 WebGL 支持或刷新重试。';
  console.error(error);
});
