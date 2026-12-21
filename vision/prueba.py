"""Prueba de integración sin descargas ni datos de usuario."""
from pathlib import Path
from tempfile import TemporaryDirectory

import mmdeploy
import mmdeploy_runtime
import mmpose
import torch
from mmdeploy.backend.onnxruntime import ORTWrapper
from mmpose.apis import init_model

config = (Path(mmpose.__file__).parent / ".mim/configs/body_2d_keypoint/rtmpose"
          / "coco/rtmpose-t_8xb256-420e_coco-256x192.py")
torch.manual_seed(42)
model = init_model(str(config), checkpoint=None, device="cpu").eval()
class Pose(torch.nn.Module):
    def __init__(self, estimator):
        super().__init__()
        self.estimator = estimator

    def forward(self, image):
        return self.estimator(image, data_samples=None, mode="tensor")


model = Pose(model).eval()
sample = torch.randn(1, 3, 256, 192)
names = ["simcc_x", "simcc_y"]
with TemporaryDirectory() as directory, torch.no_grad():
    path = str(Path(directory) / "pose.onnx")
    expected = model(sample)
    torch.onnx.export(model, sample, path, input_names=["input"],
                      output_names=names, opset_version=17)
    outputs = ORTWrapper(path, device="cpu")({"input": sample})
    for name, reference, width in zip(names, expected, (384, 512), strict=True):
        assert reference.shape == (1, 17, width)
        torch.testing.assert_close(outputs[name], reference, atol=1e-4, rtol=1e-4)
        print(name, tuple(reference.shape), "error máximo", (outputs[name] - reference).abs().max().item())
print(f"OK | MMPose {mmpose.__version__} | MMDeploy {mmdeploy.__version__} | CPU")
