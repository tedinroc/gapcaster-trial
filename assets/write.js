/* From-scratch writing page: plays one clip half, timestamped writing, timer, 送出 and JSON download.
 * The text leaves the page only when the describer presses 送出撰寫內容 (GC.send in common.js, to
 * the trial inbox, kind "write"), or when they download the file and e-mail it themselves.
 *
 * URL (hash preferred, it never reaches the server):
 *   write.html#code=W03&round=1&clip=A&half=2
 *   write.html#code=OW-7K3QX&round=1&clip=A&half=1&row=2&mode=open   (open route, from kit.html)
 *
 * One trial round only (25-29 November 2026): the round is always 1 (kept in the file name and the
 * JSON for continuity); the page never asks for it and ignores any other value in the link.
 */
(function () {
  "use strict";
  var GC = window.GC;
  // v3: 送出 button and the counterbalancing row in the JSON. v2: one round.
  var PAGE_VERSION = "v3";

  // Where each half starts inside the trial clip, in seconds. Half 1 always starts at 0.
  // Fill the two placeholders once the split points are fixed (tools/fill.py does this).
  var HALF_START_S = {
    A1: 0,
    A2: "42.083",
    B1: 0,
    B2: "46.25"
  };
  var L = GC.L;
  var CLIP_TITLE = GC.EN ? { A: "Clip A: Tears of Steel", B: "Clip B: Spring" } : { A: "片段 A：Tears of Steel", B: "片段 B：《Spring》" };
  var HALF_NAME = GC.EN ? { "1": "first half", "2": "second half" } : { "1": "前半", "2": "後半" };

  // Another personal link opened in this tab (different code, clip or half) must not reuse this
  // half's text and timer.
  GC.watchHash(["code", "clip", "half"]);

  var params = GC.readParams();
  var code = GC.cleanCode(params.code);
  // A link with a code of the wrong form is treated like no code: the setup form asks for it.
  var badLinkCode = !!code && !GC.validCode(code);
  if (badLinkCode) code = "";
  var round = 1;
  var clip = (params.clip || "").toUpperCase();
  var half = params.half === "1" || params.half === "2" ? params.half : "";
  if (clip !== "A" && clip !== "B") clip = "";
  var row = /^[1-4]$/.test(params.row || "") ? Number(params.row) : null;
  if (GC.isOpenCode(code)) row = GC.rowForCode(code); // an open describer's row follows from the code

  var $ = function (id) { return document.getElementById(id); };
  var statusEl = $("status");
  var textEl = $("text");
  var noteEl = $("timer-note");
  var video = $("video");

  // --- Setup ------------------------------------------------------------------
  $("setup-form").addEventListener("submit", function (ev) {
    ev.preventDefault();
    var c = GC.cleanCode($("in-code").value);
    var cl = $("in-clip-a").checked ? "A" : ($("in-clip-b").checked ? "B" : "");
    var h = $("in-half-1").checked ? "1" : ($("in-half-2").checked ? "2" : "");
    if (!c || !cl || !h) {
      $("who").textContent = L("請填代號，並選擇片段和哪一半。", "Please enter your code and choose the clip and the half.");
      GC.announce(statusEl, L("請填代號，並選擇片段和哪一半。", "Please enter your code and choose the clip and the half."));
      if (!c) $("in-code").focus();
      return;
    }
    if (!GC.validCode(c)) {
      $("in-code").setAttribute("aria-invalid", "true");
      $("who").textContent = GC.CODE_HELP;
      GC.announce(statusEl, GC.CODE_HELP);
      $("in-code").focus();
      return;
    }
    GC.goToHash("code=" + encodeURIComponent(c) + "&round=1&clip=" + cl + "&half=" + h +
      (GC.isOpenCode(c) ? "&mode=open" : ""));
  });

  if (!code || !clip || !half) {
    $("setup").hidden = false;
    if (badLinkCode) $("who").textContent = L("連結裡的代號用不了。" + GC.CODE_HELP + "請在下面重新輸入代號。", "The code in the link cannot be used. " + GC.CODE_HELP + " Please enter your code below.");
    if (code) $("in-code").value = code;
    if (clip) $("in-clip-" + clip.toLowerCase()).checked = true;
    if (half) $("in-half-" + half).checked = true;
    return; // nothing else to do until the setup is complete
  }

  $("work").hidden = false;
  var halfKey = clip + half;
  var halfStart = Number(HALF_START_S[halfKey]);
  var halfStartKnown = isFinite(halfStart);
  if (!halfStartKnown) {
    halfStart = 0;
    $("offset-warn").hidden = false;
  }
  var mediaPath = "media/write/" + clip + "_h" + half + ".mp4";
  // Heading with the English title marked as English for screen readers.
  var heading = $("h-clip");
  heading.removeAttribute("data-en"); // assets/lang.js must not overwrite the clip and half named here
  heading.textContent = "";
  if (clip === "A") {
    heading.appendChild(document.createTextNode(L("片段 A：", "Clip A: ")));
    var en = document.createElement("span");
    en.lang = "en";
    en.textContent = "Tears of Steel";
    heading.appendChild(en);
  } else {
    heading.appendChild(document.createTextNode(CLIP_TITLE[clip]));
  }
  heading.appendChild(document.createTextNode(L("，", ", ") + HALF_NAME[half]));
  video.setAttribute("src", mediaPath);
  if (clip === "A") {
    var track = document.createElement("track");
    track.kind = "subtitles";
    track.srclang = "zh-Hant-TW";
    track.label = "繁體中文字幕";
    track.src = "media/write/A_h" + half + ".zh-TW.vtt";
    track.default = true;
    video.appendChild(track);
  }
  $("video-link").setAttribute("href", mediaPath);

  var storageKey = "gc-write-" + PAGE_VERSION + ":" + code + ":r" + round + ":" + halfKey;

  // --- Timer ------------------------------------------------------------------
  // segments: [{s: ms, e: ms|null}]; finishedAt: ms|null
  var timer = { segments: [], finishedAt: null, lastTick: null };
  var tickHandle = null;

  function state() {
    if (timer.finishedAt) return "finished";
    if (!timer.segments.length) return "idle";
    return timer.segments[timer.segments.length - 1].e === null ? "running" : "paused";
  }

  function activeMs() {
    var now = Date.now();
    return timer.segments.reduce(function (sum, seg) {
      return sum + ((seg.e === null ? now : seg.e) - seg.s);
    }, 0);
  }

  function fmtClock(ms) {
    var t = Math.floor(ms / 1000);
    return GC.pad(Math.floor(t / 3600)) + ":" + GC.pad(Math.floor(t / 60) % 60) + ":" + GC.pad(t % 60);
  }

  var STATE_TEXT = GC.EN ? { idle: "Not started", running: "Timing", paused: "Paused", finished: "Finished" }
    : { idle: "還沒開始", running: "計時中", paused: "已暫停", finished: "已完成" };

  function render() {
    var st = state();
    $("timer").textContent = fmtClock(activeMs());
    $("timer-state").textContent = STATE_TEXT[st];
    $("t-start").disabled = st !== "idle";
    $("t-pause").disabled = st !== "running";
    $("t-resume").disabled = !(st === "paused" || st === "finished");
    $("t-resume").textContent = st === "finished" ? L("繼續（取消完成）", "Resume (undo finish)") : L("繼續", "Resume");
    $("t-finish").disabled = !(st === "running" || st === "paused");
    if (st === "running" && !tickHandle) {
      tickHandle = window.setInterval(function () {
        timer.lastTick = Date.now();
        $("timer").textContent = fmtClock(activeMs());
        if (Math.floor(timer.lastTick / 1000) % 10 === 0) save();
      }, 1000);
    } else if (st !== "running" && tickHandle) {
      window.clearInterval(tickHandle);
      tickHandle = null;
    }
  }

  function closeOpenSegment(at) {
    var last = timer.segments[timer.segments.length - 1];
    if (last && last.e === null) last.e = at;
  }

  $("t-start").addEventListener("click", function () {
    timer.segments.push({ s: Date.now(), e: null });
    timer.lastTick = Date.now();
    render(); save();
    GC.announce(statusEl, L("開始計時。", "Timer started."));
    $("t-pause").focus();
  });
  $("t-pause").addEventListener("click", function () {
    closeOpenSegment(Date.now());
    render(); save();
    GC.announce(statusEl, L("已暫停計時。", "Timer paused."));
    $("t-resume").focus();
  });
  $("t-resume").addEventListener("click", function () {
    timer.finishedAt = null;
    timer.segments.push({ s: Date.now(), e: null });
    timer.lastTick = Date.now();
    render(); save();
    GC.announce(statusEl, L("繼續計時。", "Timer resumed."));
    $("t-pause").focus();
  });
  function finish() {
    var now = Date.now();
    closeOpenSegment(now);
    timer.finishedAt = now;
    render(); save();
  }
  $("t-finish").addEventListener("click", function () {
    finish();
    GC.announce(statusEl, L("已完成，共計時 " + fmtClock(activeMs()) + "。請到「交回」按「送出撰寫內容」。",
      "Finished; timed " + fmtClock(activeMs()) + " in all. Please go to \u201cHand in\u201d and press \u201cSend your writing\u201d."));
    $("send").focus();
  });

  // --- Writing ----------------------------------------------------------------
  function fmtStamp(sec) {
    var ms = Math.max(0, Math.round(sec * 1000));
    var h = Math.floor(ms / 3600000);
    var m = Math.floor(ms / 60000) % 60;
    var s = Math.floor(ms / 1000) % 60;
    return GC.pad(h) + ":" + GC.pad(m) + ":" + GC.pad(s) + "." + GC.pad(ms % 1000, 3);
  }

  var LINE_RE = /^\s*\[(\d{1,2}):(\d{2})(?::(\d{2}))?(?:[.,](\d{1,3}))?\]\s*(.*)$/;

  function parseLines(text) {
    var lines = [];
    var unparsed = [];
    text.split(/\r?\n/).forEach(function (raw) {
      if (!raw.trim()) return;
      var m = LINE_RE.exec(raw);
      if (!m) { unparsed.push(raw.trim()); return; }
      if (!m[5].trim()) return; // a timestamp with no description yet
      var h = 0, mi, s;
      if (m[3] !== undefined) { h = Number(m[1]); mi = Number(m[2]); s = Number(m[3]); }
      else { mi = Number(m[1]); s = Number(m[2]); }
      var frac = m[4] ? Number((m[4] + "00").slice(0, 3)) / 1000 : 0;
      lines.push({ t: Math.round((h * 3600 + mi * 60 + s + frac) * 1000) / 1000, text: m[5].trim() });
    });
    return { lines: lines, unparsed: unparsed };
  }

  function updateLineInfo() {
    var p = parseLines(textEl.value);
    var msg = L("目前 " + p.lines.length + " 行有時間。", p.lines.length + " line(s) with a time so far. ");
    if (p.unparsed.length) msg += L("有 " + p.unparsed.length + " 行沒有時間或格式不符，下載時仍會保留原文。",
      p.unparsed.length + " line(s) have no time or a wrong format; their text is still kept.");
    $("line-info").textContent = msg;
  }

  function insertTime() {
    var stamp = "[" + fmtStamp((video.currentTime || 0) + halfStart) + "] ";
    var s = textEl.selectionStart, e = textEl.selectionEnd, v = textEl.value;
    var before = v.slice(0, s);
    var prefix = before.length && before.charAt(before.length - 1) !== "\n" ? "\n" : "";
    textEl.value = before + prefix + stamp + v.slice(e);
    var pos = (before + prefix + stamp).length;
    textEl.focus();
    textEl.setSelectionRange(pos, pos);
    save(); updateLineInfo();
    GC.announce(statusEl, L("已插入時間 ", "Inserted the time ") + stamp.trim());
  }

  $("insert-time").addEventListener("click", insertTime);
  textEl.addEventListener("keydown", function (ev) {
    if (!ev.altKey || ev.ctrlKey || ev.metaKey) return;
    if (ev.code === "KeyT") { ev.preventDefault(); insertTime(); }
    else if (ev.code === "KeyK") { ev.preventDefault(); if (video.paused) video.play(); else video.pause(); }
    else if (ev.code === "KeyJ") { ev.preventDefault(); video.currentTime = Math.max(0, video.currentTime - 5); }
  });
  textEl.addEventListener("input", function () { save(); updateLineInfo(); });
  noteEl.addEventListener("input", save);

  // --- Save / restore -----------------------------------------------------------
  function save() {
    GC.store.set(storageKey, { text: textEl.value, note: noteEl.value, timer: timer });
  }

  function restore() {
    var data = GC.store.get(storageKey);
    if (!data) return "";
    textEl.value = data.text || "";
    noteEl.value = data.note || "";
    if (data.timer && Array.isArray(data.timer.segments)) {
      timer = { segments: data.timer.segments, finishedAt: data.timer.finishedAt || null, lastTick: data.timer.lastTick || null };
      // If the page was closed while the timer ran, keep it running: writers may be working in
      // their own tool while this tab is closed or unloaded. Breaks without "pause" go in the note.
      var last = timer.segments[timer.segments.length - 1];
      if (last && last.e === null) {
        return L("已恢復這臺裝置上之前的內容。離開這一頁的期間，計時仍在進行；如果中間休息時沒有按暫停，請在計時備註寫下大約休息多久。",
          "Your earlier work on this device is restored. The timer kept running while you were away; if you took a break without pressing Pause, note roughly how long in the timer note.");
      }
    }
    return L("已恢復這臺裝置上之前的內容。", "Your earlier work on this device is restored.");
  }

  // --- Download -----------------------------------------------------------------
  // Times are UTC (toISOString), like the review pages' log: nothing sent reveals the time zone.
  function isoOrNull(ms) { return ms ? new Date(ms).toISOString() : null; }

  function exportData() {
    var p = parseLines(textEl.value);
    return {
      format: "gapcaster-write/1",
      page_version: PAGE_VERSION,
      participant: code,
      round: round,
      row: row,
      clip: clip,
      half: Number(half),
      half_start_s: halfStartKnown ? halfStart : null,
      media: mediaPath,
      started_at: timer.segments.length ? isoOrNull(timer.segments[0].s) : null,
      finished_at: isoOrNull(timer.finishedAt),
      active_seconds: Math.round(activeMs() / 1000),
      segments: timer.segments.map(function (seg) { return { start: isoOrNull(seg.s), end: isoOrNull(seg.e) }; }),
      timer_note: noteEl.value,
      text: textEl.value,
      lines: p.lines,
      unparsed_lines: p.unparsed,
      exported_at: new Date().toISOString(),
      // Open codes: the consent record travels with the downloaded file too (e-mail fallback).
      consent: GC.consentFor(code, params.consent)
    };
  }

  function download() {
    var data = JSON.stringify(exportData(), null, 2);
    var name = "gapcaster-write_" + code + "_r" + round + "_" + clip + "_h" + half + ".json";
    var blob = new Blob([data], { type: "application/json" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.setTimeout(function () { URL.revokeObjectURL(url); }, 10000);
    return name;
  }

  $("download").addEventListener("click", function () {
    var st = state();
    if (st === "running" || st === "paused") {
      var finishNow = window.confirm(L("你還沒有按「完成」。\n按「確定」：先結束計時再下載。\n按「取消」：下載目前的進度，計時不會停。",
        "You have not pressed Finish.\nOK: stop the timer, then download.\nCancel: download your progress; the timer keeps running."));
      if (finishNow) finish();
    }
    var name = download();
    GC.announce(statusEl, L("已下載 " + name + "。請用 email 附件寄給 Ted。", "Downloaded " + name + ". Please e-mail it to Ted as an attachment."));
  });

  // --- Send ---------------------------------------------------------------------
  var gate = GC.consentGate({ before: $("send").parentNode, root: "" });
  var needConsent = gate.update(code, params.consent);
  GC.sendButton({
    button: $("send"),
    status: $("send-status"),
    receipt: $("send-receipt"),
    help: $("send-help"),
    key: function () { return GC.receiptKey("write", code, halfKey); },
    build: function () {
      var g = gate.check(code, params.consent);
      if (g) return g;
      var st = state();
      if (st === "running" || st === "paused") {
        // 取消 means do not send (the usual meaning of Cancel). To send part-way, press 完成 first.
        if (!window.confirm(L("你還沒有按「完成」。\n按「確定」：結束計時並送出。\n按「取消」：不送出，繼續寫。",
            "You have not pressed Finish.\nOK: stop the timer and send.\nCancel: do not send; keep writing."))) {
          return { cancel: true };
        }
        finish();
      }
      save();
      var consent = GC.consentFor(code, params.consent);
      return { body: GC.envelope("write", code, "write " + PAGE_VERSION, exportData(), consent) };
    }
  });

  $("clear").addEventListener("click", function () {
    if (!window.confirm(L("確定要清除這臺裝置上的內容和計時嗎？清除後無法復原。請先確定已經送出成功，或 Ted 已經收到檔案。",
      "Clear the writing and timer on this device? This cannot be undone. Please make sure it was sent, or that Ted has the file, first."))) return;
    GC.store.remove(storageKey);
    textEl.value = "";
    noteEl.value = "";
    timer = { segments: [], finishedAt: null, lastTick: null };
    render(); updateLineInfo();
    GC.announce(statusEl, L("已清除這臺裝置上的內容和計時。", "The writing and timer on this device are cleared."));
  });

  // --- Init -------------------------------------------------------------------
  var restoredMsg = restore();
  $("who").textContent = GC.EN
    ? "Code " + code + ", " + CLIP_TITLE[clip] + ", " + HALF_NAME[half] + ". " +
      (GC.isOpenCode(code) ? "You are taking part openly (unpaid). " : "") +
      (needConsent ? "This device has no consent record for you; if you already pressed the agree-and-send button, ignore this (details in \u201cHand in\u201d). " : "") + restoredMsg
    : "代號 " + code + "，" + CLIP_TITLE[clip] + "，" + HALF_NAME[half] + "。" +
    (GC.isOpenCode(code) ? "你是公開參加（沒有酬勞）。" : "") +
    (needConsent ? "這臺裝置上沒有你的同意紀錄；已經按過「同意並送出」的話不用理會，說明在「交回」那一節。" : "") + restoredMsg;
  render();
  updateLineInfo();
  window.addEventListener("pagehide", save);
})();
