from ultralytics import RTDETR
import cv2

# Load your trained model on CPU
model = RTDETR('best.pt').to('cpu')

# Open video capture (0 for webcam, or a video file path)
cap = cv2.VideoCapture(0)  # Replace 0 with "video.mp4" for a video file

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Run inference on the current frame
    results = model(frame, device='cpu')

    # Annotate the frame
    annotated_frame = results[0].plot()

    # Show the frame in a window
    cv2.imshow('RT-DETR Real-time', annotated_frame)

    # Press 'q' to quit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Release resources
cap.release()
cv2.destroyAllWindows()
