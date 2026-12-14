"""Subprocess entry point. It reads only the local model and a 320 px input."""
import os
from pathlib import Path
import sys


def main():
    component, source, target = map(Path, sys.argv[1:])
    os.environ["ORT_DISABLE_TELEMETRY"] = "1"
    sys.path.insert(0, str(component / "site"))
    import numpy as np
    import onnxruntime as ort
    from PIL import Image

    ort.disable_telemetry_events()
    with Image.open(source) as image:
        rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    rgb /= max(1, float(rgb.max()))
    mean = np.array((.485, .456, .406), dtype=np.float32)
    std = np.array((.229, .224, .225), dtype=np.float32)
    data = np.ascontiguousarray(((rgb - mean) / std).transpose(2, 0, 1)[None])
    model = str(component / "u2netp.onnx")
    provider = "CPUExecutionProvider"
    if "DmlExecutionProvider" in ort.get_available_providers():
        try:
            mask = predict(ort, model, data, "DmlExecutionProvider")
            provider = "DmlExecutionProvider"
        except Exception as error:
            print(f"DirectML indisponível, usando CPU: {error}", file=sys.stderr)
            mask = predict(ort, model, data, provider)
    else:
        mask = predict(ort, model, data, provider)
    print(f"U²-NetP · {provider}", file=sys.stderr)
    low, high = float(mask.min()), float(mask.max())
    if not np.isfinite(mask).all() or high <= low:
        raise RuntimeError("O modelo não conseguiu identificar um objeto principal.")
    soft_alpha = np.clip(((mask - low) / (high - low) - .03) / .94, 0, 1)
    Image.fromarray(np.rint(soft_alpha * 255).astype(np.uint8)).save(target)


def predict(ort, model, data, provider):
    options = ort.SessionOptions()
    options.intra_op_num_threads = min(4, os.cpu_count() or 1)
    options.inter_op_num_threads = 1
    if provider == "DmlExecutionProvider":
        options.enable_mem_pattern = False
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    session = ort.InferenceSession(model, options, providers=[provider])
    if session.get_providers()[0] != provider:
        raise RuntimeError(f"O ONNX Runtime não ativou {provider}.")
    session.disable_fallback()
    return session.run([session.get_outputs()[0].name], {session.get_inputs()[0].name: data})[0][0, 0]


if __name__ == "__main__":
    main()
