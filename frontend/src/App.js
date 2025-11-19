import React, { useState, useRef, useEffect } from 'react';
import './App.css';

function App() {
  const [selectedImage, setSelectedImage] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [detections, setDetections] = useState([]);
  const [annotatedImage, setAnnotatedImage] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [frameInfo, setFrameInfo] = useState(null);
  
  // Camera states
  const [cameraActive, setCameraActive] = useState(false);
  const [captureEnabled, setCaptureEnabled] = useState(false);
  const [continuousCapture, setContinuousCapture] = useState(false);
  const videoRef = useRef(null);

  // Function to clear all results
  const clearResults = () => {
    setDetections([]);
    setAnnotatedImage(null);
    setFrameInfo(null);
    setError(null);
  };

  // Start camera
  const startCamera = async () => {
    try {
      // Clear previous results when starting camera
      clearResults();
      
      // Also clear the image preview when starting camera
      setPreviewUrl(null);
      setSelectedImage(null);
      
      const response = await fetch('http://localhost:5000/api/start_camera', {
        method: 'POST'
      });
      
      if (response.ok) {
        setCameraActive(true);
        // Start streaming after a short delay
        setTimeout(() => {
          if (videoRef.current) {
            videoRef.current.src = 'http://localhost:5000/api/video_feed';
          }
        }, 500);
      } else {
        const data = await response.json();
        setError(data.error || 'Failed to start camera');
      }
    } catch (err) {
      setError('Failed to connect to camera service');
    }
  };

  // Stop camera
  const stopCamera = async () => {
    try {
      // Clear previous results when stopping camera
      clearResults();
      
      const response = await fetch('http://localhost:5000/api/stop_camera', {
        method: 'POST'
      });
      
      if (response.ok) {
        setCameraActive(false);
        setCaptureEnabled(false);
        setContinuousCapture(false);
        if (videoRef.current) {
          videoRef.current.src = '';
        }
      } else {
        const data = await response.json();
        setError(data.error || 'Failed to stop camera');
      }
    } catch (err) {
      setError('Failed to connect to camera service');
    }
  };

  // Toggle real-time capture
  const toggleCapture = async () => {
    try {
      const response = await fetch('http://localhost:5000/api/toggle_capture', {
        method: 'POST'
      });
      
      if (response.ok) {
        const data = await response.json();
        setCaptureEnabled(data.enabled);
      } else {
        const data = await response.json();
        setError(data.error || 'Failed to toggle capture');
      }
    } catch (err) {
      setError('Failed to connect to capture service');
    }
  };

  // Toggle continuous frame capture
  const toggleContinuousCapture = async () => {
    try {
      const response = await fetch('http://localhost:5000/api/toggle_continuous_capture', {
        method: 'POST'
      });
      
      if (response.ok) {
        const data = await response.json();
        setContinuousCapture(data.enabled);
      } else {
        const data = await response.json();
        setError(data.error || 'Failed to toggle continuous capture');
      }
    } catch (err) {
      setError('Failed to connect to continuous capture service');
    }
  };

  // Capture single frame
  const captureFrame = async () => {
    setIsLoading(true);
    setError(null);
    setFrameInfo(null);
    
    try {
      const response = await fetch('http://localhost:5000/api/capture_frame', {
        method: 'POST'
      });
      
      const data = await response.json();
      
      if (response.ok) {
        setDetections(data.detections);
        setAnnotatedImage(`data:image/jpeg;base64,${data.annotated_image}`);
        setFrameInfo({
          original: data.frame_path,
          annotated: data.annotated_path
        });
      } else {
        setError(data.error || 'Frame capture failed');
      }
    } catch (err) {
      setError('Failed to connect to the server');
    } finally {
      setIsLoading(false);
    }
  };

  // Handle image detection
  const handleDetect = async (imageFile) => {
    if (!imageFile) {
      setError('No image provided');
      return;
    }

    setIsLoading(true);
    setError(null);
    setFrameInfo(null);

    const formData = new FormData();
    formData.append('image', imageFile);

    try {
      const response = await fetch('http://localhost:5000/api/detect', {
        method: 'POST',
        body: formData,
      });

      const data = await response.json();

      if (response.ok) {
        setDetections(data.detections);
        setAnnotatedImage(`data:image/jpeg;base64,${data.annotated_image}`);
      } else {
        setError(data.error || 'Detection failed');
      }
    } catch (err) {
      setError('Failed to connect to the server');
    } finally {
      setIsLoading(false);
    }
  };

  const handleImageChange = (event) => {
    const file = event.target.files[0];
    if (file) {
      setSelectedImage(file);
      setPreviewUrl(URL.createObjectURL(file));
      
      // Clear previous results when new image is selected
      clearResults();
      
      // Automatically detect signs when image is selected
      handleDetect(file);
    }
  };

  // Create confetti effect
  const createConfetti = () => {
    const colors = ['#ff6b6b', '#4ade80', '#60a5fa', '#fbbf24', '#c084fc'];
    const confettiContainer = document.createElement('div');
    confettiContainer.style.position = 'fixed';
    confettiContainer.style.top = '0';
    confettiContainer.style.left = '0';
    confettiContainer.style.width = '100%';
    confettiContainer.style.height = '100%';
    confettiContainer.style.pointerEvents = 'none';
    confettiContainer.style.zIndex = '9999';
    
    for (let i = 0; i < 150; i++) {
      const confetti = document.createElement('div');
      confetti.className = 'confetti';
      confetti.style.left = Math.random() * 100 + '%';
      confetti.style.backgroundColor = colors[Math.floor(Math.random() * colors.length)];
      confetti.style.width = Math.random() * 10 + 5 + 'px';
      confetti.style.height = Math.random() * 10 + 5 + 'px';
      confetti.style.animationDuration = Math.random() * 3 + 2 + 's';
      confetti.style.animationDelay = Math.random() * 2 + 's';
      confettiContainer.appendChild(confetti);
    }
    
    document.body.appendChild(confettiContainer);
    
    // Remove confetti after animation
    setTimeout(() => {
      document.body.removeChild(confettiContainer);
    }, 5000);
  };

  // Create confetti when detections are found
  useEffect(() => {
    if (detections.length > 0) {
      createConfetti();
    }
  }, [detections]);

  return (
    <div className="App">
      <header className="App-header">
        <h1>🎯 Sign Language Detector</h1>
        <p>Upload an image or use camera to detect sign language gestures</p>
      </header>

      <main className="main-content">
        <div className="upload-section">
          <div className="image-input-container">
            <input
              type="file"
              accept="image/*"
              onChange={handleImageChange}
              id="image-upload"
              style={{ display: 'none' }}
            />
            <label htmlFor="image-upload" className="btn upload-button">
              📁 Choose Image
            </label>
            
            {!cameraActive ? (
              <button onClick={startCamera} className="btn capture-button">
                📷 Start Camera
              </button>
            ) : (
              <button onClick={stopCamera} className="btn capture-button stop-camera">
                ⏹️ Stop Camera
              </button>
            )}
          </div>

          {previewUrl && (
            <div className="image-preview">
              <h3>Selected Image:</h3>
              <img src={previewUrl} alt="Preview" style={{ maxWidth: '100%', maxHeight: '300px' }} />
            </div>
          )}

          {cameraActive && (
            <div className="camera-section">
              <h3>📹 Camera Feed</h3>
              <div className="video-container">
                <img 
                  ref={videoRef} 
                  alt="Camera feed" 
                  style={{ maxWidth: '100%', maxHeight: '400px' }} 
                />
              </div>
              
              <div className="camera-controls">
                <button 
                  onClick={toggleCapture} 
                  className={`btn toggle-button ${captureEnabled ? 'active' : ''}`}
                >
                  {captureEnabled ? '🛑 Stop Real-time Detection' : '🔍 Start Real-time Detection'}
                </button>
                
                <button 
                  onClick={toggleContinuousCapture} 
                  className={`btn toggle-button continuous ${continuousCapture ? 'active' : ''}`}
                >
                  {continuousCapture ? '⏹️ Stop Continuous Capture' : '🔄 Start Continuous Capture'}
                </button>
                
                <button 
                  onClick={captureFrame} 
                  disabled={isLoading || continuousCapture}
                  className="btn capture-frame-button"
                >
                  {isLoading ? '📸 Capturing...' : '📷 Capture Single Frame'}
                </button>
              </div>
              
              {continuousCapture && (
                <div className="continuous-capture-info">
                  <p>🔄 Continuous frame capture is active. Frames are being saved to the captured_frames directory...</p>
                </div>
              )}
            </div>
          )}

          {isLoading && (
            <div>
              <div className="loading-spinner"></div>
              <div className="loading-text">Analyzing sign language gestures...</div>
            </div>
          )}

          {error && (
            <div className="error-message">
              ❌ Error: {error}
            </div>
          )}
        </div>

        {annotatedImage && (
          <div className="results-section">
            <h2>✨ Detection Results</h2>
            <div className="annotated-image">
              <img src={annotatedImage} alt="Annotated result" style={{ maxWidth: '100%' }} />
            </div>
            
            {frameInfo && (
              <div className="frame-info">
                <h3>💾 Frame Storage Information:</h3>
                <p><strong>Original Frame:</strong> {frameInfo.original}</p>
                <p><strong>Annotated Frame:</strong> {frameInfo.annotated}</p>
              </div>
            )}
            
            {detections.length > 0 ? (
              <div className="detections-list">
                <h3>✅ Detected Signs:</h3>
                <ul>
                  {detections.map((detection, index) => (
                    <li key={index} className="detection-item">
                      <strong>👉 {detection.class_name}</strong> - 
                      Confidence: <strong>{(detection.confidence * 100).toFixed(1)}%</strong>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <p>⚠️ No signs detected in the image.</p>
            )}
          </div>
        )}
      </main>

      <footer className="App-footer">
        <p>Sign Language Detection System 🤟</p>
      </footer>
    </div>
  );
}

export default App;