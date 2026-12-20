const canvas = document.getElementById('asparagus-canvas');
const ctx = canvas.getContext('2d');
const uiRoot = document.getElementById('ui-layer');

function syncCanvasSize() {
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
}
window.addEventListener('resize', syncCanvasSize);
syncCanvasSize();

// Input tracking state
const keysDown = new Set();
const mouseState = { x: 0, y: 0, pressed: false };

window.addEventListener('keydown', (e) => keysDown.add(e.key));
window.addEventListener('keyup', (e) => keysDown.delete(e.key));
window.addEventListener('mousemove', (e) => {
  mouseState.x = e.clientX;
  mouseState.y = e.clientY;
});
window.addEventListener('mousedown', () => { mouseState.pressed = true; });
window.addEventListener('mouseup', () => { mouseState.pressed = false; });

// Public Asparagus Rendering Engine Runtime API
const Asparagus = {
  // Window & System
  window(title, width, height) {
    if (title) window.AsparagusHost.setTitle(title);
    if (width && height) window.AsparagusHost.resizeWindow(width, height);
  },
  exit() {
    window.AsparagusHost.quit();
  },
  get width() { return canvas.width; },
  get height() { return canvas.height; },

  // 2D Drawing Primitives
  clear(color = '#0b0e14') {
    ctx.fillStyle = color;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
  },
  rect(x, y, w, h, color = '#4ade80') {
    ctx.fillStyle = color;
    ctx.fillRect(x, y, w, h);
  },
  circle(x, y, radius, color = '#38bdf8') {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.fill();
  },
  line(x1, y1, x2, y2, color = '#f8fafc', width = 2) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
  },
  text(content, x, y, color = '#f8fafc', size = 18) {
    ctx.fillStyle = color;
    ctx.font = `${size}px monospace`;
    ctx.fillText(String(content), x, y);
  },

  // Blink DOM UI Builder (for MyDev UI widgets)
  ui: {
    clear() {
      uiRoot.innerHTML = '';
    },
    button(label, onClick) {
      const btn = document.createElement('button');
      btn.textContent = label;
      btn.style.cssText = 'padding:8px 14px;margin:4px;background:#1e293b;color:#7ee787;border:1px solid #4ade80;border-radius:6px;cursor:pointer;font-family:monospace;';
      btn.onclick = onClick;
      uiRoot.appendChild(btn);
      return btn;
    },
    label(text) {
      const el = document.createElement('div');
      el.textContent = text;
      el.style.cssText = 'margin:4px;color:#e2e8f0;font-family:monospace;';
      uiRoot.appendChild(el);
      return el;
    }
  },

  // Input API
  input: {
    key(k) { return keysDown.has(k); },
    get mouseX() { return mouseState.x; },
    get mouseY() { return mouseState.y; },
    get mouseDown() { return mouseState.pressed; }
  },

  // Main Frame Loop
  loop(callback) {
    let last = performance.now();
    let fps = 0;
    function tick(now) {
      const dt = Math.min((now - last) / 1000, 0.1);
      last = now;
      fps = dt > 0 ? Math.round(1 / dt) : 0;
      callback(dt, fps);
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }
};

window.Asparagus = Asparagus;

// Boot compiled MyDev app if present, otherwise run built-in engine test
(async function boot() {
  const compiledCode = await window.AsparagusHost.getEntryScript();
  if (compiledCode) {
    const runApp = new Function('Asparagus', compiledCode);
    runApp(Asparagus);
    return;
  }

  // Built-in Asparagus Engine verification demo
  let boxX = 120;
  let speed = 260;
  Asparagus.window('Asparagus Rendering Engine  Ready', 960, 600);

  Asparagus.loop((dt, fps) => {
    Asparagus.clear('#0b0e14');
    boxX += speed * dt;
    if (boxX < 20 || boxX + 90 > Asparagus.width - 20) speed *= -1;

    Asparagus.rect(boxX, Asparagus.height / 2 - 45, 90, 90, '#4ade80');
    Asparagus.circle(Asparagus.input.mouseX, Asparagus.input.mouseY, 12, '#38bdf8');
    Asparagus.text('Asparagus Rendering Engine v0.1', 24, 38, '#7ee787', 22);
    Asparagus.text(`Renderer: Blink + Turnip/Zink | FPS: ${fps}`, 24, 66, '#94a3b8', 15);
    Asparagus.text('Move mouse or pass compiled .mydev script via --script', 24, 92, '#64748b', 14);
  });
})();
