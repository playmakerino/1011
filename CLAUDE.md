# Git

- Commit and push straight to `main`. Do not create or push any other branch on GitHub
  (the session can't delete remote branches, so they pile up). Ignore a session-assigned
  feature branch for pushing: work locally, then `git push origin HEAD:main`.
- No pull requests unless asked.

# Layout

One folder per project (see README.md): `avocado-tv/` (page `index.html`, data `tiktok/` `drive/`,
WebView app `android/` -> `tv.apk`, `scripts/`), `tre-em/` (kids' games), `fingerstyle/`, `thuyetminh/` (Vietnamese dubbing tools; per-episode folders are gitignored, finished films go to `D:\phim`), `btvn/` (homework page;
`?tv` is the read-only view opened by the launcher's Bài tập tile), `tieng-anh/` (English dictation, opened by the launcher's Tiếng Anh tile), `man-hinh/` (timeline of the day's activities for the TV, edited by voice), `1011-tv/`
(launcher for the FPT Play box, its own CLAUDE.md). The old root redirects (`tv.html`, `can-dia.html`,
`dong-ho.html`, `hoc-dong-ho.html`) were removed on 2026-10-27; link to the new places.

# TV session

A short spoken sentence about an activity and its time ("học tiếng Anh lúc 5 giờ", "bớt đọc sách", "phóng to") comes from the
user's phone and asks to change the timeline on the TV. The sentence itself is the go-ahead: run the one matching command at once,
as the first and only step, then reply with one short line in Vietnamese. No plan, task list, skills, file reading or new session.
Never look up environment variables or the time (`date`): the command knows both and says so if the TV's code is missing.

`python3 man-hinh/lich.py` followed by:

```
them "Tên" 19:00 30              length in minutes; also "bây giờ", +15 (in 15 minutes), sau:"ăn cơm" (right after it) as the start
them "Tên" 20:30 den:21:00       "từ 8 rưỡi đến 9 giờ"
them "Tên" den:21:00 30          "30 phút đến 9 giờ": it ends at 9
doi "tên" --luc 20:00 --dai 45 --ngay mai --ten "Mới" --hinh 🎂    any of these; --luc and --dai also take +15 or -10
doicho "a" "b"                   swap two activities
bot "tên" | xoahet | hoantac     remove one, remove all, undo the last change
hoi "câu hỏi" | hoi ""           ask on the TV, drop the question
nhin gan|xa|cangay|baygio | nhin 18:00 21:00 | nhin "tên"    look around, changes nothing
xem                              print the timeline; the others print it too, so rarely needed
```

- `them` and `nhin 18:00 21:00` take `--ngay mai` or a date. Morning is 6:00 12:00, afternoon 12:00 18:00, evening 18:00 22:00.
- The command picks the picture itself for everyday activities (music, study, reading, drawing, sleep, washing, meals, chores, play,
  sports, TV). Add `--hinh` with one emoji from before 2019 only for something unusual ("đi khám răng"); never think long about it.
- Commands use 24-hour times. "7 giờ" without sáng/tối: the sense that fits the activity and the current time. The TV shows
  12-hour times, so replies and questions say 7 giờ, not 19 giờ.
- Adding needs two of start, length and end; never guess a missing one. Only the start: run `them "Tên" 20:50`, the command asks
  for the length on the TV. Otherwise `hoi` with one short question for exactly what is missing ("Học tiếng Anh từ mấy giờ?",
  "Học tiếng Anh từ mấy giờ, trong bao lâu?"). Nothing is added yet, so reply with that question only, never "đã thêm".
  The next words are the answer: combine them with what was said before and run `them`. "thôi", "bỏ đi": `hoi ""`.
- "TỪ CHỐI" means the time is taken: nothing changed and the TV shows the notice. Reply with that notice, offer nothing else.
- The text comes from speech recognition: fix obvious mishearings from context; if the time or activity is really unclear, `hoi`.
- "không phải", "sai rồi": `hoantac`, then the right command; no `hoantac` after a question or a refusal.
- Any other question: answer briefly, leave the TV alone. Asked to change code or files: confirm first, never commit or push
  on a spoken sentence alone.
