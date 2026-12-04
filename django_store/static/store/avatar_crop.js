(() => {
  const input = document.querySelector("[data-avatar-crop-input]");
  const dialog = document.querySelector("[data-avatar-crop-dialog]");
  const avatarTrigger = document.querySelector("[data-avatar-edit-toggle]");
  const avatarMenu = document.querySelector("[data-avatar-menu]");
  const removeAvatarInput = document.querySelector('[name="remove_avatar"]');
  const actionNote = document.querySelector("[data-avatar-action-note]");
  if (!input || !dialog) return;

  const originalAccept = input.getAttribute("accept") || "";
  const fileField = input.closest("p");
  if (fileField) fileField.classList.add("avatar-file-control-hidden");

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
      avatarMenu.hidden = isEditing;
      avatarTrigger.closest(".profile-photo-editable").classList.toggle("is-menu-open", !isEditing);
    });
  }

  const closeAvatarMenu = () => {
    if (!avatarMenu || !avatarTrigger) return;
    avatarMenu.hidden = true;
    avatarTrigger.setAttribute("aria-expanded", "false");
    avatarTrigger.closest(".profile-photo-editable").classList.remove("is-menu-open");
  };

  const openFilePicker = (useCamera) => {
    if (removeAvatarInput) removeAvatarInput.value = "";
    if (useCamera) {
      input.setAttribute("accept", "image/jpeg,image/png,image/webp");
      input.setAttribute("capture", "user");
    } else {
      input.setAttribute("accept", originalAccept);
      input.removeAttribute("capture");
    }
    closeAvatarMenu();
    input.click();
  };

  if (avatarMenu) {
    avatarMenu.addEventListener("click", (event) => {
      const actionButton = event.target.closest("[data-avatar-action]");
      if (!actionButton) return;

      if (actionButton.dataset.avatarAction === "camera") {
        openFilePicker(true);
      } else if (actionButton.dataset.avatarAction === "upload") {
        openFilePicker(false);
      } else if (actionButton.dataset.avatarAction === "delete") {
        if (removeAvatarInput) removeAvatarInput.value = "true";
        input.value = "";
        if (actionNote) {
          actionNote.textContent = "Foto akan dihapus setelah Anda menekan Simpan.";
        }
        closeAvatarMenu();
      }
    });
  }

  document.addEventListener("click", (event) => {
    if (avatarMenu && !avatarMenu.contains(event.target) && !avatarTrigger.contains(event.target)) {
      closeAvatarMenu();
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeAvatarMenu();
  });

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
    input.setAttribute("accept", originalAccept);
    input.removeAttribute("capture");
    if (!file) return;
    if (removeAvatarInput) removeAvatarInput.value = "";
    if (actionNote) actionNote.textContent = "";
    if (!file.type.startsWith("image/")) return;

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
