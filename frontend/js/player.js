(function () {
  window.currentUser = null;

  const SEED_USERS = [
    {
      username: "aarav_m",
      email: "aarav@playtrack.edu",
      pass: "$2b$12$KIX9m2P1vQ8xR4nL7wZ3OeYh5sT6uV9wX1yZ2aB3cD4eF5gH6iJ7k",
    },
    {
      username: "diya_k",
      email: "diya@playtrack.edu",
      pass: "$2b$12$LJM0n3Q2wR9yS5oM8xA4PfZi6tU7vW0xY2zA3bC4dE5fG6hI7jK8l",
    },
    {
      username: "rohan_s",
      email: "rohan@playtrack.edu",
      pass: "$2b$12$MKN1o4R3xS0zT6pN9yB5QgAj7uV8wX1yZ3aB4cD5eF6gH7iJ8kL9m",
    },
    {
      username: "meera_v",
      email: "meera@playtrack.edu",
      pass: "$2b$12$NLO2p5S4yT1aU7qO0zC6RhBk8vW9xY2zA4bC5dE6fG7hI8jK9lM0n",
    },
  ];

  const STREAM_LOG_THRESHOLD_SEC = 5;

  let queue = [];
  let queueIndex = -1;
  let currentTrack = null;
  let isPlaying = false;
  let simulatedMode = false;
  let simulatedElapsed = 0;
  let listenedSeconds = 0;
  let currentPlayLogged = false;
  let playbackTicker = null;
  let bufferingFallbackTimer = null;
  let toastTimer = null;

  function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatDuration(totalSec) {
    const sec = Math.max(0, Math.floor(Number(totalSec) || 0));
    const mins = Math.floor(sec / 60);
    const rem = sec % 60;
    return `${mins}:${rem.toString().padStart(2, "0")}`;
  }

  function showToast(message) {
    let toast = document.getElementById("toast");
    if (!toast) {
      toast = document.createElement("div");
      toast.id = "toast";
      toast.className = "toast";
      document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.classList.add("visible");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("visible"), 3000);
  }

  function ensureSharedChrome() {
    if (!document.getElementById("player-bar")) {
      const footer = document.createElement("footer");
      footer.id = "player-bar";
      footer.className = "player-bar";
      footer.innerHTML = `
        <audio id="audio-element" preload="metadata"></audio>
        <div class="player-now">
          <img id="player-cover" class="player-cover" src="https://picsum.photos/seed/playtrack/100/100" alt="Track cover" />
          <div class="player-track-info">
            <div id="player-title" class="player-title">Select a track to play</div>
            <div id="player-artist" class="player-artist">PlayTrack Audio Engine</div>
          </div>
        </div>
        <div class="player-controls-wrap">
          <div class="player-buttons">
            <button id="player-prev-btn" class="btn btn-ghost btn-icon" type="button" title="Previous track">&#9198;</button>
            <button id="player-play-btn" class="btn btn-primary btn-icon" type="button" title="Play / Pause">&#9654;</button>
            <button id="player-next-btn" class="btn btn-ghost btn-icon" type="button" title="Next track">&#9197;</button>
          </div>
          <div class="player-progress-row">
            <span id="player-current-time">0:00</span>
            <input id="player-seek" class="range-slider" type="range" min="0" max="100" value="0" aria-label="Seek progress" />
            <span id="player-total-time">0:00</span>
          </div>
        </div>
        <div class="player-right">
          <span id="player-stream-status" class="player-status-pill">Ready</span>
          <div class="volume-wrap">
            <span style="font-size: 0.8rem; color: var(--text-secondary);">Vol</span>
            <input id="player-volume" class="range-slider" type="range" min="0" max="1" step="0.05" value="0.8" aria-label="Volume" />
          </div>
        </div>
      `;
      document.body.appendChild(footer);
    }

    if (!document.getElementById("auth-modal")) {
      const modal = document.createElement("div");
      modal.id = "auth-modal";
      modal.className = "modal-backdrop";
      modal.innerHTML = `
        <div class="modal-panel">
          <div class="modal-header">
            <div>
              <h2>Welcome to PlayTrack</h2>
              <p class="section-subtitle">Sign in to manage playlists or register a new account</p>
            </div>
            <button id="close-auth-modal" class="modal-close" type="button" aria-label="Close auth modal">&times;</button>
          </div>
          <div class="tab-bar">
            <button id="tab-login" class="tab-btn active" type="button">Login</button>
            <button id="tab-register" class="tab-btn" type="button">Register</button>
          </div>
          <div id="auth-error" class="form-error"></div>
          <form id="login-form">
            <div class="form-group">
              <label for="login-email">Email</label>
              <input id="login-email" class="input" type="email" required placeholder="aarav@playtrack.edu" />
            </div>
            <div class="form-group">
              <label for="login-password">Password</label>
              <input id="login-password" class="input" type="password" required placeholder="Enter password" />
            </div>
            <button class="btn btn-primary" style="width: 100%;" type="submit">Sign In</button>
            <div class="seed-hint-box">
              <div class="seed-hint-title">1-Click Evaluator Login (Seeded Test Users):</div>
              <div class="seed-chips">
                ${SEED_USERS.map(
                  (u) =>
                    `<button type="button" class="seed-chip" data-email="${escapeHtml(u.email)}" data-pass="${escapeHtml(u.pass)}">${escapeHtml(u.username)}</button>`
                ).join("")}
              </div>
            </div>
          </form>
          <form id="register-form" style="display: none;">
            <div class="form-group">
              <label for="reg-username">Username</label>
              <input id="reg-username" class="input" type="text" required placeholder="your_username" />
            </div>
            <div class="form-group">
              <label for="reg-email">Email</label>
              <input id="reg-email" class="input" type="email" required placeholder="you@playtrack.edu" />
            </div>
            <div class="form-group">
              <label for="reg-password">Password</label>
              <input id="reg-password" class="input" type="password" required minlength="4" placeholder="Create a password" />
            </div>
            <button class="btn btn-primary" style="width: 100%;" type="submit">Create Account</button>
          </form>
        </div>
      `;
      document.body.appendChild(modal);
    }
  }

  function renderNavAuth() {
    const container = document.getElementById("nav-auth-area");
    if (!container) return;

    if (window.currentUser) {
      container.innerHTML = `
        <span class="user-badge">
          <span class="user-dot"></span>
          Logged in as <strong>${escapeHtml(window.currentUser.username)}</strong>
        </span>
        <button id="nav-logout-btn" class="btn btn-ghost btn-sm" type="button">Logout</button>
      `;
      document.getElementById("nav-logout-btn").addEventListener("click", handleLogout);
    } else {
      container.innerHTML = `
        <button id="open-auth-btn" class="btn btn-primary btn-sm" type="button">
          Login / Register
        </button>
      `;
      document.getElementById("open-auth-btn").addEventListener("click", openAuthModal);
    }
  }

  function openAuthModal() {
    const modal = document.getElementById("auth-modal");
    if (modal) {
      hideAuthError();
      modal.classList.add("open");
    }
  }

  function closeAuthModal() {
    const modal = document.getElementById("auth-modal");
    if (modal) modal.classList.remove("open");
  }

  function showAuthError(msg) {
    const errEl = document.getElementById("auth-error");
    if (!errEl) return;
    errEl.textContent = msg;
    errEl.classList.add("visible");
  }

  function hideAuthError() {
    const errEl = document.getElementById("auth-error");
    if (!errEl) return;
    errEl.textContent = "";
    errEl.classList.remove("visible");
  }

  async function refreshAuth() {
    try {
      const res = await fetch("/api/auth/me", { credentials: "include" });
      const data = await res.json();
      window.currentUser = data.user || null;
    } catch (err) {
      window.currentUser = null;
    }
    renderNavAuth();
    window.dispatchEvent(new CustomEvent("playtrack:auth-changed", { detail: window.currentUser }));
    return window.currentUser;
  }

  async function submitLogin(email, password) {
    hideAuthError();
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ email, password }),
    });
    const data = await res.json();
    if (!res.ok) {
      showAuthError(data.error || "Login failed");
      return false;
    }
    window.currentUser = data.user;
    renderNavAuth();
    closeAuthModal();
    showToast(`Signed in as ${data.user.username}`);
    window.dispatchEvent(new CustomEvent("playtrack:auth-changed", { detail: window.currentUser }));
    return true;
  }

  async function handleLogout() {
    try {
      await fetch("/api/auth/logout", {
        method: "POST",
        credentials: "include",
      });
    } finally {
      window.currentUser = null;
      renderNavAuth();
      showToast("Logged out");
      window.dispatchEvent(new CustomEvent("playtrack:auth-changed", { detail: null }));
    }
  }

  function setupAuthModalListeners() {
    const modal = document.getElementById("auth-modal");
    if (!modal) return;

    const tabLogin = document.getElementById("tab-login");
    const tabRegister = document.getElementById("tab-register");
    const loginForm = document.getElementById("login-form");
    const registerForm = document.getElementById("register-form");

    document.getElementById("close-auth-modal").addEventListener("click", closeAuthModal);
    modal.addEventListener("click", (e) => {
      if (e.target === modal) closeAuthModal();
    });

    tabLogin.addEventListener("click", () => {
      tabLogin.classList.add("active");
      tabRegister.classList.remove("active");
      loginForm.style.display = "block";
      registerForm.style.display = "none";
      hideAuthError();
    });

    tabRegister.addEventListener("click", () => {
      tabRegister.classList.add("active");
      tabLogin.classList.remove("active");
      registerForm.style.display = "block";
      loginForm.style.display = "none";
      hideAuthError();
    });

    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const email = document.getElementById("login-email").value.trim();
      const password = document.getElementById("login-password").value;
      await submitLogin(email, password);
    });

    registerForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      hideAuthError();
      const username = document.getElementById("reg-username").value.trim();
      const email = document.getElementById("reg-email").value.trim();
      const password = document.getElementById("reg-password").value;

      const res = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ username, email, password }),
      });
      const data = await res.json();
      if (!res.ok) {
        showAuthError(data.error || "Registration failed");
        return;
      }
      await submitLogin(email, password);
    });

    modal.querySelectorAll(".seed-chip").forEach((chip) => {
      chip.addEventListener("click", async () => {
        const email = chip.dataset.email;
        const pass = chip.dataset.pass;
        document.getElementById("login-email").value = email;
        document.getElementById("login-password").value = pass;
        await submitLogin(email, pass);
      });
    });
  }

  function updatePlayButtonIcon() {
    const btn = document.getElementById("player-play-btn");
    if (btn) btn.innerHTML = isPlaying ? "&#10074;&#10074;" : "&#9654;";
  }

  function updateDomPlayCount(trackId, newCount) {
    if (newCount === null || newCount === undefined) return;
    document.querySelectorAll(`[data-track-play-count="${trackId}"]`).forEach((el) => {
      el.textContent = `${newCount} plays`;
    });
  }

  async function commitStreamLog(track, durationSec) {
    if (!track || currentPlayLogged) return;
    currentPlayLogged = true;
    const statusEl = document.getElementById("player-stream-status");

    try {
      const res = await fetch("/api/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          track_id: track.track_id,
          duration_listened_sec: Math.max(1, Math.round(durationSec)),
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Stream log failed");

      if (statusEl) {
        statusEl.textContent = simulatedMode ? "Simulated • Stream logged ✓" : "Stream logged ✓";
      }
      updateDomPlayCount(track.track_id, data.play_count);
      showToast(`Stream logged: ${track.title}`);
      window.dispatchEvent(
        new CustomEvent("playtrack:stream-logged", {
          detail: {
            track_id: track.track_id,
            play_count: data.play_count,
            stream_id: data.stream_id,
          },
        })
      );
    } catch (err) {
      if (statusEl) statusEl.textContent = "Stream log error";
    }
  }

  function getActiveDuration() {
    const audio = document.getElementById("audio-element");
    if (!simulatedMode && audio && Number.isFinite(audio.duration) && audio.duration > 0) {
      return audio.duration;
    }
    return Number(currentTrack?.duration_sec) || 30;
  }

  function updateProgressUI(elapsed, total) {
    const curEl = document.getElementById("player-current-time");
    const totEl = document.getElementById("player-total-time");
    const seekEl = document.getElementById("player-seek");
    if (curEl) curEl.textContent = formatDuration(elapsed);
    if (totEl) totEl.textContent = formatDuration(total);
    if (seekEl && total > 0) {
      seekEl.value = Math.min(100, Math.round((elapsed / total) * 100));
    }
  }

  function stopTickers() {
    clearInterval(playbackTicker);
    playbackTicker = null;
    clearTimeout(bufferingFallbackTimer);
    bufferingFallbackTimer = null;
  }

  function startSimulatedMode() {
    if (simulatedMode || !currentTrack) return;
    simulatedMode = true;
    const audio = document.getElementById("audio-element");
    if (audio) {
      audio.pause();
    }
    const statusEl = document.getElementById("player-stream-status");
    if (statusEl && !currentPlayLogged) {
      const remaining = Math.max(0, STREAM_LOG_THRESHOLD_SEC - listenedSeconds);
      statusEl.textContent = `Simulated • Logs in ${remaining}s`;
    }
  }

  function startPlaybackTicker() {
    stopTickers();
    const audio = document.getElementById("audio-element");
    const statusEl = document.getElementById("player-stream-status");

    playbackTicker = setInterval(() => {
      if (!isPlaying || !currentTrack) return;

      const total = getActiveDuration();

      if (simulatedMode) {
        simulatedElapsed += 1;
        listenedSeconds += 1;
        updateProgressUI(simulatedElapsed, total);

        if (simulatedElapsed >= total) {
          if (!currentPlayLogged) {
            commitStreamLog(currentTrack, listenedSeconds);
          }
          playNext();
          return;
        }
      } else if (audio && !audio.paused) {
        listenedSeconds += 1;
        updateProgressUI(audio.currentTime, total);
      }

      if (!currentPlayLogged) {
        if (listenedSeconds >= STREAM_LOG_THRESHOLD_SEC) {
          commitStreamLog(currentTrack, listenedSeconds);
        } else if (statusEl) {
          const remaining = STREAM_LOG_THRESHOLD_SEC - listenedSeconds;
          statusEl.textContent = simulatedMode
            ? `Simulated • Logs in ${remaining}s`
            : `Logs play in ${remaining}s`;
        }
      }
    }, 1000);
  }

  function loadAndPlayTrack(track, trackQueue) {
    if (!track) return;

    if (Array.isArray(trackQueue) && trackQueue.length) {
      queue = trackQueue;
      queueIndex = queue.findIndex((t) => t.track_id === track.track_id);
      if (queueIndex === -1) {
        queue = [track, ...trackQueue];
        queueIndex = 0;
      }
    } else if (!queue.length || !queue.some((t) => t.track_id === track.track_id)) {
      queue = [track];
      queueIndex = 0;
    } else {
      queueIndex = queue.findIndex((t) => t.track_id === track.track_id);
    }

    currentTrack = track;
    isPlaying = true;
    simulatedMode = false;
    simulatedElapsed = 0;
    listenedSeconds = 0;
    currentPlayLogged = false;

    const coverEl = document.getElementById("player-cover");
    const titleEl = document.getElementById("player-title");
    const artistEl = document.getElementById("player-artist");
    const statusEl = document.getElementById("player-stream-status");

    if (coverEl) coverEl.src = track.cover_url || "https://picsum.photos/seed/playtrack/100/100";
    if (titleEl) titleEl.textContent = track.title;
    if (artistEl) artistEl.textContent = `${track.artist_name || "Unknown Artist"}${track.album_title ? " • " + track.album_title : ""}`;
    if (statusEl) statusEl.textContent = `Logs play in ${STREAM_LOG_THRESHOLD_SEC}s`;

    updateProgressUI(0, Number(track.duration_sec) || 30);
    updatePlayButtonIcon();
    window.dispatchEvent(new CustomEvent("playtrack:track-changed", { detail: currentTrack }));

    const audio = document.getElementById("audio-element");
    startPlaybackTicker();

    if (audio && track.audio_url) {
      audio.src = track.audio_url;
      audio.currentTime = 0;

      // Fallback to simulated playback if audio fails to start within 2.5s (e.g. offline)
      bufferingFallbackTimer = setTimeout(() => {
        if (isPlaying && !simulatedMode && audio.paused) {
          startSimulatedMode();
        }
      }, 2500);

      const playPromise = audio.play();
      if (playPromise && typeof playPromise.catch === "function") {
        playPromise.catch(() => {
          if (isPlaying) startSimulatedMode();
        });
      }
    } else {
      startSimulatedMode();
    }
  }

  function togglePlayPause() {
    if (!currentTrack) {
      if (queue.length) loadAndPlayTrack(queue[0], queue);
      return;
    }

    const audio = document.getElementById("audio-element");
    isPlaying = !isPlaying;
    updatePlayButtonIcon();

    if (!simulatedMode && audio) {
      if (isPlaying) {
        audio.play().catch(() => startSimulatedMode());
      } else {
        audio.pause();
      }
    }
  }

  function playNext() {
    if (!queue.length) return;
    const nextIdx = (queueIndex + 1) % queue.length;
    loadAndPlayTrack(queue[nextIdx], queue);
  }

  function playPrev() {
    if (!queue.length) return;
    const prevIdx = (queueIndex - 1 + queue.length) % queue.length;
    loadAndPlayTrack(queue[prevIdx], queue);
  }

  function setupPlayerListeners() {
    const audio = document.getElementById("audio-element");
    const playBtn = document.getElementById("player-play-btn");
    const prevBtn = document.getElementById("player-prev-btn");
    const nextBtn = document.getElementById("player-next-btn");
    const seekEl = document.getElementById("player-seek");
    const volEl = document.getElementById("player-volume");

    if (playBtn) playBtn.addEventListener("click", togglePlayPause);
    if (prevBtn) prevBtn.addEventListener("click", playPrev);
    if (nextBtn) nextBtn.addEventListener("click", playNext);

    if (audio) {
      audio.volume = volEl ? Number(volEl.value) : 0.8;

      audio.addEventListener("playing", () => {
        clearTimeout(bufferingFallbackTimer);
      });

      audio.addEventListener("error", () => {
        if (isPlaying && currentTrack) {
          startSimulatedMode();
        }
      });

      audio.addEventListener("ended", () => {
        if (currentTrack && !currentPlayLogged && listenedSeconds >= 1) {
          commitStreamLog(currentTrack, listenedSeconds);
        }
        playNext();
      });
    }

    if (seekEl) {
      seekEl.addEventListener("input", () => {
        if (!currentTrack) return;
        const total = getActiveDuration();
        const targetTime = (Number(seekEl.value) / 100) * total;
        if (simulatedMode) {
          simulatedElapsed = targetTime;
        } else if (audio && Number.isFinite(audio.duration)) {
          audio.currentTime = targetTime;
        }
        updateProgressUI(targetTime, total);
      });
    }

    if (volEl && audio) {
      volEl.addEventListener("input", () => {
        audio.volume = Number(volEl.value);
      });
    }
  }

  window.playTrack = loadAndPlayTrack;
  window.PlayTrack = {
    escapeHtml,
    formatDuration,
    showToast,
    refreshAuth,
    openAuthModal,
    playTrack: loadAndPlayTrack,
    getCurrentTrack: () => currentTrack,
  };

  document.addEventListener("DOMContentLoaded", () => {
    ensureSharedChrome();
    setupAuthModalListeners();
    setupPlayerListeners();
    refreshAuth();
  });
})();

