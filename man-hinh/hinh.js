// Hình vẽ cho các hoạt động quen, tra theo emoji mà lich.py ghi; emoji không có ở đây thì trang hiện chính emoji đó.
// Mỗi hình vẽ trong khung 100 x 100, gốc ở giữa: (g, t giây từ lúc bắt đầu, dừng ở 5; a mức chuyển động từ 0 đến 1, [màu đầu, màu cuối của dải]).
window.HINH = (function(){
  const INK = '#23252d', FONT = '"Plus Jakarta Sans", system-ui, sans-serif';
  const RED = '#ff4f6d', BLUE = '#4b6bff', SKY = '#4fc3ff', GREEN = '#12b886', YELLOW = '#ffd43b', WOOD = '#8a5a3c', SKIN = '#ffd3b0', PALE = '#dfe6f2', GREY = '#8d9ab3';
  const clamp = v => Math.max(0, Math.min(1, v)), mix = (a, b, t) => a + (b - a) * t;
  const ease = t => t < .5 ? 8 * t * t * t * t : 1 - Math.pow(-2 * t + 2, 4) / 2;

  function box(g, x, y, w, h, r, c){ g.fillStyle = c; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); }
  function dot(g, x, y, r, c){ g.fillStyle = c; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
  function line(g, w, c, ...p){ g.strokeStyle = c; g.lineWidth = w; g.lineCap = g.lineJoin = 'round'; g.beginPath(); p.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.stroke(); }
  function faded(g, k, f){ const o = g.globalAlpha; g.globalAlpha = o * clamp(k); f(); g.globalAlpha = o; }

  function piano(g, t, a, [c, d]){
    box(g, -48, -22, 96, 60, 9, c);
    box(g, -48, -22, 96, 14, 9, c);
    const beat = Math.floor(t * 3), tune = [0, 2, 4, 3, 1, 3, 2, 4], hit = tune[beat % 8], f = a * Math.sin(Math.PI * (t * 3 % 1));
    for (let i = 0; i < 5; i++) { const p = i === hit ? f : 0;
      box(g, -41 + i * 16.6, -6, 15.4, 37 + 3 * p, 3, '#fff'); if (p) faded(g, p, () => box(g, -41 + i * 16.6, -6, 15.4, 37 + 3 * p, 3, d)); }
    for (const i of [0, 1, 3]) box(g, -30.3 + i * 16.6, -6, 10, 21, 2.5, INK);
    for (let i = 0; i < 2; i++) { // nốt nhạc bay lên
      const p = (t * .5 + i * .5) % 1, x = -18 + i * 34 + 4 * Math.sin(t * 3 + i * 2), y = mix(-27, -46, mix(.4, p, a));
      faded(g, mix(1, Math.sin(Math.PI * p) * 1.6, a), () => { g.fillStyle = i ? d : c; g.beginPath(); g.ellipse(x, y, 5, 3.9, -.4, 0, 7); g.fill();
        line(g, 2.4, i ? d : c, [x + 3.9, y - 1], [x + 3.9, y - 14], [x + 10, y - 10.5]); });
    }
  }

  function book(g, t, a, [c, d]){
    const page = (s, k, col, text) => { // s: bên trái -1, bên phải 1; k: bề ngang khi đang lật
      g.save(); g.scale(s * k, 1); g.fillStyle = col;
      g.beginPath(); g.moveTo(0, -24); g.quadraticCurveTo(20, -38, 41, -30); g.lineTo(41, 25); g.quadraticCurveTo(20, 17, 0, 31); g.closePath(); g.fill(); g.restore();
      if (text) faded(g, (k - .3) * 2, () => { g.save(); g.translate(s * 21 * k, 9); g.scale(k, 1); g.fillStyle = s < 0 ? c : '#ff4f6d'; g.font = '700 34px ' + FONT; g.textAlign = 'center'; g.fillText(text, 0, 0); g.restore(); });
    };
    g.fillStyle = c; g.beginPath(); g.moveTo(0, -18); g.lineTo(-48, -24); g.lineTo(-48, 35); g.lineTo(0, 39); g.lineTo(48, 35); g.lineTo(48, -24); g.closePath(); g.lineJoin = 'round'; g.lineWidth = 5; g.strokeStyle = c; g.fill(); g.stroke();
    const abc = 'ABCDAB', k = Math.min(t / 2.3, 2), p = k % 1, n = Math.floor(k) % 2 * 2, q = ease(clamp((p - .55) / .45)); // lật một tờ, chữ đổi
    page(-1, 1, '#e6f0ff', abc[n]); page(1, 1, '#f5f9ff', abc[q ? n + 3 : n + 1]);
    if (q && q < 1) { const k = Math.cos(Math.PI * q); page(k > 0 ? 1 : -1, Math.abs(k), k > 0 ? '#e9f2ff' : '#dbe8ff', abc[k > 0 ? n + 1 : n + 2]); }
    line(g, 2, d, [0, -23], [0, 30]);
  }

  function sleep(g, t, a, [c, d]){
    const b = a * Math.sin(t * 1.9);
    box(g, -49, -24, 8, 66, 4, '#8a5a3c'); box(g, 42, 2, 7, 40, 3.5, '#8a5a3c'); box(g, -46, 24, 92, 11, 3, '#8a5a3c');
    box(g, -41, 4, 34, 21, 9, '#d9e2f5');
    dot(g, -21, -1, 14.5, '#ffd3b0');
    g.fillStyle = INK; g.beginPath(); g.arc(-21, -1, 14.5, Math.PI * .93, Math.PI * 1.93); g.quadraticCurveTo(-20, -8, -35, 2); g.fill();
    for (const x of [-26, -15]) { g.strokeStyle = INK; g.lineWidth = 2; g.lineCap = 'round'; g.beginPath(); g.arc(x, 1, 3, .3, Math.PI - .3); g.stroke(); }
    dot(g, -20.5, 8, 1.6 + .7 * b, '#c4574a');
    const h = 5 + 3 * b; // chăn phồng lên theo nhịp thở
    g.fillStyle = c; g.beginPath(); g.moveTo(-13, 27); g.quadraticCurveTo(-13, 7 - h / 2, 6, 5 - h); g.quadraticCurveTo(38, 2 - h, 43, 18); g.lineTo(43, 27); g.closePath(); g.fill();
    g.fillStyle = d; g.beginPath(); g.moveTo(-13, 27); g.quadraticCurveTo(-13, 7 - h / 2, 6, 5 - h); g.quadraticCurveTo(-3, 13, -3, 27); g.closePath(); g.fill();
    for (let i = 0; i < 3; i++) { const p = mix(i / 3 + .1, (t * .33 + i / 3) % 1, a);
      faded(g, mix(1, Math.sin(Math.PI * p) * 1.5, a), () => { g.fillStyle = c; g.textAlign = 'center'; g.font = '700 ' + mix(11, 23, p) + 'px ' + FONT; g.fillText('Z', mix(-3, 30, p) + a * 2 * Math.sin(t * 2 + i), mix(-13, -31, p)); }); }
  }

  function toys(g, t, a, [c, d]){
    const j = a * Math.abs(Math.sin(t * 3.4)), wob = a * .04 * Math.sin(t * 3.4);
    box(g, -47, 9, 31, 31, 5, '#4b6bff'); box(g, -14, 9, 31, 31, 5, c);
    dot(g, -31.5, 24.5, 7, '#fff'); box(g, -5.5, 17.5, 14, 14, 2.5, '#fff');
    g.save(); g.translate(-15, 7); g.rotate(wob);
    box(g, -15.5, -31, 31, 31, 5, '#12b886'); g.fillStyle = '#fff'; g.beginPath(); g.moveTo(0, -24); g.lineTo(8.5, -8.5); g.lineTo(-8.5, -8.5); g.fill();
    g.fillStyle = '#ff4f6d'; g.strokeStyle = '#ff4f6d'; g.lineWidth = 4; g.lineJoin = 'round'; g.beginPath(); g.moveTo(0, -51); g.lineTo(14, -35); g.lineTo(-14, -35); g.closePath(); g.fill(); g.stroke(); g.restore();
    const flat = a * (1 - clamp(j * 5)) * .16; g.save(); g.translate(34, 40 - 44 * j); g.scale(1 + flat, 1 - flat); g.translate(0, -14); g.rotate(t * Math.PI * .8); // bóng nảy
    dot(g, 0, 0, 14, d); g.save(); g.beginPath(); g.arc(0, 0, 14, 0, 7); g.clip(); box(g, -20, -4.5, 40, 9, 0, '#ff4f6d'); g.restore(); g.restore();
  }

  function teeth(g, t, a, [c, d]){
    g.save(); g.translate(-3, 8); g.fillStyle = '#e3f1ff'; g.strokeStyle = '#9cc7ee'; g.lineWidth = 3; g.lineJoin = 'round'; g.beginPath(); // cái răng
    g.moveTo(0, -20); g.bezierCurveTo(16, -31, 33, -22, 31, -2); g.bezierCurveTo(30, 12, 25, 33, 18, 33); g.bezierCurveTo(10, 33, 11, 14, 0, 14); g.bezierCurveTo(-11, 14, -10, 33, -18, 33); g.bezierCurveTo(-25, 33, -30, 12, -31, -2); g.bezierCurveTo(-33, -22, -16, -31, 0, -20); g.closePath(); g.fill(); g.stroke();
    dot(g, -10, -4, 2.8, INK); dot(g, 10, -4, 2.8, INK); g.strokeStyle = INK; g.lineWidth = 2.6; g.lineCap = 'round'; g.beginPath(); g.arc(0, 0, 6, .35, Math.PI - .35); g.stroke(); g.restore();
    const x = a * 9 * Math.sin(t * 9); g.save(); g.translate(x, -22); g.rotate(-.12); // bàn chải đưa qua lại
    for (let i = 0; i < 6; i++) box(g, -27 + i * 6, -3, 5, 13, 1.5, i % 2 ? '#4fc3ff' : '#bfe6ff');
    box(g, -31, -12, 78, 10, 5, c); box(g, 18, -12, 29, 10, 5, d); g.restore();
    for (let i = 0; i < 5; i++) { const p = (t * .6 + i / 5) % 1; faded(g, a * Math.sin(Math.PI * p), () => { g.strokeStyle = '#6db8f0'; g.lineWidth = 2; g.beginPath(); g.arc(-38 + i * 17 + 3 * Math.sin(t * 2 + i), mix(-8, -44, p), 2.5 + i % 3 * 1.6, 0, 7); g.stroke(); }); }
  }

  function badminton(g, t, a, [c, d]){
    const p = t * .8 % 1, sw = a * Math.pow(Math.max(0, Math.cos(2 * Math.PI * p)), 6); // vợt vung lên khi cầu tới
    g.save(); g.translate(-32, 42); g.rotate(.62 - .22 * a + .4 * sw);
    line(g, 4, INK, [0, -14], [0, -44]); box(g, -4, -20, 8, 26, 4, c);
    g.beginPath(); g.ellipse(0, -65, 18, 22, 0, 0, 7); g.save(); g.fillStyle = '#eefaf3'; g.fill(); g.clip();
    for (let i = -3; i < 4; i++) { line(g, 1.1, '#7fcfae', [i * 6, -90], [i * 6, -40]); line(g, 1.1, '#7fcfae', [-20, -65 + i * 6.4], [20, -65 + i * 6.4]); }
    g.restore(); g.lineWidth = 5; g.strokeStyle = c; g.beginPath(); g.ellipse(0, -65, 18, 22, 0, 0, 7); g.stroke(); g.restore();
    const fly = Math.sin(Math.PI * p), x = mix(33, 27 + 15 * fly, a), y = mix(22, 6 - 46 * fly, a); // quả cầu bay lên rồi rơi xuống vợt
    g.save(); g.translate(x, y); g.rotate(mix(-.5, p < .5 ? .5 : Math.PI - .3, a * ease(clamp(p * 4 - 1.5)))); g.scale(.95, .95);
    g.fillStyle = '#dfe6f2'; g.beginPath(); g.moveTo(-5, 5); g.lineTo(-13, -17); g.quadraticCurveTo(0, -22, 13, -17); g.lineTo(5, 5); g.closePath(); g.fill();
    for (const k of [-1, 0, 1]) line(g, 1.5, '#8d9ab3', [k * 3.4, 4], [k * 8.5, -17]); line(g, 1.5, '#8d9ab3', [-8.5, -6], [8.5, -6]);
    g.fillStyle = '#ff4f6d'; g.beginPath(); g.arc(0, 5, 6.6, 0, Math.PI); g.lineTo(-6.6, 3); g.lineTo(6.6, 3); g.fill(); g.restore();
  }

  // d là đường vẽ kiểu SVG; f là màu tô, s là màu viền
  function path(g, d, f, s, w = 4){ const p = new Path2D(d); g.lineCap = g.lineJoin = 'round'; if (f) { g.fillStyle = f; g.fill(p); } if (s) { g.strokeStyle = s; g.lineWidth = w; g.stroke(p); } }
  function at(g, x, y, r, f){ g.save(); g.translate(x, y); g.rotate(r); f(); g.restore(); }
  function word(g, s, x, y, z, c){ g.fillStyle = c; g.textAlign = 'center'; g.font = '700 ' + z + 'px ' + FONT; g.fillText(s, x, y); }
  function note(g, x, y, c){ g.fillStyle = c; g.beginPath(); g.ellipse(x, y, 6, 4.6, -.4, 0, 7); g.fill(); line(g, 2.8, c, [x + 4.6, y - 1], [x + 4.6, y - 17], [x + 12, y - 13]); }
  // Các thứ bay lên rồi tan (bọt, hơi nóng); đứng yên thì vẫn thấy
  function rise(g, t, a, n, f){ for (let i = 0; i < n; i++) { const p = mix((i + .5) / n, (t * .5 + i / n) % 1, a); faded(g, mix(1, Math.sin(Math.PI * p) * 1.6, a), () => f(i, p)); } }
  const bubbles = (g, t, a, n, x, y, w) => rise(g, t, a, n, (i, p) => { g.strokeStyle = '#6db8f0'; g.lineWidth = 2.2; g.fillStyle = '#e6f5ff'; g.beginPath(); g.arc(x + (i * 37 % 100) / 100 * w, y - p * 26, 3.5 + i % 3 * 2, 0, 7); g.fill(); g.stroke(); });
  const steam = (g, t, a, y) => { for (const x of [-14, 0, 14]) { const s = a * 3 * Math.sin(t * 4 + x); path(g, `M${x} ${y}q${-6 + s} -6 0 -11q${6 + s} -5 0 -11`, null, '#c3ccdb', 3.4); } };
  const sticks = (g, r) => at(g, 22, -6, r, () => { line(g, 4, WOOD, [-8, 4], [18, -40]); line(g, 4, WOOD, [0, 5], [27, -36]); });
  function person(g, c, d, x, y, lean, arms, legs){ // arms, legs: mỗi tay chân là góc khớp trên và khớp dưới, 0 là buông thẳng xuống
    at(g, x, y, lean, () => {
      const limb = (y0, [p, q], l, w, col, tip) => { const x1 = Math.sin(p) * l, y1 = y0 + Math.cos(p) * l, x2 = x1 + Math.sin(q) * l, y2 = y1 + Math.cos(q) * l; line(g, w, col, [0, y0], [x1, y1], [x2, y2]); dot(g, x2, y2, w * .62, tip); };
      limb(-16, arms[1], 13, 7, '#f0b98f', SKIN); limb(8, legs[1], 16, 9, '#3a4256', INK);
      line(g, 17, c, [0, -13], [0, 6]); limb(8, legs[0], 16, 9, '#4c566e', INK); limb(-16, arms[0], 13, 7, SKIN, SKIN);
      dot(g, 2, -34, 12, SKIN); path(g, 'M-10.500 -32a12.500 12.500 0 0 1 23 -7q-9 5 -17 2q-1 4 -6 5z', INK); dot(g, 9, -33, 1.7, INK);
    });
  }

  function guitar(g, t, a, [c, d]){
    at(g, -8, 10, .7 + a * .05 * Math.sin(t * 6), () => {
      box(g, -4.5, -58, 9, 50, 2, WOOD); box(g, -8, -68, 16, 14, 4, INK);
      path(g, 'M0 -18c12 0 19 6 16 16c-1 4 0 6 3 10c9 14 -2 28 -19 28s-28 -14 -19 -28c3 -4 4 -6 3 -10c-3 -10 4 -16 16 -16z', c); dot(g, 0, 4, 7.5, INK); box(g, -10, 20, 20, 5, 2, WOOD);
      for (const x of [-2.4, 0, 2.4]) line(g, .9, '#fff', [x, -54], [x + a * Math.sin(t * 40 + x), -10], [x, 21]);
    });
    rise(g, t, a, 2, (i, p) => note(g, -36 + i * 17, mix(-8, -36, p), i ? d : c));
  }
  function sing(g, t, a, [c, d]){
    at(g, 0, 4, -.55 + a * .12 * Math.sin(t * 5), () => { path(g, 'M-9 -8L9 -8L5.500 40Q0 44 -5.500 40z', c); box(g, -12, -13, 24, 8, 3, INK); dot(g, 0, -26, 17, '#b9c2d3');
      for (const k of [-8, 0, 8]) { line(g, 1.4, GREY, [k, -40 + Math.abs(k) * .4], [k, -13]); line(g, 1.4, GREY, [-15 + Math.abs(k) * .3, -26 + k], [15 - Math.abs(k) * .3, -26 + k]); } });
    rise(g, t, a, 2, (i, p) => note(g, 16 + i * 17, mix(24, -26, p), i ? d : c));
  }
  function dance(g, t, a, [c, d]){
    const s = Math.sin(t * 6) * a, k = .5 + s * .5;
    person(g, c, d, 0, 8 - 3 * Math.abs(s), .1 * s, [[2.5 - k * .5, 2.9 - k], [-1.6 - k * .6, -2.4 - k * .4]], [[.35 + .3 * k, .1], [-.7 + .3 * k, -.2]]);
    rise(g, t, a, 2, (i, p) => note(g, i ? 30 : -42, mix(10, -24, (p + i * .3) % 1), i ? d : c));
  }
  function books(g, t, a, [c, d]){
    const h = a * Math.abs(Math.sin(t * 4)) * 7;
    const one = (x, y, w, r, col) => at(g, x, y, r, () => { box(g, -w / 2, -9, w, 18, 4, col); box(g, -w / 2 + 7, -5.5, w - 7, 11, 2, '#fff'); line(g, 1.3, '#cfd6e4', [-w / 2 + 11, 0], [w / 2 - 3, 0]); });
    one(0, 31, 84, 0, BLUE); one(4, 12, 74, 0, c); one(-3, -7 - h, 78, 0, GREEN); one(2, -28 - 2 * h, 66, -.09 - a * .06 * Math.sin(t * 4), RED);
  }
  function sums(g, t, a, [c, d]){
    box(g, -48, -35, 96, 68, 7, WOOD); box(g, -42, -29, 84, 56, 3, '#1f7a5c'); line(g, 5, WOOD, [-26, 34], [-33, 46]); line(g, 5, WOOD, [26, 34], [33, 46]);
    word(g, '1+2=', -10, 9, 27, '#fff'); const k = 1 + a * .25 * Math.sin(t * 6); at(g, 30, -1, 0, () => { g.scale(k, k); word(g, '3', 0, 10, 29, YELLOW); });
  }
  function write(g, t, a, [c, d]){
    box(g, -38, -44, 64, 88, 6, '#eef2fa'); g.strokeStyle = '#c9d3e6'; g.lineWidth = 2.5; g.beginPath(); g.roundRect(-38, -44, 64, 88, 6); g.stroke();
    const p = mix(.62, t * .8 % 1, a); for (const [y, w] of [[-27, 44], [-12, 44]]) line(g, 4, '#b4c0d8', [-28, y], [-28 + w, y]);
    const x = -28 + 44 * p; line(g, 4, c, [-28, 5], [x, 5 + a * Math.sin(t * 25)]);
    at(g, x, 4, .7, () => { path(g, 'M0 0L-6 -13L6 -13z', '#ffe0b8'); path(g, 'M0 0L-2.300 -5L2.300 -5z', INK); box(g, -6, -46, 12, 33, 0, YELLOW); box(g, -2, -46, 4, 33, 0, '#f5b800'); box(g, -6, -54, 12, 9, 3, RED); });
  }
  function school(g, t, a, [c, d]){
    line(g, 3, GREY, [0, -30], [0, -53]); const s = a * 3 * Math.sin(t * 7); path(g, `M1 -53q7 ${-3 + s} 12 0t11 0v12q-6 ${3 + s} -11 0t-12 0z`, RED);
    box(g, -48, -6, 96, 46, 3, '#fff1d6'); path(g, 'M-50 -4L-42 -16L42 -16L50 -4z', c); box(g, -20, -14, 40, 54, 0, '#ffe3b0'); path(g, 'M-25 -12L0 -33L25 -12z', c, c, 3);
    dot(g, 0, -16, 6, '#fff'); line(g, 1.8, INK, [0, -19.500], [0, -16], [2.500, -16]); path(g, 'M-9 40v-18a9 9 0 0 1 18 0v18z', WOOD);
    for (const x of [-42, -31, 23, 34]) box(g, x, 6, 8, 12, 1.5, SKY);
  }
  function paint(g, t, a, [c, d]){
    path(g, 'M-6 -32c26 -4 46 12 44 34c-1 12 -10 14 -20 11c-9 -3 -14 3 -10 11c4 9 -2 16 -13 15c-24 -2 -41 -17 -40 -37c1 -19 17 -31 39 -34z', '#e8b98a');
    [[RED, -24, 0], [YELLOW, -13, -17], [GREEN, 6, -19], [BLUE, 22, -7], [c, -20, 19]].forEach(([k, x, y], i) => dot(g, x, y, 6.5 + a * Math.max(0, Math.sin(t * 5 - i * 1.2)) * 2, k));
    at(g, 6 + a * 6 * Math.sin(t * 5), 17, .75, () => { line(g, 5.5, INK, [0, -22], [0, -58]); box(g, -4, -24, 8, 10, 1, '#b9c2d3'); path(g, 'M-5 -14Q-7 -4 0 2Q7 -4 5 -14z', d); });
  }
  function alarm(g, t, a, [c, d]){
    at(g, a * 2 * Math.sin(t * 40), 4, a * .1 * Math.sin(t * 34), () => {
      line(g, 7, INK, [-20, 28], [-28, 39]); line(g, 7, INK, [20, 28], [28, 39]);
      for (const s of [-1, 1]) at(g, s * 25, -32, s * .7, () => path(g, 'M-15 4a15 15 0 0 1 30 0z', d)); line(g, 5, INK, [0, -34], [0, -44]); box(g, -8, -48, 16, 6, 3, INK);
      dot(g, 0, 0, 36, c); dot(g, 0, 0, 28, '#fff'); for (let i = 0; i < 12; i++) { const r = i * Math.PI / 6; dot(g, 23 * Math.sin(r), 23 * Math.cos(r), i % 3 ? 1.2 : 2.2, GREY); }
      line(g, 4.5, INK, [0, 0], [-10, -8]); line(g, 3.5, INK, [0, 0], [11, -14]); dot(g, 0, 0, 3.5, RED);
    });
  }
  function sofa(g, t, a, [c, d]){
    box(g, -34, 32, 6, 10, 2, WOOD); box(g, 28, 32, 6, 10, 2, WOOD); box(g, -38, -26, 76, 50, 13, c); line(g, 2, 'rgba(255,255,255,.5)', [0, -20], [0, 6]);
    box(g, -36, 8, 72, 17, 6, d); box(g, -48, -4, 17, 39, 8, c); box(g, 31, -4, 17, 39, 8, c); box(g, -40, 22, 80, 13, 4, c);
    at(g, -16, -4 - a * 7 * Math.abs(Math.sin(t * 4)), -.2 + a * .15 * Math.sin(t * 4), () => { box(g, -12, -12, 24, 24, 6, '#fff'); dot(g, 0, 0, 5, YELLOW); });
  }
  function bath(g, t, a, [c, d]){
    line(g, 5, GREY, [40, 4], [40, -30], [28, -30]); box(g, 21, -31, 12, 6, 2, GREY);
    at(g, -4 + a * 5 * Math.sin(t * 2), -7 + a * 2.5 * Math.sin(t * 5), a * .1 * Math.sin(t * 5), () => { dot(g, 0, 2, 13, YELLOW); dot(g, 6, -14, 9.5, YELLOW); path(g, 'M14 -16l9 3l-9 4z', '#ff922b', '#ff922b', 2); dot(g, 8, -16, 1.9, INK); });
    for (const [x, r] of [[-37, 8], [-25, 10], [-10, 8], [4, 9], [17, 11], [31, 8]]) dot(g, x, 4 + a * Math.sin(t * 4 + x), r, '#d8f0ff');
    path(g, 'M-46 7H46C46 28 36 37 22 37H-22C-36 37 -46 28 -46 7z', c); box(g, -50, 3, 100, 8, 4, d); box(g, -30, 36, 9, 8, 3, INK); box(g, 21, 36, 9, 8, 3, INK); bubbles(g, t, a, 4, -42, -14, 40);
  }
  function wash(g, t, a, [c, d]){
    path(g, 'M-48 -36H-8Q18 -36 18 -8H4Q4 -20 -8 -20H-48z', '#b9c2d3'); box(g, -33, -48, 22, 7, 3, c); box(g, -25, -44, 6, 10, 1, GREY);
    for (let i = 0; i < 3; i++) { const y = mix(i * 11, (t * 1.4 + i / 3) % 1 * 28, a); path(g, `M11 ${-5 + y}q6 8 0 11q-6 -3 0 -11z`, SKY); }
    at(g, 6 + a * 5 * Math.sin(t * 6), 33, a * .06 * Math.sin(t * 6), () => { box(g, -29, -11, 58, 22, 11, d); box(g, -20, -5, 40, 9, 4.5, 'rgba(255,255,255,.55)'); }); bubbles(g, t, a, 4, 28, 14, 20); bubbles(g, t + .3, a, 3, -40, 18, 20);
  }
  function shirt(g, t, a, [c, d]){
    at(g, 0, -30, a * .12 * Math.sin(t * 4), () => { path(g, 'M-5 -8a5 5 0 1 1 7 4q-2 1 -2 5L-22 13M0 1L22 13', null, GREY, 3);
      path(g, 'M-17 6L-45 21L-36 41L-26 36V70H26V36L36 41L45 21L17 6Q0 20 -17 6z', c, c, 5); box(g, -26, 42, 52, 10, 0, d); });
  }
  const bowl = (g, c, d) => { path(g, 'M-42 4H42C42 26 28 38 16 40H-16C-28 38 -42 26 -42 4z', c); box(g, -45, 0, 90, 8, 4, d); box(g, -15, 38, 30, 6, 2, c); };
  function rice(g, t, a, [c, d]){
    sticks(g, .25 + a * .12 * Math.sin(t * 5)); path(g, 'M-37 4C-37 -20 -18 -25 0 -25S37 -20 37 4z', '#f4f6fb', '#d5dcea', 2.5); for (const [x, y] of [[-20, -8], [-6, -16], [8, -9], [20, -12], [-9, -4]]) line(g, 2.5, '#cdd6e6', [x, y], [x + 4, y - 1.5]);
    bowl(g, c, d); at(g, -10, -24, 0, () => steam(g, t, a, -3));
  }
  function noodles(g, t, a, [c, d]){
    const h = a * 7 * (1 + Math.sin(t * 4)) / 2; for (const x of [14, 20, 26]) path(g, `M${x} 4q${-4 + a * Math.sin(t * 8)} ${-10 - h / 2} 0 ${-20 - h}`, null, YELLOW, 3.4); at(g, 0, -h, 0, () => sticks(g, .3));
    path(g, 'M-38 4Q-34 -8 -26 -4T-10 -6T6 -4T22 -5T38 4z', '#ffe08a', '#f5c23b', 2.5); dot(g, -19, -5, 10, '#fff'); dot(g, -19, -5, 5.5, '#ff9d2e'); line(g, 4, GREEN, [0, -4], [7, -7]); bowl(g, c, d); at(g, -12, -16, 0, () => steam(g, t, a, -3));
  }
  function apple(g, t, a, [c, d]){
    at(g, 0, 38, a * .16 * Math.sin(t * 5), () => { path(g, 'M0 -58Q1 -70 7 -76', null, WOOD, 5); path(g, 'M5 -68Q14 -84 30 -78Q24 -62 5 -68z', GREEN);
      path(g, 'M0 -56C-12 -66 -37 -62 -37 -34C-37 -12 -20 6 -9 4Q0 1 9 4C20 6 37 -12 37 -34C37 -62 12 -66 0 -56z', '#f03e4f'); path(g, 'M-26 -34Q-26 -47 -16 -49', null, 'rgba(255,255,255,.75)', 5); });
  }
  const glass = (g, t, a, liquid, edge) => { const s = a * 3 * Math.sin(t * 6); path(g, `M-22.500 ${-14 + s}Q-10 ${-18 - s} 0 -14T22.500 ${-14 - s}L18 38Q0 42 -18 38z`, liquid); path(g, 'M-27 -34L-21 40Q0 45 21 40L27 -34z', null, edge, 4); };
  function milk(g, t, a, [c, d]){
    line(g, 6, c, [4, 30], [15, -36], [30, -46]); path(g, 'M-24 -20L-19 38Q0 42 19 38L24 -20z', '#fff'); g.save(); g.globalAlpha *= .94; glass(g, t, a, '#f1f3f8', '#a9b7cf'); g.restore();
    dot(g, -6, 10, 2.4, INK); dot(g, 8, 10, 2.4, INK); path(g, 'M-3 16q4 4 8 0', null, INK, 2.4);
  }
  function water(g, t, a, [c, d]){ glass(g, t, a, '#7fd0ff', '#8fb4d8'); path(g, 'M-15 -4L-12 26', null, 'rgba(255,255,255,.8)', 4); const y = a * 5 * Math.sin(t * 5); path(g, `M38 ${-46 + y}q13 17 0 23q-13 -6 0 -23z`, SKY); path(g, `M-40 ${-20 - y}q8 11 0 15q-8 -4 0 -15z`, SKY); }
  function pill(g, t, a, [c, d]){
    at(g, -6, 2, -.7 + a * .3 * Math.sin(t * 4), () => { box(g, -38, -15, 76, 30, 15, '#eef1f8'); path(g, 'M0 -15H-23a15 15 0 0 0 0 30H0z', c); line(g, 4, 'rgba(255,255,255,.7)', [-24, -7], [-8, -7]); });
    at(g, 28, 28 - a * 5 * Math.abs(Math.sin(t * 5)), .5, () => { dot(g, 0, 0, 14, d); line(g, 2.5, '#fff', [-9, 0], [9, 0]); });
  }
  function cook(g, t, a, [c, d]){
    const h = a * Math.max(0, Math.sin(t * 5)); at(g, 0, 0, -a * .08 * Math.sin(t * 5), () => { line(g, 10, c, [22, 21], [46, 37]); g.fillStyle = INK; g.beginPath(); g.ellipse(-8, 6, 40, 34, 0, 0, 7); g.fill(); g.fillStyle = '#454b5c'; g.beginPath(); g.ellipse(-8, 6, 33, 27.5, 0, 0, 7); g.fill(); });
    at(g, -8, 6 - 24 * h, .5 * h, () => { path(g, 'M-20 -4C-22 -18 -6 -20 2 -16C14 -20 24 -8 19 3C20 16 4 19 -4 15C-16 18 -24 8 -20 -4z', '#fff'); dot(g, 0, -1, 8.5, '#ffb62e'); dot(g, -3, -4, 2.2, '#ffe3a1'); }); 
  }
  function dishes(g, t, a, [c, d]){
    dot(g, -6, -2, 40, '#e4eaf5'); dot(g, -6, -2, 28, '#f8faff'); g.strokeStyle = '#cbd5e8'; g.lineWidth = 2; g.beginPath(); g.arc(-6, -2, 28, 0, 7); g.stroke();
    const r = t * 4; at(g, 10 + a * 13 * Math.cos(r), 15 + a * 9 * Math.sin(r), -.25, () => { box(g, -23, -14, 46, 21, 6, YELLOW); box(g, -23, 2, 46, 9, 4, GREEN); for (const [x, y] of [[-12, -6], [2, -8], [13, -3]]) dot(g, x, y, 2.3, '#e8b400'); }); bubbles(g, t, a, 5, -40, 6, 80);
  }
  function broom(g, t, a, [c, d]){
    at(g, 18, -50, .3 + a * .22 * Math.sin(t * 6), () => { line(g, 6, WOOD, [0, 0], [0, 58]); path(g, 'M-9 56H9L21 92Q0 97 -21 92z', YELLOW); for (const x of [-10, -3, 4, 11]) line(g, 2, '#e0a800', [x * .6, 68], [x, 90]); box(g, -11, 53, 22, 9, 3, c); });
    for (const [x, y, r] of [[-38, 38, 4], [-45, 28, 2.6], [-31, 29, 2.4]]) dot(g, x - a * 4 * Math.abs(Math.sin(t * 3 + x)), y - a * 5 * Math.abs(Math.sin(t * 3 + y)), r, '#b9c2d3');
  }
  function bag(g, t, a, [c, d]){
    at(g, 0, 44 - a * 8 * Math.abs(Math.sin(t * 5)), a * .06 * Math.sin(t * 5), () => { path(g, 'M-12 -78V-84Q-12 -92 0 -92T12 -84V-78', null, INK, 5); box(g, -41, -36, 14, 30, 6, d); box(g, 27, -36, 14, 30, 6, d);
      path(g, 'M-32 -8V-54Q-32 -82 0 -82T32 -54V-8Q32 0 24 0H-24Q-32 0 -32 -8z', c); box(g, -23, -34, 46, 27, 6, d); line(g, 2.5, '#fff', [-16, -26], [16, -26]); path(g, 'M-20 -50H20', null, 'rgba(255,255,255,.6)', 3.5); box(g, -3, -28, 6, 9, 2, '#fff'); });
  }
  function puzzle(g, t, a, [c, d]){
    const s = 4 + a * 5 * (1 + Math.sin(t * 4)); const piece = (col) => { path(g, 'M-17 -17H-6a7 7 0 1 1 12 0H17V-6a7 7 0 1 1 0 12V17H-17V6a7 7 0 1 0 0 -12z', col, col, 3); };
    at(g, -20 - s / 2, 18 + s / 4, 0, () => piece(c)); at(g, 20 + s / 2, 18 + s / 4, 0, () => piece(GREEN)); at(g, -20 - s / 2, -22 - s / 2, 0, () => piece(YELLOW)); at(g, 27 + s, -29 - s / 2, .35 + a * .1 * Math.sin(t * 4), () => piece(BLUE));
  }
  function game(g, t, a, [c, d]){
    at(g, 0, 2, a * .12 * Math.sin(t * 7), () => { path(g, 'M-26 -24H26C44 -24 50 6 48 22C47 36 33 36 26 25L20 15H-20L-26 25C-33 36 -47 36 -48 22C-50 6 -44 -24 -26 -24z', c);
      box(g, -34, -9, 20, 7, 2, '#fff'); box(g, -27.5, -15.5, 7, 20, 2, '#fff'); const b = Math.floor(t * 5) % 4; [[27, -15, YELLOW], [36, -6, RED], [27, 3, GREEN], [18, -6, SKY]].forEach(([x, y, k], i) => dot(g, x, y, a && i === b ? 6.5 : 4.8, k)); box(g, -7, -9, 5, 4, 2, d); box(g, 2, -9, 5, 4, 2, d); });
  }
  function telly(g, t, a, [c, d]){
    line(g, 5, INK, [-18, 34], [-24, 43]); line(g, 5, INK, [18, 34], [24, 43]); box(g, -48, -34, 96, 70, 9, INK); box(g, -42, -28, 84, 58, 4, SKY);
    g.save(); g.beginPath(); g.roundRect(-42, -28, 84, 58, 4); g.clip(); dot(g, 24, -14, 8, YELLOW); const m = a * 10 * Math.sin(t * 2); dot(g, -24 - m, 36, 30, GREEN); dot(g, 24 + m, 42, 32, '#5ad19f'); g.restore();
    dot(g, 0, 1, 14 + a * 1.5 * Math.sin(t * 6), '#fff'); path(g, 'M-4 -6L7 1L-4 8z', c, c, 3);
  }
  function chess(g, t, a, [c, d]){
    for (let i = 0; i < 6; i++) box(g, -48 + i * 16, 32, 16, 10, 0, i % 2 ? '#e9d3b4' : WOOD);
    const p = (x, col) => { const h = a * 11 * Math.max(0, Math.sin(t * 5 + x)); at(g, x, -h, 0, () => { path(g, 'M-8 14Q-4 0 -6 -10H6Q4 0 8 14z', col); box(g, -16, 20, 32, 11, 4, col); box(g, -12, 13, 24, 9, 4, col); box(g, -11, -14, 22, 7, 3.5, col); dot(g, 0, -25, 13, col); dot(g, -4, -29, 3, 'rgba(255,255,255,.5)'); }); };
    p(-22, INK); p(22, c);
  }
  function soccer(g, t, a, [c, d]){
    at(g, a * 14 * Math.sin(t * 3), 2, a * Math.sin(t * 3) * .5, () => { dot(g, 0, 0, 39, INK); dot(g, 0, 0, 36, '#fff'); g.save(); g.beginPath(); g.arc(0, 0, 36, 0, 7); g.clip();
      const five = (x, y, r, q) => { g.fillStyle = INK; g.beginPath(); for (let i = 0; i < 5; i++) { const k = q + i * Math.PI * .4; g.lineTo(x + r * Math.sin(k), y - r * Math.cos(k)); } g.closePath(); g.fill(); };
      five(0, 0, 14, 0); for (let i = 0; i < 5; i++) { const k = i * Math.PI * .4; line(g, 2.6, INK, [14 * Math.sin(k), -14 * Math.cos(k)], [25 * Math.sin(k), -25 * Math.cos(k)]); five(35 * Math.sin(k), -35 * Math.cos(k), 13, k + Math.PI); }
      g.restore(); });
  }
  function basket(g, t, a, [c, d]){
    const j = Math.abs(Math.sin(t * 4)) * a, f = a * (1 - clamp(j * 5)) * .13; g.fillStyle = '#e3e8f2'; g.beginPath(); g.ellipse(0, 43, 26 - 10 * j, 3.5, 0, 0, 7); g.fill();
    g.save(); g.translate(0, 42 - 22 * j); g.scale(1 + f, 1 - f); g.translate(0, -36); g.rotate(-.35 + a * Math.sin(t * 2) * .5); dot(g, 0, 0, 36, '#f7822f'); path(g, 'M0 -36V36M-36 0H36M-25 -26Q-6 0 -25 26M25 -26Q6 0 25 26', null, INK, 3); g.restore();
  }
  function swim(g, t, a, [c, d]){
    const r = t * 5; at(g, -7, 4, 0, () => { line(g, 11, SKIN, [0, 0], [-19, -17 + a * 6 * Math.sin(r)], [-37, -2 + a * 9 * Math.sin(r + .6)]); });
    at(g, 0, a * 2 * Math.sin(t * 5), 0, () => { dot(g, 12, -9, 18, SKIN); path(g, 'M-6 -10a18 18 0 0 1 36 -2z', c, c, 2); box(g, 12, -11, 17, 9, 4.500, INK); box(g, 14.500, -9, 11, 5, 2.500, SKY); path(g, 'M16 3q5 3 8 0', null, '#c4574a', 2.6); });
    [[12, SKY], [25, BLUE]].forEach(([y, k], i) => { const s = a * 6 * Math.sin(t * 4 + i * 2); g.save(); g.beginPath(); g.roundRect(-49, -10, 98, 55, 9); g.clip(); path(g, `M${-74 + s} ${y}q12.500 -10 25 0t25 0t25 0t25 0t25 0t25 0V60H-74z`, k); g.restore(); });
  }
  function bike(g, t, a, [c, d]){
    const r = t * 5; for (const x of [-28, 28]) { g.strokeStyle = INK; g.lineWidth = 5; g.beginPath(); g.arc(x, 20, 19, 0, 7); g.stroke(); at(g, x, 20, r, () => { for (let i = 0; i < 3; i++) { const k = i * Math.PI / 3; line(g, 1.4, GREY, [-16 * Math.cos(k), -16 * Math.sin(k)], [16 * Math.cos(k), 16 * Math.sin(k)]); } }); }
    line(g, 6, c, [-28, 20], [-14, -10], [17, -10], [-2, 20], [-28, 20]); line(g, 6, c, [-2, 20], [-17, -19]); line(g, 6, c, [28, 20], [15, -24]); line(g, 5, INK, [15, -24], [27, -29]); line(g, 7, INK, [-26, -21], [-10, -21]);
    at(g, -2, 20, r, () => { dot(g, 0, 0, 6, INK); line(g, 4, INK, [-10, 0], [10, 0]); });
  }
  function run(g, t, a, [c, d]){
    const s = a ? mix(1, Math.cos(t * 9), a) : 1; for (const [y, w] of [[-16, 14], [0, 20], [16, 12]]) line(g, 3.5, '#c9d3e6', [-48 - a * 3 * Math.sin(t * 9 + y), y], [-48 + w, y]);
    person(g, c, d, 6, 5 - a * 3 * Math.abs(s), .2, [[-1 * s, -1 * s + 1.6], [1 * s, 1 * s + 1.6]], [[1 * s, 1 * s - 1 + .5 * s], [-.7 * s, -.7 * s - .9 + .2 * s]]);
  }
  function tree(g, t, a, [c, d]){
    at(g, 32, -32, t, () => { for (let i = 0; i < 8; i++) at(g, 0, 0, i * Math.PI / 4, () => line(g, 3, YELLOW, [0, -15], [0, -19])); dot(g, 0, 0, 11, YELLOW); });
    path(g, 'M-48 43Q0 32 48 43z', '#a4de4f', '#a4de4f', 3); at(g, -8, 40, a * .06 * Math.sin(t * 3), () => { path(g, 'M-6 0L-4 -40H4L6 0z', WOOD); line(g, 4, WOOD, [0, -22], [12, -34]); for (const [x, y, r, k] of [[-18, -45, 17, '#0fa577'], [17, -46, 17, '#0fa577'], [0, -61, 21, GREEN], [0, -44, 17, GREEN]]) dot(g, x, y, r, k); for (const [x, y] of [[-14, -50], [9, -62], [15, -44]]) dot(g, x, y, 3.4, RED); });
  }
  function cart(g, t, a, [c, d]){
    at(g, a * 6 * Math.sin(t * 3), 0, 0, () => { box(g, -16, -38, 17, 30, 3, YELLOW); dot(g, 12, -16, 12, RED); path(g, 'M12 -27q1 -6 6 -8', null, GREEN, 4); path(g, 'M20 -4L30 -36L37 -34L34 -2z', '#e8b98a');
      path(g, 'M-28 -14H42L34 16H-20z', c); for (const x of [-10, 4, 18]) line(g, 2.5, 'rgba(255,255,255,.65)', [x, -8], [x + 1, 10]); path(g, 'M-48 -32H-34L-18 26H34', null, INK, 5); dot(g, -12, 36, 7, INK); dot(g, 28, 36, 7, INK); dot(g, -12, 36, 2.5, '#fff'); dot(g, 28, 36, 2.5, '#fff'); });
  }
  function phone(g, t, a, [c, d]){
    at(g, -6, 6, a * .14 * Math.sin(t * 30), () => path(g, 'M-34 -32L-20 -38Q-15 -39 -13 -34L-7 -20Q-6 -15 -10 -12L-17 -7Q-9 11 9 19L14 12Q17 8 22 9L36 15Q41 18 39 23L34 36Q31 40 26 40C-10 38 -38 8 -39 -25Q-39 -30 -34 -32z', c, c, 3));
    [16, 28, 40].forEach((r, i) => faded(g, mix(1, .35 + .65 * Math.max(0, Math.sin(t * 7 - i)), a), () => { g.strokeStyle = d; g.lineWidth = 5; g.lineCap = 'round'; g.beginPath(); g.arc(4, -8, r, -1.25, -.32); g.stroke(); }));
  }

  return {'🎹': piano, '🎸': guitar, '🎵': sing, '💃': dance, '📖': book, '📚': books, '🔢': sums, '📝': write, '🏫': school, '🎨': paint, '😴': sleep, '⏰': alarm, '🛋': sofa,
    '🦷': teeth, '🛁': bath, '🧼': wash, '👕': shirt, '🍚': rice, '🍜': noodles, '🍎': apple, '🥛': milk, '💧': water, '💊': pill, '🍳': cook, '🍽': dishes, '🧹': broom, '🎒': bag,
    '🧸': toys, '🧩': puzzle, '🎮': game, '📺': telly, '♟': chess, '🏸': badminton, '⚽': soccer, '🏀': basket, '🏊': swim, '🚲': bike, '🏃': run, '🌳': tree, '🛒': cart, '📞': phone};
})();
