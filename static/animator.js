/**
 * Reusable 2D sprite animation engine for Hypergamy Graph Theory game modes.
 * Supports preloaded multi-frame walk/run/action sprite cycles, smooth movement,
 * impact shake, mood FX/particles, and reduced-motion accessibility.
 */
(function (global) {
  "use strict";

  const _preloaded = new Set();

  function preloadUrls(urls) {
    urls.forEach((url) => {
      if (!url || _preloaded.has(url)) return;
      _preloaded.add(url);
      const im = new Image();
      im.src = url;
    });
  }

  function easeOutCubic(t) {
    return 1 - Math.pow(1 - t, 3);
  }

  function prefersReducedMotion() {
    return !!(
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    );
  }

  class StageActor {
    constructor(stageEl, opts) {
      this.stageEl = stageEl;
      this.id = opts.id;
      this.name = opts.name;
      this.spriteUrl = opts.spriteUrl;
      this.seatedSpriteUrl = opts.seatedSpriteUrl || null;
      this.walkFrames = Array.isArray(opts.walkFrames) ? opts.walkFrames : [];
      this.runFrames = Array.isArray(opts.runFrames) ? opts.runFrames : [];
      this.actionFrames = Array.isArray(opts.actionFrames) ? opts.actionFrames : [];
      this.hover = !!opts.hover;
      this.isStar = !!opts.isStar;
      this.height = opts.height || 205;
      this.animHeight = opts.animHeight || this.height;
      this.seatedHeight = opts.seatedHeight || Math.round(this.height * 0.88);
      this.seated = false;
      this.x = opts.x || 100;
      this.y = opts.y || 240;
      this.facing = opts.facing || 1; // 1 = right, -1 = left
      this.mood = opts.mood || "happy";

      this._animFrame = null;
      this._subFrame = null;
      this._actionTimer = null;
      this._particleTimer = null;
      this._currentSrc = this.spriteUrl;

      preloadUrls([
        this.spriteUrl,
        this.seatedSpriteUrl,
        ...this.walkFrames,
        ...this.runFrames,
        ...this.actionFrames,
      ]);

      this.el = document.createElement("div");
      this.el.className = "actor";
      this.el.dataset.actorId = this.id;
      if (this.isStar) this.el.classList.add("is-star");

      this.shadowEl = document.createElement("div");
      this.shadowEl.className = "actor-shadow";
      this.el.appendChild(this.shadowEl);

      if (this.isStar) {
        this.auraEl = document.createElement("div");
        this.auraEl.className = "actor-vip-aura";
        this.el.appendChild(this.auraEl);
      }

      this.bodyEl = document.createElement("div");
      this.bodyEl.className = "actor-body";

      this.img = document.createElement("img");
      this.img.src = this.spriteUrl;
      this.img.alt = this.name;
      this.img.style.height = `${this.height}px`;
      this.img.draggable = false;
      this.bodyEl.appendChild(this.img);

      this.fxSlot = document.createElement("div");
      this.fxSlot.className = "actor-fx";
      this.el.appendChild(this.fxSlot);

      this.labelEl = document.createElement("div");
      this.labelEl.className = "actor-label";
      this.labelEl.textContent = this.name;
      this.el.appendChild(this.labelEl);

      // Subtle phase-desynced idle breathe via CSS animation delay
      const delay = -(Math.abs(hashCode(this.id)) % 22) * 0.1;
      this.img.style.animationDelay = `${delay.toFixed(1)}s`;

      this.el.appendChild(this.bodyEl);
      this.stageEl.appendChild(this.el);

      this.el.style.setProperty("--actor-h", `${this.height}px`);
      this._syncTransform(0, 0, 1, 1);
      this.setMood(this.mood);
    }

    setHeight(heightPx, animHeightPx = null) {
      this.height = heightPx;
      this.animHeight = animHeightPx || heightPx;
      this.el.style.setProperty("--actor-h", `${this.height}px`);
      const showingAnim = this._currentSrc !== this.spriteUrl;
      this.img.style.height = `${showingAnim ? this.animHeight : this.height}px`;
    }

    _setFrame(url, isAnim) {
      if (url && url !== this._currentSrc) {
        this._currentSrc = url;
        this.img.src = url;
      }
      const targetH = isAnim ? this.animHeight : this.height;
      if (this.img.style.height !== `${targetH}px`) {
        this.img.style.height = `${targetH}px`;
      }
    }

    _restoreIdleFrame() {
      if (this.seated && this.seatedSpriteUrl) {
        this._setFrame(this.seatedSpriteUrl, false);
        this.img.style.height = `${this.seatedHeight}px`;
        this.el.style.setProperty("--actor-h", `${this.seatedHeight}px`);
      } else {
        this._setFrame(this.spriteUrl, false);
        this.el.style.setProperty("--actor-h", `${this.height}px`);
      }
    }

    setSeated(isSeated, facing = null) {
      this.seated = !!isSeated;
      if (facing !== null) this.facing = facing >= 0 ? 1 : -1;
      this.el.classList.toggle("is-seated", this.seated);
      this._restoreIdleFrame();
      this._syncTransform(0, 0, 1, 1);
    }

    setSelected(selected) {
      this.el.classList.toggle("is-selected", !!selected);
    }

    setVisible(visible) {
      this.el.style.opacity = visible ? "1" : "0";
      this.el.style.pointerEvents = visible ? "auto" : "none";
    }

    face(dir) {
      this.facing = dir >= 0 ? 1 : -1;
      this._syncTransform(0, 0, 1, 1);
    }

    stop() {
      if (this._animFrame) {
        cancelAnimationFrame(this._animFrame);
        this._animFrame = null;
      }
      if (this._subFrame) {
        cancelAnimationFrame(this._subFrame);
        this._subFrame = null;
      }
      if (this._actionTimer) {
        clearInterval(this._actionTimer);
        this._actionTimer = null;
      }
      this.el.classList.remove("is-walking");
      this._restoreIdleFrame();
      this._syncTransform(0, 0, 1, 1);
    }

    destroy() {
      this.stop();
      if (this._particleTimer) {
        clearInterval(this._particleTimer);
        this._particleTimer = null;
      }
      this.el.remove();
    }

    _syncTransform(hopY, tiltDeg, scaleX, scaleY) {
      this.el.style.transform = `translate3d(${this.x}px, ${this.y}px, 0)`;
      if (this.seated) {
        const tableZ = Math.round(this.stageEl.clientHeight * 0.765);
        this.el.style.zIndex = String(Math.max(10, tableZ - 6));
      } else {
        this.el.style.zIndex = String(Math.max(10, Math.round(this.y)));
      }
      const flip = this.facing;
      this.bodyEl.style.transform =
        `translate3d(0, ${hopY.toFixed(1)}px, 0) scaleX(${flip * scaleX}) scaleY(${scaleY}) rotate(${(tiltDeg * flip).toFixed(2)}deg)`;
      const shadowScale = Math.max(0.74, 1 - Math.abs(hopY) * 0.02);
      this.shadowEl.style.transform = `translate(-50%, -50%) scale(${shadowScale.toFixed(3)})`;
    }

    moveTo(targetX, targetY, durationMs = 680, optsOrCb = null) {
      this.stop();
      if (this.seated) this.setSeated(false);

      const opts =
        typeof optsOrCb === "function" ? { onArrive: optsOrCb } : optsOrCb || {};
      const onArrive = opts.onArrive || null;

      let frames = [];
      let defaultFrameMs = 115;
      if (opts.useAction && this.actionFrames.length) {
        frames = this.actionFrames;
        defaultFrameMs = 175;
      } else if (opts.run && this.runFrames.length) {
        frames = this.runFrames;
        defaultFrameMs = 88;
      } else if (this.walkFrames.length) {
        frames = this.walkFrames;
        defaultFrameMs = 115;
      }
      const frameMs = opts.frameMs || defaultFrameMs;

      const startX = this.x;
      const startY = this.y;
      const dx = targetX - startX;
      const dy = targetY - startY;
      const dist = Math.hypot(dx, dy);

      if (dist < 2) {
        this.x = targetX;
        this.y = targetY;
        this._syncTransform(0, 0, 1, 1);
        if (onArrive) onArrive();
        return Promise.resolve();
      }

      if (Math.abs(dx) > 4) {
        this.facing = dx >= 0 ? 1 : -1;
      }

      const reduced = prefersReducedMotion();
      const effectiveDur = reduced ? 60 : Math.max(240, durationMs);
      const hasSpriteCycle = frames.length > 0 && !reduced;

      this.el.classList.add("is-walking");
      const startTime = performance.now();
      const cycles = Math.max(2, Math.round(dist / 58));

      return new Promise((resolve) => {
        const step = (now) => {
          const elapsed = now - startTime;
          const rawT = Math.min(1, elapsed / effectiveDur);
          const t = easeOutCubic(rawT);
          this.x = startX + dx * t;
          this.y = startY + dy * t;

          if (reduced || rawT >= 1) {
            this._restoreIdleFrame();
            this._syncTransform(0, 0, 1, 1);
          } else if (hasSpriteCycle) {
            const idx = Math.floor(elapsed / frameMs) % frames.length;
            this._setFrame(frames[idx], true);
            const stepBounce = this.hover
              ? -5 - Math.sin((elapsed / 260) * Math.PI) * 5
              : -Math.abs(Math.sin((elapsed / frameMs) * Math.PI * 0.5)) * 3;
            this._syncTransform(stepBounce, 0, 1, 1);
          } else {
            const phase = rawT * cycles * Math.PI * 2;
            const hop = -Math.abs(Math.sin(phase)) * (this.hover ? 8 : 5);
            const tilt = this.hover ? 2 : Math.sin(phase) * 2.5;
            this._syncTransform(hop, tilt, 1, 1);
          }

          if (rawT < 1) {
            this._animFrame = requestAnimationFrame(step);
          } else {
            this._animFrame = null;
            this.el.classList.remove("is-walking");
            this._restoreIdleFrame();
            this._playLandingSquash();
            if (onArrive) onArrive();
            resolve();
          }
        };
        this._animFrame = requestAnimationFrame(step);
      });
    }

    playAction(sequence = "action", { loops = 3, frameMs = 150 } = {}) {
      this.stop();
      const frames =
        Array.isArray(sequence)
          ? sequence
          : sequence === "run" && this.runFrames.length
            ? this.runFrames
            : sequence === "walk" && this.walkFrames.length
              ? this.walkFrames
              : this.actionFrames.length
                ? this.actionFrames
                : this.walkFrames;

      if (!frames.length || prefersReducedMotion()) {
        this.shake(6, 280);
        return Promise.resolve();
      }

      const totalSteps = frames.length * Math.max(1, loops);
      let stepIdx = 0;
      this.el.classList.add("is-walking");
      this._setFrame(frames[0], true);

      return new Promise((resolve) => {
        this._actionTimer = setInterval(() => {
          stepIdx += 1;
          if (stepIdx >= totalSteps) {
            clearInterval(this._actionTimer);
            this._actionTimer = null;
            this.el.classList.remove("is-walking");
            this._restoreIdleFrame();
            this._syncTransform(0, 0, 1, 1);
            resolve();
            return;
          }
          this._setFrame(frames[stepIdx % frames.length], true);
          const lunge = stepIdx % 2 === 1 ? -3 : 0;
          this._syncTransform(lunge, 0, 1, 1);
        }, frameMs);
      });
    }

    _playLandingSquash() {
      if (prefersReducedMotion()) return;
      const start = performance.now();
      const dur = 160;
      const tick = (now) => {
        const t = Math.min(1, (now - start) / dur);
        const s = Math.sin(t * Math.PI);
        const sy = 1 - s * 0.065;
        const sx = 1 + s * 0.05;
        this._syncTransform(0, 0, sx, sy);
        if (t < 1) {
          this._subFrame = requestAnimationFrame(tick);
        } else {
          this._subFrame = null;
          this._syncTransform(0, 0, 1, 1);
        }
      };
      this._subFrame = requestAnimationFrame(tick);
    }

    shake(intensity = 5, durationMs = 360) {
      if (prefersReducedMotion()) return;
      if (this._subFrame) cancelAnimationFrame(this._subFrame);
      const start = performance.now();
      const step = (now) => {
        const t = Math.min(1, (now - start) / durationMs);
        const decay = 1 - t;
        const offsetX = Math.sin(now * 0.08) * intensity * decay;
        const tilt = Math.cos(now * 0.09) * (intensity * 1.1) * decay;
        this.bodyEl.style.transform =
          `translate3d(${offsetX.toFixed(1)}px, 0, 0) scaleX(${this.facing}) rotate(${tilt.toFixed(1)}deg)`;
        if (t < 1) {
          this._subFrame = requestAnimationFrame(step);
        } else {
          this._subFrame = null;
          this._syncTransform(0, 0, 1, 1);
        }
      };
      this._subFrame = requestAnimationFrame(step);
    }

    setMood(mood) {
      this.mood = mood;
      this.el.classList.remove("mood-happy", "mood-blushing", "mood-panicked", "mood-angry", "mood-sad");
      this.el.classList.add(`mood-${mood}`);
      if (this._particleTimer) {
        clearInterval(this._particleTimer);
        this._particleTimer = null;
      }

      if (mood === "blushing") {
        this.fxSlot.innerHTML = `<span class="mood-badge heart">♥</span>`;
        this._spawnFloatingParticle("♥", "#FB7185");
        this._particleTimer = setInterval(() => this._spawnFloatingParticle("♥", "#FB7185"), 950);
      } else if (mood === "panicked") {
        this.fxSlot.innerHTML = `<span class="mood-badge sweat">💧!</span>`;
        this._particleTimer = setInterval(() => this._spawnFloatingParticle("💧", "#38BDF8"), 1100);
      } else if (mood === "angry") {
        this.fxSlot.innerHTML = `<span class="mood-badge storm">⛈</span>`;
      } else if (mood === "sad") {
        this.fxSlot.innerHTML = `<span class="mood-badge gloom">...</span>`;
      } else {
        this.fxSlot.innerHTML = "";
      }
    }

    _spawnFloatingParticle(symbol, color) {
      if (prefersReducedMotion()) return;
      const p = document.createElement("span");
      p.className = "float-particle";
      p.textContent = symbol;
      p.style.color = color;
      p.style.left = `${(Math.random() * 28 - 14).toFixed(0)}px`;
      this.fxSlot.appendChild(p);
      setTimeout(() => p.remove(), 1100);
    }

    popText(text, tone = "coral") {
      const pop = document.createElement("div");
      pop.className = `comic-pop tone-${tone}`;
      pop.textContent = text;
      this.el.appendChild(pop);
      setTimeout(() => pop.remove(), 1150);
    }
  }

  function hashCode(str) {
    let h = 0;
    for (let i = 0; i < str.length; i++) {
      h = (h << 5) - h + str.charCodeAt(i);
      h |= 0;
    }
    return h;
  }

  global.StageAnimator = { StageActor };
})(window);
