// Hình vẽ cho các hoạt động quen, tra theo khoá emoji mà lich.py ghi; khoá không có ở đây thì tivi chỉ hiện tên.
// Mỗi hình vẽ trong khung 100 x 100, gốc ở giữa: (t giây từ lúc bắt đầu, dừng ở 5; a mức chuyển động từ 0 đến 1, [màu đầu, màu cuối của dải]).
window.HINH = (function(){
  let g; // canvas đang vẽ
  const INK = '#23252d', FONT = '"Plus Jakarta Sans", system-ui, sans-serif';
  const RED = '#ff4f6d', BLUE = '#4b6bff', SKY = '#4fc3ff', GREEN = '#12b886', YELLOW = '#ffd43b', WOOD = '#8a5a3c', SKIN = '#ffd3b0', GREY = '#8d9ab3', HAIR = '#6b4226';
  const clamp = v => Math.max(0, Math.min(1, v)), mix = (a, b, t) => a + (b - a) * t;
  const ease = t => t < .5 ? 8 * t * t * t * t : 1 - Math.pow(-2 * t + 2, 4) / 2;

  function box(x, y, w, h, r, c){ g.fillStyle = c; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); }
  function dot(x, y, r, c){ g.fillStyle = c; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
  function line(w, c, ...p){ g.strokeStyle = c; g.lineWidth = w; g.lineCap = g.lineJoin = 'round'; g.beginPath(); p.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.stroke(); }
  function faded(k, f){ const o = g.globalAlpha; g.globalAlpha = o * clamp(k); f(); g.globalAlpha = o; }
  // d là đường vẽ kiểu SVG; f là màu tô, s là màu viền
  function path(d, f, s, w = 4){ const p = new Path2D(d); g.lineCap = g.lineJoin = 'round'; if (f) { g.fillStyle = f; g.fill(p); } if (s) { g.strokeStyle = s; g.lineWidth = w; g.stroke(p); } }
  function at(x, y, r, f){ g.save(); g.translate(x, y); g.rotate(r); f(); g.restore(); }
  function word(s, x, y, z, c){ g.fillStyle = c; g.textAlign = 'center'; g.font = '700 ' + z + 'px ' + FONT; g.fillText(s, x, y); }
  // Đầu nhìn thẳng, chung cho mọi người trong bộ hình, r từ 12 đến 15; asleep: nhắm mắt, miệng tự vẽ
  function face(x, y, r, asleep){
    dot(x, y, r, SKIN); path(`M${x - r} ${y}a${r} ${r} 0 0 1 ${2 * r} 0Q${x + r * .3} ${y - r * .2} ${x} ${y - r * .6}Q${x - r * .3} ${y - r * .2} ${x - r} ${y}z`, HAIR, HAIR, 1.5);
    for (const k of [-.38, .38]) asleep ? path(`M${x + r * (k - .2)} ${y + r * .2}q${r * .2} ${r * .22} ${r * .4} 0`, null, INK, 2) : dot(x + r * k, y + r * .22, r * .14, INK);
    if (!asleep) path(`M${x - r * .3} ${y + r * .5}q${r * .3} ${r * .3} ${r * .6} 0`, null, '#c4574a', 2);
  }
  // Bé gái tóc búi hai bên, dùng cho mọi bạn nhỏ
  function girl(x, y, r, asleep){ for (const k of [-1, 1]) dot(x + k * r * .96, y - r * .4, r * .4, HAIR); face(x, y, r, asleep); }
  // Các thứ bay lên rồi tan (bọt, hơi nóng); đứng yên thì vẫn thấy
  function rise(t, a, n, f){ for (let i = 0; i < n; i++) { const p = mix((i + .5) / n, (t * .5 + i / n) % 1, a); faded(mix(1, Math.sin(Math.PI * p) * 1.6, a), () => f(i, p)); } }
  const bubbles = (t, a, n, x, y, w) => rise(t, a, n, (i, p) => dot(x + (i * 37 % 100) / 100 * w, y - p * 26, 4.5 + i % 3 * 2, '#9ed4f8'));
  const steam = (t, a, y) => { for (const x of [-14, 0, 14]) { const s = a * 3 * Math.sin(t * 4 + x); path(`M${x} ${y}q${-6 + s} -6 0 -11q${6 + s} -5 0 -11`, null, '#c3ccdb', 3.4); } };
  const sticks = (r) => at(14, -6, r, () => { line(4, WOOD, [-8, 4], [18, -40]); line(4, WOOD, [0, 5], [27, -36]); });

  function piano(t, a, [c, d]){
    box(-48, -22, 96, 60, 9, c);
    const beat = Math.floor(t * 3), tune = [0, 2, 4, 3, 1, 3, 2, 4], hit = tune[beat % 8], f = a * Math.sin(Math.PI * (t * 3 % 1));
    for (let i = 0; i < 5; i++) { const p = i === hit ? f : 0;
      box(-41 + i * 16.6, -6, 15.4, 37 + 3 * p, 3, '#fff'); if (p) faded(p, () => box(-41 + i * 16.6, -6, 15.4, 37 + 3 * p, 3, d)); }
    for (const i of [0, 1, 3]) box(-30.3 + i * 16.6, -6, 10, 21, 2.5, INK);
    for (let i = 0; i < 2; i++) { // nốt nhạc bay lên
      const p = (t * .5 + i * .5) % 1, x = -18 + i * 34 + 4 * Math.sin(t * 3 + i * 2), y = mix(-27, -46, mix(.4, p, a));
      faded(mix(1, Math.sin(Math.PI * p) * 1.6, a), () => { g.fillStyle = i ? d : c; g.beginPath(); g.ellipse(x, y, 5, 3.9, -.4, 0, 7); g.fill();
        line(2.4, i ? d : c, [x + 3.9, y - 1], [x + 3.9, y - 14], [x + 10, y - 10.5]); });
    }
  }

  function book(t, a, [c, d]){
    const page = (s, k, col, text) => { // s: bên trái -1, bên phải 1; k: bề ngang khi đang lật
      g.save(); g.scale(s * k, 1); g.fillStyle = col;
      g.beginPath(); g.moveTo(0, -24); g.quadraticCurveTo(20, -38, 41, -30); g.lineTo(41, 25); g.quadraticCurveTo(20, 17, 0, 31); g.closePath(); g.fill(); g.restore();
      if (text) faded((k - .3) * 2, () => { g.save(); g.translate(s * 21 * k, 9); g.scale(k, 1); g.fillStyle = s < 0 ? c : RED; g.font = '700 34px ' + FONT; g.textAlign = 'center'; g.fillText(text, 0, 0); g.restore(); });
    };
    g.fillStyle = c; g.beginPath(); g.moveTo(0, -18); g.lineTo(-48, -24); g.lineTo(-48, 35); g.lineTo(0, 39); g.lineTo(48, 35); g.lineTo(48, -24); g.closePath(); g.lineJoin = 'round'; g.lineWidth = 5; g.strokeStyle = c; g.fill(); g.stroke();
    const abc = 'ABCDAB', k = Math.min(t / 2.3, 2), p = k % 1, n = Math.floor(k) % 2 * 2, q = ease(clamp((p - .55) / .45)); // lật một tờ, chữ đổi
    page(-1, 1, '#e6f0ff', abc[n]); page(1, 1, '#f5f9ff', abc[q ? n + 3 : n + 1]);
    if (q && q < 1) { const k = Math.cos(Math.PI * q); page(k > 0 ? 1 : -1, Math.abs(k), k > 0 ? '#e9f2ff' : '#dbe8ff', abc[k > 0 ? n + 1 : n + 2]); }
    line(2, d, [0, -23], [0, 30]);
  }

  function sleep(t, a, [c, d]){
    const b = a * Math.sin(t * 1.9);
    box(-49, -24, 8, 66, 4, WOOD); box(42, 2, 7, 40, 3.5, WOOD); box(-46, 24, 92, 11, 3, WOOD);
    box(-41, 4, 34, 21, 9, '#d9e2f5');
    girl(-21, -1, 14.5, true);
    dot(-21, 8, 1.6 + .7 * b, '#c4574a');
    const h = 5 + 3 * b; // chăn phồng lên theo nhịp thở
    g.fillStyle = c; g.beginPath(); g.moveTo(-13, 27); g.quadraticCurveTo(-13, 7 - h / 2, 6, 5 - h); g.quadraticCurveTo(38, 2 - h, 43, 18); g.lineTo(43, 27); g.closePath(); g.fill();
    g.fillStyle = d; g.beginPath(); g.moveTo(-13, 27); g.quadraticCurveTo(-13, 7 - h / 2, 6, 5 - h); g.quadraticCurveTo(-3, 13, -3, 27); g.closePath(); g.fill();
    for (let i = 0; i < 3; i++) { const p = mix(i / 3 + .1, (t * .33 + i / 3) % 1, a);
      faded(mix(1, Math.sin(Math.PI * p) * 1.5, a), () => { g.fillStyle = c; g.textAlign = 'center'; g.font = '700 ' + mix(11, 23, p) + 'px ' + FONT; g.fillText('Z', mix(-3, 30, p) + a * 2 * Math.sin(t * 2 + i), mix(-13, -31, p)); }); }
  }

  function toys(t, a, [c, d]){
    const j = a * Math.abs(Math.sin(t * 3.4)), wob = a * .04 * Math.sin(t * 3.4);
    box(-47, 9, 31, 31, 5, BLUE); box(-14, 9, 31, 31, 5, c);
    dot(-31.5, 24.5, 7, '#fff'); box(-5.5, 17.5, 14, 14, 2.5, '#fff');
    g.save(); g.translate(-15, 7); g.rotate(wob);
    box(-15.5, -31, 31, 31, 5, GREEN); g.fillStyle = '#fff'; g.beginPath(); g.moveTo(0, -24); g.lineTo(8.5, -8.5); g.lineTo(-8.5, -8.5); g.fill();
    g.fillStyle = RED; g.strokeStyle = RED; g.lineWidth = 4; g.lineJoin = 'round'; g.beginPath(); g.moveTo(0, -51); g.lineTo(14, -35); g.lineTo(-14, -35); g.closePath(); g.fill(); g.stroke(); g.restore();
    const flat = a * (1 - clamp(j * 5)) * .16; g.save(); g.translate(34, 40 - 44 * j); g.scale(1 + flat, 1 - flat); g.translate(0, -14); g.rotate(t * Math.PI * .8); // bóng nảy
    dot(0, 0, 14, d); g.save(); g.beginPath(); g.arc(0, 0, 14, 0, 7); g.clip(); box(-20, -4.5, 40, 9, 0, RED); g.restore(); g.restore();
  }

  function teeth(t, a, [c, d]){
    g.save(); g.translate(-3, 8); g.fillStyle = g.strokeStyle = '#cfe6fb'; g.lineWidth = 3; g.lineJoin = 'round'; g.beginPath(); // cái răng
    g.moveTo(0, -20); g.bezierCurveTo(16, -31, 33, -22, 31, -2); g.bezierCurveTo(30, 12, 25, 33, 18, 33); g.bezierCurveTo(10, 33, 11, 14, 0, 14); g.bezierCurveTo(-11, 14, -10, 33, -18, 33); g.bezierCurveTo(-25, 33, -30, 12, -31, -2); g.bezierCurveTo(-33, -22, -16, -31, 0, -20); g.closePath(); g.fill(); g.stroke();
    dot(-10, -4, 2.8, INK); dot(10, -4, 2.8, INK); g.strokeStyle = INK; g.lineWidth = 2.6; g.lineCap = 'round'; g.beginPath(); g.arc(0, 0, 6, .35, Math.PI - .35); g.stroke(); g.restore();
    const x = a * 9 * Math.sin(t * 9); g.save(); g.translate(x, -22); g.rotate(-.12); // bàn chải đưa qua lại
    for (let i = 0; i < 6; i++) box(-27 + i * 6, -3, 5, 13, 1.5, i % 2 ? SKY : '#93d7fb');
    box(-31, -12, 78, 10, 5, c); box(18, -12, 29, 10, 5, d); g.restore();
    for (let i = 0; i < 5; i++) { const p = (t * .6 + i / 5) % 1; faded(a * Math.sin(Math.PI * p), () => { dot(-38 + i * 17 + 3 * Math.sin(t * 2 + i), mix(-8, -44, p), 3.5 + i % 3 * 1.6, '#9ed4f8'); }); }
  }

  function badminton(t, a, [c, d]){
    const p = t * .8 % 1, sw = a * Math.pow(Math.max(0, Math.cos(2 * Math.PI * p)), 6); // vợt vung lên khi cầu tới
    g.save(); g.translate(-32, 42); g.rotate(.62 - .22 * a + .4 * sw);
    line(4, INK, [0, -14], [0, -44]); box(-4, -20, 8, 26, 4, c);
    g.beginPath(); g.ellipse(0, -65, 18, 22, 0, 0, 7); g.save(); g.fillStyle = '#f1f5fb'; g.fill(); g.clip();
    for (let i = -3; i < 4; i++) { line(1.1, '#b9c5da', [i * 6, -90], [i * 6, -40]); line(1.1, '#b9c5da', [-20, -65 + i * 6.4], [20, -65 + i * 6.4]); }
    g.restore(); g.lineWidth = 5; g.strokeStyle = c; g.beginPath(); g.ellipse(0, -65, 18, 22, 0, 0, 7); g.stroke(); g.restore();
    const fly = Math.sin(Math.PI * p), x = mix(33, 27 + 15 * fly, a), y = mix(22, 6 - 46 * fly, a); // quả cầu bay lên rồi rơi xuống vợt
    g.save(); g.translate(x, y); g.rotate(mix(-.5, mix(Math.PI + .3, .3, ease(clamp(p * 4 - 1.5))), a)); g.scale(.95, .95);
    g.fillStyle = '#dfe6f2'; g.beginPath(); g.moveTo(-5, 5); g.lineTo(-13, -17); g.quadraticCurveTo(0, -22, 13, -17); g.lineTo(5, 5); g.closePath(); g.fill();
    for (const k of [-1, 0, 1]) line(1.5, GREY, [k * 3.4, 4], [k * 8.5, -17]); line(1.5, GREY, [-8.5, -6], [8.5, -6]);
    g.fillStyle = RED; g.beginPath(); g.arc(0, 5, 6.6, 0, Math.PI); g.lineTo(-6.6, 3); g.lineTo(6.6, 3); g.fill(); g.restore();
  }

  function paint(t, a, [c, d]){
    path('M-6 -32c26 -4 46 12 44 34c-1 12 -10 14 -20 11c-9 -3 -14 3 -10 11c4 9 -2 16 -13 15c-24 -2 -41 -17 -40 -37c1 -19 17 -31 39 -34z', '#e8b98a');
    [[RED, -24, 0], [YELLOW, -13, -17], [GREEN, 6, -19], [BLUE, 22, -7], ['#8b5cf6', -20, 19]].forEach(([k, x, y], i) => dot(x, y, 6.5 + a * Math.max(0, Math.sin(t * 5 - i * 1.2)) * 2, k));
    at(6 + a * 6 * Math.sin(t * 5), 17, .75, () => { line(5.5, INK, [0, -22], [0, -58]); box(-4, -24, 8, 10, 1, '#b9c2d3'); path('M-5 -14Q-7 -4 0 2Q7 -4 5 -14z', d); });
  }
  function bath(t, a, [c, d]){
    line(5, GREY, [40, 4], [40, -32], [27, -32], [27, -27]);
    at(-9 + a * 4 * Math.sin(t * 2), -7 + a * 2.5 * Math.sin(t * 5), a * .1 * Math.sin(t * 5), () => { dot(0, 2, 13, YELLOW); dot(6, -14, 9.5, YELLOW); path('M14 -16l9 3l-9 4z', '#ff922b', '#ff922b', 2); dot(8, -16, 1.9, INK); });
    for (const [x, r] of [[-37, 8], [-25, 10], [-10, 8], [4, 9], [17, 11], [31, 8]]) dot(x, 4 + a * Math.sin(t * 4 + x), r, '#d8f0ff');
    path('M-46 7H46C46 28 36 37 22 37H-22C-36 37 -46 28 -46 7z', c); box(-50, 3, 100, 8, 4, d); box(-30, 36, 9, 8, 3, INK); box(21, 36, 9, 8, 3, INK); bubbles(t, a, 4, -42, -14, 40);
  }
  const bowl = (c, d) => { path('M-42 4H42C42 26 28 38 16 40H-16C-28 38 -42 26 -42 4z', c); box(-45, 0, 90, 8, 4, d); box(-15, 38, 30, 6, 2, c); };
  function rice(t, a, [c, d]){
    sticks(.25 + a * .12 * Math.sin(t * 5)); path('M-37 4C-37 -20 -18 -25 0 -25S37 -20 37 4z', '#e4eaf5', '#e4eaf5', 2.5); for (const [x, y] of [[-20, -8], [-6, -16], [8, -9], [20, -12], [-9, -4]]) line(2.5, '#b9c5da', [x, y], [x + 4, y - 1.5]);
    bowl(c, d); at(-10, -22, 0, () => steam(t, a, -4));
  }
  function telly(t, a, [c, d]){
    line(5, INK, [-18, 34], [-24, 43]); line(5, INK, [18, 34], [24, 43]); box(-48, -34, 96, 70, 9, INK); box(-42, -28, 84, 58, 4, SKY);
    g.save(); g.beginPath(); g.roundRect(-42, -28, 84, 58, 4); g.clip(); dot(24, -14, 8, YELLOW); const m = a * 10 * Math.sin(t * 2); dot(-24 - m, 36, 30, GREEN); dot(24 + m, 42, 32, '#5ad19f'); g.restore();
    dot(0, 1, 14 + a * 1.5 * Math.sin(t * 6), '#fff'); path('M-4 -6L7 1L-4 8z', c, c, 3);
  }
  function chess(t, a, [c, d]){
    for (let i = 0; i < 6; i++) box(-48 + i * 16, 32, 16, 10, 0, i % 2 ? '#e9d3b4' : WOOD);
    const p = (x, col) => { const h = a * 11 * Math.max(0, Math.sin(t * 5 + (x < 0 ? 0 : Math.PI))); at(x, -h, 0, () => { path('M-8 14Q-4 0 -6 -10H6Q4 0 8 14z', col); box(-16, 20, 32, 11, 4, col); box(-12, 13, 24, 9, 4, col); box(-11, -14, 22, 7, 3.5, col); dot(0, -25, 13, col); dot(-4, -29, 3, 'rgba(255,255,255,.5)'); }); };
    p(-22, INK); p(22, c);
  }
  function basket(t, a, [c, d]){
    const j = Math.abs(Math.sin(t * 4)) * a, f = a * (1 - clamp(j * 5)) * .13;
    g.save(); g.translate(0, 42 - 22 * j); g.scale(1 + f, 1 - f); g.translate(0, -36); g.rotate(-.35 + a * Math.sin(t * 2) * .5); dot(0, 0, 36, '#f7822f'); g.beginPath(); g.arc(0, 0, 36, 0, 7); g.clip(); path('M0 -36V36M-36 0H36M-25 -26Q-6 0 -25 26M25 -26Q6 0 25 26', null, INK, 3); g.restore();
  }
  function cafe(t, a, [c, d]){
    box(-46, 36, 94, 7, 3.5, d); // đĩa
    path('M25 0h5a10 10 0 0 1 0 20h-8', null, c, 6.5); path('M-37 -8H27V8C27 26 16 36 4 36H-14C-26 36 -37 26 -37 8z', c);
    g.fillStyle = d; g.beginPath(); g.ellipse(-5, -8, 33.5, 7.5, 0, 0, 7); g.fill(); g.fillStyle = '#7a4a2b'; g.beginPath(); g.ellipse(-5, -7.5, 27, 5.2, 0, 0, 7); g.fill();
    path('M-5 24C-20 15 -13 4 -5 11C3 4 10 15 -5 24z', '#fff'); at(-5, 0, 0, () => steam(t, a, -19));
    at(35, 25, a * .15 * Math.sin(t * 5), () => { dot(0, 0, 12, '#e0a45e'); for (const [x, y] of [[-5, -3], [3, -6], [5, 3], [-2, 5]]) dot(x, y, 2.2, '#6b4226'); });
  }
  function ballet(t, a, [c, d]){ // bạn nhỏ mặc váy xoè, đứng một chân
    const s = a * Math.sin(t * 4), h = a * 4 * Math.abs(Math.sin(t * 4));
    at(0, 43 - h, .07 * s, () => {
      line(7.5, SKIN, [2, -28], [23, -21 - 2 * s], [5, -10]); line(7.5, SKIN, [-1, -28], [-1, -8]); line(7.5, RED, [-1, -8], [-1, -2]); line(7.5, RED, [11, -14], [5, -10]);
      for (const k of [-1, 1]) path(`M${k * 7} -42Q${k * (34 + 3 * s)} -56 ${k * 6} -86`, null, SKIN, 6.5);
      path('M-8 -45H8L6 -34H-6z', c, c, 4); path('M-6 -38H6Q27 -37 36 -29Q28 -24 18 -26Q9 -22 0 -25Q-9 -22 -18 -26Q-28 -24 -36 -29Q-27 -37 -6 -38z', d, d, 2);
      girl(0, -60, 13);
    });
  }
  function english(t, a, [c, d]){ // lớp ở trung tâm: cô giáo đứng cạnh bảng, một bạn giơ tay
    box(-49, -46, 98, 64, 6, WOOD); box(-44, -41, 88, 54, 3, '#1f7a5c');
    const k = 1 + a * .08 * Math.sin(t * 5), u = a * 3 * Math.sin(t * 8); at(-15, -25, 0, () => { g.scale(k, k); word('Hello', 0, 7, 19, '#fff'); });
    path('M13 -7Q12 -24 28 -24T43 -7V7H13z', HAIR, HAIR, 2); line(6.5, SKIN, [18, 15], [5, 4 + u]); path('M13 43V22Q13 9 28 9T43 22V43z', c, c, 2); face(28, -7, 13.5);
    const shirt = c === BLUE ? YELLOW : BLUE; line(6.5, SKIN, [-36, 36], [-44, 8 + u]); path('M-36 43V41Q-36 31 -20 31T-4 41V43z', shirt, shirt, 3); dot(-20, 18, 14, HAIR); dot(-33, 13, 5.5, HAIR); dot(-7, 13, 5.5, HAIR);
  }
  function homework(t, a, [c, d]){ // bé gái ngồi bàn viết bài dưới đèn
    path('M-33 12V4Q-33 -10 -13 -10T7 4V12z', c, c, 2); girl(-13, -25 + a * Math.sin(t * 3), 15);
    box(-43, 26, 7, 18, 2, WOOD); box(36, 26, 7, 18, 2, WOOD); path('M-41 4H41L48 22H-48z', '#b98058', '#b98058', 2); box(-49, 21, 98, 8, 3, WOOD); // mặt bàn nhìn chếch từ trên xuống
    path('M29 -27L18 13H44L43 -23z', 'rgba(255,236,150,.6)'); line(4, INK, [42, 10], [47, -10], [37, -29]); path('M26 -24L33 -38L47 -29L42 -16z', d, d, 3); box(33, 8, 14, 5, 2, INK);
    path('M-25 7H3L6 19H-28z', '#fff', '#fff', 2); for (const [x, y, w] of [[-19, 10.5, 15], [-20, 14.5, 12]]) line(2, '#9fb0cf', [x, y], [x + w, y]);
    const x = a * 2.5 * Math.sin(t * 9); // tay cầm bút đưa qua lại
    line(8, c, [-30, 0], [-39, 11]); line(7, SKIN, [-38, 12], [-28, 13]); line(8, c, [4, 0], [16, 10]); line(7, SKIN, [15, 11], [5 + x, 11]);
    at(-3 + x, 16, .62, () => { path('M0 0L-3 -6H3z', '#ffe0b8'); path('M0 0L-1.300 -2.600H1.300z', INK); box(-3, -25, 6, 19, 0, YELLOW); box(-3, -29, 6, 5, 1.5, RED); }); dot(3.5 + x, 10, 4.6, SKIN);
  }
  function read(t, a, [c, d]){ // bé gái ngồi khoanh chân đọc truyện
    const s = a * Math.sin(t * 3), shirt = c === BLUE ? RED : BLUE;
    rise(t, a, 2, (i, p) => at(i ? 37 : -37, mix(i ? -14 : -4, i ? -38 : -30, p), a * t, () => path('M0 -8L2.400 -2.800L8 -2.200L3.800 1.600L5 7.200L0 4.300L-5 7.200L-3.800 1.600L-8 -2.200L-2.400 -2.800z', YELLOW)));
    path('M-19 26V6Q-19 -11 0 -11T19 6V26z', shirt, shirt, 2); girl(0, -26 + s, 15);
    line(10, '#3a4256', [12, 31], [34, 35], [6, 39]); line(10, '#3a4256', [-12, 31], [-34, 35], [-6, 39]); dot(-1, 39, 5.5, INK); dot(8, 39, 5.5, INK);
    for (const k of [-1, 1]) line(7, shirt, [k * 17, 0], [k * 30, 12]);
    at(0, s, 0, () => { for (const k of [-1, 1]) { path(`M0 4Q${k * 13} -8 ${k * 26} -4V2L0 9z`, '#e6f0ff'); path(`M0 6L${k * 28} 0V26L0 32z`, c, c, 3); dot(k * 29, 14, 4.8, SKIN); }
      line(3, d, [0, 7], [0, 31]); at(14, 14, -.18, () => path('M0 8C-12 1 -7 -8 0 -3C7 -8 12 1 0 8z', '#fff')); path('M-20 12L-8 14.500M-20 18L-12 19.700', null, 'rgba(255,255,255,.75)', 2.5); });
  }
  function pack(t, a, [c, d]){ // cặp mở, sách đang được bỏ vào
    const y = -31 + a * (6 - 14 * Math.pow(Math.sin(t * 2.5), 2));
    path('M-31 -8V-24Q-31 -31 -24 -31H24Q31 -31 31 -24V-8z', '#3a4256');
    const one = (x, y, w, h, r, k) => at(x, y, r, () => { box(-w / 2, -h / 2, w, h, 3, k); box(-w / 2 + 4, -h / 2, 2, h, 0, 'rgba(255,255,255,.55)'); box(-w / 2 + 9, -h / 2 + 6, w - 13, 5, 1.5, '#fff'); });
    at(23, -22, .16, () => { box(-4, -22, 8, 40, 1, YELLOW); for (let i = 0; i < 5; i++) line(1.3, INK, [0, -18 + i * 6], [4, -18 + i * 6]); });
    one(-17, -20, 22, 40, -.08, c === BLUE ? RED : BLUE); one(6, y + 6, 22, 48, .06, c === GREEN ? '#f08c00' : GREEN);
    box(-43, 8, 13, 28, 6, d); box(30, 8, 13, 28, 6, d); path('M-34 -14Q0 -7 34 -14V36Q34 44 26 44H-26Q-34 44 -34 36z', c, c, 2);
    box(-23, 11, 46, 26, 6, d); line(2.5, '#fff', [-16, 19], [16, 19]); box(-3, 17, 6, 9, 2, '#fff'); path('M-26 0Q0 5 26 0', null, 'rgba(255,255,255,.6)', 3);
  }
  function friends(t, a, [c, d]){ // sang nhà bạn: một bạn mở cửa đứng bên trong, một bạn đứng ngoài vẫy tay
    const w = a * 3 * Math.sin(t * 10), h = a * 3 * Math.abs(Math.sin(t * 5)), k = -46 - a * 1.5 * Math.sin(t * 2);
    box(-33, -47, 44, 91, 4, WOOD); box(-28, -42, 34, 86, 1, '#fff1d6'); // khung cửa, trong nhà sáng đèn
    for (const x of [-16, -6]) { line(6.5, SKIN, [x, 32], [x, 40]); line(7.5, INK, [x, 40], [x, 41]); } path('M-24 33Q-21 24 -21 18Q-21 8 -11 8T-1 18Q-1 24 2 33z', YELLOW, YELLOW, 2); girl(-11, -6, 12);
    path(`M-29 -44L${k} -39V46L-29 42z`, c, c, 3); path(`M-33 -34L${k + 4} -31V-5L-33 -6z`, d); dot(k + 5, 7, 2.6, YELLOW); line(6, SKIN, [-20, 15], [-31, 9]); // cánh cửa mở ra, tay bạn giữ cửa
    at(0, -h, 0, () => { for (const x of [26, 36]) { line(6.5, SKIN, [x, 30], [x, 40]); line(7.5, INK, [x, 40], [x, 41]); } line(6.5, SKIN, [23, 13], [14, 0 - w]); line(6.5, SKIN, [39, 14], [45, 25]);
      const dress = c === BLUE ? RED : BLUE; path('M17 33Q21 24 21 18Q21 8 31 8T41 18Q41 24 45 33z', dress, dress, 2); girl(31, -6, 12); });
  }
  function slide(t, a, [c, d]){ // cầu trượt
    path('M-49 43Q0 38 49 43z', '#a4de4f', '#a4de4f', 3); line(4, GREY, [12, 16], [12, 41]);
    line(4.5, d, [-42, 42], [-36, -20]); line(4.5, d, [-24, 42], [-20, -20]); for (let i = 0; i < 4; i++) line(4, d, [-40.6 + i * 1.3, 29 - i * 13], [-23 + i * .9, 29 - i * 13]);
    line(3.5, WOOD, [-37, -20], [-37, -38]); line(3.5, WOOD, [-15, -20], [-15, -38]); path('M-43 -36L-26 -48L-9 -36z', RED, RED, 4); line(6, d, [-38, -18], [-14, -18]);
    path('M-15 -18C6 -16 6 36 45 37', null, c, 9); path('M-15 -21C9 -19 9 32 45 33.500', null, 'rgba(255,255,255,.45)', 2.5);
    const p = mix(.5, mix(.3, .84, ease(t * .55 % 1)), a), q = 1 - p, B = (e, f, g, h) => q * q * q * e + 3 * q * q * p * f + 3 * q * p * p * g + p * p * p * h;
    const r = Math.atan2(q * q * 2 + 2 * q * p * 52 + p * p, q * q * 21 + p * p * 39);
    at(B(-15, 6, 6, 45) + 8 * Math.sin(r), B(-18, -16, 36, 37) - 8 * Math.cos(r), 0, () => { const w = a * 2 * Math.sin(t * 9);
      at(0, 0, r * .9, () => { line(7.5, BLUE, [0, 0], [14, 0]); dot(16, -.5, 4.2, INK); });
      at(0, 0, -.12, () => { line(5.5, SKIN, [-3, -12], [-15, -19 - w]); line(5.5, SKIN, [3, -12], [15, -19 + w]); line(12, YELLOW, [0, -1], [0, -10]); girl(0, -25, 12); }); });
  }

  const ART = {'🎹': piano, '🎨': paint, '📖': book, '📚': read, '📝': homework, '🎒': pack, '😴': sleep, '🦷': teeth, '🛁': bath, '🍚': rice,
    '🧸': toys, '♟': chess, '📺': telly, '🏸': badminton, '🏀': basket, '🏡': friends, '🛝': slide, '☕': cafe, '🩰': ballet, '🔤': english};
  return Object.fromEntries(Object.entries(ART).map(([k, f]) => [k, (canvas, ...rest) => { g = canvas; f(...rest); }]));
})();
