import { GIFEncoder, quantize, applyPalette } from "gifenc";

export function captureScreenshot(renderer, scene, camera) {
  const overlays = document.querySelectorAll("#dashboard, #item-picker, #ui-overlay");
  overlays.forEach(el => el.style.display = "none");
  renderer.render(scene, camera);
  const dataUrl = renderer.domElement.toDataURL("image/png");
  overlays.forEach(el => el.style.display = "");
  const link = document.createElement("a");
  link.download = `space-mesh-${Date.now()}.png`;
  link.href = dataUrl;
  link.click();
}

export async function capture360Gif(renderer, scene, camera, onProgress) {
  const overlays = document.querySelectorAll("#dashboard, #item-picker, #ui-overlay");
  overlays.forEach(el => el.style.display = "none");

  const width = 500, height = 500, frames = 36, delay = 80;
  const origLeft = camera.left, origRight = camera.right;
  const origTop = camera.top, origBottom = camera.bottom;
  const origPosX = camera.position.x, origPosY = camera.position.y, origPosZ = camera.position.z;
  const THREE = await import("three");
  const origSize = renderer.getSize(new THREE.Vector2());

  const d = 15;
  camera.left = -d; camera.right = d; camera.top = d; camera.bottom = -d;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height);

  const gif = GIFEncoder();
  const center = { x: 10, y: 0, z: 10 };
  const tempCanvas = document.createElement("canvas");
  tempCanvas.width = width; tempCanvas.height = height;
  const tempCtx = tempCanvas.getContext("2d");

  for (let i = 0; i < frames; i++) {
    const angle = (i / frames) * Math.PI * 2;
    camera.position.x = center.x + 28 * Math.cos(angle);
    camera.position.z = center.z + 28 * Math.sin(angle);
    camera.position.y = 20;
    camera.lookAt(center.x, center.y, center.z);
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
    tempCtx.drawImage(renderer.domElement, 0, 0);
    const { data } = tempCtx.getImageData(0, 0, width, height);
    const palette = quantize(data, 256);
    gif.writeFrame(applyPalette(data, palette), width, height, { palette, delay });
    if (onProgress) onProgress(i + 1, frames);
    await new Promise(r => setTimeout(r, 0));
  }

  gif.finish();
  camera.left = origLeft; camera.right = origRight; camera.top = origTop; camera.bottom = origBottom;
  camera.position.set(origPosX, origPosY, origPosZ);
  camera.lookAt(0, 0, 0);
  camera.updateProjectionMatrix();
  renderer.setSize(origSize.x, origSize.y);
  overlays.forEach(el => el.style.display = "");

  const blob = new Blob([gif.bytes()], { type: "image/gif" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.download = `space-mesh-360-${Date.now()}.gif`;
  link.href = url;
  link.click();
  URL.revokeObjectURL(url);
}
