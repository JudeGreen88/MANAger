// Native Streamlit controls commit each vote after the card exits.
{
  const card = document.querySelector(".st-key-taste-card [data-recipe-card]");
  if (card && card.dataset.swipeReady !== "true") {
    card.dataset.swipeReady = "true";
    const stack = card.closest("[data-taste-stack]");
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const controls = {
      like: ".st-key-taste-like button",
      dislike: ".st-key-taste-dislike button",
      skip: ".st-key-taste-skip button",
    };
    let gesture = null;
    let submitted = false;
    let forwarding = false;

    document.manaTasteActions?.abort();
    document.manaTasteActions = new AbortController();
    if (document.documentElement.dataset.restoreTasteFocus === "true") {
      delete document.documentElement.dataset.restoreTasteFocus;
      card.focus({ preventScroll: true });
    }

    const translate = (x, y, tilt, strength) => {
      card.style.setProperty("--swipe-x", x + "px");
      card.style.setProperty("--swipe-y", y + "px");
      card.style.setProperty("--swipe-tilt", tilt + "deg");
      stack.style.setProperty("--swipe-strength", strength);
    };

    const reset = () => {
      gesture = null;
      if (submitted) return;
      delete card.dataset.dragging;
      delete card.dataset.choice;
      translate(0, 0, 0, 0);
    };

    const submit = (choice, restoreFocus) => {
      const button = document.querySelector(controls[choice]);
      if (submitted || !button || button.disabled) return;
      submitted = true;
      gesture = null;
      delete card.dataset.dragging;
      card.dataset.choice = choice;
      card.dataset.exiting = "true";
      if (restoreFocus) document.documentElement.dataset.restoreTasteFocus = "true";

      const side = choice === "like" ? 1 : -1;
      const distance = (stack.clientWidth + 92) * side;
      translate(choice === "skip" ? 0 : distance, choice === "skip" ? -28 : 22,
        choice === "skip" ? 0 : 18 * side, 1);
      const commit = () => {
        if (!card.isConnected || !button.isConnected) {
          delete document.documentElement.dataset.restoreTasteFocus;
          return;
        }
        forwarding = true;
        button.click();
        forwarding = false;
      };
      if (motion.matches) commit();
      else window.setTimeout(commit, 225);
    };

    document.addEventListener("click", event => {
      if (forwarding || !card.isConnected) return;
      const choice = Object.keys(controls).find(key => event.target.closest?.(controls[key]));
      if (!choice) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      submit(choice, event.detail === 0);
    }, { capture: true, signal: document.manaTasteActions.signal });

    card.addEventListener("pointerdown", event => {
      if (!event.isPrimary || event.button !== 0 || submitted) return;
      gesture = {
        id: event.pointerId,
        x: event.clientX,
        y: event.clientY,
        threshold: Math.max(48, Math.min(96, card.clientWidth * 0.2)),
        axis: null,
      };
      card.setPointerCapture(event.pointerId);
    });
    card.addEventListener("pointermove", event => {
      if (gesture?.id !== event.pointerId) return;
      const x = event.clientX - gesture.x;
      const y = event.clientY - gesture.y;
      if (!gesture.axis && Math.max(Math.abs(x), Math.abs(y)) > 8) {
        gesture.axis = Math.abs(x) > Math.abs(y) ? "x" : "y";
      }
      if (gesture.axis !== "x") return;
      card.dataset.dragging = "true";
      card.dataset.choice = x > 0 ? "like" : "dislike";
      const strength = Math.min(1, Math.abs(x) / gesture.threshold);
      const tilt = Math.max(-15, Math.min(15, x / 12));
      translate(x, y * .22, tilt, strength);
    });
    card.addEventListener("pointerup", event => {
      if (gesture?.id !== event.pointerId) return;
      const x = event.clientX - gesture.x;
      const y = event.clientY - gesture.y;
      if (gesture.axis !== "y" && Math.abs(x) >= gesture.threshold && Math.abs(x) > 1.35 * Math.abs(y)) {
        submit(x > 0 ? "like" : "dislike", false);
      } else {
        reset();
      }
    });
    card.addEventListener("pointercancel", reset);
    card.addEventListener("lostpointercapture", reset);
    card.addEventListener("keydown", event => {
      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
      event.preventDefault();
      if (!event.repeat) submit(event.key === "ArrowRight" ? "like" : "dislike", true);
    });
  }
}
