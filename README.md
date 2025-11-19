# Realtime Sign Language Detection using DETR

This project detects sign language gestures in real-time using a custom trained DETR model.

## Features
- Real-time sign language detection from webcam
- Image upload detection
- RESTful API for integration
- Web-based interface

## Setup Instructions

1. Clone the repository:
   ```bash
   git clone https://github.com/Zohaib-Jamal/Realtime-Sign-DETR.git
   cd Realtime-Sign-DETR
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Download the model (required only once):
   ```bash
   python download_model.py
   ```

4. Run the application:
   ```bash
   python app.py
   ```

5. Open your browser and go to `http://localhost:5000`

## Model Information
- Model: Custom trained DETR model
- Classes: 70 sign language gestures
- Input size: 640x640 pixels

## API Endpoints
- `POST /api/detect` - Detect signs in uploaded image
- `POST /api/start_camera` - Start camera feed
- `POST /api/stop_camera` - Stop camera feed
- `POST /api/toggle_capture` - Toggle real-time detection
- `POST /api/toggle_continuous_capture` - Toggle continuous frame capture
- `POST /api/capture_frame` - Capture single frame with detection

## Requirements
- Python 3.7+
- Webcam (for real-time detection)
- At least 8GB RAM recommended

## License
MIT