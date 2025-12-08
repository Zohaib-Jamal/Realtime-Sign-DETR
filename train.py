from ultralytics import RTDETR
import os
import yaml
import mlflow
import dagshub
import shutil

def load_yaml(path):
    with open(path, "r") as f:
        return yaml.safe_load(f)

def main():
    params = load_yaml("params.yaml")
    
    stats_path = os.path.join(params['data']['output']['root'], "dataset_stats.yaml")
    if not os.path.exists(stats_path):
        raise FileNotFoundError("dataset_stats.yaml not found. Run prepare.py first.")
    
    stats = load_yaml(stats_path)
    
    dagshub.init(
        repo_owner=params['remote']['owner'],
        repo_name=params['remote']['name'],
        mlflow=params['remote']['mlflow']
    )
    
    mlflow.set_experiment("RTDETR_Sign_Language")
    
    model = RTDETR(params['train']['model_name'])
    
    with mlflow.start_run(run_name="RTDETR_sign_training") as run:
        
        mlflow.log_params({
            "model_name": params['train']['model_name'],
            "epochs": params['train']['epochs'],
            "img_size": stats['imgsz'],
            "batch_size": params['train']['batch_size'],
            "deterministic": params['train']['deterministic'],
            "workers": params['train']['workers'],
            "num_images": stats['num_images'],
            "avg_image_width": stats['avg_width'],
            "avg_image_height": stats['avg_height']
        })
        
        results = model.train(
            data=stats['data_yaml_path'],
            epochs=params['train']['epochs'],
            imgsz=stats['imgsz'],
            batch=params['train']['batch_size'],
            name="rtdetr_sign_language",
            deterministic=params['train']['deterministic'],
            save=True,
            workers=params['train']['workers']
        )
        
        metrics = getattr(results, "results_dict", {}) or {}
        
        summary_metrics = {
            "mAP50": metrics.get("metrics/mAP50", 0),
            "mAP50_95": metrics.get("metrics/mAP50-95", 0),
            "precision": metrics.get("metrics/precision", 0),
            "recall": metrics.get("metrics/recall", 0)
        }
        mlflow.log_metrics(summary_metrics)
        
        loss_keys = [
            "train/box_loss", "train/cls_loss", "train/dfl_loss",
            "val/box_loss", "val/cls_loss", "val/dfl_loss",
             "train/giou_loss", "train/l1_loss", "val/giou_loss", "val/l1_loss"
        ]
        for key in loss_keys:
            if key in metrics:
                mlflow.log_metric(key.replace("/", "_"), metrics[key])
                
        if "lr" in metrics:
             if isinstance(metrics["lr"], dict):
                first = list(metrics["lr"].values())[0]
                mlflow.log_metric("learning_rate", float(first))
             else:
                mlflow.log_metric("learning_rate", float(metrics["lr"]))

        train_run_dir = os.path.join("runs", "train", "rtdetr_sign_language")
        
        best_model = os.path.join(train_run_dir, "weights", "best.pt")
        if os.path.exists(best_model):
            mlflow.log_artifact(best_model, artifact_path="models")
            
        plots = ["confusion_matrix.png", "F1_curve.png", "PR_curve.png", "labels.jpg", "results.png"]
        for p in plots:
            full_path = os.path.join(train_run_dir, p)
            if os.path.exists(full_path):
                mlflow.log_artifact(full_path, artifact_path="evaluation_plots")

    print("Training run complete.")

if __name__ == "__main__":
    main()
