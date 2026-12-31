"""
Create ml/model/panel_outline.onnx, which the app needs (234 MB, not in git).

Run in a separate environment, because the app itself does not need PyTorch:
    pip install torch torchvision onnx requests
    python ml/export_outline_model.py
"""
import tempfile
from pathlib import Path

import requests
import torch
from torchvision.models.segmentation import deeplabv3_resnet101

URL = "https://huggingface.co/gabrielkasmi/bdappv-models/resolve/main/deeplab_google_best.pth"
OUT = Path(__file__).resolve().parent / "model" / "panel_outline.onnx"


class WithProbability(torch.nn.Module):
    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, x):
        return torch.sigmoid(self.net(x)["out"])


def main():
    with tempfile.TemporaryDirectory() as tmp:
        weights = Path(tmp) / "weights.pth"
        with requests.get(URL, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(weights, "wb") as f:
                for part in r.iter_content(1 << 20):
                    f.write(part)
        state = torch.load(weights, map_location="cpu", weights_only=True)

    net = deeplabv3_resnet101(weights=None, weights_backbone=None, aux_loss=False)
    net.classifier[-1] = torch.nn.Conv2d(256, 1, kernel_size=1)
    # The file also holds a training-only branch, which is not needed here.
    missing = net.load_state_dict(state, strict=False).missing_keys
    if missing:
        raise RuntimeError(f"Weights do not fit the model: {missing[:3]}")

    torch.onnx.export(WithProbability(net).eval(), (torch.randn(1, 3, 320, 320),), str(OUT),
                      input_names=["image"], output_names=["prob"],
                      dynamic_axes={"image": {2: "h", 3: "w"}, "prob": {2: "h", 3: "w"}},
                      opset_version=17, dynamo=False)
    print("Saved", OUT)


if __name__ == "__main__":
    main()
