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

When a message is a short spoken sentence about an activity and its time ("học tiếng Anh lúc 5 giờ", "bớt đọc sách", "phóng to"),
it is a request to change the timeline on the TV, said by the user from a phone. The sentence itself is the go-ahead: run the `lich.py`
command for it straight away, as the first and only step. `lich.py` reads the TV's code from the environment by itself and says so
if it is missing, so never check, print or look for environment variables, and never start another session. Be fast: no plan, no task list,
no reading files, no skills, one command per request, then one short line in Vietnamese with the result.

- `python3 man-hinh/lich.py xem | them "Tên" 19:00 30 [--ngay mai] | them "Tên" 20:30 den:21:00 | them "Tên" den:21:00 30 | them "Tên" sau:"ăn cơm" 20 | doi "tên" [--luc 20:00|+15|-10]
  [--dai 45|+15|-10] [--ngay mai] [--ten "Mới"] | doicho "a" "b" | bot "tên" | xoahet | hoantac | hoi "câu hỏi" | nhin gan|xa|cangay|baygio | nhin 18:00 21:00 [--ngay mai] | nhin "tên"`
- Every command prints the whole timeline, so call `xem` only when nothing has been printed yet and the request needs it.
- Times in commands are 24-hour; the TV shows 12-hour times (7:00, not 19:00), so say them that way in replies and questions. "7 giờ" without sáng/tối: the sense that fits the activity and the current time.
- The command knows the current time: "bây giờ" is written `them "Tên" "bây giờ" 30`, "15 phút nữa" is `them "Tên" +15 30`. Never run `date` or any other command to find the time.
- Adding an activity needs two of these three: start (a time, "bây giờ", or after another activity), length, end.
  "từ 8 rưỡi đến 9 giờ": `20:30 den:21:00`. "30 phút đến 9 giờ": it ends at 9, `den:21:00 30`. Fewer than two: never guess.
  Only the start: `them "Tên" 20:50`, the command asks for the length on the TV itself and adds nothing yet: reply with only that question, never "đã thêm". Otherwise run `hoi` with one short question that names the activity and asks for exactly what is missing
  ("Học tiếng Anh từ mấy giờ?", "Học tiếng Anh trong bao lâu?", "Học tiếng Anh từ mấy giờ, trong bao lâu?"), and reply with the same
  question. The next words are the answer: combine them with what was said before and run `them`, which also clears the question.
  "thôi", "bỏ đi": `hoi ""`.
- Two activities never overlap: the command refuses ("TỪ CHỐI"), leaves the timeline as it was and shows the notice on the TV.
  Reply with that same notice, offer nothing else. After a refusal or a question nothing was changed, so never `hoantac` for it.
- Looking around the TV ("phóng to", "thu nhỏ", "xem cả ngày", "xem buổi tối", "xem đọc sách") is `nhin`; it never changes the timeline.
  Morning 6:00 12:00, afternoon 12:00 18:00, evening 18:00 22:00.
- The text comes from speech recognition: fix obvious mishearings from context. If the time or the activity is really
  unclear, ask with `hoi` too and change nothing else. "không phải", "sai rồi": `hoantac`, then the right command.
- Any other question: answer briefly, leave the TV alone. Asked to change code or files: confirm first, never commit or push
  on a spoken sentence alone.
