import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";

const IMAGE_EXTENSIONS = new Set([".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif"]);

function extensionOf(name) {
    const index = name.lastIndexOf(".");
    return index >= 0 ? name.slice(index).toLowerCase() : "";
}

function safeFolderName(name) {
    return (name || "image_sequence")
        .replace(/[<>:"/\\|?*\x00-\x1f]/g, "_")
        .replace(/\s+/g, "_")
        .replace(/^\.+$/, "image_sequence")
        .slice(0, 80);
}

async function refreshFolders(node, widget, select = null) {
    const response = await api.fetchApi("/load_images_upload/folders");
    if (!response.ok) throw new Error(`Folder refresh failed (${response.status})`);
    const data = await response.json();
    const folders = Array.isArray(data.folders) ? data.folders : [];
    const values = folders.length ? folders : [""];
    widget.options = widget.options || {};
    widget.options.values = values;
    widget.value = select && folders.includes(select) ? select :
        (folders.includes(widget.value) ? widget.value : values[0]);
    widget.callback?.(widget.value);
    node.setDirtyCanvas(true, true);
}

app.registerExtension({
    name: "Comfy.LoadImagesUpload.FolderPicker",
    async nodeCreated(node) {
        if (node.comfyClass !== "LoadImagesUpload") return;
        const directoryWidget = node.widgets?.find((widget) => widget.name === "directory");
        if (!directoryWidget) return;

        try { await refreshFolders(node, directoryWidget); }
        catch (error) { console.warn("[Load Images (Upload)]", error); }

        const button = node.addWidget("button", "Choose folder to upload", null, () => {
            const picker = document.createElement("input");
            picker.type = "file";
            picker.multiple = true;
            picker.webkitdirectory = true;
            picker.directory = true;
            picker.accept = "image/*";
            picker.style.display = "none";

            picker.addEventListener("change", async () => {
                const selected = Array.from(picker.files || []);
                picker.remove();
                const images = selected.filter(file => IMAGE_EXTENSIONS.has(extensionOf(file.name)));
                if (!images.length) {
                    alert("The selected folder contains no supported images.");
                    return;
                }
                const relativePath = images[0].webkitRelativePath || images[0].name;
                const folderName = safeFolderName(relativePath.split("/")[0]);
                button.name = `Uploading 0/${images.length}...`;
                button.disabled = true;
                node.setDirtyCanvas(true, true);
                try {
                    for (let i = 0; i < images.length; i++) {
                        const form = new FormData();
                        form.append("image", images[i], images[i].name);
                        form.append("type", "input");
                        form.append("subfolder", folderName);
                        form.append("overwrite", "true");
                        const response = await api.fetchApi("/upload/image", { method: "POST", body: form });
                        if (!response.ok) {
                            throw new Error(`Upload failed for ${images[i].name}: ${await response.text()}`);
                        }
                        button.name = `Uploading ${i + 1}/${images.length}...`;
                    }
                    await refreshFolders(node, directoryWidget, folderName);
                    button.name = `Uploaded ${images.length} images`;
                } catch (error) {
                    console.error("[Load Images (Upload)]", error);
                    alert(`Image upload failed:\n${error.message}`);
                    button.name = "Choose folder to upload";
                } finally {
                    button.disabled = false;
                    node.setDirtyCanvas(true, true);
                }
            }, { once: true });
            document.body.appendChild(picker);
            picker.click();
        });
        button.serialize = false;
    },
});
