/**
 * 2D Comic Sprite Renderer for Hypergamy Dating Games.
 * Uses the sliced hand-illustrated PNG sprites + crisp reaction bubbles & VIP star auras.
 */

(function (global) {
  function getReactionOverlay(expression) {
    if (expression === "blushing") {
      return `
        <svg class="fx-overlay" viewBox="0 0 44 44" aria-hidden="true">
          <path d="M12 22 C12 16 19 14 22 19 C25 14 32 16 32 22 C32 29 22 36 22 36 C22 36 12 29 12 22 Z"
                fill="#FB7185" stroke="#141413" stroke-width="2.2"/>
          <path d="M30 10 C30 7 34 6 36 9 C38 6 42 7 42 10 C42 14 36 18 36 18 C36 18 30 14 30 10 Z"
                fill="#F43F5E" stroke="#141413" stroke-width="1.8"/>
        </svg>`;
    }
    if (expression === "panicked") {
      return `
        <svg class="fx-overlay" viewBox="0 0 44 44" aria-hidden="true">
          <path d="M18 8 C18 8 27 20 27 26 A9 9 0 1 1 9 26 C9 20 18 8 18 8 Z"
                fill="#38BDF8" stroke="#141413" stroke-width="2.2"/>
          <circle cx="34" cy="14" r="8" fill="#FEF3C7" stroke="#141413" stroke-width="2"/>
          <text x="34" y="18" text-anchor="middle" font-size="11" font-weight="800" fill="#DC2626">!</text>
        </svg>`;
    }
    if (expression === "angry") {
      return `
        <svg class="fx-overlay" viewBox="0 0 48 44" aria-hidden="true">
          <path d="M10 24 A7 7 0 0 1 16 12 A9 9 0 0 1 32 14 A6 6 0 0 1 36 25 Z"
                fill="#64748B" stroke="#141413" stroke-width="2.2"/>
          <path d="M24 25 L19 33 L25 33 L21 41" fill="none" stroke="#FACC15" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>`;
    }
    if (expression === "sad") {
      return `
        <svg class="fx-overlay" viewBox="0 0 44 44" aria-hidden="true">
          <rect x="6" y="10" width="32" height="22" rx="11" fill="#E0F2FE" stroke="#141413" stroke-width="2.2"/>
          <circle cx="15" cy="21" r="2.2" fill="#334155"/>
          <circle cx="22" cy="21" r="2.2" fill="#334155"/>
          <circle cx="29" cy="21" r="2.2" fill="#334155"/>
        </svg>`;
    }
    return "";
  }

  function renderCharacterSprite(char, opts = {}) {
    const height = opts.height || 168;
    const expression = opts.expression || "happy";
    const src = char.sprite_url || "/static/sprites/man_reg_0.png";
    const starGlow = char.is_star
      ? `<div class="vip-aura" aria-hidden="true"></div>`
      : "";
    const fx = getReactionOverlay(expression);
    const moodClass = `mood-${expression}`;

    return `
      <div class="sprite-stage ${char.is_star ? 'is-vip' : ''} ${moodClass}" style="height:${height}px">
        ${starGlow}
        <div class="floor-shadow" aria-hidden="true"></div>
        <img class="char-sprite" src="${src}" alt="${char.name}" />
        ${fx}
      </div>`;
  }

  function renderSpecialSprite(sp, height = 168) {
    const src = sp.sprite_url || `/static/sprites/special_${sp.id}.png`;
    return `
      <div class="sprite-stage" style="height:${height}px">
        <div class="floor-shadow" aria-hidden="true"></div>
        <img class="char-sprite" src="${src}" alt="${sp.name}" />
      </div>`;
  }

  global.CharacterRenderer = {
    renderCharacterSprite,
    renderSpecialSprite,
  };
})(window);
