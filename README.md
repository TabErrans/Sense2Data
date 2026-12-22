# ![Sense2Data (S2D)](docs/images/header.svg)

[![CI](https://github.com/TabErrans/Sense2Data/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/TabErrans/Sense2Data/actions/workflows/ci.yml)

[**Quick start**](#quick-start) · [**Mathematics**](#linear-algebra) · [**Documentation**](docs/README.md) · [**Study v1**](https://github.com/TabErrans/Sense2Data/releases/tag/study-v1) · [**License**](#license)

Sense2Data turns sensory signals into time-indexed datasets. Its first application tracks human movement in video and stores 133 keypoints per detected person in DuckDB, with pixel coordinates, body-centered coordinates, confidence and visibility.

## Quick start

Run both commands from the repository root on Linux x86_64 with rootless Podman. The first install needs internet access.

### 1. Install

```sh
./execution_scripts/process.sh --install
```

### 2. Test

```sh
./execution_scripts/process.sh --test
```

The synthetic tests run offline. A successful run ends with `OK`. Open a [CI run](https://github.com/TabErrans/Sense2Data/actions/workflows/ci.yml) to see three poses and wrist coordinates. Download `reach-study` for Studio and DuckDB within seven days.

### 3. Process your own videos

Choose one MP4 or a folder of MP4s. Both commands save PNG frames, build a DuckDB database and open S2D Studio.

```sh
./execution_scripts/process.sh --input "/path/to/video.mp4"
./execution_scripts/process.sh --input "/path/to/videos"
```

[Add videos to a study](docs/text/processing.md#process-your-own-videos) · [Studio walkthrough](docs/text/studio.md) · [Full batch](docs/text/processing.md#full-batch-and-resumption)

![MP4 input → RTMPose-X pose estimation → affine transformation → Echo Pattern tracking → DuckDB → S2D Studio](docs/images/workflow.svg)

## Linear algebra

For each pose, S2D uses the shoulder midpoint $O=(x_o,y_o)$ as the origin and the distance $s$ between the shoulders as the unit of length. DuckDB keeps the original pixels alongside `x_tilde` and `y_tilde`.

$$
\tilde{x}=\frac{x-x_o}{s},\qquad \tilde{y}=\frac{y_o-y}{s}
$$

With fixed shoulders, raising the wrist by one shoulder width increases its transformed Y by one. If the shoulder span is too small to define a scale, both transformed coordinates are null.

[Observation matrix, affine map and change of basis](docs/text/mathematics.md) · [Illustrated PDF](docs/pdf/S2D-coordinates.pdf)

[![Climb animation comparing pixel coordinates with a shoulder-centered skeleton. The right wrist is highlighted in gold.](docs/images/climb-affine.gif)](docs/text/mathematics.md#affine-transformation-for-computer-vision-data)

Follow the gold wrist in `climb`. Blue dots show the 68 estimated facial landmarks in both views. The inset magnifies the transformed landmarks 2.4×. Estimates can be unreliable when the climber faces the wall. The grid on the left marks 50-pixel intervals in the original frame, with Y increasing downward. On the right, the white shoulder midpoint stays at the origin and one grid step equals one shoulder width.

## S2D Studio

With Node.js 22 installed, run `./execution_scripts/studio.sh --serve` to explore the included study without running inference.

[Studio guide](docs/text/studio.md) · [19-second tutorial](docs/videos/studio-tour.mp4) · [Frame 214 data card](docs/text/studio.md#reading-studio-with-a-real-recording)

## Research credit

[@George9g](https://github.com/George9g) and [@bHerreno](https://github.com/bHerreno) co-developed the underlying research in [Echo Pattern TE](https://github.com/TabErrans/echo_pattern_TE). @George9g also contributes to Sense2Data. The original R implementation and its research remain separate under GPL-3.0. The [S2D tracker](docs/text/tracking.md) implements Echo Pattern v1.1 in Python using mean Euclidean point distances and Hungarian assignment.

## License

S2D code, tests and documentation are licensed under the [Mozilla Public License 2.0](LICENSE). See [Licensing and provenance](LICENSING.md) for study materials and third-party dependencies.
