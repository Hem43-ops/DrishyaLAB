const movieGrid = document.getElementById("movieGrid");
const moodButtons = document.querySelectorAll(".mood-pill");
const langButtons = document.querySelectorAll(".lang-btn");
const shuffleBtn = document.getElementById("shuffleBtn");
const rowTitle = document.getElementById("rowTitle");
const countBadge = document.getElementById("countBadge");
const dayStoryForm = document.getElementById("dayStoryForm");
const dayStoryInput = document.getElementById("dayStoryInput");

let currentMood = movieGrid.dataset.defaultMood || "stressed";
let currentLang = "All";
let currentQuery = "";

async function loadRecommendations() {
  movieGrid.classList.add("loading");
  const params = new URLSearchParams({
    mood: currentMood,
    lang: currentLang,
    top_n: 9,
  });
  if (currentQuery) params.set("q", currentQuery);

  const res = await fetch(`/api/recommend?${params.toString()}`);
  const data = await res.json();

  if (currentQuery) {
    rowTitle.innerHTML = `Matches for <span>"${currentQuery}"</span>`;
  } else {
    const label = currentMood.charAt(0).toUpperCase() + currentMood.slice(1);
    rowTitle.innerHTML = `Curated for when you're feeling <span>${label}</span>`;
  }
  countBadge.textContent = `${data.movies.length} titles`;

  if (!data.movies.length) {
    movieGrid.innerHTML = `<div class="empty-state">No movies found for this combo yet. Try switching to <strong>All</strong>.</div>`;
  } else {
    movieGrid.innerHTML = data.movies
      .map(
        (m) => `
      <article class="movie-card">
        ${
          m.poster_url
            ? `<img class="movie-poster" src="${m.poster_url}" alt="${m.title}" loading="lazy" />`
            : `<div class="poster-fallback">${m.title.charAt(0)}</div>`
        }
        <div class="card-body">
          <div class="card-top">
            <span class="lang-tag">${m.language}</span>
            <span class="match-tag">${m.match_score}% Match</span>
          </div>
          <h3>${m.title}</h3>
          <p>${m.overview}</p>
        </div>
      </article>`
      )
      .join("");
  }
  movieGrid.classList.remove("loading");
}

dayStoryForm.addEventListener("submit", (e) => {
  e.preventDefault();
  currentQuery = dayStoryInput.value.trim();
  if (currentQuery) {
    moodButtons.forEach((b) => b.classList.remove("active"));
  }
  loadRecommendations();
});

moodButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    moodButtons.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    currentMood = btn.dataset.mood;
    currentQuery = "";
    dayStoryInput.value = "";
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