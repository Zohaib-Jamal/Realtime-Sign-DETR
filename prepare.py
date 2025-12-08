import os
import yaml
import glob
import shutil
import pathlib
import numpy as np
from PIL import Image
from math import ceil
from sklearn.model_selection import train_test_split

def load_params(yaml_path="params.yaml"):
    with open(yaml_path, "r") as f:
        return yaml.safe_load(f)

def find_label_file(image_path, images_root):
    candidates = []
    img_path = pathlib.Path(image_path)
    stem = img_path.stem

    candidates.append(str(img_path.with_suffix('.txt')))

    parts = list(img_path.parts)
    try:
        idx = parts.index('images')
        parts_labels = parts.copy()
        parts_labels[idx] = 'labels'
        lbl_path = pathlib.Path(*parts_labels).with_suffix('.txt')
        candidates.append(str(lbl_path))
    except ValueError:
        pass

    root_parent = pathlib.Path(images_root).parent
    candidate3 = root_parent / 'labels' / (stem + '.txt')
    candidates.append(str(candidate3))

    candidate4 = img_path.parent.parent / 'labels' / (stem + '.txt')
    candidates.append(str(candidate4))

    for c in candidates:
        if os.path.exists(c):
            return c
    return None

def copy_files_with_labels(file_list, subset_name, output_root, images_root):
    img_dir = os.path.join(output_root, subset_name, "images")
    lbl_dir = os.path.join(output_root, subset_name, "labels")

    os.makedirs(img_dir, exist_ok=True)
    os.makedirs(lbl_dir, exist_ok=True)

    missing_labels = []
    copied = 0
    for img in file_list:
        dest_img = os.path.join(img_dir, os.path.basename(img))
        shutil.copy(img, dest_img)

        lbl = find_label_file(img, images_root)
        if lbl and os.path.exists(lbl):
            dest_lbl = os.path.join(lbl_dir, os.path.basename(os.path.splitext(img)[0] + ".txt"))
            shutil.copy(lbl, dest_lbl)
        else:
            missing_labels.append(img)
        copied += 1

    return img_dir, lbl_dir, missing_labels

def get_image_stats(path):
    image_count = 0
    total_width = 0
    total_height = 0
    for root, dirs, files in os.walk(path):
        for f in files:
            if f.lower().endswith((".jpg", ".png", ".jpeg")):
                image_count += 1
                try:
                    with Image.open(os.path.join(root, f)) as img:
                        w, h = img.size
                        total_width += w
                        total_height += h
                except Exception:
                    pass
    avg_width = total_width / image_count if image_count > 0 else 0
    avg_height = total_height / image_count if image_count > 0 else 0
    return image_count, avg_width, avg_height

def main():
    params = load_params()

    classes_path = params['data']['input']['classes_path']
    images_root = params['data']['input']['images_root']
    output_root = params['data']['output']['root']
    
    with open(classes_path, "r") as f:
        classes = [c.strip() for c in f.readlines()]

    image_files = [
        os.path.join(images_root, f) for f in os.listdir(images_root)
        if f.lower().endswith((".jpg", ".png"))
    ]
    
    test_size = params['data']['split']['test_size']
    val_size = params['data']['split']['val_size']
    seed = params['data']['split']['seed']

    train_files, test_files = train_test_split(image_files, test_size=test_size, random_state=seed)
    train_files, val_files = train_test_split(train_files, test_size=val_size, random_state=seed)

    print(f"Splits: Train={len(train_files)}, Val={len(val_files)}, Test={len(test_files)}")

    if os.path.exists(output_root):
        shutil.rmtree(output_root)
    
    train_img_dir, train_lbl_dir, train_missing = copy_files_with_labels(train_files, "train", output_root, images_root)
    val_img_dir, val_lbl_dir, val_missing = copy_files_with_labels(val_files, "val", output_root, images_root)
    test_img_dir, test_lbl_dir, test_missing = copy_files_with_labels(test_files, "test", output_root, images_root)

    total_missing = len(train_missing) + len(val_missing) + len(test_missing)
    if total_missing > 0:
        print(f"WARNING: {total_missing} images are missing labels.")

    num_images, avg_width, avg_height = get_image_stats(train_img_dir)
    avg_size = int((avg_width + avg_height) / 2)
    imgsz = ceil(avg_size / params['train']['imgsz_divisor']) * params['train']['imgsz_divisor']
    print(f"Calculated imgsz: {imgsz}")

    data_yaml_content = {
        "train": os.path.abspath(train_img_dir),
        "val": os.path.abspath(val_img_dir),
        "test": os.path.abspath(test_img_dir),
        "nc": len(classes),
        "names": classes
    }
    
    data_yaml_path = os.path.join(output_root, "data.yaml")
    with open(data_yaml_path, "w") as f:
        yaml.dump(data_yaml_content, f)
    
    gen_config = {
        "imgsz": imgsz,
        "num_images": num_images,
        "avg_width": avg_width,
        "avg_height": avg_height,
        "data_yaml_path": os.path.abspath(data_yaml_path)
    }
    with open(os.path.join(output_root, "dataset_stats.yaml"), "w") as f:
        yaml.dump(gen_config, f)

    print("Preparation complete.")

if __name__ == "__main__":
    main()
