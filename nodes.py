import hashlib
import os
import re
from collections import Counter

import numpy as np
import torch
from PIL import Image, ImageOps
from aiohttp import web

import folder_paths
from server import PromptServer
from comfy.utils import common_upscale

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif"}


def _natural_key(value):
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", value)]


def _input_folders():
    root = os.path.abspath(folder_paths.get_input_directory())
    if not os.path.isdir(root):
        return []
    folders = [name for name in os.listdir(root)
               if os.path.isdir(os.path.join(root, name)) and not name.startswith(".")]
    return sorted(folders, key=_natural_key)


@PromptServer.instance.routes.get("/load_images_upload/folders")
async def load_images_upload_list_folders(request):
    return web.json_response({"folders": _input_folders()})


def _resolve_input_folder(directory):
    root = os.path.abspath(folder_paths.get_input_directory())
    if not directory:
        raise FileNotFoundError("No input folder selected. Upload or create a folder inside ComfyUI/input.")
    target = os.path.abspath(os.path.join(root, directory))
    if os.path.commonpath([root, target]) != root:
        raise ValueError("Selected folder must be inside ComfyUI/input.")
    if not os.path.isdir(target):
        raise FileNotFoundError(f"Input folder does not exist: {directory}")
    return target


def _list_images(directory):
    files = [os.path.join(directory, name) for name in os.listdir(directory)
             if os.path.isfile(os.path.join(directory, name))
             and os.path.splitext(name)[1].lower() in IMAGE_EXTENSIONS]
    return sorted(files, key=lambda path: _natural_key(os.path.basename(path)))


def _read_image(path):
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
        return np.asarray(image, dtype=np.float32) / 255.0


class LoadImagesUpload:
    @classmethod
    def INPUT_TYPES(cls):
        folders = _input_folders() or [""]
        return {"required": {"directory": (folders,)}}

    RETURN_TYPES = ("IMAGE", "INT")
    RETURN_NAMES = ("images", "image_count")
    FUNCTION = "load_images"
    CATEGORY = "image"

    @classmethod
    def IS_CHANGED(cls, directory):
        try:
            files = _list_images(_resolve_input_folder(directory))
            digest = hashlib.sha256()
            for filename in files:
                stat = os.stat(filename)
                digest.update(os.path.basename(filename).encode("utf-8", errors="replace"))
                digest.update(str(stat.st_size).encode())
                digest.update(str(stat.st_mtime_ns).encode())
            return digest.hexdigest()
        except Exception:
            return float("nan")

    @classmethod
    def VALIDATE_INPUTS(cls, directory):
        try:
            if not _list_images(_resolve_input_folder(directory)):
                return f"No supported images found in input/{directory}."
            return True
        except Exception as exc:
            return str(exc)

    def load_images(self, directory):
        files = _list_images(_resolve_input_folder(directory))
        if not files:
            raise FileNotFoundError(f"No supported images found in input/{directory}.")
        arrays = [_read_image(filename) for filename in files]
        dimensions = Counter((arr.shape[1], arr.shape[0]) for arr in arrays)
        target_width, target_height = dimensions.most_common(1)[0][0]
        batch = []
        for array in arrays:
            if array.shape[1] != target_width or array.shape[0] != target_height:
                tensor = torch.from_numpy(array).permute(2, 0, 1).unsqueeze(0)
                tensor = common_upscale(tensor, target_width, target_height, "lanczos", "center")
                array = tensor.squeeze(0).permute(1, 2, 0).cpu().numpy()
            batch.append(torch.from_numpy(np.ascontiguousarray(array, dtype=np.float32)))
        return (torch.stack(batch, dim=0), len(files))


NODE_CLASS_MAPPINGS = {"LoadImagesUpload": LoadImagesUpload}
NODE_DISPLAY_NAME_MAPPINGS = {"LoadImagesUpload": "Load Images (Upload)"}
