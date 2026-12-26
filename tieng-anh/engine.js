// Player logic. The page calls Dictation.start(ytHost, render) once, then Dictation.open(id) to play a
// lesson (lessons/<id>.js is loaded on demand) and Dictation.close() to leave it. render() draws from the
// state object it receives; buttons call the actions on Dictation.
//
// Every lesson plays from YouTube ("yt" = video id) through the IFrame API, in ytHost. No video is stored.
//
// state.step:  1 = listen and write, 2 = check the answer, 3 = listen and repeat
// state.phase: "loading"   the video is not ready yet
//              "blocked"   waiting for Start: the lesson was just opened, or the browser refused to start sound
//              "playing"   the line is playing
//              "write"     step 1, line finished, learner writes on paper
//              "check"     step 2, answer shown
//              "yourturn"  step 3, learner says the line (progress 0..1)
//              "recording" step 3, the learner's turn while recording is on (progress 0..1)
//              "playback"  step 3, playing the learner's recording
//              "done"      step 3 finished
//              "finished"  the last line of the lesson is done
(function () {
  window.LESSONS = [];   // lessons/<id>.js files push themselves here when loaded

  // ---------- YouTube: load(lesson, onReady, onError), time(), seek(t), play() -> Promise, pause(), show(on) ----------
  function ytSource(host) {
    let p = null, apiP = null, ready = false, onReady = null, onFail = null, state = -1;
    let want = "", up = false; // the video asked for last; the player has said it is ready and takes orders
    let lastT = 0, lastAt = 0, waitPlay = null;
    // A pause asked for takes effect a little later (a phone can run on 0.5 s into the next line): how much later
    // is measured at every stop at a line's end, kept between visits, and the next stop is asked for that much earlier.
    let lag = Math.min(1, +localStorage.getItem("ta:lag") || 0), stopAsked = null, stopWait = 0;
    // On an iPhone or iPad the sound runs on about half a second after YouTube says the video stopped (measured on an
    // iPhone: stopped at 35.70 by YouTube's time, heard up to about 36.25), and nothing in the page can see it. The same
    // half second is used on phones, tablets and the TV box (the launcher's WebView); a computer needs a quarter.
    const UA = navigator.userAgent;
    const PHONE_OR_TV = /Android|iPhone|iPad|iPod|TVApp/.test(UA) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1); // last: iPad
    const EARLY = PHONE_OR_TV ? 0.5 : 0.25;
    const YT_ERR = { 2: "bad video id", 5: "cannot play in this player", 100: "video removed or private",
                     101: "the owner does not allow embedding", 150: "the owner does not allow embedding" };
    const api = () => apiP || (apiP = new Promise((ok, no) => {
      window.onYouTubeIframeAPIReady = ok;
      const s = document.createElement("script");
      s.src = "https://www.youtube.com/iframe_api";
      s.onerror = () => { apiP = null; s.remove(); no(); }; // not kept: the next lesson opened asks again
      document.head.appendChild(s);
    }));
    function noCaptions() { try { p.unloadModule("captions"); p.unloadModule("cc"); } catch (e) {} }
    function onState(e) {
      state = e.data;
      if (state === 5 && !ready) { ready = true; onReady && onReady(); }      // cued (second video onwards)
      if (state === 2 && stopAsked !== null) {
        const asked = stopAsked; stopAsked = null;
        // the time YouTube reports right at the stop can still be an old one: read it a second later
        const mine = stopWait = setTimeout(() => {
          if (stopWait !== mine || state !== 2) return;
          const over = p.getCurrentTime() - asked;
          if (over >= 0 && over < 2) { lag = Math.min(1, lag * 0.5 + over * 0.5); localStorage.setItem("ta:lag", lag.toFixed(3)); }
        }, 1000);
      }
      if (state === 1) {
        host.classList.remove("fresh"); // the picture is there: the episode's own cover goes
        lastT = p.getCurrentTime(); lastAt = performance.now(); noCaptions();
        if (waitPlay) { const w = waitPlay; waitPlay = null; clearInterval(w.timer); w.ok(); }
      }
    }
    return {
      load(L, readyCb, failCb) {
        ready = false; onReady = readyCb; onFail = failCb; want = L.yt;
        // subtitles burnt into the picture: a box hidden from cover[0] to cover[1] of its height (0 = top, 1 = bottom)
        // and from cover[2] to cover[3] of its width (whole width when not given)
        const c = L.cover || [1, 1];
        [["top", c[0]], ["bottom", c[1]], ["left", c[2] ?? 0], ["right", c[3] ?? 1]]
          .forEach(([k, v]) => host.style.setProperty("--cover-" + k, v));
        // Until the video first plays, YouTube stretches its cover picture over the whole frame, which is three times as
        // tall as what shows (see #yt iframe): it shows zoomed in and cut. The episode's own cover is laid over it at the
        // picture's true size instead. (hqdefault is 4:3 with black bands; filling the 16:9 box cuts the bands off.)
        host.style.setProperty("--poster", 'url("https://i.ytimg.com/vi/' + encodeURIComponent(L.yt) + '/hqdefault.jpg")');
        host.classList.add("fresh");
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
                  up = true;
                  // another lesson was opened while the player was starting: it still holds the first one's video.
                  // Ask for the right one; "cued" (onState) then says ready, as for every later video.
                  if (want !== L.yt) { p.cueVideoById(want); return; }
                  ready = true; onReady && onReady();
                },
                onStateChange: onState,
                onApiChange: noCaptions,   // the captions part loads a moment after the video starts
                onError: e => onFail && onFail("YouTube cannot play this video (" + (YT_ERR[e.data] || "error " + e.data) + ")."),
              },
            });
          } else if (up) p.cueVideoById(L.yt); // still starting: its onReady asks for the video wanted by then
        }, () => failCb("Could not reach YouTube. Check the internet connection."));
      },
      // getCurrentTime() only changes a few times a second: between changes, count forward from the last one,
      // so a line stops on time instead of running into the next one.
      time() {
        if (!p || !ready) return 0;
        const t = p.getCurrentTime(), now = performance.now();
        if (t !== lastT) { lastT = t; lastAt = now; }
        return state === 1 ? lastT + Math.min(0.5, (now - lastAt) / 1000) : t;
      },
      seek(t) { stopAsked = null; stopWait = 0; p.seekTo(t, true); lastT = t; lastAt = performance.now(); },
      // Resolves when the video really plays. slow() is called (= sound maybe blocked, Start is shown) if it is still
      // not playing or loading after 3 s; while YouTube buffers or shows an ad it keeps waiting. It keeps waiting after
      // slow() too: the first play of a video can start later than that, and its line must still stop at its end.
      play(slow) {
        return new Promise(ok => {
          if (waitPlay) { clearInterval(waitPlay.timer); waitPlay = null; }
          p.playVideo();
          const t0 = performance.now();
          const w = waitPlay = { ok, timer: setInterval(() => {
            if (performance.now() - t0 > 3000 && state !== 3 && p.getPlayerState() !== 3) {
              clearInterval(w.timer); slow();
            }
          }, 300) };
        });
      },
      lag: () => lag + EARLY,
      // stop at the end of a line: also measures how late the pause comes
      stop() { if (p && ready && state === 1) stopAsked = this.time(); this.pause(); },
      pause() { if (waitPlay) { clearInterval(waitPlay.timer); waitPlay = null; } if (p && ready) p.pauseVideo(); },
      show(on) { host.hidden = !on; if (!on && p && ready) p.pauseVideo(); },
    };
  }

  // ---------- lesson state ----------
  let src, render, lesson, cur = 0, step = 1, phase = "loading", progress = 0, raf = 0, error = "";
  let active = false, ready = false, openAsk = 0;

  // Saved per lesson: cur = line to resume at, ok = numbers of the lines finished, done = how many that is.
  // Older saves have only done (the furthest line reached): those count as lines 0..done-1.
  const parse = s => { try { return JSON.parse(s) || {}; } catch (e) { return {}; } };
  // Opened with ?test: a guest. Starts from the real progress, but what is done then is kept in this tab only: it never
  // goes into the real progress, neither on this device nor in Firebase, and is forgotten when the tab closes.
  const GUEST = new URLSearchParams(location.search).has("test"), store = GUEST ? sessionStorage : localStorage;
  const load = id => parse(store.getItem("ta:" + id) || localStorage.getItem("ta:" + id));

  // ---------- the same progress on every device ----------
  // Each save is also kept in Firebase, as JSON text in tienganh/bo/<lesson id>. The page works from
  // localStorage; with no network (or no permission there) it simply goes on alone. Two saves of one lesson are put
  // together: every line finished on either of them counts, and the later one says where to resume.
  const CLOUD = "https://a2-1011-thoi-gian-default-rtdb.asia-southeast1.firebasedatabase.app/tienganh/bo";
  const cloudUrl = id => CLOUD + (id ? "/" + encodeURIComponent(id) : "") + ".json";
  const okOf = p => p.ok || Array.from({ length: p.done || 0 }, (_, i) => i);
  const merge = (a, b) => {
    const ok = [...new Set([...okOf(a), ...okOf(b)])].sort((x, y) => x - y), late = (b.at || 0) > (a.at || 0) ? b : a;
    return { cur: late.cur || 0, done: ok.length, ok, at: late.at || 0 };
  };
  const keep = (id, p) => store.setItem("ta:" + id, JSON.stringify(p));
  const push = (id, p) => { // the text of the save is itself sent as a JSON string
    if (!GUEST) fetch(cloudUrl(id), { method: "PUT", body: JSON.stringify(JSON.stringify(p)), keepalive: true }).catch(() => {});
  };
  let synced = Promise.resolve(); // the latest pull
  function pull() {
    return synced = fetch(cloudUrl(), { cache: "no-store" }).then(r => r.ok ? r.json() : Promise.reject()).then(all => {
      let changed = false;
      LESSON_INDEX.forEach(({ id }) => {
        const mine = load(id), theirs = parse((all || {})[id]);
        if (!mine.at && !mine.done && !theirs.at) return; // never opened anywhere
        const both = merge(mine, theirs), lacks = p => JSON.stringify(merge(p, {})) !== JSON.stringify(both);
        if (lacks(mine)) { keep(id, both); changed = true; }
        if (lacks(theirs)) push(id, both);
      });
      if (changed && D.onSync) D.onSync();
    }).catch(() => {});
  }
  const okLines = () => new Set(okOf(load(lesson.id)).filter(i => i < lesson.lines.length));
  const firstMissed = () => { const ok = okLines(); return lesson.lines.findIndex((_, i) => !ok.has(i)); }; // -1 = none
  let completed = false;  // the last missing line was just done
  let catchUp = false;    // going through the missed lines only
  const save = (lineDone, resumeAt = cur) => {
    const ok = okLines(), n = lesson.lines.length, before = ok.size;
    if (lineDone) ok.add(cur);
    if (before < n && ok.size === n) completed = true;
    const p = { cur: resumeAt, done: ok.size, ok: [...ok], at: Date.now() };
    keep(lesson.id, p);
    push(lesson.id, p);
  };

  // progressOnly: same moment, only the bar moved (the page then just resizes its bars, so buttons
  // are not rebuilt under the mouse)
  function emit(progressOnly) {
    const L = lesson.lines[cur];
    render({ progressOnly: !!progressOnly, lesson, cur, n: lesson.lines.length,
             step, phase, progress, error, rec: recOn, text: step === 1 ? null : L.t });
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
    if (v.audio) { v.audio.pause(); URL.revokeObjectURL(v.audio.src); } // the recording is not kept
  }
  function stopAll() { cancelAnimationFrame(raf); raf = 0; dropVoice(); if (ready) src.pause(); }

  // from: where to start (default: the start of the line)
  function playLine(after, from) {
    stopAll();
    if (!ready) { set("loading"); return; }
    const L = lesson.lines[cur];
    src.seek(from !== undefined ? Math.min(from, L.s) : L.s);
    set("playing", 0);
    const me = {};
    playLine.token = me;
    src.play(() => { if (playLine.token === me) set("blocked"); }).then(() => {
      if (playLine.token !== me) return;          // another line was started meanwhile
      if (phase === "blocked") set("playing", 0); // it started late, after Start was shown
      // nothing on the page shows how far a playing line is: only watch for its end
      const tick = () => {
        if (src.time() >= L.e - src.lag()) { src.stop(); after(); return; }
        raf = requestAnimationFrame(tick);
      };
      raf = requestAnimationFrame(tick);
    });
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

  // lead: coming from the line before with Next: the part with no words between the two lines plays too (step 1 only)
  function runStep(lead) {
    if (step === 1) playLine(() => set("write"), lead && cur > 0 ? lesson.lines[cur - 1].e : undefined);
    else if (step === 2) { stopAll(); set("check"); }
    else playLine(yourTurn);
  }

  // Step 3, the learner's turn: said once. With recording on it is recorded at the same time, then their voice plays
  // back, then the line again; without (or with no microphone) only the time is counted down.
  let recOn = localStorage.getItem("ta:rec") === "1";
  const plainTurn = () => countdown("yourturn", Math.max(1500, lineMs() * 1.5), () => { save(true); set("done"); });
  async function yourTurn() {
    if (!recOn) { plainTurn(); return; }
    const ask = micAsk;
    set("recording", 0);
    let stream;
    try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
    catch (e) { if (ask === micAsk) { error = "Microphone not available."; plainTurn(); } return; }
    if (ask !== micAsk) { stream.getTracks().forEach(t => t.stop()); return; } // the learner moved on meanwhile
    error = "";
    const chunks = [], rec = new MediaRecorder(stream), v = voice = { stream, rec, audio: null, dead: false };
    rec.ondataavailable = e => chunks.push(e.data);
    rec.onstop = () => {
      if (v.dead) return;
      stream.getTracks().forEach(t => t.stop());
      save(true);
      const original = () => { if (!v.dead) playLine(() => set("done")); };
      v.audio = new Audio(URL.createObjectURL(new Blob(chunks)));
      v.audio.onended = original;
      set("playback");
      v.audio.play().catch(original);
    };
    rec.start();
    countdown("recording", Math.max(2000, lineMs() * 1.5 + 800), () => rec.stop());
  }

  // What to tell the learner right now: icon (a name in the page's ICONS), two or three words, label of the main button.
  const COPY = {
    loading:   ["wait",   "Loading",        "Start"],
    blocked:   ["paper",  "Ready?",         "Start"],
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
    arrows: true, // Left / Right = line before / after, Up = replay; false = the arrows are left to the page
    start(ytHost, renderFn) {
      src = ytSource(ytHost); render = renderFn;
      document.addEventListener("keydown", e => {
        if (!active) return;
        if ((e.key === " " || e.key === "Enter") && e.target.closest("#player button")) return; // a button chosen with Tab presses itself
        if (e.key.startsWith("Arrow") && !D.arrows) return; // the page uses the arrows to choose a button (TV remote)
        if (e.key === "ArrowUp") { e.preventDefault(); D.replay(); }
        else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); D.primary(); } // Space = next step, like Enter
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
    async open(id) {
      const ask = ++openAsk;
      await Promise.race([synced, new Promise(ok => setTimeout(ok, 2000))]); // resume where another device stopped
      const find = () => LESSONS.find(x => x.id === id);
      if (!find()) await new Promise((ok, fail) => {
        const sc = document.createElement("script");
        sc.src = "lessons/" + encodeURIComponent(id) + ".js";
        sc.onload = ok; sc.onerror = fail;
        document.head.appendChild(sc);
      });
      if (ask === openAsk) D.pickLesson(find()); // not when the learner left meanwhile
    },
    close() { openAsk++; active = false; stopAll(); src.show(false); },
    pickLesson(L) {
      stopAll();
      active = true; lesson = L; error = ""; ready = false; completed = catchUp = false;
      src.show(true);
      cur = Math.min(load(L.id).cur || 0, L.lines.length - 1);
      save(); // marks the video as started (shows under "In progress")
      step = 1;
      set("loading");
      // answers for a lesson that was left meanwhile are ignored
      // ready: wait for Start instead of playing at once (the learner may not be looking yet)
      src.load(L, () => { if (lesson !== L) return; ready = true; set("blocked"); },
                  msg => { if (lesson !== L) return; error = msg; emit(); });
    },
    goTo(i, lead) {
      if (i < 0 || i >= lesson.lines.length) return;
      catchUp = false; error = ""; cur = i; save(); step = 1; runStep(lead);
    },
    goMissed() { const i = firstMissed(); D.goTo(i); catchUp = true; emit(); },
    nextLine() { D.goTo(cur + 1, true); },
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
        if (completed || (missed < 0 ? last || catchUp : last && !catchUp)) {
          stopAll(); completed = catchUp = false;
          save(false, Math.max(0, missed)); // opened again later: from the first missed line, or the first line
          set("finished");
        } else if (catchUp) D.goMissed();
        else D.nextLine();
      }
    },
    sync: pull, // get what the other devices did; D.onSync() is called when something changed here
    // The record button: on = the learner's turn in step 3 is recorded, then plays back (kept between visits).
    toggleRec() { recOn = !recOn; localStorage.setItem("ta:rec", recOn ? "1" : "0"); emit(); },
  };
})();
