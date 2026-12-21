// SPDX-License-Identifier: GPL-3.0-only
// Build with g++ -O3 reach.cpp -o render. Pipe stdout to FFmpeg as RGB24, 480x640, 20 fps.
#include <algorithm>
#include <cmath>
#include <cstdio>
using namespace std;
const int W = 480, H = 640;
struct P {
  double x, y, z;
  P operator+(P b) { return {x + b.x, y + b.y, z + b.z}; }
  P operator*(double k) { return {x * k, y * k, z * k}; }
};
float depth[H][W];
unsigned char rgb[H][W][3];
void oval(P p, double a, double b, int c, double t = 0) {
  double cs = cos(t), sn = sin(t), r = max(a, b) + 1;
  for (int y = max(0, int(p.y - r)); y < min(double(H), p.y + r); y++)
    for (int x = max(0, int(p.x - r)); x < min(double(W), p.x + r); x++) {
      double u = ((x - p.x) * cs + (y - p.y) * sn) / a,
             v = ((y - p.y) * cs - (x - p.x) * sn) / b;
      if (u * u + v * v > 1)
        continue;
      double w = sqrt(1 - u * u - v * v), z = p.z + w * min(a, b);
      if (z < depth[y][x])
        continue;
      depth[y][x] = z;
      double k =
          .69 + .38 * w - .17 * (u * cs - v * sn) - .24 * (v * cs + u * sn);
      for (int j = 0; j < 3; j++)
        rgb[y][x][j] = clamp(int(((c >> (16 - 8 * j)) & 255) * k), 0, 255);
    }
}
void limb(P a, P b, double r, double s, int c) {
  for (int i = 0; i <= 60; i++) {
    double f = i / 60., h = r + (s - r) * f;
    oval(a * (1 - f) + b * f, h, h, c);
  }
}
int main() {
  int skin = 0xd79872, shirt = 0x168781, pants = 0x253651, hair = 0x32232a;
  for (int n = 0; n < 60; n++) {
    double t = n * 6.283185 / 60;
    for (int y = 0; y < H; y++)
      for (int x = 0; x < W; x++) {
        depth[y][x] = -999;
        double v =
            225 - 0.04 * y - 0.00025 * (x - 240) * (x - 240) -
            (y > 535 ? 18 : 0) -
            55 * exp(-pow((x - 240) / 110., 2) - pow((y - 594) / 10., 2));
        for (int j = 0; j < 3; j++)
          rgb[y][x][j] = v + j * 6;
      }
    for (int side : {-1, 1}) {
      P hip{240. + side * 33, 322, 0}, knee{240. + side * 42, 451, 4},
          foot{240. + side * 54, 579, 0};
      limb(hip, knee, 32, 21, pants);
      limb(knee, foot, 21, 13, pants);
      oval(foot + P{side * 8., 6, 5}, 28, 12, 0x263346);
      oval(foot + P{side * 8., 13, 12}, 29, 5, 0xe6e1d6);
    }
    oval({240, 323, 1}, 65, 41, pants);
    limb({240, 151, 1}, {240, 116, 2}, 22, 17, skin);
    oval({240, 191, 0}, 78, 61, shirt);
    limb({240, 200, 0}, {240, 293, 0}, 64, 55, shirt);
    oval({240, 295, 3}, 63, 23, shirt);
    oval({240, 149, 58}, 29, 10, 0x0c5d62);
    oval({240, 145, 60}, 22, 10, skin);
    for (int s : {-1, 1}) {
      double a = s < 0 ? .85 + .45 * sin(t) : .32 + .14 * cos(t),
             b = s < 0 ? 2.36 + .65 * cos(t) : .66 + .44 * sin(t);
      P shoulder{240. + s * 66, 166, 0},
          elbow = shoulder + P{s * 83 * sin(a), 83 * cos(a), 12},
          dir{s * sin(b), cos(b), 0}, wrist = elbow + dir * 78 + P{0, 0, 16};
      limb(shoulder, elbow, 21, 15, skin);
      limb(shoulder, shoulder * .5 + elbow * .5, 27, 23, shirt);
      limb(elbow, wrist, 16, 10, skin);
      P palm = wrist + dir * 13, perp{cos(b), -s * sin(b), 0};
      oval(palm, 12, 17, skin, -s * b);
      for (int j = -2; j < 2; j++) {
        P base = palm + perp * ((j + .5) * 5) + dir * 9;
        limb(base, base + dir * (18 - abs(j + .5) * 3) + perp * (j + 0.5), 3, 2,
             skin);
      }
      limb(palm, palm + perp * (-s * 16) + dir * 10, 5, 3, skin);
      oval({240. + s * 33, 93, 15}, 7, 11, skin);
    }
    oval({240, 82, 8}, 39, 48, hair);
    oval({240, 91, 16}, 34, 43, skin);
    oval({237, 59, 46}, 36, 15, hair, -.18);
    for (int s : {-1, 1}) {
      oval({240. + s * 14, 85, 49}, 9, 2, hair, .08 * s);
      oval({240. + s * 14, 92, 49}, 7, 3, 0xffeee6);
      oval({240. + s * 14, 92, 52}, 3, 3, 0x312229);
    }
    oval({240, 100, 51}, 4, 7, 0xd18d66);
    oval({240, 114, 49}, 10, 2, 0x88473f);
    fwrite(rgb, 1, sizeof rgb, stdout);
  }
}
