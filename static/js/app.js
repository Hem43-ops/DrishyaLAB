const movieGrid = document.getElementById("movieGrid");
const moodButtons = document.querySelectorAll(".mood-pill");
const langButtons = document.querySelectorAll(".lang-btn");
const shuffleBtn = document.getElementById("shuffleBtn");
const rowTitle = document.getElementById("rowTitle");
const countBadge = document.getElementById("countBadge");

let currentMood = movieGrid.dataset.defaultMood || "stressed";
let currentLang = "All";

async function loadRecommendations() {
  movieGrid.classList.add("loading");
  const res = await fetch(
    `/api/recommend?mood=${encodeURIComponent(currentMood)}&lang=${encodeURIComponent(currentLang)}&top_n=9`
  );
  const data = await res.json();

  const label = currentMood.charAt(0).toUpperCase() + currentMood.slice(1);
  rowTitle.innerHTML = `Curated for when you're feeling <span>${label}</span>`;
  countBadge.textContent = `${data.movies.length} titles`;

  if (!data.movies.length) {
    movieGrid.innerHTML = `<div class="empty-state">No movies found for this mood + language combo yet. Try switching to <strong>All</strong>.</div>`;
  } else {
    movieGrid.innerHTML = data.movies
      .map(
        (m) => `
      <article class="movie-card">
        <div class="card-top">
          <span class="lang-tag">${m.language}</span>
          <span class="vibe-tag">${m.mood_label}</span>
        </div>
        <h3>${m.title}</h3>
        <p>${m.overview}</p>
      </article>`
      )
      .join("");
  }
  movieGrid.classList.remove("loading");
}

moodButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    moodButtons.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    currentMood = btn.dataset.mood;
    loadRecommendations();
  });
});

langButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    langButtons.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    currentLang = btn.dataset.lang;
    loadRecommendations();
  });
});

shuffleBtn.addEventListener("click", loadRecommendations);