/**
 * TaskFlow - Custom Dual-Line Smooth Spline Canvas Chart
 * Pure Vanilla JS & HTML5 Canvas (Zero external CDN dependencies needed)
 */

class TaskCompletionChart {
  constructor(canvasId) {
    this.canvas = document.getElementById(canvasId);
    if (!this.canvas) return;
    this.ctx = this.canvas.getContext('2d');
    this.data = {
      labels: ['Week 1', 'Week 2', 'Week 3', 'Week 4'],
      completed: [85, 112, 128, 142],
      opened: [70, 95, 105, 120]
    };
    this.init();
  }

  init() {
    this.resize();
    window.addEventListener('resize', () => this.resize());
    this.render();
  }

  resize() {
    if (!this.canvas) return;
    const rect = this.canvas.parentElement.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    this.canvas.width = rect.width * dpr;
    this.canvas.height = 240 * dpr;
    this.ctx.scale(dpr, dpr);
    this.width = rect.width;
    this.height = 240;
    this.render();
  }

  updateData(newData) {
    if (newData) {
      this.data = newData;
      this.render();
    }
  }

  render() {
    if (!this.canvas || !this.ctx) return;
    const ctx = this.ctx;
    const w = this.width;
    const h = this.height;
    
    ctx.clearRect(0, 0, w, h);

    const padding = { top: 20, right: 20, bottom: 35, left: 45 };
    const chartW = w - padding.left - padding.right;
    const chartH = h - padding.top - padding.bottom;
    const maxY = 160;

    // 1. Draw horizontal grid lines & Y-Axis Labels
    const ySteps = [0, 40, 80, 120, 160];
    ctx.font = '500 11px Plus Jakarta Sans, sans-serif';
    ctx.fillStyle = '#94a3b8';
    ctx.textAlign = 'right';

    ySteps.forEach(val => {
      const y = padding.top + chartH - (val / maxY) * chartH;
      
      // Grid line
      ctx.beginPath();
      ctx.strokeStyle = '#f1ece4';
      ctx.lineWidth = 1;
      ctx.moveTo(padding.left, y);
      ctx.lineTo(padding.left + chartW, y);
      ctx.stroke();

      // Label
      ctx.fillText(val.toString(), padding.left - 12, y + 4);
    });

    const numPoints = this.data.completed.length;
    const getX = (index) => padding.left + (index / (numPoints - 1)) * chartW;
    const getY = (val) => padding.top + chartH - (val / maxY) * chartH;

    // Helper: Draw Cardinal/Catmull-Rom Spline
    const drawSpline = (values, strokeColor, fillColor) => {
      if (values.length < 2) return;
      const points = values.map((val, idx) => ({ x: getX(idx), y: getY(val) }));

      // Area fill
      if (fillColor) {
        ctx.beginPath();
        ctx.moveTo(points[0].x, points[0].y);
        for (let i = 0; i < points.length - 1; i++) {
          const p0 = points[Math.max(i - 1, 0)];
          const p1 = points[i];
          const p2 = points[i + 1];
          const p3 = points[Math.min(i + 2, points.length - 1)];

          const cp1x = p1.x + (p2.x - p0.x) / 6;
          const cp1y = p1.y + (p2.y - p0.y) / 6;
          const cp2x = p2.x - (p3.x - p1.x) / 6;
          const cp2y = p2.y - (p3.y - p1.y) / 6;

          ctx.bezierCurveTo(cp1x, cp1y, cp2x, cp2y, p2.x, p2.y);
        }
        ctx.lineTo(points[points.length - 1].x, padding.top + chartH);
        ctx.lineTo(points[0].x, padding.top + chartH);
        ctx.closePath();

        const grad = ctx.createLinearGradient(0, padding.top, 0, padding.top + chartH);
        grad.addColorStop(0, fillColor);
        grad.addColorStop(1, 'rgba(255, 255, 255, 0)');
        ctx.fillStyle = grad;
        ctx.fill();
      }

      // Line stroke
      ctx.beginPath();
      ctx.moveTo(points[0].x, points[0].y);
      for (let i = 0; i < points.length - 1; i++) {
        const p0 = points[Math.max(i - 1, 0)];
        const p1 = points[i];
        const p2 = points[i + 1];
        const p3 = points[Math.min(i + 2, points.length - 1)];

        const cp1x = p1.x + (p2.x - p0.x) / 6;
        const cp1y = p1.y + (p2.y - p0.y) / 6;
        const cp2x = p2.x - (p3.x - p1.x) / 6;
        const cp2y = p2.y - (p3.y - p1.y) / 6;

        ctx.bezierCurveTo(cp1x, cp1y, cp2x, cp2y, p2.x, p2.y);
      }
      ctx.strokeStyle = strokeColor;
      ctx.lineWidth = 2.5;
      ctx.stroke();

      // Point dots
      points.forEach(p => {
        ctx.beginPath();
        ctx.arc(p.x, p.y, 4, 0, Math.PI * 2);
        ctx.fillStyle = '#ffffff';
        ctx.fill();
        ctx.strokeStyle = strokeColor;
        ctx.lineWidth = 2;
        ctx.stroke();
      });
    };

    // 2. Draw Opened Curve (Orange)
    drawSpline(this.data.opened, '#f97316', 'rgba(249, 115, 22, 0.12)');

    // 3. Draw Completed Curve (Blue)
    drawSpline(this.data.completed, '#2563eb', 'rgba(37, 99, 235, 0.16)');

    // 4. Draw X-Axis Labels
    ctx.font = '500 11px Plus Jakarta Sans, sans-serif';
    ctx.fillStyle = '#94a3b8';
    ctx.textAlign = 'center';

    this.data.labels.forEach((label, idx) => {
      const x = getX(idx);
      ctx.fillText(label, x, h - 10);
    });
  }
}

window.TaskCompletionChart = TaskCompletionChart;
