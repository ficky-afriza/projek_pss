(() => {
  const input = document.querySelector("[data-avatar-crop-input]");
  const dialog = document.querySelector("[data-avatar-crop-dialog]");
  const avatarTrigger = document.querySelector("[data-avatar-edit-toggle]");
  const selectButton = document.querySelector("[data-avatar-select]");
  if (!input || !dialog) return;

  const preview = dialog.querySelector("[data-avatar-crop-canvas]");
  const zoomControl = dialog.querySelector("[data-avatar-crop-zoom]");
  const note = dialog.querySelector("[data-avatar-crop-note]");
  const cancelButton = dialog.querySelector("[data-avatar-crop-cancel]");
  const applyButton = dialog.querySelector("[data-avatar-crop-apply]");
  const previewSize = 320;
  const outputSize = 512;
  const image = new Image();
  let objectUrl = "";
  let imageWidth = 0;
  let imageHeight = 0;
  let offsetX = 0;
  let offsetY = 0;
  let zoom = 1;
  let dragStart = null;

  const dimensions = () => {
    const scale = Math.max(previewSize / imageWidth, previewSize / imageHeight) * zoom;
    return { width: imageWidth * scale, height: imageHeight * scale };
  };

  if (avatarTrigger) {
    avatarTrigger.addEventListener("click", () => {
      const isEditing = avatarTrigger.getAttribute("aria-expanded") === "true";
      avatarTrigger.setAttribute("aria-expanded", String(!isEditing));
      avatarTrigger.closest(".profile-photo-editable").classList.toggle("is-editing", !isEditing);
    });
  }

  if (selectButton) {
    selectButton.addEventListener("click", () => input.click());
  }

  const clampOffset = () => {
    const size = dimensions();
    offsetX = Math.min(0, Math.max(previewSize - size.width, offsetX));
    offsetY = Math.min(0, Math.max(previewSize - size.height, offsetY));
  };

  const draw = (canvas) => {
    const context = canvas.getContext("2d");
    const size = dimensions();
    const scale = canvas.width / previewSize;
    context.fillStyle = "#fff";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(
      image,
      offsetX * scale,
      offsetY * scale,
      size.width * scale,
      size.height * scale,
    );
  };

  const releaseImage = () => {
    image.onload = null;
    image.onerror = null;
    image.src = "";
    if (objectUrl) URL.revokeObjectURL(objectUrl);
    objectUrl = "";
    dragStart = null;
  };

  input.addEventListener("change", () => {
    const file = input.files && input.files[0];
    if (!file || !file.type.startsWith("image/")) return;

    releaseImage();
    objectUrl = URL.createObjectURL(file);
    image.onload = () => {
      imageWidth = image.naturalWidth;
      imageHeight = image.naturalHeight;
      zoom = 1;
      offsetX = (previewSize - dimensions().width) / 2;
      offsetY = (previewSize - dimensions().height) / 2;
      zoomControl.value = "1";
      applyButton.disabled = false;
      note.textContent = file.type === "image/gif"
        ? "GIF akan menjadi foto diam setelah dipotong."
        : "";
      draw(preview);
      dialog.showModal();
    };
    image.onerror = () => {
      note.textContent = "Foto tidak dapat dibuka. Coba pilih file gambar lain.";
      input.value = "";
      applyButton.disabled = true;
      dialog.showModal();
    };
    image.src = objectUrl;
  });

  zoomControl.addEventListener("input", () => {
    const oldSize = dimensions();
    const centerX = (previewSize / 2 - offsetX) / oldSize.width;
    const centerY = (previewSize / 2 - offsetY) / oldSize.height;
    zoom = Number(zoomControl.value);
    const newSize = dimensions();
    offsetX = previewSize / 2 - centerX * newSize.width;
    offsetY = previewSize / 2 - centerY * newSize.height;
    clampOffset();
    draw(preview);
  });

  preview.addEventListener("pointerdown", (event) => {
    dragStart = { x: event.clientX, y: event.clientY, offsetX, offsetY };
    preview.setPointerCapture(event.pointerId);
  });

  preview.addEventListener("pointermove", (event) => {
    if (!dragStart) return;
    const rect = preview.getBoundingClientRect();
    const scale = previewSize / rect.width;
    offsetX = dragStart.offsetX + (event.clientX - dragStart.x) * scale;
    offsetY = dragStart.offsetY + (event.clientY - dragStart.y) * scale;
    clampOffset();
    draw(preview);
  });

  preview.addEventListener("pointerup", () => {
    dragStart = null;
  });
  preview.addEventListener("pointercancel", () => {
    dragStart = null;
  });

  cancelButton.addEventListener("click", () => dialog.close("cancel"));
  dialog.addEventListener("close", () => {
    if (dialog.returnValue !== "apply") input.value = "";
    releaseImage();
  });

  applyButton.addEventListener("click", () => {
    applyButton.disabled = true;
    const output = document.createElement("canvas");
    output.width = outputSize;
    output.height = outputSize;
    draw(output);
    output.toBlob((blob) => {
      applyButton.disabled = false;
      if (!blob) {
        note.textContent = "Foto gagal diproses. Silakan coba lagi.";
        return;
      }

      const originalName = input.files[0].name.replace(/\.[^.]+$/, "");
      const croppedFile = new File([blob], `${originalName}-cropped.jpg`, {
        type: "image/jpeg",
      });
      const transfer = new DataTransfer();
      transfer.items.add(croppedFile);
      input.files = transfer.files;
      dialog.close("apply");
    }, "image/jpeg", 0.92);
  });
})();
