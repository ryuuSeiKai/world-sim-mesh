FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY triposr/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Clone TripoSR and copy the tsr module (no setup.py in repo)
RUN git clone --depth 1 https://github.com/VAST-AI-Research/TripoSR.git /tmp/TripoSR \
    && cp -r /tmp/TripoSR/tsr /app/tsr \
    && rm -rf /tmp/TripoSR

# torchmcubes has no prebuilt wheel and fails to compile on ARM.
# Drop a pure-Python shim using scikit-image's marching_cubes instead.
COPY triposr/torchmcubes_shim.py /usr/local/lib/python3.11/site-packages/torchmcubes.py

# Pre-download model weights at build time (~1.5GB)
RUN python -c "from huggingface_hub import snapshot_download; snapshot_download('stabilityai/TripoSR')"

COPY triposr/app.py .

EXPOSE 8000

ENV PYTORCH_ENABLE_MPS_FALLBACK=1

CMD ["python", "app.py"]
