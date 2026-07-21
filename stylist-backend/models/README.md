# Model files

This folder holds the MediaPipe Tasks model weights the vision pipeline
needs. They're Google-hosted binary files (a few MB each), not part of the
`mediapipe` pip package, so they need a one-time download step.

## macOS / Linux

```bash
bash scripts/download_models.sh
```

## Windows (PowerShell)

The script above is bash and won't run directly in PowerShell. Run this instead:

```powershell
mkdir models
curl.exe -L -o models/pose_landmarker.task "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task"
curl.exe -L -o models/selfie_segmenter.tflite "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite"
curl.exe -L -o models/blaze_face_short_range.tflite "https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite"
```

(Use `curl.exe`, not plain `curl` — PowerShell aliases `curl` to
`Invoke-WebRequest`, which doesn't support the same flags.)

## What each file is for

- `pose_landmarker.task` — body landmark detection (shoulders, hips) → body shape
- `selfie_segmenter.tflite` — person/background segmentation → waist width estimate
- `blaze_face_short_range.tflite` — face detection → skin tone sampling

If you're deploying to Render/Railway, add the download step to your
build command so the model files exist before `uvicorn` starts — they are
NOT committed to git (see `.gitignore`), since they're binary and easily
re-downloaded.
