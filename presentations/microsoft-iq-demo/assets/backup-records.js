(function () {
  "use strict";

  var dock = document.getElementById("ig-backup-dock");
  var openBtn = document.getElementById("ig-backup-open");
  var dialog = document.getElementById("ig-backup-dialog");
  if (!dock || !openBtn || !dialog) return;

  var tabs = Array.prototype.slice.call(dialog.querySelectorAll("[data-backup-tab]"));
  var panels = Array.prototype.slice.call(dialog.querySelectorAll("[data-backup-panel]"));
  var closeBtns = Array.prototype.slice.call(dialog.querySelectorAll("[data-backup-close]"));
  var agentSubEl = document.getElementById("ig-backup-agent-sub");
  var panelPillEl = document.getElementById("ig-backup-panel-pill");
  var topbarV4El = document.getElementById("ig-backup-topbar-v4");
  var activeRung = "v0";
  var lastSlideId = "";

  var channel = null;
  try {
    if (typeof BroadcastChannel === "function") {
      channel = new BroadcastChannel("miq-karel-2026");
    }
  } catch (_) {
    channel = null;
  }

  function currentSlide() {
    return document.querySelector(".deck-stage .slide[data-current]") ||
      document.querySelector(".deck-stage .slide");
  }

  function selectRung(rung) {
    if (!rung) return;
    activeRung = rung;
    tabs.forEach(function (btn) {
      var match = btn.getAttribute("data-backup-tab") === rung;
      btn.setAttribute("aria-selected", match ? "true" : "false");
      btn.tabIndex = match ? 0 : -1;
      if (match && agentSubEl) {
        var sub = btn.getAttribute("data-agent-sub");
        if (sub) agentSubEl.textContent = sub;
      }
    });
    if (panelPillEl) {
      panelPillEl.textContent = rung === "v4" ? "Panel Karel (v4 \u00b7 BACKUP)" : "Panel Karel (" + rung + ")";
    }
    if (topbarV4El) {
      topbarV4El.hidden = rung !== "v4";
    }
    panels.forEach(function (panel) {
      var match = panel.getAttribute("data-backup-panel") === rung;
      panel.hidden = !match;
      if (match) {
        var scroller = panel.querySelector(".ig-backup-scroll");
        if (scroller) scroller.scrollTop = 0;
      }
    });
  }

  function syncDockWithSlide() {
    var slide = currentSlide();
    if (!slide) return;
    var rung = slide.getAttribute("data-backup-rung") || "";
    if (rung === "v4") {
      openBtn.textContent = "BACKUP v4 \u2014 prim\u00e1rn\u011b \u017eiv\u011b (B)";
      openBtn.setAttribute("data-backup-variant", "v4");
    } else if (rung) {
      openBtn.textContent = "Z\u00e1lo\u017en\u00ed z\u00e1znam " + rung + " (B)";
      openBtn.setAttribute("data-backup-variant", "stage");
    } else {
      openBtn.textContent = "Z\u00e1znamy v0\u2013v4 (B)";
      openBtn.setAttribute("data-backup-variant", "neutral");
    }
    if (slide.id && slide.id !== lastSlideId) {
      lastSlideId = slide.id;
      var msg = { type: "miq-slide-changed", slideId: slide.id, rung: rung };
      try {
        if (channel) channel.postMessage(msg);
      } catch (_) {}
      try {
        if (window.opener && !window.opener.closed) {
          window.opener.postMessage(msg, "*");
        }
      } catch (_) {}
    }
  }

  function openBackup(preferredRung) {
    var slide = currentSlide();
    var target = preferredRung || (slide && slide.getAttribute("data-backup-rung")) || activeRung || "v0";
    selectRung(target);
    if (!dialog.open) {
      if (typeof dialog.showModal === "function") {
        dialog.showModal();
      } else {
        dialog.setAttribute("open", "");
      }
    }
    var activeTab = dialog.querySelector('[data-backup-tab="' + activeRung + '"]');
    if (activeTab) {
      try {
        activeTab.focus({ preventScroll: true });
      } catch (_) {
        activeTab.focus();
      }
    }
  }

  function closeBackup() {
    if (!dialog.open && !dialog.hasAttribute("open")) return;
    if (typeof dialog.close === "function" && dialog.open) {
      dialog.close();
    } else {
      dialog.removeAttribute("open");
    }
  }

  function restoreSlideFocus() {
    var slide = currentSlide();
    if (!slide) return;
    if (!slide.hasAttribute("tabindex")) {
      slide.setAttribute("tabindex", "-1");
    }
    try {
      slide.focus({ preventScroll: true });
    } catch (_) {
      slide.focus();
    }
  }

  openBtn.addEventListener("click", function () {
    if (dialog.open) {
      closeBackup();
    } else {
      openBackup();
    }
  });

  closeBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      closeBackup();
    });
  });

  dialog.addEventListener("click", function (e) {
    if (e.target === dialog) {
      closeBackup();
    }
  });

  dialog.addEventListener("close", function () {
    restoreSlideFocus();
  });

  tabs.forEach(function (btn, idx) {
    btn.addEventListener("click", function () {
      selectRung(btn.getAttribute("data-backup-tab"));
    });
    btn.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
        e.preventDefault();
        e.stopPropagation();
        var delta = e.key === "ArrowRight" ? 1 : -1;
        var next = tabs[(idx + delta + tabs.length) % tabs.length];
        if (next) {
          selectRung(next.getAttribute("data-backup-tab"));
          next.focus();
        }
      }
    });
  });

  dialog.addEventListener("keydown", function (e) {
    var deckKeys = [
      "ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown",
      "PageUp", "PageDown", "Home", "End", " ", "o", "O", "f", "F"
    ];
    if (deckKeys.indexOf(e.key) !== -1) {
      e.stopPropagation();
    }
  });

  window.addEventListener(
    "keydown",
    function (e) {
      var target = e.target;
      var editable = target && (
        target.tagName === "INPUT" ||
        target.tagName === "TEXTAREA" ||
        target.tagName === "SELECT" ||
        target.isContentEditable
      );
      if (dialog.open) {
        if (e.key === "Escape") {
          e.preventDefault();
          e.stopPropagation();
          closeBackup();
          return;
        }
        if ((e.key === "b" || e.key === "B") && !editable && !e.ctrlKey && !e.metaKey && !e.altKey) {
          e.preventDefault();
          e.stopPropagation();
          closeBackup();
          return;
        }
        return;
      }
      if (document.querySelector("dialog[open]")) {
        return;
      }
      if ((e.key === "b" || e.key === "B") && !editable && !e.ctrlKey && !e.metaKey && !e.altKey) {
        e.preventDefault();
        openBackup();
      }
    },
    true
  );

  function sendAck(reqId) {
    var cur = currentSlide();
    var ack = {
      type: "miq-ack",
      reqId: reqId || "",
      slideId: cur ? cur.id : "",
      rung: activeRung
    };
    try {
      if (channel) channel.postMessage(ack);
    } catch (_) {}
  }

  function handleRemoteCommand(data) {
    if (!data || typeof data !== "object") return;
    if (data.type === "miq-ping") {
      var cur = currentSlide();
      var pong = {
        type: "miq-pong",
        slideId: cur ? cur.id : "",
        rung: cur ? (cur.getAttribute("data-backup-rung") || "") : ""
      };
      try {
        if (channel) channel.postMessage(pong);
      } catch (_) {}
      return;
    }
    if ((data.type === "miq-open-backup" || data.type === "miq-open-backup-record") && typeof data.rung === "string") {
      if (data.slideId && window.location.hash !== "#" + data.slideId) {
        window.location.hash = "#" + data.slideId;
      }
      openBackup(data.rung);
      sendAck(data.reqId);
    } else if (data.type === "miq-close-backup" || data.type === "miq-close-backup-record") {
      closeBackup();
      sendAck(data.reqId);
    } else if (data.type === "miq-goto-slide" && typeof data.slideId === "string") {
      closeBackup();
      if (window.location.hash !== "#" + data.slideId) {
        window.location.hash = "#" + data.slideId;
      }
      sendAck(data.reqId);
    }
  }

  window.addEventListener("message", function (e) {
    handleRemoteCommand(e.data);
  });
  if (channel) {
    channel.addEventListener("message", function (e) {
      handleRemoteCommand(e.data);
    });
  }

  window.addEventListener("beforeprint", closeBackup);
  var rootObs = new MutationObserver(function () {
    if (document.documentElement.hasAttribute("data-print")) {
      closeBackup();
    }
  });
  rootObs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-print"] });

  var stage = document.querySelector(".deck-stage");
  if (stage) {
    var stageObs = new MutationObserver(syncDockWithSlide);
    stageObs.observe(stage, { subtree: true, attributes: true, attributeFilter: ["data-current"] });
  }
  window.addEventListener("hashchange", syncDockWithSlide);
  syncDockWithSlide();
})();
