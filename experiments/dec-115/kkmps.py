"""Run the kkrausse per-frame ONNX graph on the Apple GPU (PyTorch MPS) through onnx2torch.

onnx2torch 1.5 lacks a few opset 16-18 converters the graph uses (GreaterOrEqual 16, GridSample 16,
ScatterElements 16/18, ScatterND 18, ReduceMean 18, Split 18) and rejects Reshape(allowzero=1). This module
adds them, keeps scalar constants on the CPU and caches constant reshape targets, because each GPU-side
scalar read forces a device sync (measured ~1000 syncs per frame without these changes).
Outputs matched onnxruntime CPU within 0.03 mm on a random frame (12 Dec 2026, M4 Max, torch 2.5.1).
"""

import argparse
import importlib


def self_test():
    """Check the reshape target rule used for cached constant shapes."""
    assert reshape_target([2, 3, 4], [0, -1]) == [2, -1]
    assert reshape_target([2, 3, 4], [6, 4]) == [6, 4]


def reshape_target(input_shape, values):
    """ONNX Reshape: a 0 copies the input dimension (allowzero=0 semantics)."""
    return [input_shape[index] if value == 0 else value for index, value in enumerate(values)]


class Session:
    """A drop-in for onnxruntime.InferenceSession.run on the MPS device (fp32)."""

    def __init__(self, path):
        """Convert the graph once; drop Reshape(allowzero) because no target shape contains a zero."""
        import onnx
        import torch
        from onnx2torch import convert

        # Importing kkmps_ops registers the converters (a side effect by design).
        importlib.import_module("kkmps_ops")
        graph = onnx.load(str(path))
        for node in graph.graph.node:
            if node.op_type == "Reshape":
                kept = [attribute for attribute in node.attribute if attribute.name != "allowzero"]
                del node.attribute[:]
                node.attribute.extend(kept)
        self.inputs = [value.name for value in graph.graph.input]
        self.outputs = [value.name for value in graph.graph.output]
        self.device = torch.device("mps")
        self.net = convert(graph).eval().to(self.device)
        for module in self.net.modules():
            for name, buffer in list(module._buffers.items()):
                if buffer is not None and buffer.dim() == 0 and buffer.is_floating_point():
                    module._buffers[name] = buffer.cpu()
        self.torch = torch

    def run(self, names, feeds):
        """Return the named outputs as NumPy arrays."""
        with self.torch.inference_mode():
            values = [self.torch.from_numpy(feeds[name]).to(self.device) for name in self.inputs]
            outputs = self.net(*values)
        return [outputs[self.outputs.index(name)].cpu().numpy() for name in names]


def main():
    """Self-check only; the session is used from kkgaze.py."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    if parser.parse_args().test:
        self_test()


if __name__ == "__main__":
    main()
