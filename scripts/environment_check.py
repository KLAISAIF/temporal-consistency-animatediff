import importlib.util
import platform
import sys


MODULES = [
    ("torch", "PyTorch"),
    ("diffusers", "Hugging Face Diffusers"),
    ("transformers", "Transformers"),
    ("accelerate", "Accelerate"),
    ("imageio", "Image/video writing"),
    ("PIL", "Pillow image loading"),
    ("skimage", "SSIM metric"),
    ("lpips", "LPIPS metric"),
    ("cv2", "OpenCV video loading"),
    ("insightface", "ArcFace identity scoring"),
]


def has_module(module_name: str) -> bool:
    return importlib.util.find_spec(module_name) is not None


def main() -> int:
    print("Python:", sys.version.split()[0])
    print("Platform:", platform.platform())
    print()

    missing = []
    for module_name, label in MODULES:
        ok = has_module(module_name)
        print(f"{label:28} {'OK' if ok else 'MISSING'}")
        if not ok:
            missing.append(module_name)

    print()
    if has_module("torch"):
        import torch

        print("Torch version:", torch.__version__)
        print("CUDA available:", torch.cuda.is_available())
        if torch.cuda.is_available():
            print("GPU:", torch.cuda.get_device_name(0))
        else:
            print("GPU: not detected. Use a cloud GPU for AnimateDiff generation.")

    if missing:
        print()
        print("Install missing packages with:")
        print("pip install -r requirements.txt")
        return 1

    print()
    print("Environment check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

