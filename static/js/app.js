const movieGrid = document.getElementById("movieGrid");
const moodButtons = document.querySelectorAll(".mood-pill");
const langButtons = document.querySelectorAll(".lang-btn");
const typeButtons = document.querySelectorAll(".type-btn");
const shuffleBtn = document.getElementById("shuffleBtn");
const rowTitle = document.getElementById("rowTitle");
const countBadge = document.getElementById("countBadge");
const dayStoryForm = document.getElementById("dayStoryForm");
const dayStoryInput = document.getElementById("dayStoryInput");

// Filter & search controls
const genreSelect = document.getElementById("genreSelect");
const subGenreSelect = document.getElementById("subGenreSelect");
const movieSearchInput = document.getElementById("movieSearchInput");
const movieSearchBtn = document.getElementById("movieSearchBtn");

// Modal elements (single modal: #movieModal)
const movieModal = document.getElementById("movieModal");
const modalCloseBtn = document.getElementById("modalCloseBtn");
const modalPoster = document.getElementById("modalPoster");
const modalPosterFallback = document.getElementById("modalPosterFallback");
const modalLang = document.getElementById("modalLang");
const modalGenres = document.getElementById("modalGenres");
const modalTitle = document.getElementById("modalTitle");
const modalOverview = document.getElementById("modalOverview");
const modalCastSection = document.getElementById("modalCastSection");
const modalCastGrid = document.getElementById("modalCastGrid");
const modalNote = document.getElementById("modalNote");
const starButtons = document.querySelectorAll(".star-btn");
const saveRatingBtn = document.getElementById("saveRatingBtn");
const ratingStatus = document.getElementById("ratingStatus");


let currentMood = movieGrid.dataset.defaultMood || "stressed";
let currentLang = "All";
let currentGenre = "All";
let currentSubGenre = "All";
let currentType = "all";
let currentQuery = "";

let activeMovieId = null;
let activeMovieTitle = "";
let activeRating = 0;

function renderMovieCards(
  movies,
  emptyMessage = "No titles found for this combo yet. Try switching to <strong>All</strong>."
) {
  countBadge.textContent = `${movies.length} titles`;

  if (!movies.length) {
    movieGrid.innerHTML = `<div class="empty-state">${emptyMessage}</div>`;
    return;
  }

  movieGrid.innerHTML = movies
    .map(
      (m) => `
    <article
      class="movie-card"
      data-movie-id="${m.movie_id}"
      data-media-type="${m.media_type || "movie"}"
    >
      ${
        m.poster_url
          ? `<img class="movie-poster" src="${m.poster_url}" alt="${m.title}" loading="lazy" />`
          : `<div class="poster-fallback">${m.title.charAt(0)}</div>`
      }
      <div class="card-body">
        <div class="card-top">
          <span class="lang-tag">${m.language}</span>
          ${
            m.match_score !== null && m.match_score !== undefined
              ? `<span class="match-tag">${m.match_score}% Match</span>`
              : `<span class="match-tag">${m.mood_label || "Search"}</span>`
          }
        </div>
        <h3>${m.title}</h3>
        <p>${m.overview}</p>
      </div>
    </article>`
    )
    .join("");
}

function updateStarUI(rating) {
  starButtons.forEach((btn) => {
    const val = Number(btn.dataset.star);
    btn.classList.toggle("active", val <= rating);
  });
}

async function openMovieModal(movieId, mediaType = "movie") {
  if (!movieId || !movieModal) return;

  activeMovieId = Number(movieId);
  ratingStatus.textContent = "";

  if (modalCastSection) modalCastSection.hidden = true;
  if (modalCastGrid) modalCastGrid.innerHTML = "";

  try {
    const res = await fetch(
      `/api/movie/${activeMovieId}?type=${encodeURIComponent(mediaType)}`
    );
    if (!res.ok) {
      console.error("Failed to load movie details:", res.status);
      return;
    }
    const data = await res.json();

    activeMovieTitle = data.title;
    activeRating = data.user_rating || 0;

    modalTitle.textContent = data.title;
    modalLang.textContent = data.language || "EN";
    modalGenres.textContent =
      data.genres || (mediaType === "tv" ? "TV Series" : "Curated");
    modalOverview.textContent = data.overview || "";
    modalNote.value = data.user_note || "";
    updateStarUI(activeRating);
    
    const cardImg = document.querySelector(`.movie-card[data-movie-id="${activeMovieId}"] img.movie-poster`);
    const bestPoster = data.poster_url || (cardImg ? cardImg.src : null);
    if (bestPoster) {
  modalPoster.onerror = () => {
    modalPoster.hidden = true;
    modalPosterFallback.textContent = (data.title || "?").charAt(0);
    modalPosterFallback.hidden = false;
  };
  modalPoster.src = bestPoster;
  modalPoster.alt = data.title || "Poster";
  modalPoster.hidden = false;
  modalPosterFallback.hidden = true;
} else {
  modalPoster.hidden = true;
  modalPosterFallback.textContent = (data.title || "?").charAt(0);
  modalPosterFallback.hidden = false;
}

    if (modalCastSection && modalCastGrid && data.cast && data.cast.length) {
      modalCastGrid.innerHTML = data.cast
        .map(
          (c) => `
          <div class="cast-chip">
            <strong>${c.name}</strong>
            <span>${c.character || ""}</span>
          </div>`
        )
        .join("");
      modalCastSection.hidden = false;
    }

    movieModal.hidden = false;
    document.body.style.overflow = "hidden";
  } catch (err) {
    console.error("Error opening modal:", err);
    closeMovieModal();
  }
}

function closeMovieModal() {
  if (!movieModal) return;
  movieModal.hidden = true;
  document.body.style.overflow = "";
}

async function loadRecommendations() {
  movieGrid.classList.add("loading");
  const params = new URLSearchParams({
    mood: currentMood,
    lang: currentLang,
    genre: currentGenre,
    sub_genre: currentSubGenre,
    type: currentType,
    top_n: 9,
  });
  if (currentQuery) params.set("q", currentQuery);

  const res = await fetch(`/api/recommend?${params.toString()}`);
  const data = await res.json();

  if (currentQuery) {
    rowTitle.innerHTML = `Matches for <span>"${currentQuery}"</span>`;
  } else if (currentMood === "all") {
    const parts = [];
    if (currentGenre !== "All") parts.push(currentGenre);
    if (currentSubGenre !== "All") parts.push(currentSubGenre);
    const label = parts.length
      ? parts.join(" + ")
      : currentType === "tv"
      ? "TV Series"
      : "All Titles";
    rowTitle.innerHTML = `Exploring <span>${label}</span>`;
  } else {
    const label = currentMood.charAt(0).toUpperCase() + currentMood.slice(1);
    const genreSuffix = currentGenre !== "All" ? ` · ${currentGenre}` : "";
    rowTitle.innerHTML = `Curated for when you're feeling <span>${label}${genreSuffix}</span>`;
  }

  renderMovieCards(data.movies || []);
  movieGrid.classList.remove("loading");
}

async function runTitleSearch() {
  const q = movieSearchInput ? movieSearchInput.value.trim() : "";
  if (!q) {
    loadRecommendations();
    return;
  }

  movieGrid.classList.add("loading");
  const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
  const data = await res.json();

  rowTitle.innerHTML = `Search results for <span>"${q}"</span>`;
  renderMovieCards(
    data.results || [],
    `No titles matched <strong>"${q}"</strong>. Try another search.`
  );
  movieGrid.classList.remove("loading");
}

// Click any card to open detail + cast + rating modal
movieGrid.addEventListener("click", (e) => {
  const card = e.target.closest(".movie-card");
  if (!card || !card.dataset.movieId) return;
  openMovieModal(card.dataset.movieId, card.dataset.mediaType || "movie");
});

if (modalCloseBtn) modalCloseBtn.addEventListener("click", closeMovieModal);
if (movieModal) {
  movieModal.addEventListener("click", (e) => {
    if (e.target === movieModal) closeMovieModal();
  });
}
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && movieModal && !movieModal.hidden) closeMovieModal();
});

// Star rating & save
starButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    activeRating = Number(btn.dataset.star);
    updateStarUI(activeRating);
  });
});

if (saveRatingBtn) {
  saveRatingBtn.addEventListener("click", async () => {
    if (!activeMovieId || activeRating < 1) {
      ratingStatus.textContent = "Pick 1–5 stars first.";
      return;
    }
    const res = await fetch("/api/rate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        movie_id: activeMovieId,
        title: activeMovieTitle,
        rating: activeRating,
        note: modalNote.value.trim(),
      }),
    });
    ratingStatus.textContent = res.ok ? "Saved ✓" : "Error saving.";
  });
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
    if (movieSearchInput) movieSearchInput.value = "";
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

typeButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    typeButtons.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    currentType = btn.dataset.type;
    loadRecommendations();
  });
});

if (genreSelect) {
  genreSelect.addEventListener("change", () => {
    currentGenre = genreSelect.value;
    if (currentGenre !== "All") {
      currentMood = "all";
      currentQuery = "";
      dayStoryInput.value = "";
      moodButtons.forEach((b) =>
        b.classList.toggle("active", b.dataset.mood === "all")
      );
    }
    loadRecommendations();
  });
}

if (subGenreSelect) {
  subGenreSelect.addEventListener("change", () => {
    currentSubGenre = subGenreSelect.value;
    if (currentSubGenre !== "All") {
      currentMood = "all";
      currentQuery = "";
      dayStoryInput.value = "";
      moodButtons.forEach((b) =>
        b.classList.toggle("active", b.dataset.mood === "all")
      );
    }
    loadRecommendations();
  });
}

if (movieSearchBtn) {
  movieSearchBtn.addEventListener("click", runTitleSearch);
}

if (movieSearchInput) {
  movieSearchInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      runTitleSearch();
    }
  });
}

// Footer catalog links -> trigger navbar media toggle
document.querySelectorAll(".site-footer [data-filter-type]").forEach((link) => {
  link.addEventListener("click", (e) => {
    e.preventDefault();
    const targetType = link.dataset.filterType; // "movie" or "tv"
    const toggleBtn = document.querySelector(
      `#mediaToggle .type-btn[data-type="${targetType}"]`
    );
    if (toggleBtn) toggleBtn.click();
    window.scrollTo({ top: 0, behavior: "smooth" });
  });
});

shuffleBtn.addEventListener("click", loadRecommendations);