FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies for OpenCV
RUN apt-get update && apt-get install -y \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libglib2.0-0 \
    libgl1-mesa-glx \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir \
    opencv-python==4.8.1.78 \
    scikit-learn==1.3.0 \
    numpy==1.24.3 \
    PyYAML==6.0 \
    prometheus-client \
    psutil

# Copy application code
COPY . .

# Set Python path
ENV PYTHONPATH=/app

# Expose metrics port
EXPOSE 8001

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "from src.backend.agents.ai_ml.video_analysis.scene_detection.scene_detection_engine import SceneDetectionEngine; engine = SceneDetectionEngine(); exit(0 if engine.health_check()['status'] == 'ready' else 1)"

# Run the scene detection engine
CMD ["python", "-m", "src.backend.agents.ai_ml.video_analysis.scene_detection.scene_detection_engine"]