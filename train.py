from ultralytics import RTDETR
import os
import yaml
import mlflow
from PIL import Image
from sklearn.model_selection import train_test_split
import shutil
from math import ceil
import dagshub
import numpy as np
import glob
import pathlib
import sys

# Initialize Dagshub (Ensure you are logged in or have env vars set)
try:
    dagshub.init(repo_owner='z1911j', repo_name='Sign-DETR', mlflow=True)
except Exception as e:
    print(f"Warning: Dagshub init failed: {e}")

# -----------------------------
# Paths & Dataset Preparation
# -----------------------------
classes_path = os.path.join("data", "classes.txt")
images_root = os.path.join("data", "images")
output_root = os.path.join("data_split")   # will create train/val/test under this

if not os.path.exists(classes_path):
     print(f"Error: {classes_path} not found.")
     sys.exit(1)

with open(classes_path, "r") as f:
    classes = [c.strip() for c in f.readlines()]

image_files = [
    os.path.join(images_root, f) for f in os.listdir(images_root)
    if f.lower().endswith((".jpg", ".png"))
]

if not image_files:
    print(f"No images found in {images_root}")
    sys.exit(1)

train_files, test_files = train_test_split(image_files, test_size=0.1, random_state=42)
train_files, val_files = train_test_split(train_files, test_size=0.1, random_state=42)

# -----------------------------
# Helper: find label for an image
# -----------------------------
def find_label_file(image_path):
    """
    Try common label locations and return the path if found.
    Common possibilities:
      - same folder as image, but .txt (image.jpg -> image.txt)
      - sibling 'labels' folder (replace '/images/' with '/labels/')
      - top-level data 'labels' folder (data/labels/image.txt)
    """
    candidates = []
    img_path = pathlib.Path(image_path)
    stem = img_path.stem  # filename without suffix

    # 1) same directory: image.txt
    candidates.append(str(img_path.with_suffix('.txt')))

    # 2) sibling labels dir (images/ -> labels/)
    parts = list(img_path.parts)
    try:
        idx = parts.index('images')
        parts_labels = parts.copy()
        parts_labels[idx] = 'labels'
        lbl_path = pathlib.Path(*parts_labels).with_suffix('.txt')
        candidates.append(str(lbl_path))
    except ValueError:
        # 'images' not in path - skip
        pass

    # 3) data/labels/<basename>.txt (assuming images_root is data/images)
    root_parent = pathlib.Path(images_root).parent  # e.g. data
    candidate3 = root_parent / 'labels' / (stem + '.txt')
    candidates.append(str(candidate3))

    # 4) sibling folder two levels up (safety)
    candidate4 = img_path.parent.parent / 'labels' / (stem + '.txt')
    candidates.append(str(candidate4))

    # 5) same dir but different extension possibilities (.txt only valid), kept for future
    # Return the first existing file
    for c in candidates:
        if os.path.exists(c):
            return c
    return None

# -----------------------------
# Copy function (images + labels)
# -----------------------------
def copy_files_with_labels(file_list, subset_name):
    img_dir = os.path.join(output_root, subset_name, "images")
    lbl_dir = os.path.join(output_root, subset_name, "labels")

    os.makedirs(img_dir, exist_ok=True)
    os.makedirs(lbl_dir, exist_ok=True)

    missing_labels = []
    copied = 0
    for img in file_list:
        # copy image
        dest_img = os.path.join(img_dir, os.path.basename(img))
        shutil.copy(img, dest_img)

        # find label
        lbl = find_label_file(img)
        if lbl and os.path.exists(lbl):
            dest_lbl = os.path.join(lbl_dir, os.path.basename(os.path.splitext(img)[0] + ".txt"))
            shutil.copy(lbl, dest_lbl)
        else:
            missing_labels.append(img)

        copied += 1

    return img_dir, lbl_dir, missing_labels

# -----------------------------
# Run copying and validation
# -----------------------------
train_img_dir, train_lbl_dir, train_missing = copy_files_with_labels(train_files, "train")
val_img_dir, val_lbl_dir, val_missing = copy_files_with_labels(val_files, "val")
test_img_dir, test_lbl_dir, test_missing = copy_files_with_labels(test_files, "test")

print("=== Dataset copy summary ===")
print("Train images:", len(glob.glob(os.path.join(train_img_dir, "*"))))
print("Train labels:", len(glob.glob(os.path.join(train_lbl_dir, "*.txt"))))
print("Val images:", len(glob.glob(os.path.join(val_img_dir, "*"))))
print("Val labels:", len(glob.glob(os.path.join(val_lbl_dir, "*.txt"))))
print("Test images:", len(glob.glob(os.path.join(test_img_dir, "*"))))
print("Test labels:", len(glob.glob(os.path.join(test_lbl_dir, "*.txt"))))

total_missing = len(train_missing) + len(val_missing) + len(test_missing)
if total_missing > 0:
    print("\nERROR: Missing label files detected for some images.")
    # Print example missing items (limit)
    if len(train_missing) > 0:
        print("\nSome missing train labels (up to 5):")
        for p in train_missing[:5]:
            print("  ", p)
    if len(val_missing) > 0:
        print("\nSome missing val labels (up to 5):")
        for p in val_missing[:5]:
            print("  ", p)
    if len(test_missing) > 0:
        print("\nSome missing test labels (up to 5):")
        for p in test_missing[:5]:
            print("  ", p)

    print("\nYou must ensure label .txt files exist in YOLO format for every image.")
    print("Expected label format per line: <class> <x_center> <y_center> <width> <height> (normalized 0..1)\n")
    # Stop to avoid training on empty labels
    raise SystemExit("Aborting training due to missing labels. Fix dataset and re-run.")

# -----------------------------
# Image Statistics (only runs if all labels present)
# -----------------------------
def get_image_stats(path):
    image_count = 0
    total_width = 0
    total_height = 0
    for root, dirs, files in os.walk(path):
        for f in files:
            if f.lower().endswith((".jpg", ".png", ".jpeg")):
                image_count += 1
                with Image.open(os.path.join(root, f)) as img:
                    w, h = img.size
                    total_width += w
                    total_height += h
    avg_width = total_width / image_count if image_count > 0 else 0
    avg_height = total_height / image_count if image_count > 0 else 0
    return image_count, avg_width, avg_height

num_images, avg_width, avg_height = get_image_stats(train_img_dir)
avg_size = int((avg_width + avg_height) / 2) if num_images > 0 else 640
imgsz = ceil(avg_size / 32) * 32

# -----------------------------
# Create data.yaml for training
# -----------------------------
data_yaml_path = os.path.join(output_root, "data.yaml")
data = {
    "train": os.path.abspath(train_img_dir),
    "val": os.path.abspath(val_img_dir),
    "test": os.path.abspath(test_img_dir),
    "nc": len(classes),
    "names": classes
}
with open(data_yaml_path, "w") as f:
    yaml.dump(data, f)
print("\nData YAML written to:", data_yaml_path)

# -----------------------------
# Remove old runs (so we train fresh)
# -----------------------------
old_run_dir = "runs/train/rtdetr_sign_language"
if os.path.exists(old_run_dir):
    print("Removing old run directory:", old_run_dir)
    shutil.rmtree(old_run_dir)

# -----------------------------
# Quick label format spot-check (optional)
# -----------------------------
# Check first few label files for formatting: lines should have 5 values (class + 4 floats)
bad_labels = []
for lbl_path in glob.glob(os.path.join(train_lbl_dir, "*.txt"))[:20]:
    with open(lbl_path, "r") as f:
        lines = [l.strip() for l in f.readlines() if l.strip()]
    for ln in lines:
        parts = ln.split()
        if len(parts) != 5:
            bad_labels.append(lbl_path)
            break
        # check numeric
        try:
            _ = int(parts[0])
            floats = list(map(float, parts[1:5]))
        except Exception:
            bad_labels.append(lbl_path)
            break

if bad_labels:
    print("ERROR: Found label files not in YOLO format (class + 4 floats). Examples:")
    for b in bad_labels[:5]:
        print("  ", b)
    raise SystemExit("Fix label formatting (normalize coords 0..1) and re-run.")

# -----------------------------
# Load Model
# -----------------------------
try:
    model = RTDETR("rtdetr-l.pt")
except Exception as e:
    print(f"Error loading model: {e}")
    # Fallback or exit
    sys.exit(1)

# -----------------------------
# MLflow Setup
# -----------------------------
mlflow.set_experiment("RTDETR_Sign_Language")

with mlflow.start_run(run_name="RTDETR_sign_training") as run:

    # Log training parameters
    mlflow.log_params({
        "model_name": "rtdetr-l",
        "epochs": 150,
        "img_size": imgsz,
        "batch_size": 8,
        "deterministic": True,
        "workers": 0,
        "num_classes": len(classes),
        "num_images": num_images,
        "avg_image_width": avg_width,
        "avg_image_height": avg_height
    })

    # -----------------------------
    # Training
    # -----------------------------
    results = model.train(
        data=data_yaml_path,
        epochs=150,
        imgsz=imgsz,
        batch=8,
        name="rtdetr_sign_language",
        deterministic=True,
        save=True,
        workers=0,
    )

    # -----------------------------
    # Log DETECTION METRICS
    # -----------------------------
    metrics = getattr(results, "results_dict", {}) or {}

    summary_metrics = {
        "mAP50": metrics.get("metrics/mAP50", 0),
        "mAP50_95": metrics.get("metrics/mAP50-95", 0),
        "precision": metrics.get("metrics/precision", 0),
        "recall": metrics.get("metrics/recall", 0)
    }

    mlflow.log_metrics(summary_metrics)

    # Per-class mAP
    for i, class_name in enumerate(classes):
        key = f"metrics/mAP_{i}"
        if key in metrics:
            mlflow.log_metric(f"mAP_class_{class_name}", metrics[key])

    # -----------------------------
    # Log LOSS Metrics
    # -----------------------------
    loss_keys = [
        "train/box_loss", "train/cls_loss", "train/dfl_loss",
        "val/box_loss", "val/cls_loss", "val/dfl_loss",
        "train/giou_loss", "train/l1_loss", "val/giou_loss", "val/l1_loss"
    ]

    for key in loss_keys:
        if key in metrics:
            mlflow.log_metric(key.replace("/", "_"), metrics[key])

    # -----------------------------
    # Log Learning Rate
    # -----------------------------
    # Some ultralytics versions provide lr as dict per param group; handle both
    if "lr" in metrics:
        try:
            mlflow.log_metric("learning_rate", float(metrics["lr"]))
        except Exception:
            # if lr is dict-like, log first group
            if isinstance(metrics["lr"], dict):
                first = list(metrics["lr"].values())[0]
                mlflow.log_metric("learning_rate", float(first))

    # -----------------------------
    # Log Evaluation Plots (Confusion Matrix, PR curve)
    # -----------------------------
    eval_dir = "runs/detect/predict"  # Ultralytics may save preds here
    plots = ["confusion_matrix.png", "F1_curve.png", "PR_curve.png", "labels.jpg"]

    for p in plots:
        full_path = os.path.join(eval_dir, p)
        if os.path.exists(full_path):
            mlflow.log_artifact(full_path, artifact_path="evaluation_plots")

    # -----------------------------
    # Log Model File
    # -----------------------------
    model_path = os.path.abspath("runs/train/rtdetr_sign_language/weights/best.pt")
    if os.path.exists(model_path):
        mlflow.log_artifact(model_path, artifact_path="models")

print("Training completed and fully tracked on DagsHub with metrics!")
