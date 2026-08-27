/**
 * CAREFLOW - Client Side Interactive Logic
 * Vanilla JavaScript
 */

document.addEventListener("DOMContentLoaded", () => {
  setupSidebarToggle();
  setupAlertDismissals();
  setupPrescriptionDynamicRows();
  setupVitalsChartRenderer();
});

/**
 * Sidebar collapsing toggle handler
 */
function setupSidebarToggle() {
  const toggleBtn = document.getElementById("menu-toggle-btn");
  const sidebar = document.getElementById("sidebar");
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", (e) => {
      e.preventDefault();
      sidebar.classList.toggle("show");
    });
  }
}

/**
 * Alert boxes dismiss timer and click handler
 */
function setupAlertDismissals() {
  const alertCloseBtns = document.querySelectorAll(".alert-close");
  alertCloseBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      const alert = btn.closest(".alert");
      if (alert) {
        alert.style.opacity = "0";
        alert.style.transition = "opacity 0.3s ease";
        setTimeout(() => {
          alert.remove();
        }, 300);
      }
    });
  });
}

/**
 * Dynamic row adder/remover for prescription building forms
 */
function setupPrescriptionDynamicRows() {
  const addRowBtn = document.getElementById("add-prescription-row-btn");
  const tableBody = document.getElementById("prescription-items-body");
  
  if (addRowBtn && tableBody) {
    addRowBtn.addEventListener("click", (e) => {
      e.preventDefault();
      
      // Clone the template row
      const template = document.getElementById("prescription-row-template");
      if (template) {
        const clone = template.content.cloneNode(true);
        
        // Add delete button event
        const delBtn = clone.querySelector(".delete-row-btn");
        if (delBtn) {
          delBtn.addEventListener("click", (evt) => {
            evt.preventDefault();
            evt.target.closest(".dynamic-prescription-row").remove();
          });
        }
        
        tableBody.appendChild(clone);
      }
    });
    
    // Add delete event to initial rows if any exist
    const delBtns = document.querySelectorAll(".delete-row-btn");
    delBtns.forEach(btn => {
      btn.addEventListener("click", (e) => {
        e.preventDefault();
        btn.closest(".dynamic-prescription-row").remove();
      });
    });
  }
}

/**
 * Custom Canvas-based statistical chart renderer for patient vitals
 */
function setupVitalsChartRenderer() {
  const canvas = document.getElementById("vitalsTrendCanvas");
  if (!canvas) return;
  
  const patientId = canvas.dataset.patientId;
  const measurementType = canvas.dataset.measurementType;
  
  if (!patientId || !measurementType) return;
  
  // Fetch data series from API
  fetch(`/vitals/patient/${patientId}/trends/json?type=${measurementType}`)
    .then(res => res.json())
    .then(data => {
      if (data.error || !data.data_points || data.data_points.length === 0) {
        renderEmptyChartState(canvas);
        return;
      }
      drawTrendLineChart(canvas, data.data_points, measurementType);
    })
    .catch(err => {
      console.error("Failed to load vitals chart data", err);
      renderEmptyChartState(canvas);
    });
}

function renderEmptyChartState(canvas) {
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#6c757d";
  ctx.font = "14px Segoe UI";
  ctx.textAlign = "center";
  ctx.fillText("No historical measurements logged for this vital type.", canvas.width / 2, canvas.height / 2);
}

function drawTrendLineChart(canvas, dataPoints, title) {
  const ctx = canvas.getContext("2d");
  const width = canvas.width;
  const height = canvas.height;
  
  // Clear canvas
  ctx.clearRect(0, 0, width, height);
  
  // Layout padding
  const paddingLeft = 50;
  const paddingRight = 20;
  const paddingTop = 40;
  const paddingBottom = 40;
  
  const graphWidth = width - paddingLeft - paddingRight;
  const graphHeight = height - paddingTop - paddingBottom;
  
  // Draw Graph Grid Box
  ctx.strokeStyle = "#dee2e6";
  ctx.lineWidth = 1;
  ctx.strokeRect(paddingLeft, paddingTop, graphWidth, graphHeight);
  
  // Parse Min/Max bounds
  const values = dataPoints.map(dp => dp.value);
  const minVal = Math.min(...values) * 0.95; // 5% pad
  const maxVal = Math.max(...values) * 1.05; // 5% pad
  const range = maxVal - minVal;
  
  // Draw Graph Title
  ctx.fillStyle = "#212529";
  ctx.font = "bold 14px Segoe UI";
  ctx.textAlign = "left";
  ctx.fillText(`${title} History - Trends`, paddingLeft, 24);
  
  // Plot coordinates
  const points = [];
  const stepX = graphWidth / (dataPoints.length - 1 || 1);
  
  dataPoints.forEach((dp, idx) => {
    const x = paddingLeft + (idx * stepX);
    // Y is inverted in canvas space
    const yRatio = range === 0 ? 0.5 : (dp.value - minVal) / range;
    const y = paddingTop + graphHeight - (yRatio * graphHeight);
    points.push({ x, y, val: dp.value, label: dp.date.split("T")[0] });
  });
  
  // Draw grid lines and labels
  ctx.font = "10px Segoe UI";
  ctx.fillStyle = "#6c757d";
  ctx.textAlign = "right";
  
  // Y-axis labels (3 horizontal guidelines)
  const grids = [minVal, minVal + (range / 2), maxVal];
  grids.forEach(g => {
    const yRatio = range === 0 ? 0.5 : (g - minVal) / range;
    const y = paddingTop + graphHeight - (yRatio * graphHeight);
    
    // label
    ctx.fillText(g.toFixed(1), paddingLeft - 8, y + 4);
    
    // dash line
    ctx.beginPath();
    ctx.setLineDash([4, 4]);
    ctx.moveTo(paddingLeft, y);
    ctx.lineTo(width - paddingRight, y);
    ctx.strokeStyle = "#e9ecef";
    ctx.stroke();
  });
  
  // Reset dash
  ctx.setLineDash([]);
  
  // Draw trend line connection
  ctx.beginPath();
  ctx.moveTo(points[0].x, points[0].y);
  for (let i = 1; i < points.length; i++) {
    ctx.lineTo(points[i].x, points[i].y);
  }
  ctx.strokeStyle = "#0d6efd";
  ctx.lineWidth = 3;
  ctx.stroke();
  
  // Draw points circles and values
  ctx.textAlign = "center";
  points.forEach((p, idx) => {
    // Circle dot
    ctx.beginPath();
    ctx.arc(p.x, p.y, 5, 0, 2 * Math.PI);
    ctx.fillStyle = "#0d6efd";
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = "#fff";
    ctx.stroke();
    
    // Draw text value above dot
    ctx.fillStyle = "#212529";
    ctx.fillText(p.val.toFixed(1), p.x, p.y - 10);
    
    // Draw Date label on X-axis below dot
    ctx.fillStyle = "#6c757d";
    ctx.fillText(p.label, p.x, height - paddingBottom + 16);
  });
}
