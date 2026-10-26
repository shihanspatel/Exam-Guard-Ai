<script setup>
import { ref, onMounted } from 'vue'
import { RouterLink } from 'vue-router'

const stats = ref({
  total_monitored: 28,
  normal_count: 26,
  spying_count: 1,
  phone_count: 1,
  prohibited_count: 0,
  active_cameras: 3,
  latency_ms: 28.5,
  fps: 24.5
})

const recentAlerts = ref([
  {
    id: 1,
    time: '10:14:22',
    camera: 'CAM 01 - FRONT HALL',
    type: 'USING PHONE',
    severity: 'CRITICAL',
    confidence: 94,
    desk: 'Row 1 • Desk #04',
    status: 'Flagged'
  },
  {
    id: 2,
    time: '10:18:05',
    camera: 'CAM 02 - SIDE AISLE',
    type: 'SPYING',
    severity: 'WARNING',
    confidence: 86,
    desk: 'Row 3 • Desk #18',
    status: 'Reviewed'
  },
  {
    id: 3,
    time: '10:22:41',
    camera: 'CAM 01 - FRONT HALL',
    type: 'SPYING',
    severity: 'WARNING',
    confidence: 81,
    desk: 'Row 2 • Desk #08',
    status: 'Flagged'
  }
])

const camerasSummary = ref([
  { id: 1, name: 'CAM 01 - FRONT HALL', type: 'NVR Ch 01', status: 'ONLINE', fps: 24.5, students: 12 },
  { id: 2, name: 'CAM 02 - SIDE AISLE', type: 'NVR Ch 02', status: 'ONLINE', fps: 25.0, students: 9 },
  { id: 3, name: 'CAM 03 - REAR VIEW', type: 'NVR Ch 03', status: 'ONLINE', fps: 24.2, students: 7 }
])

onMounted(async () => {
  try {
    const res = await fetch('/api/stats')
    if (res.ok) {
      const data = await res.json()
      stats.value = { ...stats.value, ...data }
    }
  } catch (e) {
    // Offline fallback
  }
})
</script>

<template>
  <div class="dashboard-page">
    
    <!-- Top KPI Strip -->
    <section class="kpi-grid">
      <!-- Active Cameras -->
      <div class="stat-card">
        <div class="stat-header">
          <span class="stat-title">ACTIVE CAMERAS</span>
          <span class="stat-icon-pill blue">📹</span>
        </div>
        <div class="stat-main">
          <span class="stat-num">3 / 3</span>
          <span class="stat-tag text-green">● All Feeds Connected</span>
        </div>
        <div class="stat-footer-text">NVR RTSP Multi-Channel</div>
      </div>

      <!-- Total Students -->
      <div class="stat-card">
        <div class="stat-header">
          <span class="stat-title">STUDENTS MONITORED</span>
          <span class="stat-icon-pill blue">👥</span>
        </div>
        <div class="stat-main">
          <span class="stat-num">{{ stats.total_monitored }}</span>
          <span class="stat-tag text-blue">93% Hall Capacity</span>
        </div>
        <div class="stat-footer-text">Hall A-104 • 30 Desks</div>
      </div>

      <!-- Normal Students -->
      <div class="stat-card">
        <div class="stat-header">
          <span class="stat-title">VERIFIED NORMAL</span>
          <span class="stat-icon-pill green">✓</span>
        </div>
        <div class="stat-main">
          <span class="stat-num text-green">{{ stats.normal_count }}</span>
          <span class="stat-tag text-green">Compliant</span>
        </div>
        <div class="stat-footer-text">Zero anomalies detected</div>
      </div>

      <!-- Spying Alerts -->
      <div class="stat-card">
        <div class="stat-header">
          <span class="stat-title">SPYING / PEEKING</span>
          <span class="stat-icon-pill amber">⚠️</span>
        </div>
        <div class="stat-main">
          <span class="stat-num text-amber">{{ stats.spying_count }}</span>
          <span class="stat-tag text-amber">Suspicious Posture</span>
        </div>
        <div class="stat-footer-text">Head turn > 45° angle</div>
      </div>

      <!-- Phone Violations -->
      <div class="stat-card">
        <div class="stat-header">
          <span class="stat-title">PHONE IN HAND</span>
          <span class="stat-icon-pill red">🚨</span>
        </div>
        <div class="stat-main">
          <span class="stat-num text-red">{{ stats.phone_count }}</span>
          <span class="stat-tag text-red">Critical Alert</span>
        </div>
        <div class="stat-footer-text">Prohibited device detected</div>
      </div>
    </section>

    <!-- Mid Section: Cameras Quick Preview + Exam Session Details -->
    <div class="two-column-layout">
      
      <!-- Left: Cameras Overview -->
      <section class="card-section">
        <div class="section-heading-row">
          <div>
            <h3 class="section-title">Camera Channels Overview</h3>
            <p class="section-sub">Live status of CCTV cameras connected to Raspberry Pi 5</p>
          </div>
          <RouterLink to="/cameras" class="btn-link">View Full Surveillance Screen →</RouterLink>
        </div>

        <div class="mini-cam-grid">
          <div v-for="cam in camerasSummary" :key="cam.id" class="mini-cam-card">
            <div class="mini-cam-header">
              <span class="cam-title">{{ cam.name }}</span>
              <span class="live-pill">● {{ cam.status }}</span>
            </div>
            <div class="mini-cam-screen">
              <div class="screen-cctv-pattern">
                <span class="cam-cctv-label">CCTV // {{ cam.type }}</span>
                <span class="cam-fps">{{ cam.fps }} FPS</span>
              </div>
            </div>
            <div class="mini-cam-footer">
              <span>👤 {{ cam.students }} Students Detected</span>
              <RouterLink to="/cameras" class="view-stream-link">Open Feed</RouterLink>
            </div>
          </div>
        </div>
      </section>

      <!-- Right: Active Exam Session & Hardware Specs -->
      <section class="card-section">
        <div class="section-heading-row">
          <div>
            <h3 class="section-title">Active Examination Session</h3>
            <p class="section-sub">Invigilator &amp; Hall Information</p>
          </div>
        </div>

        <div class="session-info-card">
          <div class="info-item">
            <span class="info-label">Exam Subject</span>
            <span class="info-val">CS-402 • Computer Networks &amp; Security</span>
          </div>
          <div class="info-item">
            <span class="info-label">Exam Room</span>
            <span class="info-val">Hall A-104 (Engineering Block 1)</span>
          </div>
          <div class="info-item">
            <span class="info-label">Supervising Invigilator</span>
            <span class="info-val">Prof. R. Patel &amp; Dr. S. Shah</span>
          </div>
          <div class="info-item">
            <span class="info-label">Edge AI Hardware</span>
            <span class="info-val text-blue">Raspberry Pi 5 (Quad Cortex-A76 @ 2.4GHz)</span>
          </div>
          <div class="info-item">
            <span class="info-label">Inference Engine</span>
            <span class="info-val">YOLO11 (Custom Trained on Exam Hall Dataset)</span>
          </div>
          <div class="info-item">
            <span class="info-label">Avg AI Latency</span>
            <span class="info-val font-mono">{{ stats.latency_ms }} ms / frame (NCNN ARM)</span>
          </div>
        </div>
      </section>

    </div>

    <!-- Bottom Section: Recent Cheating Incidents Table -->
    <section class="card-section">
      <div class="section-heading-row">
        <div>
          <h3 class="section-title">Recent Flagged Cheating Violations</h3>
          <p class="section-sub">Incidents automatically tagged with bounding box snapshots</p>
        </div>
        <RouterLink to="/proofs" class="btn-link">View All Labelled Proofs →</RouterLink>
      </div>

      <div class="table-container">
        <table class="report-table">
          <thead>
            <tr>
              <th>Timestamp</th>
              <th>Camera Source</th>
              <th>Desk Location</th>
              <th>Violation Type</th>
              <th>AI Confidence</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="alert in recentAlerts" :key="alert.id">
              <td class="font-mono">{{ alert.time }}</td>
              <td><strong>{{ alert.camera }}</strong></td>
              <td>{{ alert.desk }}</td>
              <td>
                <span class="badge" :class="alert.severity.toLowerCase()">
                  {{ alert.type }}
                </span>
              </td>
              <td class="font-mono text-blue">{{ alert.confidence }}%</td>
              <td>
                <span class="status-badge">{{ alert.status }}</span>
              </td>
              <td>
                <RouterLink to="/proofs" class="table-link">Inspect Proof 📁</RouterLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

  </div>
</template>

<style scoped>
.dashboard-page {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

/* KPI Cards */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
}

.stat-card {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 1.15rem 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  box-shadow: var(--shadow-card);
}

.stat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.stat-title {
  font-size: 0.72rem;
  font-family: var(--font-mono);
  font-weight: 700;
  color: var(--text-dim);
  letter-spacing: 0.05em;
}

.stat-icon-pill {
  width: 30px;
  height: 30px;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.85rem;
}

.stat-icon-pill.blue { background: var(--accent-blue-light); color: var(--accent-blue); }
.stat-icon-pill.green { background: var(--accent-green-light); color: var(--accent-green); }
.stat-icon-pill.amber { background: var(--accent-amber-light); color: var(--accent-amber); }
.stat-icon-pill.red { background: var(--accent-red-light); color: var(--accent-red); }

.stat-main {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-top: 0.2rem;
}

.stat-num {
  font-family: var(--font-heading);
  font-size: 2rem;
  font-weight: 800;
  color: var(--text-main);
  line-height: 1;
}

.stat-tag {
  font-size: 0.72rem;
  font-weight: 600;
}

.stat-footer-text {
  font-size: 0.7rem;
  color: var(--text-muted);
}

.text-green { color: var(--accent-green); }
.text-amber { color: var(--accent-amber); }
.text-red { color: var(--accent-red); }
.text-blue { color: var(--accent-blue); }

/* Layout */
.two-column-layout {
  display: grid;
  grid-template-columns: 1.2fr 1fr;
  gap: 1.5rem;
}

@media (max-width: 1100px) {
  .two-column-layout {
    grid-template-columns: 1fr;
  }
}

.card-section {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 1.4rem 1.5rem;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  gap: 1.2rem;
}

.section-heading-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  border-bottom: 1px solid var(--border-subtle);
  padding-bottom: 0.85rem;
}

.section-title {
  font-family: var(--font-heading);
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-main);
}

.section-sub {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.btn-link {
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--accent-blue);
  text-decoration: none;
}

.btn-link:hover {
  text-decoration: underline;
}

/* Mini Cam Grid */
.mini-cam-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
}

.mini-cam-card {
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  background: var(--bg-surface-elevated);
}

.mini-cam-header {
  padding: 0.5rem 0.75rem;
  background: #ffffff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid var(--border-subtle);
}

.cam-title {
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--text-main);
}

.live-pill {
  font-size: 0.65rem;
  font-weight: 700;
  color: var(--accent-green);
}

.mini-cam-screen {
  aspect-ratio: 16 / 9;
  background: #0f172a;
  display: flex;
  align-items: flex-end;
  padding: 0.5rem;
}

.screen-cctv-pattern {
  width: 100%;
  display: flex;
  justify-content: space-between;
  font-family: var(--font-mono);
  font-size: 0.6rem;
  color: #94a3b8;
}

.mini-cam-footer {
  padding: 0.5rem 0.75rem;
  background: #ffffff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.68rem;
  color: var(--text-muted);
  border-top: 1px solid var(--border-subtle);
}

.view-stream-link {
  color: var(--accent-blue);
  font-weight: 700;
  text-decoration: none;
}

/* Session Info */
.session-info-card {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
  background: var(--bg-surface-elevated);
  padding: 1.25rem;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-subtle);
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.info-label {
  font-size: 0.68rem;
  font-weight: 600;
  color: var(--text-dim);
}

.info-val {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--text-main);
}

.font-mono {
  font-family: var(--font-mono);
}

/* Table */
.table-container {
  overflow-x: auto;
}

.report-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.82rem;
  text-align: left;
}

.report-table th {
  padding: 0.75rem 1rem;
  background: var(--bg-surface-elevated);
  font-family: var(--font-mono);
  font-size: 0.7rem;
  color: var(--text-muted);
  font-weight: 700;
  border-bottom: 1px solid var(--border-subtle);
}

.report-table td {
  padding: 0.85rem 1rem;
  border-bottom: 1px solid var(--border-subtle);
  color: var(--text-main);
}

.badge {
  font-size: 0.68rem;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 4px;
}

.badge.critical {
  background: var(--accent-red-light);
  color: var(--accent-red);
  border: 1px solid var(--accent-red-border);
}

.badge.warning {
  background: var(--accent-amber-light);
  color: var(--accent-amber);
  border: 1px solid var(--accent-amber-border);
}

.status-badge {
  font-size: 0.7rem;
  font-weight: 600;
  padding: 2px 7px;
  border-radius: 12px;
  background: var(--bg-surface-elevated);
  color: var(--text-muted);
}

.table-link {
  color: var(--accent-blue);
  font-weight: 700;
  text-decoration: none;
}

.table-link:hover {
  text-decoration: underline;
}
</style>
