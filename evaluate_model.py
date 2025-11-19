#!/usr/bin/env python3
"""
Script to evaluate model accuracy by comparing predictions with ground truth labels.
"""

import os
from ultralytics import YOLO

def load_class_names():
    """Load class names from classes.txt"""
    class_names = []
    with open("Data/classes.txt", "r") as f:
        for line in f:
            class_names.append(line.strip())
    return class_names

def get_ground_truth_labels():
    """Get ground truth labels for all images"""
    ground_truth = {}
    labels_dir = "Data/labels"
    
    # Get list of image files
    images_dir = "Data/images"
    image_files = [f for f in os.listdir(images_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    
    for image_file in image_files:
        # Get corresponding label file
        label_file = os.path.splitext(image_file)[0] + ".txt"
        label_path = os.path.join(labels_dir, label_file)
        
        if os.path.exists(label_path):
            # Read ground truth labels
            with open(label_path, "r") as f:
                lines = f.readlines()
                gt_classes = []
                for line in lines:
                    if line.strip():
                        parts = line.strip().split()
                        if len(parts) >= 5:
                            class_id = int(parts[0])
                            gt_classes.append(class_id)
                ground_truth[image_file] = gt_classes
    
    return ground_truth

def run_predictions_on_dataset():
    """Run predictions on the entire dataset"""
    print("Loading improved model...")
    model = YOLO("runs/detect/improved_sign_model/weights/best.pt")
    
    # Get list of image files
    images_dir = "Data/images"
    image_files = [f for f in os.listdir(images_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    
    predictions = {}
    
    print(f"Running predictions on {len(image_files)} images...")
    for i, image_file in enumerate(image_files):
        if i % 50 == 0:
            print(f"Processed {i}/{len(image_files)} images...")
            
        image_path = os.path.join(images_dir, image_file)
        
        try:
            # Run prediction
            results = model.predict(image_path, imgsz=640, conf=0.15, iou=0.45)
            result = results[0]
            
            # Extract predicted classes
            pred_classes = []
            if result.boxes:
                for box in result.boxes:
                    class_id = int(box.cls[0])
                    pred_classes.append(class_id)
            
            predictions[image_file] = pred_classes
            
        except Exception as e:
            print(f"Error processing {image_file}: {e}")
            predictions[image_file] = []
    
    return predictions

def calculate_accuracy(ground_truth, predictions, class_names):
    """Calculate accuracy metrics"""
    total_images = len(ground_truth)
    correct_detections = 0
    total_gt_objects = 0
    total_pred_objects = 0
    
    # Per-class statistics
    class_stats = {}
    for i in range(len(class_names)):
        class_stats[i] = {"tp": 0, "fp": 0, "fn": 0}
    
    # Compare predictions with ground truth
    for image_file in ground_truth:
        gt_classes = ground_truth.get(image_file, [])
        pred_classes = predictions.get(image_file, [])
        
        total_gt_objects += len(gt_classes)
        total_pred_objects += len(pred_classes)
        
        # Simple matching: count how many predicted classes match ground truth
        gt_copy = gt_classes.copy()
        pred_copy = pred_classes.copy()
        
        matches = 0
        for pred_class in pred_classes:
            if pred_class in gt_copy:
                matches += 1
                gt_copy.remove(pred_class)  # Remove to avoid double counting
                class_stats[pred_class]["tp"] += 1
            else:
                if pred_class in class_stats:
                    class_stats[pred_class]["fp"] += 1
        
        # Count false negatives (missed ground truth objects)
        for gt_class in gt_copy:
            if gt_class in class_stats:
                class_stats[gt_class]["fn"] += 1
        
        correct_detections += matches
    
    # Calculate overall metrics
    precision = correct_detections / total_pred_objects if total_pred_objects > 0 else 0
    recall = correct_detections / total_gt_objects if total_gt_objects > 0 else 0
    f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    
    # Calculate per-class metrics
    class_metrics = {}
    for class_id, stats in class_stats.items():
        tp = stats["tp"]
        fp = stats["fp"]
        fn = stats["fn"]
        
        class_precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        class_recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        class_f1 = 2 * (class_precision * class_recall) / (class_precision + class_recall) if (class_precision + class_recall) > 0 else 0
        
        class_metrics[class_id] = {
            "precision": class_precision,
            "recall": class_recall,
            "f1": class_f1,
            "tp": tp,
            "fp": fp,
            "fn": fn
        }
    
    return {
        "total_images": total_images,
        "total_gt_objects": total_gt_objects,
        "total_pred_objects": total_pred_objects,
        "correct_detections": correct_detections,
        "precision": precision,
        "recall": recall,
        "f1_score": f1_score,
        "class_metrics": class_metrics
    }

def print_results(results, class_names):
    """Print evaluation results"""
    print("\n" + "="*50)
    print("MODEL EVALUATION RESULTS")
    print("="*50)
    print(f"Total images: {results['total_images']}")
    print(f"Total ground truth objects: {results['total_gt_objects']}")
    print(f"Total predicted objects: {results['total_pred_objects']}")
    print(f"Correct detections: {results['correct_detections']}")
    print(f"Precision: {results['precision']:.4f}")
    print(f"Recall: {results['recall']:.4f}")
    print(f"F1-Score: {results['f1_score']:.4f}")
    
    print("\nTop 10 Best Performing Classes:")
    sorted_classes = sorted(results['class_metrics'].items(), 
                          key=lambda x: x[1]['f1'], reverse=True)
    
    for i, (class_id, metrics) in enumerate(sorted_classes[:10]):
        if class_id < len(class_names):
            print(f"  {i+1:2d}. {class_names[class_id]:20s} "
                  f"F1: {metrics['f1']:.3f} "
                  f"P: {metrics['precision']:.3f} "
                  f"R: {metrics['recall']:.3f} "
                  f"(TP:{metrics['tp']:3d} FP:{metrics['fp']:3d} FN:{metrics['fn']:3d})")
    
    print("\nTop 10 Worst Performing Classes:")
    for i, (class_id, metrics) in enumerate(sorted_classes[-10:]):
        if class_id < len(class_names) and metrics['f1'] > 0:
            print(f"  {i+1:2d}. {class_names[class_id]:20s} "
                  f"F1: {metrics['f1']:.3f} "
                  f"P: {metrics['precision']:.3f} "
                  f"R: {metrics['recall']:.3f} "
                  f"(TP:{metrics['tp']:3d} FP:{metrics['fp']:3d} FN:{metrics['fn']:3d})")

def main():
    """Main evaluation function"""
    print("Loading class names...")
    class_names = load_class_names()
    print(f"Loaded {len(class_names)} classes")
    
    print("Loading ground truth labels...")
    ground_truth = get_ground_truth_labels()
    print(f"Loaded ground truth for {len(ground_truth)} images")
    
    print("Running predictions...")
    predictions = run_predictions_on_dataset()
    
    print("Calculating accuracy...")
    results = calculate_accuracy(ground_truth, predictions, class_names)
    
    print_results(results, class_names)

if __name__ == "__main__":
    main()