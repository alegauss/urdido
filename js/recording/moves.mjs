// How a recorded page moves (UR15), one driver for every recording: a visible pointer that a
// headless recording would leave out, a quick hand-like move to what is about to be used, and a
// slow, eased scroll so a page is read on the way down rather than jumped over. It was three
// copies (the Viglet Turing WordPress story and walkthrough, and the Viglet Shio promo's scenes),
// and the copies had drifted.
//
//   const moves = await storyMoves(page, { record, mark });  // before the first navigation
//   await moves.click(locator);             // move to it, ring, click
//   await moves.type(locator, "quilhara");  // move to it, click, type at a hand's pace
//   await moves.glide(locator);             // scroll slowly (the page, or its dialog) until it shows
//   await moves.scrollBy(900);              // scroll slowly by a distance
//
// With `record: false` nothing is drawn and nothing waits: a click is a click and typing fills
// the field, so the same steps run as a test. `mark(box)` hears the box of each element clicked or
// typed into, as the step starts, for a video to follow (a 9:16 crop, a push-in).

/**
 * Draws the pointer and rings it on a click. Runs in the page before its own scripts.
 */
function pointer() {
  // The browser's red spell-check underline reads, in a video, as the page marking the words
  // wrong. An input does not inherit spellcheck from the document in Edge, so each field is
  // turned off as it takes the focus, before a word is typed into it.
  document.addEventListener("focusin", (event) => {
    if ("spellcheck" in event.target) event.target.spellcheck = false;
  }, true);
  // The dot is moved by a transform on its own layer, never by left/top, so a move is drawn by
  // the compositor every frame without a layout. The ring inside it is what grows on a click.
  let place = null;
  window.addEventListener("DOMContentLoaded", () => {
    const dot = document.createElement("div");
    dot.setAttribute("aria-hidden", "true");
    dot.style.cssText = "position:fixed;z-index:2147483647;left:0;top:0;pointer-events:none;"
      + "will-change:transform;transform:translate3d(-40px,-40px,0)";
    const ring = document.createElement("div");
    ring.style.cssText = "width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;"
      + "background:rgba(232,93,4,.45);border:2px solid #E85D04;box-sizing:border-box;transition:transform .15s";
    dot.append(ring);
    document.body.append(dot);
    place = (x, y) => { dot.style.transform = `translate3d(${x}px,${y}px,0)`; };
    // Where the pointer was on the last page, so a navigation does not hide it until it moves.
    const last = window.__storyCursor;
    if (last) place(last.x, last.y);
    document.addEventListener("mousemove", (event) => place(event.clientX, event.clientY));
    document.addEventListener("mousedown", () => { ring.style.transform = "scale(1.8)"; });
    document.addEventListener("mouseup", () => { ring.style.transform = ""; });
  });
  // A hand's move, drawn by the page at its own frame rate: a minimum-jerk curve (quick away,
  // settling onto the target) along a slight arc, as a wrist moves. Driven from outside step by
  // step, each step waited on a round trip and the dot stuttered.
  window.__storyGlide = (from, to, ms) => new Promise((done) => {
    if (!place) { done(); return; }
    const dx = to.x - from.x, dy = to.y - from.y, bend = 0.12;
    const control = { x: from.x + dx / 2 - dy * bend, y: from.y + dy / 2 + dx * bend };
    const t0 = performance.now();
    const step = (now) => {
      const t = Math.min(1, (now - t0) / ms);
      const s = t * t * t * (10 - 15 * t + 6 * t * t), u = 1 - s;
      place(u * u * from.x + 2 * u * s * control.x + s * s * to.x, u * u * from.y + 2 * u * s * control.y + s * s * to.y);
      if (t < 1) window.requestAnimationFrame(step); else done();
    };
    window.requestAnimationFrame(step);
  });
}

/**
 * Lays each page out at a phone's width inside a larger, mobile-emulated viewport: the meta
 * viewport says how many CSS pixels wide the page is, and the browser scales that up to fill the
 * screen, so the recording is a phone's layout at the frame's full resolution. Runs in the page
 * before its own scripts.
 *
 * @param {number} width The layout width, in CSS pixels.
 */
function phoneLayout(width) {
  const content = `width=${width}, initial-scale=${window.innerWidth / width}`;
  const set = () => {
    let meta = document.querySelector('meta[name="viewport"]');
    if (!meta && document.head) {
      meta = document.createElement("meta");
      meta.name = "viewport";
      document.head.append(meta);
    }
    if (meta && meta.content !== content) meta.content = content;
  };
  // As soon as the page's own tag is parsed, before the first layout, and again if a script
  // writes it back.
  new window.MutationObserver(set).observe(document, {
    childList: true, subtree: true, attributes: true, attributeFilter: ["content"],
  });
}

/**
 * Every page of this visit laid out at `width` CSS pixels, scaled up to the viewport.
 *
 * @param {import('playwright').Page} page  The visit, before its first navigation.
 * @param {number}                    width The layout width.
 */
export const layoutAt = (page, width) => page.addInitScript(phoneLayout, width);

/** A slow scroll by `distance` px, eased at both ends: about 200 px a second, 3 to 12 s. */
async function scrollByEased(page, distance, given = 0) {
  await page.evaluate(([dist, givenMs]) => new Promise((done) => {
    const from = window.scrollY;
    const target = Math.max(0, Math.min(from + dist, document.documentElement.scrollHeight - window.innerHeight));
    const d = target - from;
    const ms = givenMs || Math.min(12000, Math.max(3000, (Math.abs(d) / 200) * 1000));
    const t0 = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - t0) / ms);
      const eased = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
      window.scrollTo({ top: from + d * eased, behavior: "instant" });
      if (k < 1) window.requestAnimationFrame(step); else done();
    };
    window.requestAnimationFrame(step);
  }), [distance, given]);
}

/**
 * The moves of one visit.
 *
 * @param {import('playwright').Page} page            The visit, before its first navigation.
 * @param {Object}                    options
 * @param {boolean}                   options.record  Draw and pace the moves; false runs the
 *                                                    same steps as a test, at once.
 * @param {function(Object): void}    options.mark    Hears each clicked or typed-into element's
 *                                                    box, as the step starts.
 */
export async function storyMoves(page, { record = true, mark = null } = {}) {
  if (record) await page.addInitScript(pointer);
  let cursor = { x: 960, y: 540 };

  const marked = async (locator) => {
    if (!mark) return;
    const box = await locator.boundingBox().catch(() => null);
    if (box) mark(box);
  };

  /**
   * Scroll slowly until the element sits in view. What scrolls is what holds the element: a
   * dialog's own body when it is in one, else the page, so a modal is read on the way down and
   * the page behind it stays still. It shows all of the element where it fits, and its top where
   * it does not; with `bottom`, its bottom edge, however tall it is. With `ifHidden`, nothing
   * moves when the element is already in view. `ms` paces the scroll to a length (a line's end),
   * between 3 and 20 s.
   */
  const glide = async (locator, { ifHidden = false, bottom = false, ms = 0 } = {}) => {
    if (!record) return;
    await locator.evaluate((el, [hiddenOnly, toBottom, given]) => {
      let holder = el.parentElement;
      while (holder && holder !== document.body && holder !== document.documentElement) {
        const o = getComputedStyle(holder).overflowY;
        if ((o === "auto" || o === "scroll" || o === "overlay") && holder.scrollHeight > holder.clientHeight + 1) break;
        holder = holder.parentElement;
      }
      const inner = holder && holder !== document.body && holder !== document.documentElement ? holder : null;
      const box = el.getBoundingClientRect();
      const view = inner ? inner.getBoundingClientRect() : { top: 0, bottom: window.innerHeight };
      if (hiddenOnly && box.top >= view.top && box.bottom <= view.bottom) return null;
      const room = inner ? 24 : 160;
      const below = box.bottom - view.bottom + room;
      const distance = toBottom ? below
        : box.top < view.top ? box.top - view.top - 24
        : Math.min(below, box.top - view.top - 24);
      if (Math.abs(distance) <= 4) return null;
      const from = inner ? inner.scrollTop : window.scrollY;
      const most = inner ? inner.scrollHeight - inner.clientHeight
        : document.documentElement.scrollHeight - window.innerHeight;
      const d = Math.max(0, Math.min(from + distance, most)) - from;
      const length = given ? Math.min(20000, Math.max(3000, given))
        : Math.min(12000, Math.max(inner ? 1200 : 3000, (Math.abs(d) / 200) * 1000));
      const to = (y) => (inner ? (inner.scrollTop = y) : window.scrollTo({ top: y, behavior: "instant" }));
      return new Promise((done) => {
        const t0 = performance.now();
        const step = (t) => {
          const k = Math.min(1, (t - t0) / length);
          to(from + d * (k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2));
          if (k < 1) window.requestAnimationFrame(step); else done(null);
        };
        window.requestAnimationFrame(step);
      });
    }, [ifHidden, bottom, ms]);
  };

  /** The pointer moved to a control before it is used, so the eye follows it there. */
  const reach = async (locator) => {
    if (!record) return;
    await locator.waitFor({ state: "visible" });
    // Out of view (of the page, or of the dialog it sits in): brought in slowly first, so the
    // click never makes its holder jump.
    await glide(locator, { ifHidden: true });
    const box = await locator.boundingBox();
    if (!box) return;
    const to = { x: box.x + box.width / 2, y: box.y + box.height / 2 };
    // Its length grows with the distance, as a hand's does.
    const ms = Math.min(900, Math.max(350, 250 + Math.hypot(to.x - cursor.x, to.y - cursor.y) * 0.45));
    await page.evaluate(([from, target, length]) => window.__storyGlide?.(from, target, length), [cursor, to, ms]);
    await page.mouse.move(to.x, to.y);
    cursor = to;
    await page.evaluate((c) => { window.__storyCursor = c; }, cursor);
    // A beat on the target before the click, as a hand settles.
    await page.waitForTimeout(150);
  };

  return {
    glide,
    reach,
    scrollBy: (distance, ms = 0) => (record ? scrollByEased(page, distance, ms) : undefined),
    click: async (locator) => {
      await marked(locator);
      await reach(locator);
      await locator.click();
    },
    // `delay` is the hand's pace per key; a field the viewer cannot read (a password's dots) can
    // go faster. Not recording, the field is filled at once.
    type: async (locator, text, { delay = 120 } = {}) => {
      await marked(locator);
      if (!record) return locator.fill(text);
      await reach(locator);
      await locator.click();
      await locator.fill("");
      await locator.pressSequentially(text, { delay });
    },
    /** Park the pointer somewhere neutral, quickly, as a hand rests. */
    rest: async (x = 1500, y = 900) => {
      if (!record) return;
      const to = { x, y };
      await page.evaluate(([from, target]) => window.__storyGlide?.(from, target, 500), [cursor, to]);
      await page.mouse.move(x, y);
      cursor = to;
    },
  };
}
