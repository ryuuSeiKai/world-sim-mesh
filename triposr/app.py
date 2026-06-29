# triposr/app.py
import io as _io
import threading

import torch
from flask import Flask, jsonify, request, send_file
from PIL import Image
from rembg import remove

app = Flask(__name__)

MODEL_CACHE = None
_model_lock = threading.Lock()


def get_model():
    global MODEL_CACHE
    if MODEL_CACHE is None:
        with _model_lock:
            if MODEL_CACHE is None:
                from tsr.system import TSR
                MODEL_CACHE = TSR.from_pretrained(
                    "stabilityai/TripoSR",
                    config_name="config.yaml",
                    weight_name="model.ckpt",
                )
                MODEL_CACHE.renderer.set_chunk_size(8192)
                MODEL_CACHE.to("cpu")
    return MODEL_CACHE


@app.get("/health")
def health():
    if MODEL_CACHE is None:
        return jsonify({"status": "loading", "model": "TripoSR"}), 503
    return jsonify({"status": "ok", "model": "TripoSR"})


@app.post("/generate")
def generate():
    if "image" not in request.files:
        return jsonify({"error": "Missing 'image' field"}), 400

    try:
        image_bytes = request.files["image"].read()
        image = Image.open(_io.BytesIO(image_bytes)).convert("RGBA")

        # Remove background
        image_no_bg = remove(image)
        image_rgb = Image.new("RGB", image_no_bg.size, (127, 127, 127))
        image_rgb.paste(image_no_bg, mask=image_no_bg.split()[3])

        model = get_model()

        with torch.no_grad():
            scene_codes = model([image_rgb], device="cpu")

        meshes = model.extract_mesh(scene_codes, has_vertex_color=False, resolution=64)
        mesh = meshes[0]

        buf = _io.BytesIO()
        mesh.export(buf, file_type="glb")
        buf.seek(0)
        return send_file(buf, mimetype="model/gltf-binary", as_attachment=True, download_name="mesh.glb")

    except Exception as e:
        app.logger.exception("generate failed")
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    # Pre-load model on startup
    get_model()
    app.run(host="0.0.0.0", port=8000)
