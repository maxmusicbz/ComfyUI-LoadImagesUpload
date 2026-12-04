# ComfyUI-LoadImagesUpload

Standalone ComfyUI custom node for selecting a local image folder, uploading its images directly into `ComfyUI/input/<folder_name>/`, and loading them as one IMAGE batch.

## Install
1. Extract this folder into `ComfyUI/custom_nodes/`.
2. Restart ComfyUI and refresh the browser.
3. Add **Load Images (Upload)** from the `image` category.
4. Click **Choose folder to upload** and select a folder on your computer.
5. The node uploads supported images, refreshes the directory dropdown, and selects the uploaded folder automatically.
6. Queue the workflow.

## Inputs
- `directory`: Dropdown populated with direct subfolders of `ComfyUI/input`.
- `Choose folder to upload`: Selects a local folder and uploads its image files.

## Outputs
- `images` (`IMAGE`): All images loaded as one batch.
- `image_count` (`INT`): Number of loaded images.

## Upload behavior
- Destination: `ComfyUI/input/<selected-folder-name>/`
- Supported: PNG, JPG, JPEG, WEBP, BMP, TIF, TIFF, GIF.
- Non-image files are ignored.
- Existing files with matching names are overwritten.
- Natural filename order is used (`frame2.png` before `frame10.png`).
- If image dimensions differ, the most common dimensions are used and other images are resized to match for batching.

## license
The upstream project is GPL-3.0; this package is distributed under GPL-3.0-only. License text: https://www.gnu.org/licenses/gpl-3.0.txt
