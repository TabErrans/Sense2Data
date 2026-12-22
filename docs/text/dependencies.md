# Sense2Data dependencies and downloads

This Linux x86_64 CPU inventory was checked with Podman 6.2.1, Python 3.10.22 and `pip check`. The package lists describe the tested image. Transitive dependencies may change during rebuilds.

## Host requirements

- Rootless Podman, a POSIX shell and standard Linux utilities.
- For Studio server and photo packaging, use Node.js 24 on PATH. With nvm, run `nvm install && nvm use` at the repository root. Studio and CI both read `.nvmrc`. Opening a generated HTML file directly requires only a browser.
- Zenity for desktop file selection. Direct photo unlocking uses a local Node.js 24 server. Creating an archive also requires FFmpeg and Zenity.
- Firefox for automatic opening, with Google Chrome or Chromium as a fallback. Run `./execution_scripts/studio.sh --no-open` to generate the HTML only.
- Local MP4 files. The repository includes a synthetic clip. Processing downloads no datasets.

## First installation

1. Docker Hub supplies `docker.io/library/python:3.10-slim-bookworm`.
2. Debian supplies package indexes, `libgl1`, `libglib2.0-0`, `libgomp1`, `gcc`, `libc6-dev` and dependencies.
3. pip retrieves packages and build dependencies from PyPI, the [PyTorch CPU index](https://download.pytorch.org/whl/cpu) and [OpenMMLab wheels](https://download.openmmlab.com/mmcv/dist/cpu/torch2.1.0/index.html). See the [Containerfile](../../pipeline/vision/Containerfile).
4. [The installer](../../execution_scripts/process.sh) downloads missing weights into separate volumes.

| Model | Used for | Approximate size | Volume |
|---|---|---:|---|
| [RTMPose-X WholeBody](https://download.openmmlab.com/mmpose/v1/projects/rtmposev1/rtmpose-x_simcc-coco-wholebody_pt-body7_270e-384x288-401dfc90_20230629.pth) | Pose estimation | 227.2 MB | `s2d-x-test` |
| [Faster R-CNN MobileNet V3 Large 320 FPN](https://download.pytorch.org/models/fasterrcnn_mobilenet_v3_large_320_fpn-907ea3f9.pth) | Person detection | 77.8 MB | `s2d-detector` |

The installed image occupies about 2.46 GB excluding weights. Network transfer size varies. PNG storage depends on frame dimensions and count.

## Reuse

`./execution_scripts/process.sh --install` prepares both models. Subsequent runs reuse cached layers and weights. Rebuilding without a cache or losing a volume may require internet access. Inference and Studio generation run offline. Regenerate the viewer when the database changes.

Batch inference uses PyTorch. MMDeploy, MMDeploy Runtime, ONNX and ONNX Runtime support export tests. The production tracker uses NumPy and an in-tree Hungarian solver. Only the continuity experiment uses SciPy for assignment.

## Python · 71 installed distributions

```text
addict==2.4.0
aenum==3.1.18
av==16.0.1
certifi==2026.11.20
charset-normalizer==3.5.3
chumpy==0.70
coloredlogs==15.0.1
contourpy==1.3.2
cycler==0.12.1
Cython==3.3.2
dill==0.4.1
duckdb==1.4.4
filelock==4.1.0
flatbuffers==26.12.11
fonttools==4.65.0
fsspec==2026.9.0
grpcio==1.86.1
humanfriendly==10.1
idna==3.22
Jinja2==3.1.6
json_tricks==3.20.0
kiwisolver==1.5.1
markdown-it-py==4.4.0
MarkupSafe==3.0.4
matplotlib==3.10.9
mdurl==0.1.2
mmcv==2.1.0
mmdeploy==1.3.1
mmdeploy-runtime==1.3.1
mmdet==3.3.0
mmengine==0.10.7
mmpose==1.3.2
mpmath==1.3.0
multiprocess==0.70.19
munkres==3.0.0
networkx==3.4.2
numpy==1.26.4
onnx==1.16.2
onnxruntime==1.18.1
opencv-python==4.10.0.84
packaging==26.3
pillow==12.3.0
pip==24.3.1
platformdirs==4.12.4
prettytable==3.18.0
protobuf==3.20.2
pycocotools==2.0.11
Pygments==2.21.0
pyparsing==3.3.4
python-dateutil==3.0.0
PyYAML==6.0.5
requests==2.34.2
rich==15.0.0
scipy==1.15.3
setuptools==75.8.0
shapely==2.1.2
six==1.17.0
sympy==1.14.0
termcolor==3.3.0
terminaltables==3.1.10
tomli==2.5.0
torch==2.1.0+cpu
torchvision==0.16.0+cpu
tqdm==4.70.2
typing_extensions==4.16.0
tzdata==2026.6
urllib3==2.8.1
wcwidth==0.9.6
wheel==0.46.3
xtcocotools==1.14.3
yapf==0.43.0
```

## Debian · packages in the final image

This includes packages inherited from the base image. Temporary build packages and extra download sizes are outside the scope of this list.

```text
adduser	3.134
apt	2.6.1
base-files	12.4+deb12u15
base-passwd	3.6.1
bash	5.2.15-2+b13
binutils	2.40-2
binutils-common:amd64	2.40-2
binutils-x86-64-linux-gnu	2.40-2
bsdutils	1:2.38.1-5+deb12u3
ca-certificates	20250419~deb12u1
coreutils	9.1-1
cpp	4:12.2.0-3
cpp-12	12.2.0-14+deb12u1
dash	0.5.12-2
debconf	1.5.82
debian-archive-keyring	2023.3+deb12u2
debianutils	5.7-0.5~deb12u1
diffutils	1:3.8-4
dpkg	1.21.23
e2fsprogs	1.47.0-2+b2
findutils	4.9.0-4
gcc	4:12.2.0-3
gcc-12	12.2.0-14+deb12u1
gcc-12-base:amd64	12.2.0-14+deb12u1
gpgv	2.2.40-1.1+deb12u2
grep	3.8-5
gzip	1.12-1
hostname	3.23+nmu1
init-system-helpers	1.65.2+deb12u1
libacl1:amd64	2.3.1-3
libapt-pkg6.0:amd64	2.6.1
libasan8:amd64	12.2.0-14+deb12u1
libatomic1:amd64	12.2.0-14+deb12u1
libattr1:amd64	1:2.5.1-4
libaudit-common	1:3.0.9-1
libaudit1:amd64	1:3.0.9-1
libbinutils:amd64	2.40-2
libblkid1:amd64	2.38.1-5+deb12u3
libbsd0:amd64	0.11.7-2
libbz2-1.0:amd64	1.0.8-5+b1
libc-bin	2.36-9+deb12u15
libc-dev-bin	2.36-9+deb12u15
libc6:amd64	2.36-9+deb12u15
libc6-dev:amd64	2.36-9+deb12u15
libcap-ng0:amd64	0.8.3-1+b3
libcap2:amd64	1:2.66-4+deb12u3+b1
libcc1-0:amd64	12.2.0-14+deb12u1
libcom-err2:amd64	1.47.0-2+b2
libcrypt-dev:amd64	1:4.4.33-2
libcrypt1:amd64	1:4.4.33-2
libctf-nobfd0:amd64	2.40-2
libctf0:amd64	2.40-2
libdb5.3:amd64	5.3.28+dfsg2-1
libdebconfclient0:amd64	0.270
libdrm-amdgpu1:amd64	2.4.114-1+b1
libdrm-common	2.4.114-1
libdrm-intel1:amd64	2.4.114-1+b1
libdrm-nouveau2:amd64	2.4.114-1+b1
libdrm-radeon1:amd64	2.4.114-1+b1
libdrm2:amd64	2.4.114-1+b1
libedit2:amd64	3.1-20221030-2
libelf1:amd64	0.188-2.1
libexpat1:amd64	2.5.0-1+deb12u6
libext2fs2:amd64	1.47.0-2+b2
libffi8:amd64	3.4.4-1
libgcc-12-dev:amd64	12.2.0-14+deb12u1
libgcc-s1:amd64	12.2.0-14+deb12u1
libgcrypt20:amd64	1.10.1-3+deb12u1
libgdbm6:amd64	1.23-3
libgl1:amd64	1.6.0-1
libgl1-mesa-dri:amd64	22.3.6-1+deb12u2
libglapi-mesa:amd64	22.3.6-1+deb12u2
libglib2.0-0:amd64	2.74.6-2+deb12u9
libglvnd0:amd64	1.6.0-1
libglx-mesa0:amd64	22.3.6-1+deb12u2
libglx0:amd64	1.6.0-1
libgmp10:amd64	2:6.2.1+dfsg1-1.1
libgnutls30:amd64	3.7.9-2+deb12u7
libgomp1:amd64	12.2.0-14+deb12u1
libgpg-error0:amd64	1.46-1
libgprofng0:amd64	2.40-2
libgssapi-krb5-2:amd64	1.20.1-2+deb12u5
libhogweed6:amd64	3.8.1-2
libicu72:amd64	72.1-3+deb12u1
libidn2-0:amd64	2.3.3-1+b1
libisl23:amd64	0.25-1.1
libitm1:amd64	12.2.0-14+deb12u1
libjansson4:amd64	2.14-2
libk5crypto3:amd64	1.20.1-2+deb12u5
libkeyutils1:amd64	1.6.3-2
libkrb5-3:amd64	1.20.1-2+deb12u5
libkrb5support0:amd64	1.20.1-2+deb12u5
libllvm15:amd64	1:15.0.6-4+b1
liblsan0:amd64	12.2.0-14+deb12u1
liblz4-1:amd64	1.9.4-1
liblzma5:amd64	5.4.1-1+deb12u2
libmd0:amd64	1.0.4-2
libmount1:amd64	2.38.1-5+deb12u3
libmpc3:amd64	1.3.1-1
libmpfr6:amd64	4.2.0-1
libncursesw6:amd64	6.4-4
libnettle8:amd64	3.8.1-2
libnsl-dev:amd64	1.3.0-2
libnsl2:amd64	1.3.0-2
libp11-kit0:amd64	0.24.1-2
libpam-modules:amd64	1.5.2-6+deb12u2
libpam-modules-bin	1.5.2-6+deb12u2
libpam-runtime	1.5.2-6+deb12u2
libpam0g:amd64	1.5.2-6+deb12u2
libpciaccess0:amd64	0.17-2
libpcre2-8-0:amd64	10.42-1+deb12u2
libquadmath0:amd64	12.2.0-14+deb12u1
libreadline8:amd64	8.2-1.3
libseccomp2:amd64	2.5.4-1+deb12u1
libselinux1:amd64	3.4-1+b6
libsemanage-common	3.4-1
libsemanage2:amd64	3.4-1+b5
libsensors-config	1:3.6.0-7.1
libsensors5:amd64	1:3.6.0-7.1
libsepol2:amd64	3.4-2.1
libsmartcols1:amd64	2.38.1-5+deb12u3
libsqlite3-0:amd64	3.40.1-2+deb12u2
libss2:amd64	1.47.0-2+b2
libssl3:amd64	3.0.22-1~deb12u1
libstdc++6:amd64	12.2.0-14+deb12u1
libsystemd0:amd64	252.39-1~deb12u2
libtasn1-6:amd64	4.19.0-2+deb12u1
libtinfo6:amd64	6.4-4
libtirpc-common	1.3.3+ds-1
libtirpc-dev:amd64	1.3.3+ds-1
libtirpc3:amd64	1.3.3+ds-1
libtsan2:amd64	12.2.0-14+deb12u1
libubsan1:amd64	12.2.0-14+deb12u1
libudev1:amd64	252.39-1~deb12u2
libunistring2:amd64	1.0-2
libuuid1:amd64	2.38.1-5+deb12u3
libx11-6:amd64	2:1.8.4-2+deb12u2
libx11-data	2:1.8.4-2+deb12u2
libx11-xcb1:amd64	2:1.8.4-2+deb12u2
libxau6:amd64	1:1.0.9-1
libxcb-dri2-0:amd64	1.15-1
libxcb-dri3-0:amd64	1.15-1
libxcb-glx0:amd64	1.15-1
libxcb-present0:amd64	1.15-1
libxcb-randr0:amd64	1.15-1
libxcb-shm0:amd64	1.15-1
libxcb-sync1:amd64	1.15-1
libxcb-xfixes0:amd64	1.15-1
libxcb1:amd64	1.15-1
libxdmcp6:amd64	1:1.1.2-3
libxext6:amd64	2:1.3.4-1+b1
libxfixes3:amd64	1:6.0.0-2
libxml2:amd64	2.9.14+dfsg-1.3~deb12u6
libxshmfence1:amd64	1.3-1
libxxf86vm1:amd64	1:1.1.4-1+b2
libxxhash0:amd64	0.8.1-1
libz3-4:amd64	4.8.12-3.1
libzstd1:amd64	1.5.4+dfsg2-5
linux-libc-dev:amd64	6.1.195-1
login	1:4.13+dfsg1-1+deb12u2
logsave	1.47.0-2+b2
mawk	1.3.4.20200120-3.1
mount	2.38.1-5+deb12u3
ncurses-base	6.4-4
ncurses-bin	6.4-4
netbase	6.4
openssl	3.0.22-1~deb12u1
passwd	1:4.13+dfsg1-1+deb12u2
perl-base	5.36.0-7+deb12u4
readline-common	8.2-1.3
rpcsvc-proto	1.4.3-1
sed	4.9-1+deb12u1
sysvinit-utils	3.06-4
tar	1.34+dfsg-1.2+deb12u1
tzdata	2026c-0+deb12u1
usr-is-merged	37~deb12u1
util-linux	2.38.1-5+deb12u3
util-linux-extra	2.38.1-5+deb12u3
zlib1g:amd64	1:1.2.13.dfsg-1
```
