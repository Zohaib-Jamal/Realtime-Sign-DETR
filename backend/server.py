import cv2
import numpy as np
import base64
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from ultralytics import RTDETR


model = RTDETR("../artifacts/best.pt")

def predict_rtdetr(frame):
    results_list = model.predict(frame, imgsz=640, conf=0.25)
    output = []

    for results in results_list:
        for box in results.boxes:
            cls_id = int(box.cls[0])
            label = results.names[cls_id]
            conf = float(box.conf[0])

            x1, y1, x2, y2 = box.xyxy[0].tolist()

            output.append({
                "class_name": label,
                "confidence": conf,
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
            })
    return output


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()

    print("Client connected")

    try:
        while True:
            frame_b64 = await ws.receive_text()

            img_bytes = base64.b64decode(frame_b64.split(",")[1])
            np_arr = np.frombuffer(img_bytes, np.uint8)
            frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

            predictions = predict_rtdetr(frame)

            await ws.send_json({"predictions": predictions})

    except WebSocketDisconnect:
        print("Client disconnected")