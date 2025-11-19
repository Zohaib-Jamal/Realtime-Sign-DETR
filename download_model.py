#!/usr/bin/env python3
"""
Script to download the sign language detection model.
This script will download the model files from GitHub Releases.
"""

import os
import requests
from tqdm import tqdm

def download_file(url, filename):
    """
    Download a file from URL with progress bar
    """
    print(f"Downloading {filename}...")
    
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    
    response = requests.get(url, stream=True)
    response.raise_for_status()
    
    total_size = int(response.headers.get('content-length', 0))
    block_size = 1024
    
    with open(filename, 'wb') as file, tqdm(
        total=total_size,
        unit='B',
        unit_scale=True,
        desc=filename
    ) as progress_bar:
        for data in response.iter_content(block_size):
            file.write(data)
            progress_bar.update(len(data))
    
    print(f"Downloaded {filename} successfully!")

def main():
    print("Sign Language Detection Model Downloader")
    print("=" * 40)
    
    # TODO: You'll need to update this URL after uploading your model to GitHub Releases
    model_url = "https://github.com/Zohaib-Jamal/Realtime-Sign-DETR/releases/download/v1.0/best.pt"
    model_path = "runs/detect/larger_sign_model/weights/best.pt"
    
    try:
        download_file(model_url, model_path)
        print("\nModel downloaded successfully!")
        print(f"Model location: {os.path.abspath(model_path)}")
        print("\nYou can now run the application with:")
        print("  python app.py")
    except Exception as e:
        print(f"\nError downloading model: {e}")
        print("Please check the URL and try again.")

if __name__ == "__main__":
    main()