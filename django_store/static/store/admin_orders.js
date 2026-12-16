(function () {
  const filterForm = document.querySelector(".admin-filter");
  const searchInput = document.getElementById("order-search");
  if (filterForm && searchInput) {
    let searchTimeout;
    let submittedQuery = searchInput.value.trim();
    searchInput.addEventListener("input", function () {
      window.clearTimeout(searchTimeout);
      searchTimeout = window.setTimeout(function () {
        const query = searchInput.value.trim();
        if (query === submittedQuery) return;

        submittedQuery = query;
        if (typeof filterForm.requestSubmit === "function") {
          filterForm.requestSubmit();
        } else {
          filterForm.submit();
        }
      }, 500);
    });
  }

  const panel = document.getElementById("admin-order-notifications");
  if (!panel) return;

  const list = panel.querySelector(".admin-order-notification-list");
  let afterId = Number(panel.dataset.afterId);
  let polling = false;
  let pollingFailed = false;

  function makeTextElement(tagName, className, text) {
    const element = document.createElement(tagName);
    element.className = className;
    element.textContent = text;
    return element;
  }

  function updatePanelVisibility() {
    panel.hidden = list.childElementCount === 0 && !pollingFailed;
  }

  function appendOrder(order) {
    const card = document.createElement("article");
    card.className = "admin-order-toast";
    card.setAttribute("role", "group");
    card.setAttribute("aria-label", `Pesanan baru nomor ${order.id}`);

    const heading = document.createElement("div");
    heading.className = "admin-order-toast-heading";
    heading.append(
      makeTextElement("h2", "", `Pesanan baru #${order.id}`)
    );

    const dismiss = makeTextElement("button", "admin-order-toast-dismiss", "×");
    dismiss.type = "button";
    dismiss.setAttribute("aria-label", `Tutup notifikasi pesanan ${order.id}`);
    dismiss.addEventListener("click", function () {
      card.remove();
      updatePanelVisibility();
    });
    heading.append(dismiss);

    card.append(heading);
    card.append(
      makeTextElement(
        "p",
        "admin-order-toast-meta",
        `${order.username} · ${order.created_at} · ${order.status}`
      )
    );

    if (order.items.length) {
      const items = document.createElement("ul");
      for (const item of order.items) {
        items.append(
          makeTextElement("li", "", `${item.name} × ${item.quantity}`)
        );
      }
      card.append(items);
    }

    const total = Number(order.total);
    card.append(
      makeTextElement(
        "p",
        "admin-order-toast-total",
        `Total: Rp${new Intl.NumberFormat("id-ID").format(total)}`
      )
    );

    const link = makeTextElement("a", "button admin-order-toast-link", "Buka konfirmasi");
    link.href = order.list_url;
    card.append(link);
    list.prepend(card);
    updatePanelVisibility();
  }

  function showPollingError() {
    let error = panel.querySelector(".admin-order-poll-error");
    if (!error) {
      error = makeTextElement(
        "p",
        "admin-order-poll-error",
        "Notifikasi pesanan baru tidak dapat diperbarui. Periksa koneksi lalu muat ulang halaman."
      );
      error.setAttribute("role", "alert");
      panel.prepend(error);
    }
    pollingFailed = true;
    updatePanelVisibility();
  }

  async function checkForNewOrders() {
    if (polling || document.hidden) return;
    polling = true;

    try {
      const url = new URL(panel.dataset.updatesUrl, window.location.href);
      url.searchParams.set("after", String(afterId));
      const response = await fetch(url.toString(), {
        headers: { Accept: "application/json" },
        cache: "no-store",
      });
      if (!response.ok) {
        throw new Error(`Order update request failed with status ${response.status}`);
      }

      const data = await response.json();
      if (!Array.isArray(data.orders) || !Number.isSafeInteger(data.latest_id)) {
        throw new Error("Order update response has an invalid format");
      }

      for (const order of data.orders) {
        appendOrder(order);
      }
      afterId = Math.max(afterId, data.latest_id);
      const error = panel.querySelector(".admin-order-poll-error");
      if (error) error.remove();
      pollingFailed = false;
      updatePanelVisibility();
    } catch (error) {
      console.error("Could not check for new orders.", error);
      showPollingError();
    } finally {
      polling = false;
    }
  }

  checkForNewOrders();
  window.setInterval(checkForNewOrders, 15000);
  document.addEventListener("visibilitychange", checkForNewOrders);
})();
