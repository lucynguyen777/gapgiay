"""Download pinned third-party dependencies into a disposable local cache."""

import hashlib
import subprocess
from pathlib import Path

CACHE = Path(".cache")
VOICE = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
)
XR = (
    "https://raw.githubusercontent.com/immersive-web/webxr-input-profiles/"
    "f4992299601614adbfefd398dc8e281556bb7444/packages/assets/profiles/generic-hand/"
)
FONTS = "https://raw.githubusercontent.com/google/fonts/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/"
FILES = {
    "right.glb": (
        XR + "right.glb",
        "291790c14f7f88a7f9bd35330c47392ed8e8d395ae6728f4bb7089f1bc1f2b96",
    ),
    "voices-v1.0.bin": (
        VOICE + "voices-v1.0.bin",
        "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
    ),
    "kokoro-v1.0.int8.onnx": (
        VOICE + "kokoro-v1.0.int8.onnx",
        "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
    ),
    "Nunito.ttf": (
        FONTS + "nunito/Nunito%5Bwght%5D.ttf",
        "bb55a5ca5c2042335b3991af27c4d0705d0ef41cac6164ac737fd8f2a1e85207",
    ),
    "Fraunces.ttf": (
        FONTS + "fraunces/Fraunces%5BSOFT,WONK,opsz,wght%5D.ttf",
        "177ff6c0f14e5550a3c624247cd1189611d4eb65d000b14944c63d967958abbb",
    ),
}


def prepare():
    CACHE.mkdir(exist_ok=True)
    for name, (url, checksum) in FILES.items():
        file = CACHE / name
        if file.exists() and hashlib.sha256(file.read_bytes()).hexdigest() == checksum:
            continue
        tmp = CACHE / (name + ".part")
        subprocess.run(
            [
                "curl",
                "--proto",
                "=https",
                "-fLsS",
                "--retry",
                "3",
                "--max-time",
                "240",
                url,
                "-o",
                str(tmp),
            ],
            check=True,
        )
        if hashlib.sha256(tmp.read_bytes()).hexdigest() != checksum:
            raise ValueError(
                f"Unexpected content: {name}. Check upstream before changing hashes."
            )
        tmp.replace(file)
    subprocess.run(
        [
            "g++",
            "-O3",
            "-std=c++17",
            "-shared",
            "-fPIC",
            "src/raster.cpp",
            "-o",
            ".cache/raster.so",
        ],
        check=True,
    )


if __name__ == "__main__":
    prepare()
