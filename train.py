from ultralytics import RTDETR
import cv2
from matplotlib import pyplot as plt

# Load model on CPU
model = RTDETR('best.pt').to('cpu')

# Run inference on an image
results = model("me.jpeg", device='cpu')

# Get annotated frame
annotated_frame = results[0].plot()

# Convert BGR to RGB for displaying
annotated_frame = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)

# Display using matplotlib
plt.figure(figsize=(10, 10))
plt.imshow(annotated_frame)
plt.axis('off')
plt.show()
