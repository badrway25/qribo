/* =====================================================================
   LAB / V2 — Atrium Profondo · motion wire-up
     1. Chrome scroll state (vanilla, never fails)
     2. Reveal on view (vanilla IntersectionObserver — independent of
        Motion One so full-page screenshots and offline CDN never leave
        content invisible)
     3. Hero entrance + CTA shimmer + search console pulse (Motion One)
   Respects prefers-reduced-motion.
   ===================================================================== */

const REDUCE = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

if (!REDUCE) {
  document.documentElement.classList.add("atr-motion-ready");
}

/* ==================================================================== */
/* -2. MARQUEE — duplicate cards in the "Sélection du moment" track so  */
/*     the CSS keyframes loop seamlessly. Disabled on small viewports   */
/*     (CSS overrides to native swipe scroll-snap).                     */
/* ==================================================================== */
(function trendMarquee() {
  const marquee = document.querySelector('[data-atr-marquee]');
  if (!marquee) return;
  const track = marquee.querySelector('.atr-trend-track');
  if (!track) return;
  const originals = [...track.children];
  if (!originals.length) return;
  originals.forEach(card => {
    const clone = card.cloneNode(true);
    clone.setAttribute('aria-hidden', 'true');
    clone.tabIndex = -1;
    // strip data-atr-card hooks on clones to avoid double-binding parallax
    clone.removeAttribute('data-atr-card');
    track.appendChild(clone);
  });
})();

/* ==================================================================== */
/* -1. COUNTDOWN — live "dans X jours" on `[data-atr-countdown]`        */
/* ==================================================================== */
(function countdown() {
  const els = document.querySelectorAll('[data-atr-countdown]');
  if (!els.length) return;
  const fmt = (days) => {
    if (days < 0)  return "passé";
    if (days === 0) return "aujourd'hui";
    if (days === 1) return "demain";
    return `dans ${days} jours`;
  };
  const tick = () => {
    const now = new Date();
    const todayUTC = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
    els.forEach(el => {
      const target = el.getAttribute('data-atr-countdown'); // YYYY-MM-DD
      const [y, m, d] = target.split('-').map(Number);
      const tgt = Date.UTC(y, m - 1, d);
      const days = Math.round((tgt - todayUTC) / 86400000);
      el.textContent = fmt(days);
    });
  };
  tick();
  // Re-tick every minute in case the page stays open across midnight.
  setInterval(tick, 60_000);
})();

/* ==================================================================== */
/* -0.5. SECTION REVEAL — staged fade for [data-atr-reveal-section]     */
/* ==================================================================== */
(function sectionReveal() {
  const sections = document.querySelectorAll('[data-atr-reveal-section]');
  if (!sections.length) return;
  if (REDUCE || !("IntersectionObserver" in window)) {
    sections.forEach(s => s.classList.add('is-in'));
    return;
  }
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        e.target.classList.add('is-in');
        io.unobserve(e.target);
      }
    });
  }, { threshold: 0.18, rootMargin: '0px 0px -8% 0px' });
  sections.forEach(s => io.observe(s));
  setTimeout(() => sections.forEach(s => s.classList.add('is-in')), 1800);
})();

/* ==================================================================== */
/* 0. DROPDOWN CONTROLLER — vanilla, keyboard a11y, hidden input sync   */
/* ==================================================================== */
(function dropdowns() {
  const segs = document.querySelectorAll('[data-atr-dropdown]');
  if (!segs.length) return;

  /* Ensure only one dropdown is open at a time */
  const registry = [];

  function closeAllExcept(keepSeg) {
    registry.forEach(ctrl => { if (ctrl.seg !== keepSeg) ctrl.close(); });
  }

  class DropdownCtrl {
    constructor(seg) {
      this.seg    = seg;
      this.panel  = seg.querySelector('.atr-dropdown-panel');
      this.input  = seg.querySelector('input[type="hidden"]');
      this.value  = seg.querySelector('[data-atr-value]');
      this.items  = [...seg.querySelectorAll('.atr-dropdown-item')];
      this.open   = false;
      this.cursor = 0;
      this._bind();
    }
    _bind() {
      this.seg.addEventListener('click', (e) => {
        // ignore if the click came from inside an item
        if (e.target.closest('.atr-dropdown-item')) return;
        this.toggle();
      });
      this.seg.addEventListener('keydown', (e) => {
        if (!this.open && (e.key === 'Enter' || e.key === ' ' || e.key === 'ArrowDown')) {
          e.preventDefault(); this.show(); this.moveCursor(0); return;
        }
        if (this.open) this._handleKey(e);
      });
      this.items.forEach((item, i) => {
        item.addEventListener('click', (e) => { e.stopPropagation(); this.select(i); });
        item.addEventListener('mouseenter', () => this.moveCursor(i));
      });
      // click outside
      document.addEventListener('mousedown', (e) => {
        if (this.open && !this.seg.contains(e.target)) this.close();
      });
    }
    _handleKey(e) {
      if (e.key === 'Escape') { e.preventDefault(); this.close(); this.seg.focus(); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); this.moveCursor(Math.min(this.cursor + 1, this.items.length - 1)); }
      else if (e.key === 'ArrowUp')   { e.preventDefault(); this.moveCursor(Math.max(this.cursor - 1, 0)); }
      else if (e.key === 'Enter')     { e.preventDefault(); this.select(this.cursor); }
      else if (e.key === 'Home')      { e.preventDefault(); this.moveCursor(0); }
      else if (e.key === 'End')       { e.preventDefault(); this.moveCursor(this.items.length - 1); }
    }
    moveCursor(i) {
      this.items.forEach((it, idx) => it.classList.toggle('is-cursor', idx === i));
      this.cursor = i;
      const tgt = this.items[i];
      if (tgt) tgt.scrollIntoView({ block: 'nearest' });
    }
    toggle() { this.open ? this.close() : this.show(); }
    show() {
      if (this.open) return;
      closeAllExcept(this.seg);
      this.open = true;
      this.seg.setAttribute('aria-expanded', 'true');
      this.panel.setAttribute('data-open', 'true');
      this.cursor = Math.max(0, this.items.findIndex(it => it.getAttribute('aria-selected') === 'true'));
      this.moveCursor(this.cursor);
      // Motion One animate-in
      if (window.__atrMotion) {
        const { animate } = window.__atrMotion;
        animate(this.panel,
          { opacity: [0, 1], transform: ['translateY(8px) scale(0.96)', 'translateY(0) scale(1)'] },
          { duration: 0.28, easing: [0.16, 1, 0.3, 1] }
        );
      } else {
        this.panel.style.opacity = '1';
        this.panel.style.transform = 'translateY(0) scale(1)';
      }
    }
    close() {
      if (!this.open) return;
      this.open = false;
      this.seg.setAttribute('aria-expanded', 'false');
      this.items.forEach(it => it.classList.remove('is-cursor'));
      if (window.__atrMotion) {
        const { animate } = window.__atrMotion;
        animate(this.panel,
          { opacity: [1, 0], transform: ['translateY(0) scale(1)', 'translateY(8px) scale(0.96)'] },
          { duration: 0.18, easing: [0.7, 0, 0.84, 0] }
        ).finished.then(() => { this.panel.setAttribute('data-open', 'false'); });
      } else {
        this.panel.style.opacity = '0';
        this.panel.style.transform = 'translateY(8px) scale(0.96)';
        this.panel.setAttribute('data-open', 'false');
      }
    }
    select(i) {
      const item = this.items[i];
      if (!item) return;
      const v  = item.getAttribute('data-value') || '';
      const lb = item.querySelector('.atr-dropdown-item-label').textContent.trim();
      this.input.value = v;
      this.value.textContent = lb;
      this.items.forEach(it => it.setAttribute('aria-selected', 'false'));
      item.setAttribute('aria-selected', 'true');
      this.close();
      this.seg.focus();
    }
  }

  segs.forEach(seg => {
    seg.setAttribute('tabindex', '0');
    registry.push(new DropdownCtrl(seg));
  });
})();

/* -------- 1. chrome scroll ------------------------------------------- */
(function chromeScroll() {
  const chrome = document.querySelector("[data-atr-chrome]");
  if (!chrome) return;
  let ticking = false;
  const update = () => {
    chrome.classList.toggle("atr-chrome--scrolled", window.scrollY > 40);
    ticking = false;
  };
  window.addEventListener("scroll", () => {
    if (!ticking) {
      window.requestAnimationFrame(update);
      ticking = true;
    }
  }, { passive: true });
  update();
})();

/* -------- 2. reveal on view (vanilla IO) ----------------------------- */
(function revealOnView() {
  const els = document.querySelectorAll(".atr-reveal, [data-atr-reveal]");
  if (!els.length) return;
  if (REDUCE || !("IntersectionObserver" in window)) {
    els.forEach(el => el.classList.add("is-in"));
    return;
  }
  const io = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add("is-in");
        io.unobserve(entry.target);
      }
    });
  }, { threshold: 0.10, rootMargin: "0px 0px -6% 0px" });
  els.forEach(el => io.observe(el));

  /* Failsafe: reveal everything after 1.8s so fullpage screenshots and
     any rare IO no-op still render the content. */
  setTimeout(() => {
    els.forEach(el => el.classList.add("is-in"));
  }, 1800);
})();

/* -------- 3. Motion One — hero, CTAs, search pulse ------------------- */
if (!REDUCE) {
  import("https://esm.run/motion@10.18.0")
    .then((motion) => {
      /* Expose Motion One to other modules (dropdown, magnetic CTA, parallax) */
      window.__atrMotion = motion;
      const { animate, stagger, inView } = motion;

      /* HERO ENTRANCE — kicker + title + console + chipbar */
      const head    = document.querySelector('[data-atr-reveal="head"]');
      const console_= document.querySelector('[data-atr-reveal="console"]');
      const chips   = document.querySelector('[data-atr-reveal="chips"]');
      const chipEls = chips ? chips.querySelectorAll(".atr-chip") : [];
      const lattice = document.querySelector(".atr-hero-lattice");

      const hidden = [head, console_, chips].filter(Boolean);
      hidden.forEach(el => {
        el.style.opacity = "0";
        el.style.transform = "translateY(22px)";
      });
      chipEls.forEach(c => {
        c.style.opacity = "0";
        c.style.transform = "translateY(10px)";
      });

      const ease = [0.16, 1, 0.3, 1];

      if (head) {
        animate(head,
          { opacity: [0, 1], transform: ["translateY(22px)", "translateY(0)"] },
          { duration: 0.9, delay: 0.1, easing: ease }
        );
      }
      if (console_) {
        animate(console_,
          { opacity: [0, 1], transform: ["translateY(30px) scale(0.98)", "translateY(0) scale(1)"] },
          { duration: 1.05, delay: 0.35, easing: ease }
        );
      }
      if (chips) {
        animate(chips,
          { opacity: [0, 1], transform: ["translateY(16px)", "translateY(0)"] },
          { duration: 0.7, delay: 0.9, easing: ease }
        );
      }
      if (chipEls.length) {
        animate(chipEls,
          { opacity: [0, 1], transform: ["translateY(10px)", "translateY(0)"] },
          { duration: 0.5, delay: stagger(0.04, { start: 1.0 }), easing: ease }
        );
      }
      if (lattice) {
        animate(lattice,
          { opacity: [0, 0.10] },
          { duration: 1.8, delay: 0.3, easing: "ease-out" }
        );
      }

      /* Failsafe: clear inline hides in case anything no-ops */
      setTimeout(() => {
        [...hidden, ...chipEls].forEach(el => {
          if (!el) return;
          el.style.opacity = "";
          el.style.transform = "";
        });
      }, 2600);

      /* CTA SHIMMER — mount + re-run on view */
      document.querySelectorAll("[data-atr-shimmer]").forEach((cta, i) => {
        setTimeout(() => cta.classList.add("is-shimmer"), 1300 + i * 120);
        inView(cta, () => {
          cta.classList.remove("is-shimmer");
          void cta.offsetWidth;
          cta.classList.add("is-shimmer");
        }, { amount: 0.6 });
      });

      /* CTA MAGNETIC — cursor pulls the button toward it (0-5px range). */
      document.querySelectorAll("[data-atr-magnetic]").forEach(btn => {
        let hovering = false;
        btn.addEventListener("pointerenter", () => { hovering = true; });
        btn.addEventListener("pointerleave", () => {
          hovering = false;
          animate(btn, { transform: "translate(0, 0)" }, { duration: 0.55, easing: [0.16, 1, 0.3, 1] });
        });
        btn.addEventListener("pointermove", (e) => {
          if (!hovering) return;
          const r = btn.getBoundingClientRect();
          const dx = (e.clientX - (r.left + r.width / 2)) / (r.width / 2);
          const dy = (e.clientY - (r.top + r.height / 2)) / (r.height / 2);
          const max = 5; // px
          btn.style.transform = `translate(${dx * max}px, ${dy * max}px)`;
        });
      });

      /* CTA BREATHE — dolce pulse of the gold rim while idle. Auto-stops
         on pointer enter (the magnetic transform wins).                  */
      document.querySelectorAll("[data-atr-breathe]").forEach(btn => {
        inView(btn, () => { btn.classList.add("is-breathe"); }, { amount: 0.7 });
        btn.addEventListener("pointerenter", () => btn.classList.remove("is-breathe"));
        btn.addEventListener("pointerleave", () => { setTimeout(() => btn.classList.add("is-breathe"), 200); });
      });

      /* CARD POINTER PARALLAX — subtle ±4px image shift on trending cards.
         Plus a 2° tilt on pointer position. Light, premium, not gimmicky. */
      document.querySelectorAll(".atr-trend-card").forEach(card => {
        const img = card.querySelector(".atr-trend-media img");
        if (!img) return;
        let raf = null;
        card.addEventListener("pointermove", (e) => {
          if (raf) return;
          raf = requestAnimationFrame(() => {
            const r = card.getBoundingClientRect();
            const cx = (e.clientX - r.left) / r.width - 0.5;  // -0.5..0.5
            const cy = (e.clientY - r.top) / r.height - 0.5;
            img.style.transform = `scale(1.06) translate(${cx * -6}px, ${cy * -6}px)`;
            card.style.transform = `translateY(-3px) perspective(900px) rotateX(${cy * -1.6}deg) rotateY(${cx * 1.6}deg)`;
            raf = null;
          });
        });
        card.addEventListener("pointerleave", () => {
          img.style.transform = "";
          card.style.transform = "";
        });
      });

      /* SEARCH FOCUS — 3-layer premium state.
         (1) CSS drives the console lift + outer warm aura + filet
             illumination via `.is-focus-active` class.
         (2) Motion One runs a short lift-curve for a tactile feel on
             initial focus.
         The `is-focus-active` class persists while ANY segment is
         focused, so tabbing between them keeps the whole console lit. */
      const consoleEl = document.querySelector(".atr-console");
      const searchInputs = document.querySelectorAll(".atr-search-seg input, .atr-search-seg select");
      if (consoleEl && searchInputs.length) {
        searchInputs.forEach(inp => {
          inp.addEventListener("focus", () => {
            consoleEl.classList.add("is-focus-active");
            animate(consoleEl,
              { transform: ["translateY(0)", "translateY(-4px)", "translateY(-2px)"] },
              { duration: 0.5, easing: ease }
            );
          });
          inp.addEventListener("blur", () => {
            // Defer so focus-within is evaluated AFTER the tab target
            // gets focus. If no segment still holds focus, drop the class.
            setTimeout(() => {
              if (!consoleEl.querySelector(".atr-search-seg:focus-within")) {
                consoleEl.classList.remove("is-focus-active");
              }
            }, 0);
          });
        });
      }

    })
    .catch(() => {
      /* Motion One unavailable — strip inline hides so hero stays visible. */
      document.querySelectorAll(
        '[data-atr-reveal], .atr-chip'
      ).forEach(el => {
        el.style.opacity = "";
        el.style.transform = "";
      });
    });
}
