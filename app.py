from flask import Flask, request, jsonify, send_from_directory, Response
from flask_cors import CORS
import os
import cv2
import numpy as np
from ultralytics import YOLO
import base64
from io import BytesIO
from PIL import Image
import tempfile
import time
from datetime import datetime
import threading

app = Flask(__name__, static_folder='frontend/build')
CORS(app)  # Enable CORS for all routes

# Load the trained model
model_path = "runs/detect/larger_sign_model/weights/best.pt"
model = YOLO(model_path)

# Load class names
def load_class_names():
    class_names = []
    with open("Data/classes.txt", "r") as f:
        for line in f:
            class_names.append(line.strip())
    return class_names

class_names = load_class_names()

# Global variables for video streaming
camera = None
capture_enabled = False
continuous_capture = False
capture_thread = None
capture_stop_event = threading.Event()

# Create directory for storing captured frames
CAPTURED_FRAMES_DIR = "captured_frames"
if not os.path.exists(CAPTURED_FRAMES_DIR):
    os.makedirs(CAPTURED_FRAMES_DIR)

def continuous_capture_frames():
    """Function to continuously capture frames in a separate thread"""
    global camera, continuous_capture, capture_stop_event
    frame_count = 0
    
    while continuous_capture and not capture_stop_event.is_set():
        if camera is not None:
            success, frame = camera.read()
            if success:
                # Generate timestamp for unique filename
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                frame_filename = f"frame_{timestamp}_{frame_count:04d}.jpg"
                annotated_filename = f"frame_{timestamp}_{frame_count:04d}_annotated.jpg"
                
                # Save original frame
                frame_path = os.path.join(CAPTURED_FRAMES_DIR, frame_filename)
                cv2.imwrite(frame_path, frame)
                
                # Save frame temporarily for detection
                with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp:
                    cv2.imwrite(tmp.name, frame)
                    image_path = tmp.name
                
                # Run prediction
                results = model.predict(image_path, imgsz=320, conf=0.15, verbose=False)
                result = results[0]
                
                # Save annotated image
                annotated_image_path = os.path.join(CAPTURED_FRAMES_DIR, annotated_filename)
                result.save(filename=annotated_image_path)
                
                # Clean up temporary files
                os.unlink(image_path)
                
                frame_count += 1
                
                # Limit capture rate to avoid overwhelming the system
                time.sleep(0.5)
        else:
            # If camera is not available, stop capture
            continuous_capture = False
            break

@app.route('/api/detect', methods=['POST'])
def detect_sign():
    try:
        # Get the image from the request
        if 'image' not in request.files:
            return jsonify({'error': 'No image provided'}), 400
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': 'No image selected'}), 400
        
        # Save the image to a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp:
            file.save(tmp.name)
            image_path = tmp.name
        
        # Run prediction
        results = model.predict(image_path, imgsz=640, conf=0.15)
        result = results[0]
        
        # Process results
        detections = []
        if result.boxes:
            for box in result.boxes:
                cls_id = int(box.cls[0])
                conf = float(box.conf[0])
                xyxy = box.xyxy[0].tolist()
                
                detections.append({
                    'class_id': cls_id,
                    'class_name': class_names[cls_id] if cls_id < len(class_names) else f"class_{cls_id}",
                    'confidence': conf,
                    'bbox': {
                        'x1': xyxy[0],
                        'y1': xyxy[1],
                        'x2': xyxy[2],
                        'y2': xyxy[3]
                    }
                })
        
        # Save annotated image
        annotated_image_path = image_path.replace('.jpg', '_annotated.jpg')
        result.save(filename=annotated_image_path)
        
        # Read annotated image and convert to base64
        with open(annotated_image_path, "rb") as image_file:
            encoded_image = base64.b64encode(image_file.read()).decode('utf-8')
        
        # Clean up temporary files
        os.unlink(image_path)
        os.unlink(annotated_image_path)
        
        return jsonify({
            'detections': detections,
            'annotated_image': encoded_image
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Camera streaming endpoint
def generate_frames():
    global camera, capture_enabled
    while True:
        if camera is not None:
            success, frame = camera.read()
            if not success:
                break
            else:
                # Process frame for detection if capture is enabled
                if capture_enabled:
                    # Run detection on frame
                    results = model.predict(frame, imgsz=320, conf=0.15, verbose=False)
                    result = results[0]
                    
                    # Draw bounding boxes on frame
                    if result.boxes:
                        for box in result.boxes:
                            cls_id = int(box.cls[0])
                            conf = float(box.conf[0])
                            xyxy = box.xyxy[0].cpu().numpy().astype(int)
                            
                            # Draw rectangle
                            cv2.rectangle(frame, (xyxy[0], xyxy[1]), (xyxy[2], xyxy[3]), (0, 255, 0), 2)
                            
                            # Draw label
                            label = f"{class_names[cls_id] if cls_id < len(class_names) else f'class_{cls_id}'} {conf:.2f}"
                            cv2.putText(frame, label, (xyxy[0], xyxy[1] - 10), 
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                
                # Encode frame as JPEG
                ret, buffer = cv2.imencode('.jpg', frame)
                frame = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

@app.route('/api/video_feed')
def video_feed():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/start_camera', methods=['POST'])
def start_camera():
    global camera
    try:
        if camera is None:
            camera = cv2.VideoCapture(0)
            if not camera.isOpened():
                return jsonify({'error': 'Could not access camera'}), 500
        return jsonify({'status': 'Camera started'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stop_camera', methods=['POST'])
def stop_camera():
    global camera, continuous_capture, capture_thread, capture_stop_event
    try:
        # Stop continuous capture if running
        if continuous_capture:
            continuous_capture = False
            capture_stop_event.set()
            if capture_thread is not None:
                capture_thread.join(timeout=2)
        
        # Release camera
        if camera is not None:
            camera.release()
            camera = None
            
        return jsonify({'status': 'Camera stopped'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/toggle_capture', methods=['POST'])
def toggle_capture():
    global capture_enabled
    capture_enabled = not capture_enabled
    return jsonify({'status': 'Capture enabled' if capture_enabled else 'Capture disabled', 
                   'enabled': capture_enabled})

@app.route('/api/toggle_continuous_capture', methods=['POST'])
def toggle_continuous_capture():
    global continuous_capture, capture_thread, capture_stop_event
    
    continuous_capture = not continuous_capture
    
    if continuous_capture:
        # Start continuous capture thread
        capture_stop_event.clear()
        capture_thread = threading.Thread(target=continuous_capture_frames)
        capture_thread.daemon = True
        capture_thread.start()
        return jsonify({'status': 'Continuous capture started', 'enabled': True})
    else:
        # Stop continuous capture
        capture_stop_event.set()
        if capture_thread is not None:
            capture_thread.join(timeout=2)
        return jsonify({'status': 'Continuous capture stopped', 'enabled': False})

@app.route('/api/capture_frame', methods=['POST'])
def capture_frame():
    global camera
    try:
        if camera is None:
            return jsonify({'error': 'Camera not started'}), 400
            
        success, frame = camera.read()
        if not success:
            return jsonify({'error': 'Failed to capture frame'}), 500
            
        # Generate timestamp for unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        frame_filename = f"frame_{timestamp}.jpg"
        annotated_filename = f"frame_{timestamp}_annotated.jpg"
        
        # Save original frame
        frame_path = os.path.join(CAPTURED_FRAMES_DIR, frame_filename)
        cv2.imwrite(frame_path, frame)
        
        # Save frame temporarily for detection
        with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp:
            cv2.imwrite(tmp.name, frame)
            image_path = tmp.name
        
        # Run prediction
        results = model.predict(image_path, imgsz=640, conf=0.15)
        result = results[0]
        
        # Process results
        detections = []
        if result.boxes:
            for box in result.boxes:
                cls_id = int(box.cls[0])
                conf = float(box.conf[0])
                xyxy = box.xyxy[0].tolist()
                
                detections.append({
                    'class_id': cls_id,
                    'class_name': class_names[cls_id] if cls_id < len(class_names) else f"class_{cls_id}",
                    'confidence': conf,
                    'bbox': {
                        'x1': xyxy[0],
                        'y1': xyxy[1],
                        'x2': xyxy[2],
                        'y2': xyxy[3]
                    }
                })
        
        # Save annotated image
        annotated_image_path = os.path.join(CAPTURED_FRAMES_DIR, annotated_filename)
        result.save(filename=annotated_image_path)
        
        # Read annotated image and convert to base64
        with open(annotated_image_path, "rb") as image_file:
            encoded_image = base64.b64encode(image_file.read()).decode('utf-8')
        
        # Clean up temporary files
        os.unlink(image_path)
        
        return jsonify({
            'detections': detections,
            'annotated_image': encoded_image,
            'frame_path': frame_path,
            'annotated_path': annotated_image_path
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Serve React App
@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    if path != "" and os.path.exists(app.static_folder + '/' + path):
        return send_from_directory(app.static_folder, path)
    else:
        return send_from_directory(app.static_folder, 'index.html')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)