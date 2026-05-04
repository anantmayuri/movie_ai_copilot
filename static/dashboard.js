const recoGrid = document.getElementById("recoGrid");
const browseGrid = document.getElementById("browseGrid");
const modeBanner = document.getElementById("modeBanner");
const recoStatus = document.getElementById("recoStatus");
const browseStatus = document.getElementById("browseStatus");
const profileSummary = document.getElementById("profileSummary");

const COLD_MIN = typeof window.__COLD_MIN__ === "number" ? window.__COLD_MIN__ : 3;

async function fetchJson(url, options = {}) {
  const res = await fetch(url, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || res.statusText || "Request failed");
  }
  return data;
}

function el(html) {
  const t = document.createElement("template");
  t.innerHTML = html.trim();
  return t.content.firstElementChild;
}

function fmtYear(y) {
  return y == null ? "" : ` (${y})`;
}

function buildTooltip(movie) {
  const y = movie.year != null ? movie.year : "—";
  return `
    <div>
      <div><strong>${movie.title_short || movie.title}</strong></div>
      <div>Year: ${y}</div>
      <div>Genres: ${movie.genres_text || "Unknown"}</div>
    </div>
  `;
}

function renderRecoCard(movie) {
  const pred =
    movie.predicted_rating != null
      ? `<span class="badge">Pred ★ ${movie.predicted_rating}</span>`
      : "";
  const pop =
    movie.rating_count != null
      ? `<span class="badge">Popular · ${movie.rating_count} ratings</span>`
      : "";

  const card = el(`
    <article class="card">
      <div class="poster-ph">No image<br /><small>MovieLens has no poster URLs</small></div>
      <div class="card-body">
        <h3>${movie.title_short || movie.title}${fmtYear(movie.year)}</h3>
        <p class="meta">${(movie.genres && movie.genres[0]) || ""}</p>
        ${pred || pop}
      </div>
      <div class="tooltip">${buildTooltip(movie)}</div>
    </article>
  `);
  return card;
}

function renderBrowseCard(movie) {
  const rates = [1, 2, 3, 4, 5]
    .map(
      (r) =>
        `<button type="button" data-mid="${movie.movie_id}" data-r="${r}">★ ${r}</button>`
    )
    .join("");
  const card = el(`
    <article class="card">
      <div class="poster-ph">${movie.title_short || movie.title}</div>
      <div class="card-body">
        <h3>${movie.title_short || movie.title}${fmtYear(movie.year)}</h3>
        <div class="rate-row">${rates}</div>
      </div>
      <div class="tooltip">${buildTooltip(movie)}</div>
    </article>
  `);
  return card;
}

async function refreshProfile() {
  const p = await fetchJson("/api/me/profile");
  profileSummary.textContent = `${p.rating_count} rating(s) · ${
    p.cold_start ? `cold start (< ${p.threshold} for SVD)` : "personalized SVD"
  }`;
  return p;
}

async function loadRecommendations() {
  recoStatus.textContent = "Loading recommendations…";
  recoGrid.innerHTML = "";
  try {
    const data = await fetchJson("/api/me/recommendations");
    modeBanner.textContent = data.message || "";
    (data.movies || []).forEach((m) => recoGrid.appendChild(renderRecoCard(m)));
    recoStatus.textContent = "";
  } catch (e) {
    recoStatus.textContent = String(e.message);
  }
}

async function loadBrowse() {
  browseStatus.textContent = "Loading movies to rate…";
  browseGrid.innerHTML = "";
  try {
    const data = await fetchJson("/api/me/browse");
    (data.movies || []).forEach((m) => browseGrid.appendChild(renderBrowseCard(m)));
    browseStatus.textContent = "";
  } catch (e) {
    browseStatus.textContent = String(e.message);
  }
}

browseGrid.addEventListener("click", async (ev) => {
  const btn = ev.target.closest("button[data-mid]");
  if (!btn) return;
  const movieId = parseInt(btn.getAttribute("data-mid"), 10);
  const rating = parseFloat(btn.getAttribute("data-r"));
  browseStatus.textContent = "Saving rating…";
  try {
    await fetchJson("/api/me/ratings", {
      method: "POST",
      body: JSON.stringify({ movie_id: movieId, rating }),
    });
    await refreshProfile();
    await loadRecommendations();
    await loadBrowse();
    browseStatus.textContent = "Saved.";
    setTimeout(() => {
      browseStatus.textContent = "";
    }, 1500);
  } catch (e) {
    browseStatus.textContent = String(e.message);
  }
});

document.addEventListener("DOMContentLoaded", async () => {
  await refreshProfile();
  await loadRecommendations();
  await loadBrowse();
});
