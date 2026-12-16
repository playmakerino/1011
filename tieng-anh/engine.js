// Player logic. The page calls Dictation.start(ytHost, render) once, then Dictation.open(id) to play a
// lesson (lessons/<id>.js is loaded on demand) and Dictation.close() to leave it. render() draws from the
// state object it receives; buttons call the actions on Dictation.
//
// Every lesson plays from YouTube ("yt" = video id) through the IFrame API, in ytHost. No video is stored.
//
// state.step:  1 = listen and write, 2 = check the answer, 3 = listen and repeat
// state.phase: "loading"   the video is not ready yet
//              "blocked"   the browser refused to start sound, waiting for a click
//              "playing"   the line is playing (progress 0..1)
//              "write"     step 1, line finished, learner writes on paper
//              "check"     step 2, answer shown
//              "yourturn"  step 3, learner says the line (progress 0..1)
//              "recording" step 3, recording the learner (progress 0..1)
//              "playback"  step 3, playing the learner's recording
//              "done"      step 3 finished
//              "finished"  the last line of the lesson is done
(function () {
  window.LESSONS = [];   // lessons/<id>.js files push themselves here when loaded

  // ---------- YouTube: load(lesson, onReady, onError), time(), seek(t), play() -> Promise, pause(), show(on) ----------
  // Debug line (bottom of the screen) until stopping on time is confirmed on the phone: line end, time the stop was
  // asked at, time the video really stopped, the delay learnt, how often YouTube reports the time.
  const dbg = { gap: 0, last: "" };
  function showDbg(text) {
    let d = document.getElementById("dbg");
    if (!d) { d = document.createElement("div"); d.id = "dbg";
      d.style.cssText = "position:fixed;left:0;right:0;bottom:0;z-index:99;font:12px monospace;color:#9aa;background:#000c;padding:2px 6px;pointer-events:none";
      document.body.appendChild(d); }
    d.textContent = "v5 " + text;
  }
  function ytSource(host) {
    let p = null, apiP = null, ready = false, onReady = null, onFail = null, state = -1;
    let lastT = 0, lastAt = 0, waitPlay = null;
    // A pause asked for takes effect a little later (a phone can run on 0.5 s into the next line): how much later
    // is measured at every stop at a line's end, kept between visits, and the next stop is asked for that much earlier.
    let lag = Math.min(1, +localStorage.getItem("ta:lag") || 0), stopAsked = null, stopWait = 0;
    // On an iPhone or iPad the sound runs on about half a second after YouTube says the video stopped (measured on an
    // iPhone: stopped at 35.70 by YouTube's time, heard up to about 36.25), and nothing in the page can see it.
    const IOS = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    const EARLY = IOS ? 0.5 : 0;
    const YT_ERR = { 2: "bad video id", 5: "cannot play in this player", 100: "video removed or private",
                     101: "the owner does not allow embedding", 150: "the owner does not allow embedding" };
    const api = () => apiP || (apiP = new Promise((ok, no) => {
      window.onYouTubeIframeAPIReady = ok;
      const s = document.createElement("script");
      s.src = "https://www.youtube.com/iframe_api"; s.onerror = no;
      document.head.appendChild(s);
    }));
    function noCaptions() { try { p.unloadModule("captions"); p.unloadModule("cc"); } catch (e) {} }
    function onState(e) {
      state = e.data;
      if (state === 5 && !ready) { ready = true; onReady && onReady(); }      // cued (second video onwards)
      if (state === 2 && stopAsked !== null) {
        // the time YouTube reports at this moment can still be an old one: read it again a second later
        const asked = stopAsked, first = p.getCurrentTime(); stopAsked = null;
        showDbg(dbg.last + " dừng " + first.toFixed(2) + " ...");
        const mine = stopWait = setTimeout(() => {
          if (stopWait !== mine || state !== 2) return;
          const real = p.getCurrentTime(), over = real - asked;
          if (over >= 0 && over < 2) { lag = Math.min(1, lag * 0.5 + over * 0.5); localStorage.setItem("ta:lag", lag.toFixed(3)); }
          showDbg(dbg.last + " dừng " + first.toFixed(2) + ", 1 giây sau " + real.toFixed(2) + " trễ " + over.toFixed(2) +
                  " học " + lag.toFixed(2) + (EARLY ? " + iPhone " + EARLY.toFixed(2) : "") + " | báo giờ mỗi " + Math.round(dbg.gap) + "ms");
        }, 1000);
      }
      if (state === 1) {
        lastT = p.getCurrentTime(); lastAt = performance.now(); noCaptions();
        if (waitPlay) { const w = waitPlay; waitPlay = null; clearInterval(w.timer); w.ok(); }
      }
    }
    return {
      load(L, readyCb, failCb) {
        ready = false; onReady = readyCb; onFail = failCb;
        // YouTube refuses to play inside a page opened as a file (no web origin); say so instead of hanging
        if (location.protocol === "file:") {
          failCb("YouTube videos do not play when the page is opened as a file. Open http://localhost:8000/ instead.");
          return;
        }
        api().then(() => {
          if (!p) {
            const div = document.createElement("div"); host.appendChild(div);
            p = new YT.Player(div, {
              host: "https://www.youtube-nocookie.com", width: "100%", height: "100%", videoId: L.yt,
              // no controls, no captions (they would show the answer), no annotations, no keyboard in the iframe
              playerVars: { controls: 0, disablekb: 1, rel: 0, modestbranding: 1, playsinline: 1, iv_load_policy: 3,
                            fs: 0, cc_load_policy: 0, autoplay: 0, hl: "en", origin: location.origin },
              events: {
                onReady: () => {
                  // The picture inside the iframe does not follow when the frame changes size (window resized,
                  // phone turned): tell the player its new size every time.
                  const f = p.getIframe();
                  new ResizeObserver(() => { if (f.clientWidth) p.setSize(f.clientWidth, f.clientHeight); }).observe(f);
                  ready = true; onReady && onReady();
                },
                onStateChange: onState,
                onApiChange: noCaptions,   // the captions part loads a moment after the video starts
                onError: e => onFail && onFail("YouTube cannot play this video (" + (YT_ERR[e.data] || "error " + e.data) + ")."),
              },
            });
          } else p.cueVideoById(L.yt);
        }, () => failCb("Could not reach YouTube. Check the internet connection."));
      },
      // getCurrentTime() only changes a few times a second: between changes, count forward from the last one,
      // so a line stops on time instead of running into the next one.
      time() {
        if (!p || !ready) return 0;
        const t = p.getCurrentTime(), now = performance.now();
        if (t !== lastT) { if (state === 1 && now - lastAt < 3000) dbg.gap = dbg.gap ? dbg.gap * 0.8 + (now - lastAt) * 0.2 : now - lastAt; lastT = t; lastAt = now; }
        return state === 1 ? lastT + Math.min(0.5, (now - lastAt) / 1000) : t;
      },
      seek(t) { stopAsked = null; stopWait = 0; p.seekTo(t, true); lastT = t; lastAt = performance.now(); },
      // Resolves when the video really plays. Rejects (= sound blocked, needs a click) if it is still not playing
      // or loading after 3 s; while YouTube buffers or shows an ad it keeps waiting.
      play() {
        return new Promise((ok, fail) => {
          if (waitPlay) { clearInterval(waitPlay.timer); waitPlay = null; }
          p.playVideo();
          const t0 = performance.now();
          const w = waitPlay = { ok, timer: setInterval(() => {
            if (performance.now() - t0 > 3000 && state !== 3 && p.getPlayerState() !== 3) {
              clearInterval(w.timer); if (waitPlay === w) waitPlay = null; fail();
            }
          }, 300) };
        });
      },
      lag: () => lag + EARLY,
      // stop at the end of a line: also measures how late the pause comes
      stop(end) {
        if (p && ready && state === 1) {
          stopAsked = this.time();
          dbg.last = "cắt " + end.toFixed(2) + " lệnh " + stopAsked.toFixed(2) + " (youtube báo " + p.getCurrentTime().toFixed(2) + ")";
          showDbg(dbg.last + " ...");
        }
        this.pause();
      },
      pause() { if (waitPlay) { clearInterval(waitPlay.timer); waitPlay = null; } if (p && ready) p.pauseVideo(); },
      show(on) { host.hidden = !on; if (!on && p && ready) p.pauseVideo(); },
    };
  }

  // ---------- lesson state ----------
  let src, render, lesson, cur = 0, step = 1, phase = "loading", progress = 0, raf = 0, error = "";
  let active = false, ready = false;

  // Saved per lesson: cur = line to resume at, ok = numbers of the lines finished, done = how many that is.
  // Older saves have only done (the furthest line reached): those count as lines 0..done-1.
  const load = id => { try { return JSON.parse(localStorage.getItem("ta:" + id)) || {}; } catch (e) { return {}; } };
  const okLines = () => {
    const p = load(lesson.id);
    return new Set((p.ok || Array.from({ length: p.done || 0 }, (_, i) => i)).filter(i => i < lesson.lines.length));
  };
  const firstMissed = () => { const ok = okLines(); return lesson.lines.findIndex((_, i) => !ok.has(i)); }; // -1 = none
  let completed = false;  // the last missing line was just done
  let catchUp = false;    // going through the missed lines only
  const save = (lineDone, resumeAt = cur) => {
    const ok = okLines(), n = lesson.lines.length, before = ok.size;
    if (lineDone) ok.add(cur);
    if (before < n && ok.size === n) completed = true;
    localStorage.setItem("ta:" + lesson.id, JSON.stringify({ cur: resumeAt, done: ok.size, ok: [...ok], at: Date.now() }));
  };

  // progressOnly: same moment, only the bar moved (the page then just resizes its bars, so buttons
  // are not rebuilt under the mouse)
  function emit(progressOnly) {
    const L = lesson.lines[cur];
    render({ progressOnly: !!progressOnly, lesson, cur, n: lesson.lines.length,
             step, phase, progress, error, text: step === 1 ? null : L.t });
  }
  function set(p, prog) { phase = p; progress = prog || 0; emit(); }
  // The learner's recording in progress: { stream, rec, audio, dead }. Moving on at any moment drops it:
  // microphone off, voice silent, and its late events (dead) ignored.
  let voice = null, micAsk = 0;
  function dropVoice() {
    micAsk++; // also forgets a microphone question that is still open
    if (!voice) return;
    const v = voice; voice = null; v.dead = true;
    if (v.rec.state !== "inactive") v.rec.stop();
    v.stream.getTracks().forEach(t => t.stop());
    if (v.audio) v.audio.pause();
  }
  function stopAll() { cancelAnimationFrame(raf); raf = 0; dropVoice(); if (ready) src.pause(); }

  function playLine(after) {
    stopAll();
    if (!ready) { set("loading"); return; }
    const L = lesson.lines[cur];
    src.seek(L.s);
    set("playing", 0);
    const me = {};
    playLine.token = me;
    src.play().then(() => {
      if (playLine.token !== me) return;          // another line was started meanwhile
      const tick = () => {
        const t = src.time();
        if (t >= L.e - src.lag()) { src.stop(L.e); after(); return; }
        progress = Math.max(0, Math.min(1, (t - L.s) / (L.e - L.s))); emit(progress > 0);
        raf = requestAnimationFrame(tick);
      };
      raf = requestAnimationFrame(tick);
    }).catch(() => { if (playLine.token === me) set("blocked"); });
  }

  function countdown(p, ms, after) {
    const t0 = performance.now();
    const tick = () => {
      const k = (performance.now() - t0) / ms;
      if (k >= 1) { after(); return; }
      const same = phase === p; progress = k; phase = p; emit(same);
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
  }
  const lineMs = () => { const L = lesson.lines[cur]; return (L.e - L.s) * 1000; };

  function runStep() {
    if (step === 1) playLine(() => set("write"));
    else if (step === 2) { stopAll(); set("check"); }
    else playLine(() => countdown("yourturn", Math.max(1500, lineMs() * 1.5), () => { save(true); set("done"); }));
  }

  // What to tell the learner right now: icon (a name in the page's ICONS), two or three words, label of the main button.
  const COPY = {
    loading:   ["wait",   "Loading",        "Start"],
    blocked:   ["listen", "Ready?",         "Start"],
    "1playing":["listen", "Listen",         "Check"],
    write:     ["write",  "Write on paper", "Check"],
    "2playing":["listen", "Listen",         "Say it"],
    check:     ["look",   "Check your paper", "Say it"],
    "3playing":["listen", "Listen",         "Next"],
    yourturn:  ["say",    "Say it",         "Next"],
    recording: ["mic",    "Speak now",      "Next"],
    playback:  ["listen", "Your voice",     "Next"],
    done:      ["tick",   "Done",           "Next"],
    finished:  ["tick",   "Finished!",      "Episodes"],
  };
  const copy = s => {
    const c = COPY[s.phase === "playing" ? s.step + "playing" : s.phase];
    return { icon: c[0], title: c[1], primary: c[2] === "Next" && !catchUp && s.cur === s.n - 1 ? "Finish" : c[2] };
  };

  const D = window.Dictation = {
    copy,
    start(ytHost, renderFn) {
      src = ytSource(ytHost); render = renderFn;
      document.addEventListener("keydown", e => {
        if (!active || e.target.tagName === "INPUT") return;
        if ((e.key === " " || e.key === "Enter") && e.target.closest("#player button")) return; // a button chosen with Tab presses itself
        if (e.key === " " || e.key === "ArrowUp") { e.preventDefault(); D.replay(); }
        else if (e.key === "Enter") { e.preventDefault(); D.primary(); }
        else if (e.key === "ArrowRight") { e.preventDefault(); D.nextLine(); }
        else if (e.key === "ArrowLeft") { e.preventDefault(); D.prevLine(); }
        else if (e.key === "ArrowDown") e.preventDefault();
      });
      // Tab or app in the background: the browser stops the timing there, so stop the video too; start the line again on return.
      let resume = false;
      document.addEventListener("visibilitychange", () => {
        if (!active || !ready) return;
        if (document.hidden) {
          resume = ["playing", "yourturn", "recording", "playback"].includes(phase);
          if (resume) stopAll();
        } else if (resume) { resume = false; D.replay(); }
      });
      document.addEventListener("click", e => { if (e.detail && e.target.closest("button")) e.target.closest("button").blur(); });
    },
    progressOf: id => load(id),
    // Load lessons/<id>.js if needed, then start it.
    open(id) {
      const L = LESSONS.find(x => x.id === id);
      if (L) { D.pickLesson(L); return Promise.resolve(); }
      return new Promise((ok, fail) => {
        const sc = document.createElement("script");
        sc.src = "lessons/" + encodeURIComponent(id) + ".js";
        sc.onload = () => { const L2 = LESSONS.find(x => x.id === id); L2 ? (D.pickLesson(L2), ok()) : fail(); };
        sc.onerror = fail;
        document.head.appendChild(sc);
      });
    },
    close() { active = false; stopAll(); src.show(false); },
    pickLesson(L) {
      stopAll();
      active = true; lesson = L; error = ""; ready = false; completed = catchUp = false;
      src.show(true);
      cur = Math.min(load(L.id).cur || 0, L.lines.length - 1);
      save(); // marks the video as started (shows under "In progress")
      step = 1;
      set("loading");
      // answers for a lesson that was left meanwhile are ignored
      src.load(L, () => { if (lesson !== L) return; ready = true; runStep(); },
                  msg => { if (lesson !== L) return; error = msg; emit(); });
    },
    goTo(i) {
      if (i < 0 || i >= lesson.lines.length) return;
      catchUp = false; error = ""; cur = i; save(); step = 1; runStep();
    },
    goMissed() { const i = firstMissed(); D.goTo(i); catchUp = true; emit(); },
    nextLine() { D.goTo(cur + 1); },
    prevLine() { D.goTo(cur - 1); },
    replay() { if (phase === "finished") { D.goTo(0); return; } if (step === 3) runStep(); else playLine(() => set(step === 1 ? "write" : "check")); },
    // The one main action of the current moment (also the Enter / OK key).
    primary() {
      if (phase === "loading") return;
      if (phase === "blocked") { runStep(); return; }
      if (phase === "finished") { if (firstMissed() >= 0) D.goMissed(); else if (D.onHome) D.onHome(); return; }
      if (step === 1) { step = 2; runStep(); }
      else if (step === 2) { step = 3; runStep(); }
      else {
        save(true); // counts as done even when "Say it" was cut short
        const last = cur + 1 >= lesson.lines.length, missed = firstMissed();
        if (completed || (missed < 0 ? last : last && !catchUp)) {
          stopAll(); completed = catchUp = false;
          save(false, Math.max(0, missed)); // opened again later: from the first missed line, or the first line
          set("finished");
        } else if (catchUp) D.goMissed();
        else D.nextLine();
      }
    },
    async record() {
      if (phase !== "done") return;
      stopAll();
      const ask = micAsk;
      let stream;
      try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
      catch (e) { if (ask === micAsk) { error = "Microphone not available."; emit(); } return; }
      if (ask !== micAsk) { stream.getTracks().forEach(t => t.stop()); return; } // the learner moved on meanwhile
      error = "";
      const chunks = [], rec = new MediaRecorder(stream), v = voice = { stream, rec, audio: null, dead: false };
      rec.ondataavailable = e => chunks.push(e.data);
      rec.onstop = () => {
        if (v.dead) return;
        stream.getTracks().forEach(t => t.stop());
        const original = () => { if (!v.dead) playLine(() => set("done")); };
        v.audio = new Audio(URL.createObjectURL(new Blob(chunks)));
        v.audio.onended = original;
        set("playback");
        v.audio.play().catch(original);
      };
      rec.start();
      countdown("recording", Math.max(2000, lineMs() * 1.5 + 800), () => rec.stop());
    },
  };
})();
