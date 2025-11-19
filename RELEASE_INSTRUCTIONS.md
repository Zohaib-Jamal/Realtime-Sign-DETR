# GitHub Release Instructions

## How to Create a Release with Model Files

Follow these steps to create a GitHub release for your model:

### 1. Push Code to GitHub
First, push your main branch to GitHub:
```bash
git remote add origin https://github.com/Zohaib-Jamal/Realtime-Sign-DETR.git
git branch -M main
git push -u origin main
```

### 2. Push Model Branch
Push the model branch to GitHub:
```bash
git checkout model-branch
git push -u origin model-branch
```

### 3. Create GitHub Release
1. Go to your GitHub repository: https://github.com/Zohaib-Jamal/Realtime-Sign-DETR
2. Click on "Releases" in the right sidebar
3. Click "Draft a new release"
4. Choose a tag (e.g., v1.0.0)
5. Set release title (e.g., "Version 1.0.0")
6. Add description of changes
7. Upload model files as assets:
   - Go to the model-branch
   - Download the model files from `runs/detect/larger_sign_model/weights/`
   - Upload `best.pt` and `last.pt` as release assets

### 4. Update Download Script
After creating the release, update the download URL in `download_model.py`:
1. Get the direct download URL for your release assets
2. Update the `model_url` variable in `download_model.py`

### 5. Alternative: Direct Release Asset Upload
Instead of using the model branch, you can:
1. Go to Releases → Draft a new release
2. Attach the model files directly as binary assets
3. This is simpler and doesn't require maintaining a separate branch

### Release Asset URLs
Once you've uploaded the model files as release assets, the URLs will be:
- `https://github.com/Zohaib-Jamal/Realtime-Sign-DETR/releases/download/v1.0/best.pt`
- `https://github.com/Zohaib-Jamal/Realtime-Sign-DETR/releases/download/v1.0/last.pt`

Update these URLs in your `download_model.py` script after creating the release.