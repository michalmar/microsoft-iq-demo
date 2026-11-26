(() => {
  "use strict";

  const state = {
    loading: true,
    authenticated: false,
    loginConfigured: false,
    authMode: "entra",
    csrfToken: "",
    user: null,
    authError: new URLSearchParams(window.location.search).get("auth_error") || "",
    portal: null,
    agentsProbe: null,
    activeNav: "overview",
    chatOpen: true,
    chatExpanded: false,
    selectedVersion: "v0",
    conversations: {},
    activeRuns: {},
    drafts: { v0: "", v1: "", v2: "", v3: "", v4: "" },
    failedPrompts: {},
    submittingVersion: "",
    uiError: "",
    pollTimer: null,
    pollInFlight: false,
    clockTimer: null,
    teamsAccess: null,
    teamsPreview: null,
    teamsSending: false,
  };

  const NAV_ITEMS = [
    { id: "overview", label: "Přehled provozu" },
    { id: "warehouses", label: "Sklady a zásoby" },
    { id: "suppliers", label: "Nákup a dodavatelé" },
    { id: "orders", label: "Zákaznické zakázky" },
  ];

  const STATUS_LABELS = {
    queued: "Čekám na zahájení v Microsoft Foundry",
    in_progress: "Karel připravuje odpověď",
    denying_write_action: "Zamítám zápisovou akci (režim pouze pro čtení)",
    completed: "Odpověď dokončena",
    failed: "Běh skončil chybou",
    incomplete: "Běh byl ukončen před dokončením",
  };

  const PROGRESS_ICONS = {
    mail:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 6 9 7 9-7"/></svg>',
    warehouse:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 9.5 12 4l9 5.5V20H3V9.5Z"/><path d="M7 20v-7h10v7"/><path d="M7 16.5h10"/></svg>',
    database:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.66 3.58 3 8 3s8-1.34 8-3V5"/><path d="M4 12c0 1.66 3.58 3 8 3s8-1.34 8-3"/></svg>',
    orders:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4.5h6"/><path d="M8.5 10h7"/><path d="M8.5 14h7"/><path d="M8.5 18h4.5"/></svg>',
    truck:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 6h12v10H2z"/><path d="M14 9h4l3 3.5V16h-7z"/><circle cx="6.5" cy="17.5" r="2"/><circle cx="17.5" cy="17.5" r="2"/></svg>',
    document:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/><path d="M9 13h6"/><path d="M9 17h4.5"/></svg>',
    globe:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3.6 9h16.8"/><path d="M3.6 15h16.8"/><path d="M12 3a14.5 14.5 0 0 0 0 18"/><path d="M12 3a14.5 14.5 0 0 1 0 18"/></svg>',
    collaboration:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17.5 3.5 20V6.5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H7Z"/><path d="M17.5 9.5H19a2 2 0 0 1 2 2V20l-3-2h-5.5a2 2 0 0 1-2-1.5"/></svg>',
    calendar:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M8 3.5v3"/><path d="M16 3.5v3"/><path d="M3.5 9.5h17"/></svg>',
    plug:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 3v5"/><path d="M15 3v5"/><path d="M6 8h12v3a6 6 0 0 1-6 6v4"/><path d="M12 17v4"/></svg>',
    shield:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3 5 6v6c0 4.5 3 7.8 7 9 4-1.2 7-4.5 7-9V6l-7-3Z"/><path d="m9.5 12 1.8 1.8 3.5-3.6"/></svg>',
    spark:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m12 3 2.1 5.9L20 11l-5.9 2.1L12 19l-2.1-5.9L4 11l5.9-2.1L12 3Z"/></svg>',
    clock:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 1.8"/></svg>',
    check:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12.5 4.2 4.2L19 7"/></svg>',
    alert:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 8v4.5"/><path d="M12 16h.01"/></svg>',
    wrench:
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L4 17l3 3 5.3-5.3a4 4 0 0 0 5.4-5.4l-2.3 2.3-2.4-2.4 1.7-2.9Z"/></svg>',
  };

  function iconSvg(name) {
    return PROGRESS_ICONS[name] || PROGRESS_ICONS.spark;
  }

  const TOOL_LABELS = {
    fabric_iq: "📊 Fabric IQ",
    foundry_iq: "📚 Foundry IQ",
    web_iq: "🌐 Web IQ",
    work_iq: "👥 Work IQ",
    web_search: "🌐 Web IQ",
  };

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeHttpUrl(raw) {
    try {
      const parsed = new URL(String(raw || "").trim());
      if (parsed.protocol === "http:" || parsed.protocol === "https:") {
        return parsed.toString();
      }
    } catch (_) {
      // Ignore malformed URLs
    }
    return "";
  }

  function formatInlineMarkdown(escapedLine) {
    const codeTokens = [];
    let text = escapedLine.replace(/`([^`]+)`/g, (_, code) => {
      const idx = codeTokens.push(`<code>${code}</code>`) - 1;
      return `\u0000CODE${idx}\u0000`;
    });

    const linkTokens = [];
    text = text.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label, rawHref) => {
      const unescapedHref = rawHref.replace(/&amp;/g, "&");
      const valid = safeHttpUrl(unescapedHref);
      const rendered = valid
        ? `<a href="${escapeHtml(valid)}" target="_blank" rel="noopener noreferrer">${label}</a>`
        : label;
      const idx = linkTokens.push(rendered) - 1;
      return `\u0000LINK${idx}\u0000`;
    });

    text = text.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    text = text.replace(/(^|[\s(])\*([^*\n]+)\*(?=[\s).,;:!?]|$)/g, "$1<em>$2</em>");

    text = text.replace(/\u0000LINK(\d+)\u0000/g, (_, idx) => linkTokens[Number(idx)] || "");
    text = text.replace(/\u0000CODE(\d+)\u0000/g, (_, idx) => codeTokens[Number(idx)] || "");
    return text;
  }

  function splitTableRow(line) {
    const trimmed = line.trim().replace(/^\|/, "").replace(/\|$/, "");
    return trimmed.split("|").map((cell) => cell.trim());
  }

  function isTableDivider(line) {
    const trimmed = line.trim();
    if (!trimmed.includes("|") || !trimmed.includes("-")) return false;
    return /^\|?[\s:-]+(\|[\s:-]+)+\|?$/.test(trimmed);
  }

  function renderSanitizedMarkdown(rawText) {
    const normalized = String(rawText ?? "").replace(/\r\n/g, "\n");
    const lines = normalized.split("\n");
    const blocks = [];
    let i = 0;

    while (i < lines.length) {
      const line = lines[i];
      const trimmed = line.trim();

      if (!trimmed) {
        i += 1;
        continue;
      }

      if (trimmed.startsWith("```")) {
        const codeLines = [];
        i += 1;
        while (i < lines.length && !lines[i].trim().startsWith("```")) {
          codeLines.push(escapeHtml(lines[i]));
          i += 1;
        }
        if (i < lines.length) i += 1;
        blocks.push(`<pre><code>${codeLines.join("\n")}</code></pre>`);
        continue;
      }

      if (/^---+$/.test(trimmed) || /^\*\*\*+$/.test(trimmed)) {
        blocks.push("<hr>");
        i += 1;
        continue;
      }

      const headingMatch = trimmed.match(/^(#{1,4})\s+(.+)$/);
      if (headingMatch) {
        const level = headingMatch[1].length;
        blocks.push(`<h${level}>${formatInlineMarkdown(escapeHtml(headingMatch[2]))}</h${level}>`);
        i += 1;
        continue;
      }

      if (
        trimmed.includes("|") &&
        i + 1 < lines.length &&
        isTableDivider(lines[i + 1])
      ) {
        const headers = splitTableRow(lines[i]);
        i += 2;
        const rows = [];
        while (i < lines.length && lines[i].trim().includes("|") && lines[i].trim() !== "") {
          rows.push(splitTableRow(lines[i]));
          i += 1;
        }
        const thead = `<thead><tr>${headers
          .map((h) => `<th>${formatInlineMarkdown(escapeHtml(h))}</th>`)
          .join("")}</tr></thead>`;
        const tbody = `<tbody>${rows
          .map(
            (row) =>
              `<tr>${headers
                .map((_, colIdx) => `<td>${formatInlineMarkdown(escapeHtml(row[colIdx] ?? ""))}</td>`)
                .join("")}</tr>`
          )
          .join("")}</tbody>`;
        blocks.push(`<div class="md-table-wrap"><table>${thead}${tbody}</table></div>`);
        continue;
      }

      if (trimmed.startsWith(">")) {
        const quoteLines = [];
        while (i < lines.length && lines[i].trim().startsWith(">")) {
          quoteLines.push(formatInlineMarkdown(escapeHtml(lines[i].trim().replace(/^>\s?/, ""))));
          i += 1;
        }
        blocks.push(`<blockquote>${quoteLines.join("<br>")}</blockquote>`);
        continue;
      }

      if (/^[-*•]\s+/.test(trimmed)) {
        const items = [];
        while (i < lines.length && /^[-*•]\s+/.test(lines[i].trim())) {
          const itemText = lines[i].trim().replace(/^[-*•]\s+/, "");
          items.push(`<li>${formatInlineMarkdown(escapeHtml(itemText))}</li>`);
          i += 1;
        }
        blocks.push(`<ul>${items.join("")}</ul>`);
        continue;
      }

      if (/^\d+[.)]\s+/.test(trimmed)) {
        const startNum = parseInt(trimmed, 10) || 1;
        const items = [];
        while (i < lines.length && /^\d+[.)]\s+/.test(lines[i].trim())) {
          const itemText = lines[i].trim().replace(/^\d+[.)]\s+/, "");
          i += 1;
          const subBullets = [];
          while (i < lines.length && /^\s{2,}[-*•]\s+/.test(lines[i])) {
            subBullets.push(`<li>${formatInlineMarkdown(escapeHtml(lines[i].trim().replace(/^[-*•]\s+/, "")))}</li>`);
            i += 1;
          }
          const subHtml = subBullets.length ? `<ul>${subBullets.join("")}</ul>` : "";
          items.push(`<li>${formatInlineMarkdown(escapeHtml(itemText))}${subHtml}</li>`);
        }
        blocks.push(`<ol start="${startNum}">${items.join("")}</ol>`);
        continue;
      }

      const paraLines = [];
      while (
        i < lines.length &&
        lines[i].trim() !== "" &&
        !lines[i].trim().startsWith("```") &&
        !/^(#{1,4})\s+/.test(lines[i].trim()) &&
        !/^[-*•]\s+/.test(lines[i].trim()) &&
        !/^\d+[.)]\s+/.test(lines[i].trim()) &&
        !lines[i].trim().startsWith(">") &&
        !(lines[i].trim().includes("|") && i + 1 < lines.length && isTableDivider(lines[i + 1]))
      ) {
        paraLines.push(formatInlineMarkdown(escapeHtml(lines[i])));
        i += 1;
      }
      blocks.push(`<p>${paraLines.join("<br>")}</p>`);
    }

    return blocks.join("");
  }

  function formatInt(num) {
    return Number(num || 0).toLocaleString("cs-CZ");
  }

  function formatCzk(num) {
    return `${Number(num || 0).toLocaleString("cs-CZ")} Kč`;
  }

  function formatEur(num) {
    return `${Number(num || 0).toLocaleString("cs-CZ", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })} EUR`;
  }

  function formatElapsed(seconds) {
    const total = Math.max(0, Math.round(Number(seconds || 0)));
    const mins = Math.floor(total / 60);
    const secs = total % 60;
    if (mins === 0) return `${secs} s`;
    return `${mins} min ${String(secs).padStart(2, "0")} s`;
  }

  function initialsFromName(name) {
    const parts = String(name || "U")
      .trim()
      .split(/\s+/)
      .filter(Boolean);
    return parts
      .slice(0, 2)
      .map((p) => p[0].toUpperCase())
      .join("");
  }

  function toggleTheme() {
    const root = document.documentElement;
    const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try {
      window.localStorage.setItem("cm_user_theme", next);
    } catch (_) {
      // Ignore restricted storage environments
    }
    renderApp();
  }

  async function apiFetch(path, options = {}) {
    const headers = Object.assign({ Accept: "application/json" }, options.headers || {});
    if (options.body && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
    if (state.csrfToken && options.method && options.method !== "GET") {
      headers["X-CSRF-Token"] = state.csrfToken;
    }
    const response = await fetch(path, {
      method: options.method || "GET",
      headers,
      credentials: "same-origin",
      body: options.body ? JSON.stringify(options.body) : undefined,
    });
    let payload = null;
    try {
      payload = await response.json();
    } catch (_) {
      payload = null;
    }
    return { ok: response.ok, status: response.status, data: payload };
  }

  async function bootstrap() {
    state.loading = true;
    renderApp();

    const sessionRes = await apiFetch("/api/auth/session");
    if (!sessionRes.ok || !sessionRes.data) {
      state.loading = false;
      state.uiError = "Nepodařilo se ověřit stav přihlášení serveru.";
      renderApp();
      return;
    }

    state.authenticated = Boolean(sessionRes.data.authenticated);
    state.loginConfigured = Boolean(sessionRes.data.entra_login_configured);
    state.csrfToken = sessionRes.data.csrf_token || "";
    state.user = sessionRes.data.user || null;
    state.teamsAccess = sessionRes.data.teams || null;
    state.teamsPreview = null;

    if (!state.authenticated) {
      state.loading = false;
      renderApp();
      return;
    }

    if (state.authError) {
      const cleanUrl = new URL(window.location.href);
      cleanUrl.searchParams.delete("auth_error");
      window.history.replaceState({}, "", cleanUrl.toString());
      state.authError = "";
    }

    const [portalRes, convRes, agentsRes] = await Promise.all([
      apiFetch("/api/portal"),
      apiFetch("/api/chat/conversations"),
      apiFetch("/api/agents"),
    ]);

    if (portalRes.status === 401 || convRes.status === 401) {
      state.authenticated = false;
      state.loading = false;
      renderApp();
      return;
    }

    if (portalRes.ok && portalRes.data) {
      state.portal = portalRes.data;
    }
    if (convRes.ok && convRes.data && convRes.data.conversations) {
      state.conversations = convRes.data.conversations;
      state.activeRuns = {};
      for (const [ver, view] of Object.entries(state.conversations)) {
        if (view && view.active_run) {
          state.activeRuns[ver] = Object.assign({ client_started_ms: Date.now() - (view.active_run.elapsed_seconds || 0) * 1000 }, view.active_run);
        }
      }
    }
    if (agentsRes.ok && agentsRes.data) {
      state.agentsProbe = agentsRes.data;
    }

    state.loading = false;
    renderApp();
    syncRunPolling();
  }

  function hasAnyRunningJob() {
    return Object.values(state.activeRuns || {}).some(
      (run) => run && (run.status === "queued" || run.status === "in_progress")
    );
  }

  function syncRunPolling() {
    if (hasAnyRunningJob()) {
      if (!state.pollTimer) {
        state.pollTimer = window.setInterval(pollActiveRuns, 1200);
      }
      if (!state.clockTimer) {
        state.clockTimer = window.setInterval(updateLiveRunClocks, 1000);
      }
    } else {
      if (state.pollTimer) {
        window.clearInterval(state.pollTimer);
        state.pollTimer = null;
      }
      if (state.clockTimer) {
        window.clearInterval(state.clockTimer);
        state.clockTimer = null;
      }
    }
  }

  function updateLiveRunClocks() {
    const clockEl = document.getElementById("live-run-elapsed");
    const run = state.activeRuns[state.selectedVersion];
    if (!clockEl || !run) return;
    if (run.client_started_ms) {
      const sec = Math.max(0, (Date.now() - run.client_started_ms) / 1000);
      clockEl.textContent = formatElapsed(sec);
    } else if (run.elapsed_seconds != null) {
      clockEl.textContent = formatElapsed(run.elapsed_seconds);
    }
  }

  async function pollActiveRuns() {
    if (state.pollInFlight) return;
    const entries = Object.entries(state.activeRuns || {}).filter(
      ([, run]) => run && (run.status === "queued" || run.status === "in_progress")
    );
    if (!entries.length) {
      syncRunPolling();
      return;
    }

    state.pollInFlight = true;
    let stateChanged = false;
    let selectedVersionChanged = false;
    const scrollEl = document.getElementById("chat-messages-scroll");
    const wasNearBottom = !scrollEl || scrollEl.scrollHeight - scrollEl.scrollTop - scrollEl.clientHeight < 80;
    try {
      for (const [version, run] of entries) {
        const res = await apiFetch(`/api/chat/runs/${encodeURIComponent(run.run_id)}`);
        if (res.status === 401) {
          state.authenticated = false;
          syncRunPolling();
          renderApp();
          return;
        }
        if (!res.ok || !res.data) {
          continue;
        }
        const updatedRun = res.data;
        if (updatedRun.status === "queued" || updatedRun.status === "in_progress") {
          updatedRun.client_started_ms = run.client_started_ms || Date.now() - (updatedRun.elapsed_seconds || 0) * 1000;
          if (
            updatedRun.foundry_status !== run.foundry_status ||
            JSON.stringify(updatedRun.current_activity || null) !== JSON.stringify(run.current_activity || null) ||
            JSON.stringify(updatedRun.steps || []) !== JSON.stringify(run.steps || []) ||
            JSON.stringify(updatedRun.observed_tool_badges || []) !== JSON.stringify(run.observed_tool_badges || [])
          ) {
            stateChanged = true;
            if (version === state.selectedVersion) {
              selectedVersionChanged = true;
            }
          }
          state.activeRuns[version] = updatedRun;
        } else {
          delete state.activeRuns[version];
          const convRes = await apiFetch(`/api/chat/conversations?version=${encodeURIComponent(version)}`);
          if (convRes.ok && convRes.data) {
            state.conversations[version] = convRes.data;
          }
          if (updatedRun.status === "failed") {
            const msgs = (state.conversations[version] && state.conversations[version].messages) || [];
            const lastUser = [...msgs].reverse().find((m) => m.role === "user");
            if (lastUser && lastUser.content) {
              state.failedPrompts[version] = lastUser.content;
            }
            if (version === state.selectedVersion) {
              state.uiError =
                updatedRun.error_message ||
                `Běh asistenta Karel (${version}) skončil chybou.`;
            }
          } else {
            delete state.failedPrompts[version];
          }
          stateChanged = true;
          if (version === state.selectedVersion) {
            selectedVersionChanged = true;
          }
        }
      }
    } finally {
      state.pollInFlight = false;
    }

    syncRunPolling();
    if (stateChanged) {
      renderApp({
        preserveScroll: true,
        scrollChatBottom: selectedVersionChanged && wasNearBottom,
      });
    }
  }

  async function submitQuestion() {
    const version = state.selectedVersion;
    const rawQuestion = (state.drafts[version] || "").trim();
    if (!rawQuestion || state.submittingVersion) return;

    const currentConv = state.conversations[version] || {};
    state.uiError = "";
    state.submittingVersion = version;
    renderApp({ focusComposer: true });

    const res = await apiFetch("/api/chat/runs", {
      method: "POST",
      body: {
        version,
        message: rawQuestion,
        conversation_id: currentConv.conversation_id || undefined,
      },
    });
    state.submittingVersion = "";

    if (res.status === 401) {
      state.authenticated = false;
      renderApp();
      return;
    }

    if (res.status === 409 && res.data && res.data.active_run) {
      state.activeRuns[version] = Object.assign({ client_started_ms: Date.now() }, res.data.active_run);
      state.uiError = res.data.error || "Pro tuto variantu již probíhá dotaz.";
      syncRunPolling();
      renderApp();
      return;
    }

    if (!res.ok || !res.data || !res.data.run) {
      state.uiError = (res.data && res.data.error) || "Odeslání dotazu do Microsoft Foundry selhalo.";
      renderApp();
      return;
    }

    state.drafts[version] = "";
    const startedRun = Object.assign({ client_started_ms: Date.now() }, res.data.run);
    if (!state.conversations[version]) {
      state.conversations[version] = { conversation_id: res.data.conversation_id, version, messages: [] };
    }
    state.conversations[version].conversation_id = res.data.conversation_id;
    if (res.data.user_message) {
      state.conversations[version].messages = [...(state.conversations[version].messages || []), res.data.user_message];
    }
    if (startedRun.status === "queued" || startedRun.status === "in_progress") {
      state.activeRuns[version] = startedRun;
      syncRunPolling();
    } else {
      delete state.activeRuns[version];
      const convRes = await apiFetch(`/api/chat/conversations?version=${encodeURIComponent(version)}`);
      if (convRes.ok && convRes.data) {
        state.conversations[version] = convRes.data;
      }
      if (startedRun.status === "failed") {
        state.failedPrompts[version] = rawQuestion;
        state.uiError = startedRun.error_message || `Běh asistenta Karel (${version}) skončil chybou.`;
      } else {
        delete state.failedPrompts[version];
      }
    }
    renderApp({ scrollChatBottom: true });
  }

  async function resetCurrentConversation() {
    const version = state.selectedVersion;
    state.uiError = "";
    delete state.failedPrompts[version];
    const res = await apiFetch("/api/chat/conversations/reset", {
      method: "POST",
      body: { version },
    });
    if (res.status === 409) {
      state.uiError = (res.data && res.data.error) || "Nelze vymazat konverzaci během běžícího dotazu.";
      renderApp();
      return;
    }
    if (res.ok && res.data) {
      state.teamsPreview = null;
      state.conversations[version] = res.data;
      delete state.activeRuns[version];
      renderApp();
    }
  }

  async function logout() {
    await apiFetch("/auth/logout", { method: "POST", body: {} });
    window.location.href = "/";
  }

  const TEAMS_STATE_LABELS = {
    ready: "Poslat do Teams",
    sending: "Odesílání do Teams…",
    sent: "Odesláno do Teams",
    rejected: "Odeslání odmítnuto",
    unknown: "Výsledek nepotvrzen",
  };

  function updateTeamsState(draftId, result) {
    for (const conv of Object.values(state.conversations)) {
      for (const msg of (conv.messages || [])) {
        for (const draft of (msg.drafts || [])) {
          if (draft.draft_id === draftId) {
            draft.state = result.state;
            draft.error = result.error || "";
          }
        }
      }
    }
    if (state.teamsPreview && state.teamsPreview.draft_id === draftId) {
      state.teamsPreview = Object.assign({}, state.teamsPreview, result);
    }
  }

  async function openTeamsPreview(draftId) {
    state.uiError = "";
    try {
      const res = await apiFetch(`/api/teams/drafts/${encodeURIComponent(draftId)}`);
      if (!res.ok || !res.data) {
        state.uiError = (res.data && res.data.error) || "Náhled konceptu není dostupný.";
      } else {
        state.teamsPreview = res.data;
      }
    } catch (_) {
      state.uiError = "Náhled se nepodařilo načíst. Nic se neodeslalo.";
    }
    renderApp();
  }

  async function confirmTeamsDraft() {
    const preview = state.teamsPreview;
    if (!preview || preview.state !== "ready" || state.teamsSending) return;
    const draftId = preview.draft_id;
    state.teamsSending = true;
    updateTeamsState(draftId, { state: "sending", error: "" });
    renderApp();
    try {
      const res = await apiFetch("/api/teams/send", {
        method: "POST",
        body: { draft_id: draftId },
      });
      const result = res.data || {};
      const knownState = Object.hasOwn(TEAMS_STATE_LABELS, result.state);
      updateTeamsState(draftId, {
        state: knownState ? result.state : (res.status < 500 ? "rejected" : "unknown"),
        error: result.error || (res.ok ? "" : "Server nepotvrdil odeslání. Ověřte stav v Teams; koncept znovu neodesílejte."),
      });
    } catch (_) {
      updateTeamsState(draftId, {
        state: "unknown",
        error: "Spojení bylo přerušeno a výsledek nelze potvrdit. Ověřte chat v Teams; tento koncept znovu neodesílejte.",
      });
    } finally {
      state.teamsSending = false;
      renderApp();
    }
  }

  function renderProposal(draft) {
    const channel = {
      email: { icon: "mail", label: "E-mail", button: "Odeslat e-mail" },
      teams: { icon: "collaboration", label: "Teams", button: "Poslat do Teams" },
      meeting: { icon: "calendar", label: "Pozvánka", button: "Odeslat pozvánku" },
    }[draft.type];
    if (!channel) return "";
    const canPreview = draft.type === "teams" && draft.draft_id && draft.state === "ready";
    const buttonLabel = draft.type === "teams"
      ? (TEAMS_STATE_LABELS[draft.state] || channel.button) : channel.button;
    return `
      <section class="proposal-card">
        <div class="proposal-head">
          <h3>${escapeHtml(draft.title)}</h3>
          <button type="button" class="btn btn-sm"
            ${canPreview ? `data-action="preview-teams" data-draft-id="${escapeHtml(draft.draft_id)}"` : "disabled"}
            title="${escapeHtml(draft.type === "teams" ? (draft.unavailable_reason || buttonLabel) : "Nefunkční maketa — nic se neodesílá ani neukládá.")}">
            ${iconSvg(channel.icon)} ${escapeHtml(buttonLabel)}
          </button>
        </div>
        <p class="proposal-label">${escapeHtml(channel.label)} · ${escapeHtml(draft.label)}</p>
        ${draft.recipient ? `<p class="proposal-recipient"><strong>Příjemce:</strong>
          ${escapeHtml(draft.recipient.name || "Neověřený příjemce")} (${escapeHtml(draft.recipient.upn || "účet neověřen")})<br>
          <span>${escapeHtml(draft.recipient.evidence || (draft.draft_id ? "Příjemce ověřen podle pevné konfigurace demo chatu." : ""))}</span></p>` : ""}
        <pre class="proposal-body">${escapeHtml(draft.body)}</pre>
        ${draft.unavailable_reason || draft.error ? `<p class="proposal-status" role="status">${escapeHtml(draft.unavailable_reason || draft.error)}</p>` : ""}
      </section>
    `;
  }

  function renderTeamsPreview() {
    const preview = state.teamsPreview;
    if (!preview) return "";
    const connected = state.teamsAccess && state.teamsAccess.connected;
    const canConfirm = preview.state === "ready" && connected && !state.teamsSending;
    return `
      <dialog id="teams-preview-dialog" class="teams-preview" aria-labelledby="teams-preview-title">
        <h2 id="teams-preview-title">Potvrdit odeslání do Teams</h2>
        <p><strong>Odesílatel:</strong> ${escapeHtml(preview.sender.name)} (${escapeHtml(preview.sender.upn)})</p>
        <p><strong>Příjemce:</strong> ${escapeHtml(preview.recipient.name)} (${escapeHtml(preview.recipient.upn)})</p>
        <p class="proposal-label">Úplný neměnný text · odeslání pouze po potvrzení</p>
        <pre class="proposal-body">${escapeHtml(preview.body)}</pre>
        <p role="status"><strong>${escapeHtml(TEAMS_STATE_LABELS[preview.state] || "Koncept není dostupný")}</strong>
          ${preview.error ? `<br>${escapeHtml(preview.error)}` : ""}</p>
        ${!connected || preview.state === "rejected" ? `<p>Připojení Teams vyžaduje samostatný delegovaný souhlas.
          <a href="/auth/teams/login">Připojit Teams stejným účtem Jany</a>.
          Po návratu se nic neodešle; náhled otevřete a případně potvrďte ručně.</p>` : ""}
        <div class="proposal-actions">
          <button type="button" id="teams-preview-cancel" class="btn" data-action="cancel-teams" autofocus>${preview.state === "ready" ? "Zrušit" : "Zavřít"}</button>
          <button type="button" class="btn btn-primary" data-action="confirm-teams" ${canConfirm ? "" : "disabled"}>
            ${iconSvg("collaboration")} Potvrdit a poslat do Teams
          </button>
        </div>
      </dialog>
    `;
  }

  function renderAuthGate() {
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    return `
      <main class="auth-shell">
        <section class="auth-card" aria-labelledby="login-heading">
          <div class="auth-header">
            <div class="auth-brand">
              <div class="brand-mark" aria-hidden="true">CM</div>
              <div>
                <div style="font-weight:700;font-size:15px;">Contoso Moravia a.s. · Zlín</div>
                <div style="font-size:12px;color:var(--cp-text-muted);">Podnikový portál provozu, skladů a nákupu</div>
              </div>
            </div>
            <button type="button" class="btn btn-sm" data-action="toggle-theme">
              ${isDark ? "Světlý motiv" : "Tmavý motiv"}
            </button>
          </div>

          <h1 id="login-heading" class="auth-title">Přihlášení do provozního portálu</h1>
          <p class="auth-desc">
            Přihlaste se účtem Microsoft Entra ID pro zobrazení provozního přehledu závodu Zlín
            a interaktivního asistenta <strong>Karel (v0–v4)</strong> v Microsoft Foundry.
          </p>

          ${
            state.authError
              ? `<div class="alert-box alert-danger" role="alert"><strong>Chyba přihlášení:</strong> ${escapeHtml(state.authError)}</div>`
              : ""
          }
          ${
            state.uiError
              ? `<div class="alert-box alert-danger" role="alert">${escapeHtml(state.uiError)}</div>`
              : ""
          }

          <div class="auth-facts">
            <strong>Architektura identit a zabezpečení v tomto demu:</strong>
            <ul>
              <li>Aplikace v Azure Container Apps využívá <strong>Managed Identity</strong> (žádné uložené API klíče ani client secrety).</li>
              <li>Dotazy na asistenta Karel běží pod <strong>delegovanou identitou přihlášeného uživatele</strong> (<code>UserEntraToken</code>) pro čtení Microsoft 365 v Work IQ (např. Jana Králová).</li>
              <li>Každá varianta <code>v0</code> až <code>v4</code> má na serveru striktně oddělenou historii konverzace a zápisové akce jsou automaticky blokovány.</li>
            </ul>
          </div>

          ${
            state.loginConfigured
              ? `<a class="btn btn-primary" style="width:100%;padding:11px 16px;text-decoration:none;" href="/auth/login">
                   Přihlásit se účtem Microsoft Entra ID
                 </a>`
              : `<div class="alert-box alert-danger">
                   Přihlášení Microsoft Entra ID zatím není v prostředí nakonfigurováno (chybí <code>ENTRA_CLIENT_ID</code>).
                 </div>`
          }
        </section>
      </main>
    `;
  }

  function renderOverviewSection(portal) {
    const kpi = portal.kpis;
    const inc = portal.incident;
    const priorityOrder =
      (portal.orders || []).find((o) => String(o.id).includes("4711")) ||
      portal.orders[0] ||
      { id: "#4711", due_date: "2026-12-12", value_formatted: "8 900 000 Kč" };
    return `
      <div class="page-header">
        <div>
          <h1 class="page-title">Přehled provozu a zásobování</h1>
          <p class="page-subtitle">Závod ${escapeHtml(portal.company.city)} · hlavní výrobek <strong>${escapeHtml(portal.bom.finished_good_name)} (${escapeHtml(portal.bom.finished_good_code)})</strong></p>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <button type="button" class="btn btn-primary" data-action="open-karel-with-prompt">
            Řešit výpadek K-200 s Karlem
          </button>
        </div>
      </div>

      <section class="incident-banner" aria-label="Aktivní provozní mimořádnost">
        <div>
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px;flex-wrap:wrap;">
            <span class="badge badge-danger">Aktivní událost ${escapeHtml(inc.event_id)}</span>
            <span class="badge badge-warning">Posun dodávky +${escapeHtml(inc.delay_days)} dní</span>
            <span class="badge">Hlášeno ${escapeHtml(inc.reported_at)}</span>
          </div>
          <div class="incident-title">${escapeHtml(inc.supplier_name)}: zpoždění kritické komponenty ${escapeHtml(inc.component)}</div>
          <div class="incident-meta">${escapeHtml(inc.summary)} · Porada vedení: <strong>dnes ve ${escapeHtml(portal.company.meeting_time)}</strong></div>
        </div>
        <button type="button" class="btn btn-soft" data-action="switch-nav" data-nav="suppliers">
          Zobrazit dodavatele
        </button>
      </section>

      <div class="kpi-grid">
        <article class="card">
          <div class="kpi-label">Skladová zásoba ${escapeHtml(kpi.component)}</div>
          <div class="kpi-value">${formatInt(kpi.stock_units)} ks</div>
          <div class="kpi-note">Pokrytí výroby na <strong>${escapeHtml(kpi.stock_cover_days)} pracovních dní</strong> (spotřeba ${formatInt(kpi.daily_consumption_units)} ks/den)</div>
        </article>
        <article class="card">
          <div class="kpi-label">Čistý výpadek po dobu 21 dní</div>
          <div class="kpi-value">${formatInt(kpi.net_shortage_units)} ks</div>
          <div class="kpi-note">Evidované alternativní zdroje v ERP: ${escapeHtml(kpi.alternative_suppliers_count)} dodavatelé</div>
        </article>
        <article class="card">
          <div class="kpi-label">Otevřené zakázky v ohrožení</div>
          <div class="kpi-value">${escapeHtml(kpi.at_risk_orders_count)} zakázek</div>
          <div class="kpi-note">Hodnota ohrožených dodávek: <strong>${escapeHtml(kpi.at_risk_total_millions_cs)}</strong> (${formatCzk(kpi.at_risk_total_czk)})</div>
        </article>
        <article class="card">
          <div class="kpi-label">Klíčová zakázka v ohrožení (${escapeHtml(priorityOrder.id)})</div>
          <div class="kpi-value">${escapeHtml(priorityOrder.value_formatted)}</div>
          <div class="kpi-note">Termín expedice <strong>${escapeHtml(priorityOrder.due_date)}</strong> · odběratel ${escapeHtml(priorityOrder.customer || "Fabrikam Auto")}</div>
        </article>
      </div>

      <div class="two-col">
        <section class="card">
          <h2 class="section-title">
            <span>Stav skladů v závodě ${escapeHtml(portal.company.city)}</span>
            <button type="button" class="btn btn-sm" data-action="switch-nav" data-nav="warehouses">Detail skladů</button>
          </h2>
          <div class="data-table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Sklad</th>
                  <th>Položka</th>
                  <th class="num">Stav</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                ${portal.warehouses
                  .map(
                    (w) => `
                  <tr>
                    <td><span class="mono">${escapeHtml(w.warehouse_code)}</span><div style="font-size:12px;color:var(--cp-text-muted);">${escapeHtml(w.warehouse_name)}</div></td>
                    <td><strong>${escapeHtml(w.item_code)}</strong><div style="font-size:12px;color:var(--cp-text-muted);">${escapeHtml(w.item_name)}</div></td>
                    <td class="num"><strong>${formatInt(w.stock_units)} ${escapeHtml(w.unit)}</strong></td>
                    <td><span class="badge ${w.severity === "danger" ? "badge-danger" : w.severity === "warning" ? "badge-warning" : "badge-success"}">${escapeHtml(w.status)}</span></td>
                  </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </section>

        <section class="card">
          <h2 class="section-title">
            <span>Nejbližší ohrožené zakázky</span>
            <button type="button" class="btn btn-sm" data-action="switch-nav" data-nav="orders">Všechny zakázky</button>
          </h2>
          <div class="data-table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Zakázka</th>
                  <th>Termín</th>
                  <th class="num">Za dnů</th>
                  <th class="num">Hodnota</th>
                </tr>
              </thead>
              <tbody>
                ${portal.orders
                  .slice(0, 4)
                  .map(
                    (o) => `
                  <tr>
                    <td><strong class="mono">${escapeHtml(o.id)}</strong><div style="font-size:12px;color:var(--cp-text-muted);">${escapeHtml(o.customer)}</div></td>
                    <td>${escapeHtml(o.due_date)}</td>
                    <td class="num">${escapeHtml(o.due_in_days)} d</td>
                    <td class="num"><strong>${escapeHtml(o.value_formatted)}</strong></td>
                  </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    `;
  }

  function renderWarehousesSection(portal) {
    return `
      <div class="page-header">
        <div>
          <h1 class="page-title">Sklady a zásoby · Závod ${escapeHtml(portal.company.city)}</h1>
          <p class="page-subtitle">Evidence skladových lokací a kusovníková vazba hlavního výrobku ${escapeHtml(portal.bom.finished_good_code)}</p>
        </div>
      </div>

      <section class="card" style="margin-bottom:16px;">
        <h2 class="section-title">Skladové lokace a disponibilní zásoba</h2>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Kód skladu</th>
                <th>Název lokace</th>
                <th>Kód položky</th>
                <th>Název položky</th>
                <th class="num">Na skladě</th>
                <th class="num">Denní spotřeba</th>
                <th>Provozní stav</th>
              </tr>
            </thead>
            <tbody>
              ${portal.warehouses
                .map(
                  (w) => `
                <tr>
                  <td class="mono"><strong>${escapeHtml(w.warehouse_code)}</strong></td>
                  <td>${escapeHtml(w.warehouse_name)}</td>
                  <td class="mono">${escapeHtml(w.item_code)}</td>
                  <td>${escapeHtml(w.item_name)}</td>
                  <td class="num"><strong>${formatInt(w.stock_units)} ${escapeHtml(w.unit)}</strong></td>
                  <td class="num">${formatInt(w.daily_consumption)} ${escapeHtml(w.unit)}/den</td>
                  <td><span class="badge ${w.severity === "danger" ? "badge-danger" : w.severity === "warning" ? "badge-warning" : "badge-success"}">${escapeHtml(w.status)}</span></td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </section>

      <section class="card">
        <h2 class="section-title">Kusovníková vazba (BOM)</h2>
        <p style="margin:0;font-size:14px;color:var(--cp-text-muted);">
          Finální sestava <strong>${escapeHtml(portal.bom.finished_good_name)} (${escapeHtml(portal.bom.finished_good_code)})</strong> vyžaduje
          <strong>${escapeHtml(portal.bom.units_per_finished_good)} ks</strong> komponenty
          <strong>${escapeHtml(portal.bom.component_code)}</strong> na každý vyrobený kus.
          Plánovaná linková spotřeba činí <strong>${formatInt(portal.kpis.daily_consumption_units)} ks/den</strong>.
        </p>
      </section>
    `;
  }

  function renderSuppliersSection(portal) {
    return `
      <div class="page-header">
        <div>
          <h1 class="page-title">Nákup a evidovaní dodavatelé · ${escapeHtml(portal.incident.component)}</h1>
          <p class="page-subtitle">Kmenová data nákupu v ERP (smluvní ujednání, interní směrnice a e-mailová komunikace nejsou součástí tabulky ERP)</p>
        </div>
      </div>

      <section class="card" style="margin-bottom:16px;">
        <h2 class="section-title">Přehled dodavatelů komponenty ${escapeHtml(portal.incident.component)}</h2>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Kód</th>
                <th>Dodavatel</th>
                <th>Role v ERP</th>
                <th class="num">Spolehlivost OTIF</th>
                <th class="num">Jedn. cena</th>
                <th>Poznámka v ERP</th>
                <th>Stav</th>
              </tr>
            </thead>
            <tbody>
              ${portal.suppliers
                .map(
                  (s) => `
                <tr>
                  <td class="mono">${escapeHtml(s.id)}</td>
                  <td><strong>${escapeHtml(s.name)}</strong></td>
                  <td>${escapeHtml(s.role)}</td>
                  <td class="num">${s.otif_percent != null ? `${escapeHtml(s.otif_percent)} %` : "—"}</td>
                  <td class="num"><strong>${s.price_eur != null ? formatEur(s.price_eur) : "dle rámcové smlouvy"}</strong></td>
                  <td>${escapeHtml(s.note)}</td>
                  <td>
                    <span class="badge ${s.role_code === "current" ? "badge-danger" : "badge-accent"}">
                      ${escapeHtml(s.status)}
                    </span>
                  </td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </section>

      <section class="card">
        <h2 class="section-title">Aktivní hlášení dodavatelského řetězce (${escapeHtml(portal.incident.event_id)})</h2>
        <p style="margin:0;font-size:14px;color:var(--cp-text-muted);">
          ${escapeHtml(portal.incident.summary)} (hlášeno ${escapeHtml(portal.incident.reported_at)}).
          Pro ověření smluvních pokut, schvalovacích limitů, aktuálního kurzu ČNB a poslední komunikace v Microsoft 365 použijte panel asistenta <strong>Karel</strong>.
        </p>
      </section>
    `;
  }

  function renderOrdersSection(portal) {
    return `
      <div class="page-header">
        <div>
          <h1 class="page-title">Otevřené zákaznické zakázky</h1>
          <p class="page-subtitle">Výrobek <strong>${escapeHtml(portal.bom.finished_good_name)} (${escapeHtml(portal.bom.finished_good_code)})</strong></p>
        </div>
      </div>

      <section class="card">
        <h2 class="section-title">
          <span>Otevřené zakázky ohrožené výpadkem ${escapeHtml(portal.kpis.component)}</span>
          <span class="badge badge-danger">Celkem v ohrožení: ${escapeHtml(portal.kpis.at_risk_total_millions_cs)}</span>
        </h2>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Číslo zakázky</th>
                <th>Odběratel</th>
                <th>Výrobek</th>
                <th>Termín dodání</th>
                <th class="num">Zbývá dnů</th>
                <th class="num">Hodnota zakázky</th>
                <th>Priorita a stav</th>
              </tr>
            </thead>
            <tbody>
              ${portal.orders
                .map(
                  (o) => `
                <tr>
                  <td class="mono"><strong>${escapeHtml(o.id)}</strong></td>
                  <td>${escapeHtml(o.customer)}</td>
                  <td>${escapeHtml(o.product_code)}</td>
                  <td><strong>${escapeHtml(o.due_date)}</strong></td>
                  <td class="num">${escapeHtml(o.due_in_days)} dní</td>
                  <td class="num"><strong>${escapeHtml(o.value_formatted)}</strong></td>
                  <td>
                    <span class="badge ${o.priority === "Vysoká" ? "badge-danger" : "badge-warning"}">
                      ${escapeHtml(o.priority)} · ${escapeHtml(o.status)}
                    </span>
                  </td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </section>
    `;
  }

  function renderAssistantMessage(msg) {
    const tools = msg.tool_badges && msg.tool_badges.length
      ? msg.tool_badges
      : (msg.tools_used || []).map((t) => TOOL_LABELS[t] || t);
    const citations = msg.citations || [];
    const deniedCount = (msg.denied_approvals || []).length;
    const toolWarnings = msg.tool_warnings || [];

    return `
      <article class="msg msg-assistant">
        <div class="msg-head">
          <span><strong>Karel (${escapeHtml(msg.version || state.selectedVersion)})</strong> · <span class="mono">karel-${escapeHtml(msg.version || state.selectedVersion)}</span></span>
          <span>${msg.elapsed_seconds != null ? `Doba běhu: ${formatElapsed(msg.elapsed_seconds)}` : ""}</span>
        </div>
        <div class="msg-bubble">
          <div class="md-body">${renderSanitizedMarkdown(msg.content || "")}</div>
          ${(msg.drafts || []).map(renderProposal).join("")}
          <div class="msg-provenance">
            <div class="prov-row">
              ${
                tools.length
                  ? tools.map((label) => `<span class="badge badge-accent">${escapeHtml(label)}</span>`).join("")
                  : `<span class="badge">Pouze model (bez externích nástrojů)</span>`
              }
              ${
                deniedCount > 0
                  ? `<span class="badge badge-warning">Bezpečnostní pojistka: zápisová akce zamítnuta (${deniedCount}×) — pouze čtení</span>`
                  : ""
              }
            </div>
            ${
              citations.length
                ? `<div class="prov-row">
                    <span style="color:var(--cp-text-muted);font-weight:600;">Zdroje:</span>
                    ${citations
                      .map((c) => {
                        const validUrl = safeHttpUrl(c.url);
                        if (validUrl) {
                          return `<a class="citation-link" href="${escapeHtml(validUrl)}" target="_blank" rel="noopener noreferrer" title="${escapeHtml(validUrl)}">${escapeHtml(c.title || validUrl)}</a>`;
                        }
                        return `<span class="citation-link">${escapeHtml(c.title || "Dokument")}</span>`;
                      })
                      .join("")}
                  </div>`
                : ""
            }
            ${
              toolWarnings.length
                ? `<div class="alert-box alert-danger" style="margin:4px 0 0 0;padding:8px 12px;font-size:12px;">
                     <strong>Upozornění nástroje:</strong> ${escapeHtml(toolWarnings.join(" | "))}
                   </div>`
                : ""
            }
          </div>
        </div>
      </article>
    `;
  }

  function renderRunProgressCard(activeRun, initialElapsed) {
    const runStatusKey = activeRun.foundry_status || activeRun.status || "in_progress";
    const activity = activeRun.current_activity || {
      icon: "spark",
      label: STATUS_LABELS[runStatusKey] || "Karel připravuje odpověď",
    };
    const steps = Array.isArray(activeRun.steps) ? activeRun.steps : [];

    return `
      <div class="run-progress-card" role="status" aria-live="polite" aria-atomic="false">
        <div class="run-progress-head">
          <div class="run-progress-headline">
            <span class="run-progress-badge">${iconSvg(activity.icon)}</span>
            <span class="spinner-ring" aria-hidden="true"></span>
            <span>${escapeHtml(activity.label || STATUS_LABELS[runStatusKey] || "Karel připravuje odpověď")}</span>
          </div>
          <span class="run-progress-elapsed mono" id="live-run-elapsed">${escapeHtml(initialElapsed)}</span>
        </div>
        ${
          steps.length
            ? `<ul class="run-step-list" aria-label="Průběh prováděných kroků">
                ${steps
                  .map((step) => {
                    const st = step.status || "in_progress";
                    const cls = st === "in_progress" ? "is-running" : st === "failed" ? "is-failed" : "is-done";
                    const stateHtml =
                      st === "in_progress"
                        ? `<span class="spinner-ring" aria-hidden="true"></span><span>Probíhá</span>`
                        : st === "failed"
                          ? `${iconSvg("alert")}<span>Selhalo</span>`
                          : `${iconSvg("check")}<span>Hotovo</span>`;
                    return `
                      <li class="run-step ${cls}" data-step-id="${escapeHtml(step.id || "")}" data-step-status="${escapeHtml(st)}">
                        <span class="run-step-main">
                          <span class="run-step-icon">${iconSvg(step.icon)}</span>
                          <span>${escapeHtml(step.label || "")}</span>
                          ${Number(step.count) > 1 ? `<span class="run-step-count">${Number(step.count)}×</span>` : ""}
                        </span>
                        <span class="run-step-state">${stateHtml}</span>
                      </li>
                    `;
                  })
                  .join("")}
               </ul>`
            : ""
        }
      </div>
    `;
  }

  function renderChatPanel(portal) {
    const versions = portal.versions || [];
    const currentMeta = versions.find((v) => v.version === state.selectedVersion) || {
      version: state.selectedVersion,
      agent_name: `karel-${state.selectedVersion}`,
      label: `Karel ${state.selectedVersion}`,
      subtitle: "",
      sources_summary: "",
    };
    const probeList = (state.agentsProbe && state.agentsProbe.agents) || [];
    const probeAgent = probeList.find((a) => a.version === state.selectedVersion);
    const agentBadgeText =
      probeAgent && probeAgent.deployed_version
        ? `${probeAgent.agent_name}:v${probeAgent.deployed_version} · ${probeAgent.model || "gpt-6.1-sol"}`
        : `${currentMeta.agent_name} · Microsoft Foundry`;

    const conv = state.conversations[state.selectedVersion] || {
      messages: [],
      conversation_id: null,
    };
    const messages = conv.messages || [];
    const activeRun = state.activeRuns[state.selectedVersion] || null;
    const draftValue = state.drafts[state.selectedVersion] || "";
    const failedPrompt = state.failedPrompts[state.selectedVersion] || "";
    const isBusy = Boolean(activeRun) || state.submittingVersion === state.selectedVersion;

    let initialElapsed = "0 s";
    if (activeRun) {
      if (activeRun.client_started_ms) {
        initialElapsed = formatElapsed((Date.now() - activeRun.client_started_ms) / 1000);
      } else if (activeRun.elapsed_seconds != null) {
        initialElapsed = formatElapsed(activeRun.elapsed_seconds);
      }
    }

    return `
      <div class="chat-backdrop ${state.chatOpen && state.chatExpanded ? "visible" : ""}" data-action="collapse-chat"></div>
      <aside
        class="chat-panel ${state.chatOpen ? "" : "hidden"} ${state.chatExpanded ? "expanded" : ""}"
        aria-label="Konverzační panel asistenta Karel"
      >
        <header class="chat-header">
          <div class="chat-persona">
            <div class="karel-avatar" aria-hidden="true">KA</div>
            <div style="min-width:0;">
              <div class="chat-title">Karel · AI asistent provozu a nákupu</div>
              <div class="chat-agent-meta mono" title="${escapeHtml(agentBadgeText)}">${escapeHtml(agentBadgeText)}</div>
            </div>
          </div>
          <div class="chat-actions">
            <button
              type="button"
              class="btn btn-sm"
              data-action="reset-conversation"
              ${isBusy ? "disabled" : ""}
              title="Začít novou izolovanou konverzaci pro vybranou variantu"
            >
              Nová konverzace
            </button>
            <button
              type="button"
              class="btn btn-sm"
              data-action="toggle-expand-chat"
              title="${state.chatExpanded ? "Ukotvit panel zpět doprava" : "Rozšířit chat pro prezentaci"}"
            >
              ${state.chatExpanded ? "Ukotvit" : "Rozšířit"}
            </button>
            <button type="button" class="btn btn-sm" data-action="toggle-chat" title="Skrýt panel asistenta">
              Skrýt
            </button>
          </div>
        </header>

        <div class="ladder-bar">
          <div class="version-tabs" role="tablist" aria-label="Výběr varianty agenta Karel v0 až v4">
            ${versions
              .map((v) => {
                const vConv = state.conversations[v.version];
                const hasMsgs = vConv && vConv.messages && vConv.messages.length > 0;
                const vRunning = Boolean(state.activeRuns[v.version]);
                const selected = v.version === state.selectedVersion;
                return `
                  <button
                    type="button"
                    role="tab"
                    id="tab-${escapeHtml(v.version)}"
                    aria-selected="${selected ? "true" : "false"}"
                    class="version-tab ${selected ? "active" : ""}"
                    data-action="select-version"
                    data-version="${escapeHtml(v.version)}"
                  >
                    ${escapeHtml(v.label)}${vRunning || hasMsgs ? '<span class="version-dot" aria-hidden="true"></span>' : ""}
                  </button>
                `;
              })
              .join("")}
          </div>
          <div class="version-context-strip">
            <span><strong>${escapeHtml(currentMeta.subtitle)}:</strong> ${escapeHtml(currentMeta.sources_summary)}</span>
            <span class="mono" style="font-size:11px;">
              ${conv.conversation_id ? `Vlákno: ${escapeHtml(conv.conversation_id.slice(0, 18))}…` : "Nové izolované vlákno"}
            </span>
          </div>
        </div>

        <div class="chat-messages" id="chat-messages-scroll" role="log" aria-live="polite">
          ${messages
            .map((msg) => {
              if (msg.role === "user") {
                return `
                  <article class="msg msg-user">
                    <div class="msg-head" style="justify-content:flex-end;">
                      <span>${escapeHtml(state.user ? state.user.name : "Uživatel")}</span>
                    </div>
                    <div class="msg-bubble">${escapeHtml(msg.content || "")}</div>
                  </article>
                `;
              }
              return renderAssistantMessage(msg);
            })
            .join("")}

          ${activeRun ? renderRunProgressCard(activeRun, initialElapsed) : ""}

          ${
            state.uiError
              ? `<div class="alert-box alert-danger" role="alert" style="margin:0;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;">
                   <span><strong>Upozornění:</strong> ${escapeHtml(state.uiError)}</span>
                   ${
                     failedPrompt && !isBusy
                       ? `<button type="button" class="btn btn-sm" data-action="restore-failed-prompt">Vrátit dotaz k opakování</button>`
                       : ""
                   }
                 </div>`
              : ""
          }
        </div>

        <footer class="chat-composer">
          <div class="composer-tools">
            <button
              type="button"
              class="btn btn-sm"
              data-action="fill-canonical-question"
              ${isBusy ? "disabled" : ""}
            >
              Vložit dotaz k výpadku K-200
            </button>
            <span style="font-size:11.5px;color:var(--cp-text-soft);">
              Identita: <strong>${escapeHtml(state.user ? state.user.upn : "")}</strong> · pouze čtení
            </span>
          </div>
          <label for="karel-composer-input" class="sr-only">Zadejte dotaz pro asistenta Karel</label>
          <textarea
            id="karel-composer-input"
            class="composer-textarea"
            placeholder="Napište dotaz pro asistenta Karel (${escapeHtml(state.selectedVersion)})…"
            ${isBusy ? "disabled" : ""}
          >${escapeHtml(draftValue)}</textarea>
          <div class="composer-bottom">
            <span>Odeslání: <kbd class="mono">Ctrl+Enter</kbd> / kliknutí na Odeslat</span>
            <button
              type="button"
              class="btn btn-primary"
              data-action="send-question"
              ${isBusy || !draftValue.trim() ? "disabled" : ""}
            >
              ${state.submittingVersion === state.selectedVersion ? "Odesílám…" : `Odeslat (${escapeHtml(state.selectedVersion)})`}
            </button>
          </div>
        </footer>
      </aside>
    `;
  }

  function renderPortalShell() {
    const portal = state.portal;
    if (!portal) {
      return `<main class="auth-shell"><div class="auth-card">Načítání provozního portálu…</div></main>`;
    }

    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    const runningCount = Object.keys(state.activeRuns || {}).length;
    const miOk = state.agentsProbe && state.agentsProbe.foundry_connected;

    let mainSectionHtml = "";
    if (state.activeNav === "warehouses") {
      mainSectionHtml = renderWarehousesSection(portal);
    } else if (state.activeNav === "suppliers") {
      mainSectionHtml = renderSuppliersSection(portal);
    } else if (state.activeNav === "orders") {
      mainSectionHtml = renderOrdersSection(portal);
    } else {
      mainSectionHtml = renderOverviewSection(portal);
    }

    return `
      <div class="app-shell">
        <header class="topbar">
          <div class="topbar-left">
            <div class="brand-mark" aria-hidden="true">CM</div>
            <div class="topbar-titles">
              <div class="topbar-company">${escapeHtml(portal.company.system_name)}</div>
              <div class="topbar-sub">
                <span>Závod ${escapeHtml(portal.company.city)}</span>
                <span>·</span>
                <span>Datum scénáře: ${escapeHtml(portal.company.scenario_date)}</span>
                <span>·</span>
                <span class="badge ${miOk ? "badge-success" : ""}" style="padding:1px 7px;font-size:11px;">
                  ${miOk ? "Foundry MI připojeno" : "Foundry MI připraveno"}
                </span>
              </div>
            </div>
          </div>

          <div class="topbar-right">
            <button type="button" class="btn btn-sm" data-action="toggle-theme">
              ${isDark ? "Světlý" : "Tmavý"}
            </button>
            <div class="user-chip" title="${escapeHtml(state.user ? state.user.upn : "")}">
              <span class="user-avatar" aria-hidden="true">${escapeHtml(initialsFromName(state.user ? state.user.name : "JK"))}</span>
              <span><strong>${escapeHtml(state.user ? state.user.name : "")}</strong></span>
              <button type="button" class="btn btn-sm" style="padding:3px 8px;font-size:12px;" data-action="logout">
                Odhlásit
              </button>
            </div>
            <button type="button" class="btn btn-primary" data-action="toggle-chat">
              ${state.chatOpen ? "Panel Karel" : "Otevřít Karla"} (${escapeHtml(state.selectedVersion)})${runningCount ? ` · běží ${runningCount}` : ""}
            </button>
          </div>
        </header>

        <div class="workspace">
          <nav class="sidebar" aria-label="Moduly podnikového systému">
            <div>
              <div class="nav-group-label">Provozní moduly</div>
              <div class="nav-list">
                ${NAV_ITEMS.map(
                  (item) => `
                  <button
                    type="button"
                    class="nav-item ${state.activeNav === item.id ? "active" : ""}"
                    data-action="switch-nav"
                    data-nav="${escapeHtml(item.id)}"
                  >
                    <span>${escapeHtml(item.label)}</span>
                  </button>`
                ).join("")}
              </div>
            </div>

            <div class="sidebar-footer">
              <div style="font-weight:700;color:var(--cp-text);margin-bottom:4px;">Ukázkové prostředí</div>
              <div>${escapeHtml(portal.demo_notice)}</div>
            </div>
          </nav>

          <main class="erp-main">
            <div class="demo-strip">
              <span><strong>Režim ukázky:</strong> Referenční provozní pohled ERP závodu ${escapeHtml(portal.company.city)} (data na obrazovce se nevkládají do promptu asistenta Karel).</span>
              <span class="mono">Scénář: ${escapeHtml(portal.incident.event_id)} · ${escapeHtml(portal.incident.component)}</span>
            </div>
            ${mainSectionHtml}
          </main>

          ${renderChatPanel(portal)}
        </div>
      </div>
    `;
  }

  function renderApp(options = {}) {
    const root = document.getElementById("app-root");
    if (!root) return;

    const prevScrollEl = document.getElementById("chat-messages-scroll");
    const prevScrollTop = prevScrollEl ? prevScrollEl.scrollTop : null;
    const prevComposer = document.getElementById("karel-composer-input");
    const composerHadFocus = Boolean(prevComposer && document.activeElement === prevComposer);
    const prevSelStart = composerHadFocus ? prevComposer.selectionStart : null;
    const prevSelEnd = composerHadFocus ? prevComposer.selectionEnd : null;

    if (state.loading) {
      root.innerHTML = `<main class="auth-shell"><div class="auth-card">Ověřuji relaci a načítám podnikový portál Contoso Moravia…</div></main>`;
      return;
    }

    root.innerHTML = state.authenticated ? renderPortalShell() + renderTeamsPreview() : renderAuthGate();
    const dialog = document.getElementById("teams-preview-dialog");
    if (dialog) dialog.showModal();

    const nextScrollEl = document.getElementById("chat-messages-scroll");
    if (nextScrollEl) {
      if (options.scrollChatBottom) {
        nextScrollEl.scrollTop = nextScrollEl.scrollHeight;
      } else if (prevScrollTop !== null && options.preserveScroll !== false) {
        nextScrollEl.scrollTop = prevScrollTop;
      }
    }

    if (!dialog && (options.focusComposer || composerHadFocus)) {
      const input = document.getElementById("karel-composer-input");
      if (input && !input.disabled) {
        input.focus();
        const start = options.focusComposer ? input.value.length : (prevSelStart ?? input.value.length);
        const end = options.focusComposer ? input.value.length : (prevSelEnd ?? input.value.length);
        input.setSelectionRange(start, end);
      }
    }
  }

  document.addEventListener("click", (event) => {
    const target = event.target.closest("[data-action]");
    if (!target || target.disabled) return;
    const action = target.getAttribute("data-action");

    if (action === "toggle-theme") {
      toggleTheme();
    } else if (action === "switch-nav") {
      state.activeNav = target.getAttribute("data-nav") || "overview";
      renderApp();
    } else if (action === "toggle-chat") {
      state.chatOpen = !state.chatOpen;
      if (!state.chatOpen) state.chatExpanded = false;
      renderApp();
    } else if (action === "toggle-expand-chat") {
      state.chatOpen = true;
      state.chatExpanded = !state.chatExpanded;
      renderApp();
    } else if (action === "collapse-chat") {
      state.chatExpanded = false;
      renderApp();
    } else if (action === "select-version") {
      const nextVersion = target.getAttribute("data-version");
      if (nextVersion && nextVersion !== state.selectedVersion) {
        state.teamsPreview = null;
        state.selectedVersion = nextVersion;
        state.uiError = "";
        renderApp({ scrollChatBottom: true });
      }
    } else if (action === "fill-canonical-question") {
      if (state.portal && state.portal.canonical_question) {
        state.drafts[state.selectedVersion] = state.portal.canonical_question;
        renderApp({ focusComposer: true });
      }
    } else if (action === "restore-failed-prompt") {
      const prev = state.failedPrompts[state.selectedVersion];
      if (prev) {
        state.drafts[state.selectedVersion] = prev;
        state.uiError = "";
        renderApp({ focusComposer: true });
      }
    } else if (action === "open-karel-with-prompt") {
      state.chatOpen = true;
      if (state.portal && state.portal.canonical_question && !state.drafts[state.selectedVersion]) {
        state.drafts[state.selectedVersion] = state.portal.canonical_question;
      }
      renderApp({ focusComposer: true });
    } else if (action === "send-question") {
      submitQuestion();
    } else if (action === "reset-conversation") {
      resetCurrentConversation();
    } else if (action === "logout") {
      logout();
    } else if (action === "preview-teams") {
      openTeamsPreview(target.getAttribute("data-draft-id"));
    } else if (action === "cancel-teams") {
      state.teamsPreview = null;
      renderApp();
    } else if (action === "confirm-teams") {
      confirmTeamsDraft();
    }
  });

  document.addEventListener("cancel", (event) => {
    if (event.target.id === "teams-preview-dialog") {
      event.preventDefault();
      state.teamsPreview = null;
      renderApp();
    }
  }, true);

  document.addEventListener("input", (event) => {
    if (event.target && event.target.id === "karel-composer-input") {
      state.drafts[state.selectedVersion] = event.target.value;
      const sendBtn = document.querySelector('[data-action="send-question"]');
      if (sendBtn) {
        const activeRun = state.activeRuns[state.selectedVersion];
        sendBtn.disabled = Boolean(activeRun) || !event.target.value.trim();
      }
    }
  });

  document.addEventListener("keydown", (event) => {
    if (state.teamsPreview) return;
    if (event.key === "Escape" && state.chatExpanded) {
      state.chatExpanded = false;
      renderApp();
      return;
    }
    if (
      event.target &&
      event.target.id === "karel-composer-input" &&
      event.key === "Enter" &&
      (event.ctrlKey || event.metaKey)
    ) {
      event.preventDefault();
      submitQuestion();
      return;
    }
    if (event.target && event.target.getAttribute("role") === "tab") {
      const versions = ["v0", "v1", "v2", "v3", "v4"];
      const idx = versions.indexOf(state.selectedVersion);
      if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
        event.preventDefault();
        const delta = event.key === "ArrowRight" ? 1 : -1;
        const next = versions[(idx + delta + versions.length) % versions.length];
        state.selectedVersion = next;
        renderApp({ scrollChatBottom: true });
        const nextBtn = document.getElementById(`tab-${next}`);
        if (nextBtn) nextBtn.focus();
      }
    }
  });

  bootstrap();
})();
