# Model files

This folder holds the MediaPipe Tasks model weights the vision pipeline
needs. They're Google-hosted binary files (~3-10MB each), not part of the
`mediapipe` pip package, so they need a one-time download step:

```bash
bash scripts/download_models.sh
```

This fetches:
- `pose_landmarker.task` — body landmark detection (shoulders, hips)
- `selfie_segmenter.tflite` — person/background segmentation

If you're deploying to Render/Railway, add this script (or the two curl
commands) as part of your build step so the model files exist before
`uvicorn` starts — they are NOT committed to git (see `.gitignore`),
since they're binary and easily re-downloaded.
