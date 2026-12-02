/* Open self-serve route (join.html). The only thing this page sends is the consent record, when the
 * participant presses 同意並送出 (its CSP allows connect-src to the inbox origin only).
 *
 * The participant picks 聽眾 or 撰稿人, ticks the consent v5 items, and gets a random code made in
 * the browser: "OL-" (listener) or "OW-" (describer) plus 5 characters from
 * 23456789ABCDEFGHJKMNPQRSTUVWXYZ (crypto.getRandomValues). Describers also get one of the four
 * counterbalancing rows, each with probability 1/4: the row follows from the code's 5 random
 * characters (GC.rowForCode), so it is the same on every device. 同意並送出 makes the code and sends
 * the consent record {version, items, at} to the inbox at once (kind "consent"), so the person never
 * has to agree again, on any device. The record (never the name) is also kept in this browser and,
 * as a short token, in the next link, and goes with every 送出 of that code from this device. A
 * describer who chooses 可以 and 願意 types their legal name here; it goes only into this one
 * consent submission (payload.licence), never into storage, links or later submissions.
 *
 * Site v6 (2 December 2026): three steps with a progress indicator (1 choose a role, 2 the consent and
 * the required boxes, 3 the code and one start button), and English (assets/lang.js; GC.L picks the
 * words). What is sent is unchanged: the consent items stay in Chinese (GC.OPEN_CONSENT_ITEMS) in both
 * languages; GC.envelope adds only payload.ui_lang and payload.site_version.
 *
 * Codes are issued only inside the trial window by this device's clock. join.html#test=1 issues
 * test codes (TOL-..., TOW-...) at any time; tests are always accepted by the inbox and are never
 * counted.
 */
(function () {
  "use strict";
  var GC = window.GC;
  var CURRENT_KEY = "gc-open:current";

  var params = GC.readParams();
  var testMode = params.test === "1";

  var $ = function (id) { return document.getElementById(id); };
  var statusEl = $("j-status");
  var L = GC.L;
  var EN = GC.EN;
  var WT = EN ? GC.WINDOW_TEXT_EN : GC.WINDOW_TEXT;
  var ROLE_NAME = { listener: L("聽眾", "Listener"), writer: L("撰稿人", "Describer") };

  // --- Steps (1 role, 2 consent, 3 code) ------------------------------------------
  // Focus moves to the step heading without its own scroll; the page then shows the progress bar at the top.
  function focusStep(h) {
    try { h.focus({ preventScroll: true }); } catch (e) { h.focus(); }
    var bar = $("progress");
    if (bar && bar.scrollIntoView) bar.scrollIntoView({ block: "start" });
  }
  function setStep(n, focus) {
    // The browser may restore the role and the ticks after this script ran (a reload on Back from
    // consent.html restores form state without a "change" event), so show the matching sections first.
    sync();
    $("progress").hidden = false;
    // Step 1 showed the window and its end; later steps keep the screen for the task (a closed window's
    // message stays).
    $("window-msg").hidden = n > 1 && state === "open";
    for (var i = 1; i <= 3; i++) {
      var li = $("prog-" + i);
      if (i === n) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
      li.className = i < n ? "done" : "";
    }
    if (n <= 2) {
      $("step-1").hidden = n !== 1;
      $("step-2").hidden = n !== 2;
    }
    if (n === 2) {
      var r = checked("j-role");
      $("role-chosen").textContent = r ? L("你選了：", "You chose: ") + ROLE_NAME[r] + L("。要改的話，按「上一步」。", ". To change it, press Back.") : "";
    }
    if (focus) {
      focusStep($(n === 1 ? "h-step-1" : n === 2 ? "h-step-2" : "h-code"));
    }
  }

  function checked(name) {
    var el = document.querySelector("input[name='" + name + "']:checked");
    return el ? el.value : "";
  }

  function sync() {
    var writer = checked("j-role") === "writer";
    $("j-writer").hidden = !writer;
    var yes = writer && checked("j-text") === "Y";
    $("j-sign-wrap").hidden = !yes;
    $("j-licence-wrap").hidden = !(yes && checked("j-sign") === "Y");
  }
  function licenceWanted() {
    return checked("j-role") === "writer" && checked("j-text") === "Y" && checked("j-sign") === "Y";
  }
  $("join-form").addEventListener("change", sync);
  // Restored form state (Back from consent.html, a reload) arrives without a "change" event.
  window.addEventListener("pageshow", sync);

  // --- Window -------------------------------------------------------------------
  var state = testMode ? "open" : GC.windowState();
  var msg = $("window-msg");
  if (testMode) $("test-msg").hidden = false;
  if (state === "before") {
    msg.textContent = L(WT.name + "的公開參加從 " + WT.start + "開始，到時候再回來這一頁取得代號。" +
      WT.name + "到 " + WT.end + "結束。",
      "Open participation in " + WT.name + " starts at " + WT.start + "; please come back to this page then to get your code. " +
      WT.name + " ends at " + WT.end + ".");
  } else if (state === "after") {
    msg.textContent = L(WT.name + "已經在 " + WT.end + "結束，這一頁不再產生新的代號。謝謝你的關心。",
      WT.name + " ended at " + WT.end + "; this page no longer makes new codes. Thank you for your interest.");
  } else {
    msg.textContent = L("現在是" + WT.name + "的試用時間，可以取得代號。" + WT.name + "到 " + WT.end + "結束，請在這之前做完並按「送出」。",
      WT.name + " is open now: you can get a code. It ends at " + WT.end + "; please finish and press \u201cSend\u201d before then.");
  }

  // --- Result -------------------------------------------------------------------
  function spell(code) {
    if (EN) {
      return "Letter by letter: " + code.split("").map(function (ch) {
        return ch === "-" ? "dash" : ch;
      }).join(", ") + ".";
    }
    return "一個字一個字唸：" + code.split("").map(function (ch) {
      return ch === "-" ? "減號" : ch;
    }).join("、") + "。";
  }

  function nextLink(cur) {
    var token = cur.consent ? "&consent=" + encodeURIComponent(cur.token || "") : "";
    var page = EN ? "?lang=en" : "";
    if (cur.role === "listener") {
      return "listen.html" + page + "#code=" + encodeURIComponent(cur.code) + "&round=1&mode=open" + token;
    }
    return "kit.html" + page + "#code=" + encodeURIComponent(cur.code) + "&round=1&mode=open&row=" + GC.rowForCode(cur.code) + token;
  }

  function showResult(cur, fresh) {
    $("form-section").hidden = true;
    $("result").hidden = false;
    setStep(3, false);
    $("code-show").textContent = cur.code;
    $("code-spell").textContent = spell(cur.code);
    var link = $("next-link");
    link.setAttribute("href", nextLink(cur));
    var before = fresh ? "" : L("這臺裝置之前拿過這個代號。", "This device got this code earlier. ");
    if (cur.role === "listener") {
      $("next-text").textContent = before + L("請打開聆聽頁。代號已經放在連結裡，會自動帶入。",
        "Open the listening page. Your code is in the link and fills in by itself.");
      link.textContent = L("開始聆聽（聆聽頁）", "Start listening (listening page)");
      $("move-text").textContent = L("要換到另一臺裝置聽的話，請按「複製下一步的連結」，傳到那臺裝置上打開，" +
        "或在那臺裝置的聆聽頁輸入代號。你已經同意過，換裝置不用再同意。",
        "To listen on another device, press \u201cCopy the link to the next step\u201d and open it there, or type your code " +
        "on that device's listening page. You have already agreed; you do not need to agree again.");
    } else {
      $("next-text").textContent = before + L("請打開你的工作清單：上面有四個步驟的連結，照順序做，最後回答幾個問題。代號已經放在連結裡。" +
        "可以把工作清單加入書籤，下次從那裡繼續。",
        "Open your work list: it links to four steps; do them in order, then answer a few questions. Your code is in the link. " +
        "You can bookmark the work list and continue from it next time.");
      link.textContent = L("打開撰稿人工作清單", "Open the describer's work list");
      $("move-text").textContent = L("撰寫頁和審閱頁請用電腦的瀏覽器。現在用的是手機的話，請按「複製下一步的連結」，" +
        "傳到電腦上打開。你已經同意過，換裝置不用再同意。",
        "Please use a computer browser for the writing and review pages. If you are on a phone now, press \u201cCopy the link " +
        "to the next step\u201d and open it on a computer. You have already agreed; you do not need to agree again.");
    }
    if (!fresh) showConsentReceipt(cur.code, cur);
    if (fresh) focusStep($("h-code"));
  }

  $("copy-link").addEventListener("click", function () {
    var href = $("next-link").href; // absolute address, with the code and the consent token
    GC.copyText(href, null).then(function (ok) {
      GC.announce($("code-status"), ok ? L("已複製下一步的連結。請貼到訊息或 email 傳給自己，在另一臺裝置上打開。",
        "Link copied. Paste it into a message or e-mail to yourself and open it on the other device.")
        : L("沒有複製成功。請在「下一步」的按鈕上用瀏覽器的選單複製連結。",
          "Could not copy. Please copy the link from the browser's menu on the next-step button."));
    });
  });

  $("copy-code").addEventListener("click", function () {
    var code = $("code-show").textContent;
    GC.copyText(code, null).then(function (ok) {
      GC.announce($("code-status"), ok ? L("已複製代號 " + code + "。", "Code " + code + " copied.")
        : L("沒有複製成功，請自己記下代號：" + code + "。", "Could not copy; please write your code down: " + code + "."));
    });
  });

  $("new-person").addEventListener("click", function () {
    if (!window.confirm(L("確定要換另一個人嗎？你的代號會從這一頁消失，請先記下來。",
      "Switch to another person? Your code will disappear from this page, so note it first."))) return;
    GC.store.remove(CURRENT_KEY);
    pending = null;
    gen += 1;
    retryBtn.hidden = true;
    sendStatus.textContent = "";
    $("join-form").reset();
    sync();
    $("result").hidden = true;
    if (state === "open") {
      $("form-section").hidden = false;
      setStep(1, false);
      $("j-role-l").focus();
      GC.announce($("j-status-1"), L("已經清除。下一位請重新選擇參加方式並勾選。", "Cleared. The next person, please choose a role and tick the boxes again."));
    } else {
      $("progress").hidden = true;
      msg.setAttribute("tabindex", "-1");
      msg.focus();
    }
  });

  // --- Send the consent record ------------------------------------------------------
  var sendStatus = $("send-status");
  var retryBtn = $("consent-retry");
  var pending = null; // {body} still to send; holds the name only in memory, for 再送一次
  var gen = 0;        // bumped for every new person, so a late answer for the previous one is ignored
  function receiptKey(code) { return GC.receiptKey("consent", code); }
  function licencePendingKey(code) { return "gc-licence-pending:" + code; } // a flag, never the name
  function errText(r) {
    if (EN) {
      return GC.sendErrorText(r).replace(/ Please use the other way below[^.]*\./g, " Please try again in a few minutes.")
        .replace(/,? or use the other way below[^.]*\./g, ".");
    }
    return GC.sendErrorText(r).replace(/請改用下面的方法傳給 Ted/g, "請過幾分鐘再試").replace(/，或改用下面的方法傳給 Ted/g, "");
  }
  function licenceLink(code) {
    var a = document.createElement("a");
    a.setAttribute("href", "consent.html#code=" + encodeURIComponent(code));
    a.textContent = L("同意書頁（代號已經帶入）", "the consent page (your code is filled in)");
    return a;
  }
  // After a reload: say whether the consent record reached Ted, and offer to send it again if not.
  function showConsentReceipt(code, cur) {
    var r = GC.store.get(receiptKey(code));
    if (r && r.id) {
      sendStatus.classList.remove("err");
      sendStatus.textContent = L("同意紀錄已經送給 Ted：" + GC.receiptText(r) + "不用再同意。",
        "Your consent record reached Ted: " + GC.receiptText(r) + "No need to agree again.");
      return;
    }
    var rec = GC.consentFor(code, cur && cur.token);
    if (!rec) return;
    pending = { body: GC.envelope("consent", code, "join " + GC.CONSENT_VERSION,
      { format: "gapcaster-consent/1", page_version: GC.CONSENT_VERSION, route: "open", role: cur.role }, rec) };
    sendStatus.classList.add("err");
    sendStatus.textContent = "";
    sendStatus.appendChild(document.createTextNode(L("同意紀錄還沒送到 Ted。請按「再送一次同意紀錄」。",
      "Your consent record has not reached Ted yet. Please press \u201cSend the consent record again\u201d. ")));
    if (GC.store.get(licencePendingKey(code))) {
      sendStatus.appendChild(document.createTextNode(L("你的本名和授權聲明也還沒送到：請打開", "Your legal name and licence statement have not arrived either: please open ")));
      sendStatus.appendChild(licenceLink(code));
      sendStatus.appendChild(document.createTextNode(L("，重新打上本名、勾選授權聲明，按「同意並送出」。送到以前，你的文字只用來計算數字。",
        ", type your legal name again, tick the licence statement and press the agree-and-send button. Until it arrives, your text is used only to compute numbers.")));
    }
    retryBtn.hidden = false;
  }
  function sendConsent() {
    if (!pending) return;
    retryBtn.hidden = true;
    GC.announce(sendStatus, L("正在送出同意紀錄，最多等 15 秒。", "Sending your consent record; this takes at most 15 seconds."));
    var body = pending.body;
    var mine = gen;
    GC.send(body).then(function (r) {
      if (mine !== gen) return;
      if (r.ok) {
        pending = null;
        GC.store.set(receiptKey(body.code), { id: r.id, received_at: r.received_at });
        if (body.payload && body.payload.licence) GC.store.remove(licencePendingKey(body.code));
        sendStatus.classList.remove("err");
        GC.announce(sendStatus, L("同意紀錄已經送給 Ted：" + GC.receiptText(r) + "不用再同意。",
          "Your consent record reached Ted: " + GC.receiptText(r) + "No need to agree again."));
        return;
      }
      sendStatus.classList.add("err");
      var named = body.payload && body.payload.licence;
      GC.announce(sendStatus, L("同意紀錄還沒送到 Ted：", "Your consent record has not reached Ted yet: ") + errText(r) +
        (named ? L("你的本名和授權聲明要送到以後才算數；請按「再送一次同意紀錄」。還是不行的話，過一陣子到同意書頁（填上你的代號）再按一次「同意並送出」；一直不行，請寫信告訴 Ted 發生了什麼事。",
                   " Your legal name and licence statement count only once they arrive; please press \u201cSend the consent record again\u201d. If that fails, try again later on the consent page (with your code); if it keeps failing, please write to Ted and say what happened.")
               : L("不用擔心：你在這臺裝置的其他頁按「送出」時，同意紀錄會跟著作答一起送出。也可以按「再送一次同意紀錄」。",
                   " Don't worry: when you press \u201cSend\u201d on the other pages on this device, the consent record goes with your answers. You can also press \u201cSend the consent record again\u201d.")));
      retryBtn.hidden = false;
    });
  }
  retryBtn.addEventListener("click", function (ev) { ev.preventDefault(); sendConsent(); });

  // --- Issue a code ---------------------------------------------------------------
  function allTicked() {
    var boxes = document.querySelectorAll("#j-agree input[type=checkbox]");
    for (var i = 0; i < boxes.length; i++) if (!boxes[i].checked) return false;
    return true;
  }
  function ready() {
    if (!checked("j-role")) {
      setStep(1, false);
      GC.announce($("j-status-1"), L("請先選擇參加方式：聽眾或撰稿人。", "Please choose a role first: listener or describer."));
      $("j-role-l").focus();
      return false;
    }
    var boxes = document.querySelectorAll("#j-agree input[type=checkbox]");
    for (var i = 0; i < boxes.length; i++) {
      if (!boxes[i].checked) {
        var label = document.querySelector("label[for='" + boxes[i].id + "']");
        GC.announce(statusEl, L("還有一項沒有勾：" + (label ? label.textContent.trim() : "") + "每一項都要勾，才能取得代號。",
          "One item is not ticked: \u201c" + (label ? label.textContent.trim() : "") + "\u201d Every item must be ticked to get a code."));
        boxes[i].focus();
        return false;
      }
    }
    if (checked("j-role") === "writer") {
      if (!checked("j-text")) {
        GC.announce(statusEl, L("請先回答選項 A：你的文字可以放進參賽作品嗎？", "Please answer option A first: may your text go into the competition entry?"));
        $("j-text-yes").focus();
        return false;
      }
      if (checked("j-text") === "Y" && !checked("j-sign")) {
        GC.announce(statusEl, L("請先回答選項 A-1：主辦單位要求時，你願意提供本名並簽署嗎？", "Please answer option A-1 first: if the organiser requires it, are you willing to give your legal name and sign?"));
        $("j-sign-yes").focus();
        return false;
      }
      if (licenceWanted() && !GC.oneLine($("j-name").value)) {
        GC.announce(statusEl, L("你選了「願意」：請打上你的本名。不想提供本名的話，請改選「不願意」。", "You chose \u201cwilling\u201d: please type your legal name. If you would rather not give it, choose \u201cnot willing\u201d instead."));
        $("j-name").focus();
        return false;
      }
      if (licenceWanted() && !$("j-lic-ok").checked) {
        GC.announce(statusEl, L("你選了「願意」：請勾選同意第 7 節的授權聲明。", "You chose \u201cwilling\u201d: please tick to agree to the licence statement in section 7."));
        $("j-lic-ok").focus();
        return false;
      }
    }
    return true;
  }

  $("join-form").addEventListener("submit", function (ev) {
    ev.preventDefault();
    // Enter pressed on step 1 (implicit submission) always means "next": nobody agrees without seeing
    // step 2, even when the browser restored ticked boxes there (Back from consent.html).
    if (!$("step-1").hidden) { $("to-step-2").click(); return; }
    var now = testMode ? "open" : GC.windowState();
    if (now !== "open") {
      GC.announce(statusEl, now === "before"
        ? L("還沒到試用時間，不能取得代號。" + WT.name + "的公開參加從 " + WT.start + "開始。",
            "The trial has not started yet, so no code can be made. Open participation in " + WT.name + " starts at " + WT.start + ".")
        : L(WT.name + "已經結束，不能取得代號。", WT.name + " has ended; no code can be made."));
      return;
    }
    if (!ready()) return;
    var role = checked("j-role");
    var writer = role === "writer";
    var code = GC.newOpenCode((testMode ? "T" : "") + (writer ? "OW-" : "OL-"));
    var atMs = Date.now();
    var flags = "";
    var items = GC.OPEN_CONSENT_ITEMS.slice();
    if (writer) {
      var a = checked("j-text");
      var a1 = a === "Y" ? checked("j-sign") : "";
      var b = a === "Y" && a1 === "Y" ? checked("j-ccby") : "";
      flags = a + (a1 || "-") + (b || "-");
      items.push(GC.CHOICE_TEXT.A[a]);
      if (a1) items.push(GC.CHOICE_TEXT.A1[a1]);
      if (b) items.push(GC.CHOICE_TEXT.B[b]);
    }
    var consent = { version: GC.CONSENT_VERSION, items: items, at: new Date(atMs).toISOString() };
    var cur = { code: code, role: role, consent: true, token: GC.consentToken(atMs, flags) };
    if (writer) cur.row = GC.rowForCode(code);
    GC.rememberConsent(code, consent);
    GC.store.set(CURRENT_KEY, cur);
    if (licenceWanted()) GC.store.set(licencePendingKey(code), 1);
    statusEl.textContent = "";
    var payload = { format: "gapcaster-consent/1", page_version: GC.CONSENT_VERSION, route: "open", role: role };
    if (licenceWanted()) {
      payload.licence = { statement: "試用同意書 " + GC.CONSENT_VERSION + " 第 7 節授權聲明", agreed: true, name: GC.oneLine($("j-name").value).slice(0, 60) };
    }
    gen += 1;
    pending = { body: GC.envelope("consent", code, "join " + GC.CONSENT_VERSION, payload, consent) };
    $("j-name").value = "";
    showResult(cur, true);
    sendConsent();
  });

  // --- Init ---------------------------------------------------------------------
  // A code from an earlier round (its consent token names an older version: round 1's codes carry v4)
  // is not shown again as this device's code, so round 2 starts with the form. Its record and
  // receipts stay on the device untouched.
  function thisRound(cur) {
    return typeof cur.token === "string" && cur.token.indexOf(GC.CONSENT_VERSION + ".") === 0;
  }
  var saved = GC.store.get(CURRENT_KEY);
  // A test code (leading T) is shown again only in test mode.
  if (saved && GC.isOpenCode(saved.code) && thisRound(saved) && (testMode || saved.code.charAt(0) !== "T") &&
      (saved.role === "listener" || saved.role === "writer") &&
      (saved.role === "listener" || GC.rowForCode(saved.code))) {
    showResult(saved, false);
  } else if (state === "open") {
    $("form-section").hidden = false;
    setStep(1, false);
  }
  sync();

  $("to-step-2").addEventListener("click", function () {
    if (!checked("j-role")) {
      GC.announce($("j-status-1"), L("請先選擇參加方式：聽眾或撰稿人。", "Please choose a role first: listener or describer."));
      $("j-role-l").focus();
      return;
    }
    $("j-status-1").textContent = "";
    setStep(2, true);
  });
  $("back-step-1").addEventListener("click", function () {
    statusEl.textContent = "";
    setStep(1, true);
  });
})();
