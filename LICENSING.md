# Sense2Data licensing and provenance

## Public distribution

Sense2Data's own software is available under the **GNU General Public License, version 3 only** (`GPL-3.0-only`). This is the general license for individuals and organizations without separate contractual authorization. Commercial use is permitted under its terms. The complete text is in [LICENSE](LICENSE) and [LICENSES/GPL-3.0-only.txt](LICENSES/GPL-3.0-only.txt).

## Contractual grant to Alignerr

Under the signed agreement, the **non-exclusive, irrevocable** alternative [Mozilla Public License 2.0](LICENSES/MPL-2.0.txt) grant applies specifically to **Alignerr, The Client and The Client’s affiliates**, without prejudice to the rights of their users under that agreement. The agreement determines the covered versions, components and rights. The identity of The Client remains confidential.

This contractual grant does not constitute a public MPL-2.0 offer. Including the license text here does not itself grant an alternative license. The identification of the direct contractual recipients does not restrict the rights of downstream recipients under MPL-2.0.

## Other agreements

Rights holders may negotiate separate alternative licenses with other parties. **No exclusive rights to the project will be granted.** Existing contractual commitments, rights already granted and licenses covering earlier releases remain in effect.

## Component provenance

| Component | Origin and public terms | Alternative licensing |
|---|---|---|
| Processing, SQL, validation and visualization | S2D implementation, GPL-3.0-only | Limited to rights held and covered by the agreement |
| Tracking and tests in `pipeline/echo_pattern/echo.py`, `pipeline/vision/multi.py`, `pipeline/vision/test/test_multi.py` and `pipeline/vision/test/continuity.py` | Python adaptation and integration of Hecho Pattern research, including a separate continuity experiment based on version 1.1. GPL-3.0-only in this distribution | Authorization for the relevant Hecho Pattern material is pending. Do not treat the full tracker as cleared for MPL-2.0 |
| Synthetic demonstration | `pipeline/hopper/reach.mp4`, `docs/images/reach.png` and `docs/images/studio.png`, GPL-3.0-only | Subject to verified ownership and agreement scope |
| Libraries, container images and model weights | Third-party materials under their respective terms | S2D does not relicense these materials |

### Hecho Pattern

See the [research credit](README.md#research-credit) for authorship and provenance. The original project retains its GPL-3.0 license. Any alternative authorization must identify the version, files and rights granted by the relevant rights holders. It does not automatically extend to future developments.

### Dependencies and recordings

The [Containerfile](pipeline/vision/Containerfile) and [dependency inventory](docs/text/dependencies.md) identify the runtime and optional tools. The [installer](execution_scripts/process.sh) identifies the model weights. Review the applicable terms before redistributing weights or container images.

The photographic content of the [Studio screenshot](docs/images/studio-headstand.png) is shown for documentation and excluded from the software licenses. Requests for the original recordings are reviewed individually. This policy grants no rights to personal data, third-party datasets or original recordings.

## Before an alternative distribution

1. Record the version or commit, included and excluded files, sources and rights holders.
2. Check each contribution, pending permissions and prior commitments. A public GPL contribution alone does not establish permission to offer different terms.
3. Keep the recipient, agreement, date, non-exclusive scope and evidence of authorization outside the public repository.
4. Include applicable license texts and third-party notices. Exclude unauthorized material and review the files that integrate it before distribution.

Official texts are available from [GNU](https://www.gnu.org/licenses/gpl-3.0.txt) and [Mozilla](https://www.mozilla.org/en-US/MPL/2.0/).
