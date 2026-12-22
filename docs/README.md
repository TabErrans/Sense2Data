# Sense2Data documentation

[Quick start](../README.md#quick-start) · [Studio walkthrough](videos/studio-tour.mp4) · [Coordinate guide (PDF)](pdf/S2D-coordinates.pdf)

Run all shell commands from the repository root.

| Task | Guide |
| --- | --- |
| Prepare the CPU environment | [Dependencies and downloads](text/dependencies.md) |
| Turn video into a dataset | [Processing](text/processing.md) · [Flags and resumption](text/processing.md#full-batch-and-resumption) |
| Explore the results | [Studio](text/studio.md) · [Encrypted photos](text/studio.md#download-encrypted-photos) |
| Inspect one observation | [Frame 214 and data card](text/studio.md#reading-studio-with-a-real-recording) · [DuckDB queries](text/processing.md#query-the-observations) |
| Understand the mathematics | [Observation matrix and affine transformation](text/mathematics.md) · [Changing the basis](text/mathematics.md#optional-coordinate-systems) |
| Evaluate identity tracking | [Echo Pattern tracking](text/tracking.md) · [Review short tracks](text/tracking.md#reviewing-short-tracks) |
| Verify the implementation | [Vision runtime and export tests](../pipeline/vision/README.md) |

## Repository layout

- `execution_scripts/` contains the shell commands for building, processing, validating and opening Studio.
- `pipeline/` contains the video inputs in `hopper/` and the implementation in `vision/`, `echo_pattern/` and `transformations/`.
- `output/` includes the reviewed study snapshot alongside ignored local processing results.
- `docs/` contains documentation, figures and the coordinate reference.

## Models and references

- **Pose estimation.** The batch runs RTMPose-X at 384 × 288 with [OpenMMLab MMPose](https://github.com/open-mmlab/mmpose) 1.3.2 and PyTorch. See Jiang et al. (2023), [RTMPose: Real-Time Multi-Person Pose Estimation based on MMPose](https://arxiv.org/abs/2303.07399). The [download inventory](text/dependencies.md) links to the exact WholeBody checkpoint. The [installer](../execution_scripts/process.sh) verifies its SHA-256 digest.
- **Landmark definitions.** Jin et al. (ECCV 2020), [Whole-Body Human Pose Estimation in the Wild](https://github.com/jin-s13/COCO-WholeBody), describes the COCO-WholeBody convention for body, feet, face and hands.
- **Person detection.** Multi-person mode uses [Torchvision Faster R-CNN MobileNetV3 Large 320 FPN](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.fasterrcnn_mobilenet_v3_large_320_fpn.html) before estimating each pose. S2D performs temporal association separately.
- **Export check.** [OpenMMLab MMDeploy](https://github.com/open-mmlab/mmdeploy) is used in the separate [ONNX compatibility test](../pipeline/vision/README.md#check-the-runtime).
