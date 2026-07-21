#!/usr/bin/env bash
# Downloads the MediaPipe Tasks model files the vision pipeline needs.
# These are Google-hosted model weights, not part of the mediapipe pip
# package, so this is a one-time setup step before body-shape detection
# will work (both locally and on your deploy target).
set -e

mkdir -p models

echo "Downloading pose landmarker model..."
curl -L -o models/pose_landmarker.task \
  "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task"

echo "Downloading selfie segmenter model..."
curl -L -o models/selfie_segmenter.tflite \
  "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite"

echo "Downloading face detector model (for skin tone detection)..."
curl -L -o models/blaze_face_short_range.tflite \
  "https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite"

echo "Done. Models saved to ./models/"
