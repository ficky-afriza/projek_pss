(() => {
  const input = document.querySelector("[data-avatar-crop-input]");
  const dialog = document.querySelector("[data-avatar-crop-dialog]");
  const avatarTrigger = document.querySelector("[data-avatar-edit-toggle]");
  const avatarMenu = document.querySelector("[data-avatar-menu]");
  const actionNote = document.querySelector("[data-avatar-action-note]");
  const cameraDialog = document.querySelector("[data-avatar-camera-dialog]");
  const cameraPreview = cameraDialog.querySelector("[data-avatar-camera-preview]");
  const cameraNote = cameraDialog.querySelector("[data-avatar-camera-note]");
  const cameraCapture = cameraDialog.querySelector("[data-avatar-camera-capture]");
  const cameraCancel = cameraDialog.querySelector("[data-avatar-camera-cancel]");
  const deleteAvatarForm = document.querySelector("[data-delete-avatar-form]");
  if (!input || !dialog) return;

  const originalAccept = input.getAttribute("accept") || "";
  const fileField = input.closest("p");
  if (fileField) fileField.classList.add("avatar-file-control-hidden");

  const preview = dialog.querySelector("[data-avatar-crop-canvas]");
  const cropVideoSource = dialog.querySelector("[data-avatar-crop-source]");
  const zoomControl = dialog.querySelector("[data-avatar-crop-zoom]");
  const note = dialog.querySelector("[data-avatar-crop-note]");
  const cancelButton = dialog.querySelector("[data-avatar-crop-cancel]");
  const applyButton = dialog.querySelector("[data-avatar-crop-apply]");
  const previewSize = 320;
  const outputSize = 512;
  const image = new Image();
  const initialAvatar = avatarTrigger.querySelector("img, video, .profile-photo-placeholder");
  const videoPositionFields = {
    left: document.querySelector('[name="avatar_video_left"]'),
    top: document.querySelector('[name="avatar_video_top"]'),
    width: document.querySelector('[name="avatar_video_width"]'),
    height: document.querySelector('[name="avatar_video_height"]'),
  };
  let pendingPreviewUrl = "";
  let objectUrl = "";
  let sourceWidth = 0;
  let sourceHeight = 0;
  let offsetX = 0;
  let offsetY = 0;
  let zoom = 1;
  let dragStart = null;
  let cameraStream = null;
  let mediaKind = "image";
  let videoFrameRequest = 0;

  const dimensions = () => {
    const scale = Math.max(previewSize / sourceWidth, previewSize / sourceHeight) * zoom;
    return { width: sourceWidth * scale, height: sourceHeight * scale };
  };

  const replaceAvatarPreview = (node) => {
    const currentAvatar = avatarTrigger.querySelector("img, video, .profile-photo-placeholder");
    if (currentAvatar) currentAvatar.replaceWith(node);
  };

  const restoreAvatarPreview = () => {
    const original = initialAvatar
      ? initialAvatar.cloneNode(true)
      : Object.assign(document.createElement("div"), {
        className: "profile-photo-placeholder",
        textContent: "FR",
      });
    if (!initialAvatar) original.setAttribute("aria-label", "Belum ada foto profil");
    replaceAvatarPreview(original);
    avatarTrigger.classList.toggle(
      "profile-photo-trigger-video",
      Boolean(initialAvatar && initialAvatar.matches("video")),
    );
    if (pendingPreviewUrl) URL.revokeObjectURL(pendingPreviewUrl);
    pendingPreviewUrl = "";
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

  const openFilePicker = () => {
    input.setAttribute("accept", originalAccept);
    input.removeAttribute("capture");
    closeAvatarMenu();
    input.click();
  };

  const stopCamera = () => {
    if (cameraStream) {
      cameraStream.getTracks().forEach((track) => track.stop());
      cameraStream = null;
    }
    cameraPreview.srcObject = null;
  };

  const openCamera = async () => {
    closeAvatarMenu();
    actionNote.textContent = "";
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      actionNote.textContent = "Browser ini tidak mendukung kamera langsung. Pilih Unggah foto.";
      return;
    }

    try {
      cameraNote.textContent = "";
      cameraStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "user" } },
        audio: false,
      });
      cameraPreview.srcObject = cameraStream;
      await cameraPreview.play();
      cameraDialog.showModal();
    } catch (error) {
      stopCamera();
      const cameraErrors = {
        NotAllowedError: "Izin kamera ditolak. Izinkan akses kamera di browser lalu coba lagi.",
        NotFoundError: "Kamera tidak ditemukan pada perangkat ini.",
        NotReadableError: "Kamera sedang digunakan aplikasi lain.",
      };
      const message = cameraErrors[error.name]
        || "Kamera tidak dapat dibuka. Periksa izin kamera atau pilih Unggah foto.";
      cameraNote.textContent = message;
      cameraDialog.showModal();
    }
  };

  if (avatarMenu) {
    avatarMenu.addEventListener("click", (event) => {
      const actionButton = event.target.closest("[data-avatar-action]");
      if (!actionButton) return;

      if (actionButton.dataset.avatarAction === "camera") {
        openCamera();
      } else if (actionButton.dataset.avatarAction === "upload") {
        openFilePicker();
      }
    });
  }

  deleteAvatarForm.addEventListener("submit", (event) => {
    closeAvatarMenu();
    if (!window.confirm("Hapus foto profil sekarang?")) event.preventDefault();
  });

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
    const source = mediaKind === "video" ? cropVideoSource : image;
    const scale = canvas.width / previewSize;
    context.fillStyle = "#fff";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(
      source,
      offsetX * scale,
      offsetY * scale,
      size.width * scale,
      size.height * scale,
    );
  };

  const drawVideoFrame = () => {
    if (!dialog.open || mediaKind !== "video") return;
    draw(preview);
    videoFrameRequest = requestAnimationFrame(drawVideoFrame);
  };

  const releaseImage = () => {
    image.onload = null;
    image.onerror = null;
    image.src = "";
    cropVideoSource.onloadedmetadata = null;
    cropVideoSource.onerror = null;
    cropVideoSource.pause();
    cropVideoSource.removeAttribute("src");
    cropVideoSource.load();
    cancelAnimationFrame(videoFrameRequest);
    videoFrameRequest = 0;
    if (objectUrl) URL.revokeObjectURL(objectUrl);
    objectUrl = "";
    dragStart = null;
  };

  input.addEventListener("change", () => {
    const file = input.files && input.files[0];
    input.setAttribute("accept", originalAccept);
    input.removeAttribute("capture");
    if (!file) return;
    if (actionNote) actionNote.textContent = "";
    releaseImage();
    objectUrl = URL.createObjectURL(file);
    const isVideo = file.type.startsWith("video/")
      || /\.(mp4|webm)$/i.test(file.name);
    if (isVideo) {
      mediaKind = "video";
      cropVideoSource.onloadedmetadata = async () => {
        sourceWidth = cropVideoSource.videoWidth;
        sourceHeight = cropVideoSource.videoHeight;
        zoom = 1;
        offsetX = (previewSize - dimensions().width) / 2;
        offsetY = (previewSize - dimensions().height) / 2;
        zoomControl.value = "1";
        note.textContent = "Video tetap utuh; hanya posisi tampilannya yang disimpan.";
        try {
          await cropVideoSource.play();
          applyButton.disabled = false;
          dialog.showModal();
          drawVideoFrame();
        } catch (error) {
          note.textContent = "Pratinjau video gagal diputar. Coba file video lain.";
          applyButton.disabled = true;
          dialog.showModal();
        }
      };
      cropVideoSource.onerror = () => {
        note.textContent = "Pratinjau video gagal dibuka. Coba file video lain.";
        applyButton.disabled = true;
        dialog.showModal();
      };
      cropVideoSource.src = objectUrl;
      cropVideoSource.load();
      return;
    }

    if (!file.type.startsWith("image/")) {
      note.textContent = "File tidak dapat dipratinjau sebagai foto atau video.";
      input.value = "";
      return;
    }
    mediaKind = "image";
    image.onload = () => {
      sourceWidth = image.naturalWidth;
      sourceHeight = image.naturalHeight;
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

  cameraCancel.addEventListener("click", () => cameraDialog.close("cancel"));
  cameraDialog.addEventListener("close", stopCamera);
  cameraCapture.addEventListener("click", () => {
    if (!cameraPreview.videoWidth || !cameraPreview.videoHeight) {
      cameraNote.textContent = "Kamera belum siap. Tunggu sebentar lalu coba lagi.";
      return;
    }

    cameraCapture.disabled = true;
    const output = document.createElement("canvas");
    output.width = cameraPreview.videoWidth;
    output.height = cameraPreview.videoHeight;
    output.getContext("2d").drawImage(cameraPreview, 0, 0);
    output.toBlob((blob) => {
      cameraCapture.disabled = false;
      if (!blob) {
        cameraNote.textContent = "Foto gagal diambil. Silakan coba lagi.";
        return;
      }

      const transfer = new DataTransfer();
      transfer.items.add(new File([blob], "camera-avatar.jpg", { type: "image/jpeg" }));
      input.files = transfer.files;
      stopCamera();
      cameraDialog.close("captured");
      input.dispatchEvent(new Event("change", { bubbles: true }));
    }, "image/jpeg", 0.92);
  });

  cancelButton.addEventListener("click", () => dialog.close("cancel"));
  dialog.addEventListener("close", () => {
    if (dialog.returnValue !== "apply") {
      input.value = "";
      restoreAvatarPreview();
    }
    releaseImage();
  });

  applyButton.addEventListener("click", () => {
    applyButton.disabled = true;
    if (mediaKind === "video") {
      const size = dimensions();
      const position = {
        left: (offsetX / previewSize * 100).toFixed(2),
        top: (offsetY / previewSize * 100).toFixed(2),
        width: (size.width / previewSize * 100).toFixed(2),
        height: (size.height / previewSize * 100).toFixed(2),
      };
      Object.entries(position).forEach(([key, value]) => {
        videoPositionFields[key].value = value;
      });

      if (pendingPreviewUrl) URL.revokeObjectURL(pendingPreviewUrl);
      pendingPreviewUrl = URL.createObjectURL(input.files[0]);
      const avatarVideo = document.createElement("video");
      avatarVideo.src = pendingPreviewUrl;
      avatarVideo.width = 120;
      avatarVideo.height = 120;
      avatarVideo.autoplay = true;
      avatarVideo.loop = true;
      avatarVideo.muted = true;
      avatarVideo.playsInline = true;
      avatarVideo.dataset.avatarVideo = "";
      avatarVideo.setAttribute("aria-label", "Pratinjau video profil");
      Object.assign(avatarVideo.style, {
        left: `${position.left}%`,
        top: `${position.top}%`,
        width: `${position.width}%`,
        height: `${position.height}%`,
      });
      avatarTrigger.classList.add("profile-photo-trigger-video");
      replaceAvatarPreview(avatarVideo);
      dialog.close("apply");
      return;
    }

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
      if (pendingPreviewUrl) URL.revokeObjectURL(pendingPreviewUrl);
      pendingPreviewUrl = URL.createObjectURL(croppedFile);
      const avatarImage = new Image(120, 120);
      avatarImage.src = pendingPreviewUrl;
      avatarImage.alt = "Pratinjau foto profil";
      avatarTrigger.classList.remove("profile-photo-trigger-video");
      replaceAvatarPreview(avatarImage);
      dialog.close("apply");
    }, "image/jpeg", 0.92);
  });
})();
