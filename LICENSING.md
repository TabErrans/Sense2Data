# Sense2Data licensing and provenance

The [Mozilla Public License 2.0](LICENSE) covers the original Sense2Data software and documentation, including the synthetic reach demonstration, its frames and tutorial. Prior grants and contractual commitments remain in effect. No exclusive rights are granted.

## Tracking components

The following files retain [GPL-3.0-only](LICENSES/GPL-3.0-only.txt) pending authorization from the relevant rights holders, including Jorge ([@George9g](https://github.com/George9g)).

- `pipeline/echo_pattern/echo.py`
- `pipeline/vision/multi.py`
- `pipeline/vision/test/test_multi.py`
- `pipeline/vision/test/continuity.py`

These files adapt or integrate work from [Hecho Pattern](README.md#research-credit). Its original license remains unchanged. This distribution includes both licenses. Review both before redistributing the combined pipeline.

## Study materials and dependencies

The software license excludes the recorded images, including the climb frames and the headstand screenshot, the encrypted photo archive and the study data derived from recordings. Access to the original recordings is reviewed on specific request. Access to the repository does not grant permission to redistribute those materials.

Third-party libraries, images and model weights retain their own terms. See the [dependency inventory](docs/text/dependencies.md), [container definition](pipeline/vision/Containerfile) and [model installer](execution_scripts/process.sh).
