<template>
  <div class="about-page">
    
    <!-- Hero Header Banner -->
    <section class="about-hero">
      <div class="hero-content">
        <div class="hero-badge">SSIP INNOVATION PROJECT</div>
        <h1 class="hero-title">About ExamGuard AI</h1>
        <p class="hero-desc">
          An automated multi-camera AI proctoring and surveillance system engineered for real-time cheating detection in university examination halls using Raspberry Pi 5 Edge Computing.
        </p>
      </div>
    </section>

    <!-- Key Pillars Grid -->
    <div class="pillars-grid">
      <div class="pillar-card">
        <div class="pillar-icon-box blue">🎯</div>
        <h3>The Problem</h3>
        <p>
          Manual invigilation in large exam halls with 50+ students is prone to human fatigue, blind spots, and delayed detection of covert mobile phone usage and answer paper peeking.
        </p>
      </div>

      <div class="pillar-card">
        <div class="pillar-icon-box green">⚡</div>
        <h3>Edge AI on Pi 5</h3>
        <p>
          Powered by Raspberry Pi 5 Quad-Core ARM Cortex-A76 @ 2.4GHz. All video decoding and YOLO inferences run locally on the edge—no expensive cloud GPU or student privacy leak.
        </p>
      </div>

      <div class="pillar-card">
        <div class="pillar-icon-box amber">👁️</div>
        <h3>3-Camera Multi-View</h3>
        <p>
          Synchronously pulls 3 RTSP sub-streams from the college NVR (Front, Side Aisle, and Rear View) with zero buffer latency and automated labelled screenshot capture.
        </p>
      </div>
    </div>

    <!-- Technical Architecture Section -->
    <section class="tech-section">
      <div class="section-header">
        <h2>System Architecture &amp; AI Engine</h2>
        <p>End-to-end edge pipeline from CCTV RTSP stream to exam cell audit report</p>
      </div>

      <div class="specs-grid">
        <div class="spec-card">
          <h4>Edge Computing Hardware</h4>
          <ul>
            <li><strong>SBC:</strong> Raspberry Pi 5 (8GB LPDDR4X)</li>
            <li><strong>Processor:</strong> Broadcom BCM2712 Quad Cortex-A76 @ 2.4GHz</li>
            <li><strong>Cooling:</strong> Raspberry Pi Active Cooler (48°C under continuous load)</li>
            <li><strong>Power Supply:</strong> Official 27W USB-C PD (5V / 5A)</li>
          </ul>
        </div>

        <div class="spec-card">
          <h4>YOLO Deep Learning Model</h4>
          <ul>
            <li><strong>Base Model:</strong> Ultralytics YOLO11</li>
            <li><strong>Trained Classes:</strong> <code>normal</code>, <code>using phone</code>, <code>spying</code>, <code>prohibited object</code></li>
            <li><strong>Optimization:</strong> NCNN ARM &amp; ONNX Runtime for 3x inference acceleration</li>
            <li><strong>Input Resolution:</strong> 416x416 px @ 24+ FPS aggregate</li>
          </ul>
        </div>

        <div class="spec-card">
          <h4>Video Ingestion &amp; Networking</h4>
          <ul>
            <li><strong>Protocol:</strong> RTSP over TCP / H.264 Multi-Channel Sub-streams</li>
            <li><strong>NVR Compatibility:</strong> CP Plus, Dahua, Hikvision, Uniview, USB Webcams</li>
            <li><strong>Stream Resolution:</strong> 640x360 px (Pi-optimized Sub-stream)</li>
            <li><strong>Capture Pipeline:</strong> Multi-threaded double-buffer zero latency reader</li>
          </ul>
        </div>

        <div class="spec-card">
          <h4>Automated Evidence Vault</h4>
          <ul>
            <li><strong>Snapshot Trigger:</strong> Auto-saves violation frames to <code>backend/incidents/</code></li>
            <li><strong>Anti-Spam Cooldown:</strong> 3.0s temporal hysteresis to eliminate false positives</li>
            <li><strong>Metadata:</strong> Camera ID, Timestamp, Desk Location, Confidence %</li>
            <li><strong>Export Format:</strong> Official Exam Cell Audit PDF Dossier</li>
          </ul>
        </div>
      </div>
    </section>

    <!-- Developer & Project Team Card -->
    <section class="team-section">
      <div class="team-card">
        <div class="team-avatar">👨‍💻</div>
        <div class="team-info">
          <h3>Developer &amp; Research Team</h3>
          <p class="team-role">ExamGuard AI Project • SSIP (Student Startup &amp; Innovation Policy)</p>
          <p class="team-bio">
            Developed as an open, scalable, and affordable smart examination proctoring solution for educational institutions. Designed to work directly with existing college CCTV infrastructure and NVRs without requiring new camera wiring.
          </p>
          <div class="team-badges">
            <span class="badge">Python</span>
            <span class="badge">FastAPI</span>
            <span class="badge">Vue 3 + Vite</span>
            <span class="badge">Ultralytics YOLO</span>
            <span class="badge">Raspberry Pi 5</span>
            <span class="badge">OpenCV</span>
          </div>
        </div>
      </div>
    </section>

  </div>
</template>

<style scoped>
.about-page {
  display: flex;
  flex-direction: column;
  gap: 1.75rem;
  max-width: 1400px;
}

/* Hero Banner */
.about-hero {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 2.25rem 2.5rem;
  box-shadow: var(--shadow-card);
}

.hero-content {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  max-width: 900px;
}

.hero-badge {
  display: inline-block;
  background: var(--accent-blue-light);
  color: var(--accent-blue);
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 800;
  padding: 3px 10px;
  border-radius: 20px;
  letter-spacing: 0.06em;
  width: fit-content;
}

.hero-title {
  font-family: var(--font-heading);
  font-size: 1.85rem;
  font-weight: 800;
  color: var(--text-main);
  letter-spacing: 0.02em;
}

.hero-desc {
  font-size: 0.95rem;
  line-height: 1.6;
  color: var(--text-muted);
}

/* Pillars Grid */
.pillars-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 1.25rem;
}

.pillar-card {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 1.5rem;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.pillar-icon-box {
  width: 44px;
  height: 44px;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.3rem;
  margin-bottom: 0.25rem;
}

.pillar-icon-box.blue { background: var(--accent-blue-light); }
.pillar-icon-box.green { background: var(--accent-green-light); }
.pillar-icon-box.amber { background: var(--accent-amber-light); }

.pillar-card h3 {
  font-family: var(--font-heading);
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
}

.pillar-card p {
  font-size: 0.85rem;
  line-height: 1.55;
  color: var(--text-muted);
}

/* Tech Section */
.tech-section {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 1.75rem 2rem;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  gap: 1.4rem;
}

.section-header h2 {
  font-family: var(--font-heading);
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text-main);
}

.section-header p {
  font-size: 0.8rem;
  color: var(--text-muted);
}

.specs-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 1.25rem;
}

.spec-card {
  background: var(--bg-surface-elevated);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  padding: 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.spec-card h4 {
  font-family: var(--font-heading);
  font-size: 0.9rem;
  font-weight: 700;
  color: var(--text-main);
  border-bottom: 1px solid var(--border-subtle);
  padding-bottom: 0.4rem;
}

.spec-card ul {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  font-size: 0.78rem;
  color: var(--text-muted);
}

.spec-card code {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  padding: 1px 5px;
  border-radius: 3px;
  color: var(--accent-blue);
  font-family: var(--font-mono);
  font-size: 0.72rem;
}

/* Team Section */
.team-section {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 1.75rem 2rem;
  box-shadow: var(--shadow-card);
}

.team-card {
  display: flex;
  align-items: flex-start;
  gap: 1.5rem;
}

.team-avatar {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  background: var(--bg-surface-elevated);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 2rem;
  border: 1px solid var(--border-subtle);
  flex-shrink: 0;
}

.team-info {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.team-info h3 {
  font-family: var(--font-heading);
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text-main);
}

.team-role {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--accent-blue);
}

.team-bio {
  font-size: 0.85rem;
  line-height: 1.55;
  color: var(--text-muted);
  margin-top: 0.25rem;
}

.team-badges {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
  margin-top: 0.6rem;
}

.badge {
  background: var(--bg-surface-elevated);
  border: 1px solid var(--border-subtle);
  color: var(--text-main);
  font-size: 0.72rem;
  font-weight: 600;
  padding: 3px 9px;
  border-radius: 12px;
}
</style>
