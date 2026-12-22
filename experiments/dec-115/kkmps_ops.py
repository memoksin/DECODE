"""onnx2torch converters for the opset 16-18 operators of the kkrausse graph, used by kkmps.py.

Importing this module registers the converters and patches Reshape to cache constant targets.
"""

import torch
from kkmps import reshape_target
from onnx2torch.node_converters import reshape
from onnx2torch.node_converters.registry import _CONVERTER_REGISTRY, OperationDescription, add_converter
from onnx2torch.utils.common import OnnxMapping, OperationConverterResult, onnx_mapping_from_node
from torch.nn import functional


class GreaterEqual(torch.nn.Module):
    """Elementwise a >= b."""

    def forward(self, first, second):
        """Compare two tensors."""
        return torch.ge(first, second)


class GridSample(torch.nn.Module):
    """ONNX GridSample on 4-D inputs."""

    def __init__(self, mode, padding, align):
        """Store the sampling options."""
        super().__init__()
        self.mode, self.padding, self.align = mode, padding, align

    def forward(self, image, grid):
        """Sample image at grid positions."""
        return functional.grid_sample(image, grid, mode=self.mode, padding_mode=self.padding, align_corners=self.align)


class ScatterElements(torch.nn.Module):
    """ONNX ScatterElements without reduction."""

    def __init__(self, axis):
        """Store the scatter axis."""
        super().__init__()
        self.axis = axis

    def forward(self, data, indices, updates):
        """Write updates at indices along the axis; negative indices count from the end."""
        indices = torch.where(indices < 0, indices + data.shape[self.axis], indices)
        return data.scatter(self.axis, indices.long(), updates)


class MeanOver(torch.nn.Module):
    """ONNX ReduceMean 18, where axes moved from an attribute to an input."""

    def __init__(self, axes, keepdims):
        """Store constant axes (None: read the input) and keepdims."""
        super().__init__()
        self.axes, self.keepdims = axes, keepdims

    def forward(self, values, axes=None):
        """Mean over the axes."""
        dims = self.axes if self.axes is not None else tuple(axes.tolist())
        return values.mean(dim=dims, keepdim=self.keepdims)


class Chunk(torch.nn.Module):
    """ONNX Split 18 with num_outputs: equal parts, the last may be smaller (as torch.chunk)."""

    def __init__(self, parts, axis):
        """Store the part count and axis."""
        super().__init__()
        self.parts, self.axis = parts, axis

    def forward(self, values):
        """Split into parts."""
        return torch.chunk(values, self.parts, dim=self.axis)


def result(module, node, mapping=None):
    """Wrap a module with the node's default input and output mapping."""
    return OperationConverterResult(torch_module=module, onnx_mapping=mapping or onnx_mapping_from_node(node))


@add_converter(operation_type="GreaterOrEqual", version=16)
def greater_equal(node, graph):
    """GreaterOrEqual 16."""
    return result(GreaterEqual(), node)


@add_converter(operation_type="GridSample", version=16)
def grid_sample(node, graph):
    """GridSample 16; opset 20 renamed the modes."""
    attributes = node.attributes
    mode = attributes.get("mode", "bilinear")
    mode = {"linear": "bilinear", "cubic": "bicubic"}.get(mode, mode)
    padding = attributes.get("padding_mode", "zeros")
    return result(GridSample(mode, padding, bool(attributes.get("align_corners", 0))), node)


def scatter_elements(node, graph):
    """ScatterElements 16 and 18 without reduction."""
    if node.attributes.get("reduction", "none") != "none":
        raise NotImplementedError("ScatterElements with reduction")
    return result(ScatterElements(node.attributes.get("axis", 0)), node)


def reduce_mean(node, graph):
    """ReduceMean 18 with axes from an initializer when possible."""
    name = node.input_values[1]
    keepdims = bool(node.attributes.get("keepdims", 1))
    if name in graph.initializers:
        axes = tuple(graph.initializers[name].to_torch().tolist())
        mapping = OnnxMapping(inputs=(node.input_values[0],), outputs=node.output_values)
        return result(MeanOver(axes, keepdims), node, mapping)
    return result(MeanOver(None, keepdims), node)


def split(node, graph):
    """Split 18 with num_outputs."""
    if len(node.input_values) > 1 or "num_outputs" not in node.attributes:
        raise NotImplementedError("Split with explicit sizes")
    return result(Chunk(node.attributes["num_outputs"], node.attributes.get("axis", 0)), node)


add_converter(operation_type="ScatterElements", version=16)(scatter_elements)
add_converter(operation_type="ScatterElements", version=18)(scatter_elements)
add_converter(operation_type="ReduceMean", version=18)(reduce_mean)
add_converter(operation_type="Split", version=18)(split)
# ScatterND 18 only adds max/min reductions; the graph uses none.
older = OperationDescription(domain="", operation_type="ScatterND", version=16)
newer = OperationDescription(domain="", operation_type="ScatterND", version=18)
_CONVERTER_REGISTRY[newer] = _CONVERTER_REGISTRY[older]


def cached_forward(self, input_tensor, shape):
    """Reshape targets in this graph are constants: read them once, not on every frame."""
    target = getattr(self, "cached_target", None)
    if target is None:
        values = shape.tolist()
        target = reshape_target(list(input_tensor.shape), values)
        if 0 not in values:
            self.cached_target = target
    return input_tensor.reshape(target)


reshape.OnnxReshape.forward = cached_forward
