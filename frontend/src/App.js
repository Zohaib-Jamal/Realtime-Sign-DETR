import React, { useRef, useEffect, useState } from "react";

function App() {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [ws, setWs] = useState(null);

  useEffect(() => {
    // Start webcam
    navigator.mediaDevices.getUserMedia({ video: true })
      .then(stream => {
        videoRef.current.srcObject = stream;
        videoRef.current.play();
      });
  }, []);

  useEffect(() => {
    const socket = new WebSocket("wss://44731e9f5140.ngrok-free.app/ws");

    socket.onmessage = (event) => {
      const { predictions } = JSON.parse(event.data);
      drawBoxes(predictions);
    };

    setWs(socket);

    return () => socket.close();
  }, []);

  // Send frames every 150ms
  useEffect(() => {
    if (!ws) return;
    let interval;

    const canvas = document.createElement("canvas");
    const ctx = canvas.getContext("2d");

    interval = setInterval(() => {
      if (!videoRef.current) return;

      canvas.width = videoRef.current.videoWidth;
      canvas.height = videoRef.current.videoHeight;

      ctx.drawImage(videoRef.current, 0, 0);
      ws.send(canvas.toDataURL("image/jpeg", 0.6));
    }, 150);

    return () => clearInterval(interval);
  }, [ws]);

  // Draw boxes on canvas
  const drawBoxes = (predictions) => {
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");

    canvas.width = videoRef.current.videoWidth;
    canvas.height = videoRef.current.videoHeight;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    predictions.forEach((p) => {
      ctx.strokeStyle = "red";
      ctx.lineWidth = 2;
      ctx.font = "18px Arial";
      ctx.fillStyle = "red";

      const { x1, y1, x2, y2, class_name, confidence } = p;

      ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
      ctx.fillText(`${class_name} ${(confidence * 100).toFixed(1)}%`, x1, y1 - 5);
    });
  };

  return (
    <div style={{ position: "relative", width: "640px" }}>
      <video
        ref={videoRef}
        style={{ width: "640px", height: "480px" }}
        autoPlay
        playsInline
      />

      <canvas
        ref={canvasRef}
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          width: "640px",
          height: "480px"
        }}
      />
    </div>
  );
}

export default App;
