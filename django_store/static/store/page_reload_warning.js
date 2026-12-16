(() => {
  const navigation = performance.getEntriesByType("navigation")[0];
  if (!navigation || navigation.type !== "reload") return;

  const now = Date.now();
  const key = "page-reload-times:v2";
  const storedTimes = sessionStorage.getItem(key);
  const reloadTimes = storedTimes ? JSON.parse(storedTimes) : [];
  const recentTimes = reloadTimes.filter(
    (timestamp) => Number.isFinite(timestamp) && timestamp <= now && now - timestamp < 10000
  );
  recentTimes.push(now);
  sessionStorage.setItem(key, JSON.stringify(recentTimes));

  if (recentTimes.length < 3) return;

  const main = document.querySelector("main.container");
  if (!main) return;

  const notice = document.createElement("div");
  notice.className = "notice error";
  notice.setAttribute("role", "alert");
  notice.textContent =
    "Anda terlalu sering me-refresh halaman (3 kali dalam 10 detik). Tunggu sebentar sebelum mencoba lagi.";
  main.prepend(notice);
})();
