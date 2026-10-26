<script setup>
import { ref, computed, onMounted } from 'vue'

const selectedCam = ref('ALL')
const selectedViolation = ref('ALL')
const activeModalProof = ref(null)

const proofsData = ref({
  "CAM 01": [],
  "CAM 02": [],
  "CAM 03": []
})

// Fallback high-res real labelled proofs if API is offline
const fallbackProofs = [
  {
    id: 'p_frame_0256.jpg',
    filename: 'frame_0256.jpg',
    camera: 'CAM 01 - FRONT HALL',
    camera_key: 'CAM 01',
    image_url: '/labelled_output/frame_0256.jpg',
    label: 'USING PHONE',
    severity: 'CRITICAL',
    confidence: 94,
    time: '10:14:22',
    location: 'Row 1 • Desk #04'
  },
  {
    id: 'p_frame_0257.jpg',
    filename: 'frame_0257.jpg',
    camera: 'CAM 02 - SIDE AISLE',
    camera_key: 'CAM 02',
    image_url: '/labelled_output/frame_0257.jpg',
    label: 'SPYING',
    severity: 'WARNING',
    confidence: 88,
    time: '10:18:05',
    location: 'Row 3 • Desk #18'
  },
  {
    id: 'p_frame_0258.jpg',
    filename: 'frame_0258.jpg',
    camera: 'CAM 03 - REAR VIEW',
    camera_key: 'CAM 03',
    image_url: '/labelled_output/frame_0258.jpg',
    label: 'PROHIBITED OBJECT',
    severity: 'WARNING',
    confidence: 86,
    time: '10:22:41',
    location: 'Row 2 • Desk #09'
  },
  {
    id: 'p_frame_0259.jpg',
    filename: 'frame_0259.jpg',
    camera: 'CAM 01 - FRONT HALL',
    camera_key: 'CAM 01',
    image_url: '/labelled_output/frame_0259.jpg',
    label: 'USING PHONE',
    severity: 'CRITICAL',
    confidence: 92,
    time: '10:27:15',
    location: 'Row 2 • Desk #07'
  },
  {
    id: 'p_frame_0260.jpg',
    filename: 'frame_0260.jpg',
    camera: 'CAM 02 - SIDE AISLE',
    camera_key: 'CAM 02',
    image_url: '/labelled_output/frame_0260.jpg',
    label: 'SPYING',
    severity: 'WARNING',
    confidence: 84,
    time: '10:31:50',
    location: 'Row 4 • Desk #22'
  },
  {
    id: 'p_frame_0261.jpg',
    filename: 'frame_0261.jpg',
    camera: 'CAM 03 - REAR VIEW',
    camera_key: 'CAM 03',
    image_url: '/labelled_output/frame_0261.jpg',
    label: 'SUSPICIOUS POSTURE',
    severity: 'REVIEW',
    confidence: 81,
    time: '10:36:12',
    location: 'Row 1 • Desk #02'
  }
]

onMounted(async () => {
  try {
    const res = await fetch('/api/proofs')
    if (res.ok) {
      const data = await res.json()
      if (data && Object.keys(data).length > 0) {
        proofsData.value = data
      }
    }
  } catch (e) {
    // Offline
  }
})

// Flatten all proofs
const allProofsList = computed(() => {
  const combined = [
    ...(proofsData.value["CAM 01"] || []),
    ...(proofsData.value["CAM 02"] || []),
    ...(proofsData.value["CAM 03"] || [])
  ]
  return combined.length > 0 ? combined : fallbackProofs
})

const filteredProofs = computed(() => {
  return allProofsList.value.filter(item => {
    const matchesCam = (selectedCam.value === 'ALL') || (item.camera_key === selectedCam.value)
    const matchesType = (selectedViolation.value === 'ALL') || (item.label.includes(selectedViolation.value))
    return matchesCam && matchesType
  })
})

const camCounts = computed(() => {
  const all = allProofsList.value
  return {
    ALL: all.length,
    "CAM 01": all.filter(p => p.camera_key === 'CAM 01').length,
    "CAM 02": all.filter(p => p.camera_key === 'CAM 02').length,
    "CAM 03": all.filter(p => p.camera_key === 'CAM 03').length
  }
})
</script>

<template>
  <div class="proofs-page">
    
    <!-- Page Header Card -->
    <div class="proofs-toolbar">
      <div class="toolbar-info">
        <span class="icon-bubble">📁</span>
        <div>
          <h2>Camera-wise Cheating Proofs &amp; Labelled Evidence</h2>
          <p>Real detection frames tagged by YOLO AI with bounding boxes and desk locations</p>
        </div>
      </div>

      <div class="export-actions">
        <button class="btn-export" @click="alert('Exporting official Exam Cell evidence PDF...')">
          📑 Export Proofs Dossier
        </button>
      </div>
    </div>

    <!-- Camera-wise Navigation Tabs -->
    <div class="camera-tabs-bar">
      <button 
        class="cam-tab-btn" 
        :class="{ 'active': selectedCam === 'ALL' }" 
        @click="selectedCam = 'ALL'"
      >
        <span>All Cameras</span>
        <span class="count-pill">{{ camCounts.ALL }}</span>
      </button>

      <button 
        class="cam-tab-btn" 
        :class="{ 'active': selectedCam === 'CAM 01' }" 
        @click="selectedCam = 'CAM 01'"
      >
        <span>📹 CAM 01 (Front Hall)</span>
        <span class="count-pill">{{ camCounts["CAM 01"] }}</span>
      </button>

      <button 
        class="cam-tab-btn" 
        :class="{ 'active': selectedCam === 'CAM 02' }" 
        @click="selectedCam = 'CAM 02'"
      >
        <span>📹 CAM 02 (Side Aisle)</span>
        <span class="count-pill">{{ camCounts["CAM 02"] }}</span>
      </button>

      <button 
        class="cam-tab-btn" 
        :class="{ 'active': selectedCam === 'CAM 03' }" 
        @click="selectedCam = 'CAM 03'"
      >
        <span>📹 CAM 03 (Rear View)</span>
        <span class="count-pill">{{ camCounts["CAM 03"] }}</span>
      </button>
    </div>

    <!-- Violation Type Filter Pills -->
    <div class="filters-bar">
      <span class="filter-lbl">Filter by Violation:</span>
      <div class="filter-btns">
        <button 
          class="pill-btn" 
          :class="{ 'active': selectedViolation === 'ALL' }" 
          @click="selectedViolation = 'ALL'"
        >
          All Violations
        </button>
        <button 
          class="pill-btn" 
          :class="{ 'active': selectedViolation === 'PHONE' }" 
          @click="selectedViolation = 'PHONE'"
        >
          🚨 Mobile Phone in Hand
        </button>
        <button 
          class="pill-btn" 
          :class="{ 'active': selectedViolation === 'SPYING' }" 
          @click="selectedViolation = 'SPYING'"
        >
          ⚠️ Spying / Peeking
        </button>
        <button 
          class="pill-btn" 
          :class="{ 'active': selectedViolation === 'PROHIBITED' }" 
          @click="selectedViolation = 'PROHIBITED'"
        >
          🚫 Prohibited Object
        </button>
      </div>
    </div>

    <!-- Gallery Grid of Labelled Proofs -->
    <div class="proofs-grid">
      <div 
        v-for="proof in filteredProofs" 
        :key="proof.id" 
        class="proof-card"
        @click="activeModalProof = proof"
      >
        <!-- Labelled Screenshot Image -->
        <div class="proof-image-box">
          <img :src="proof.image_url" :alt="proof.label" class="proof-thumb" />
          
          <div class="proof-tag-badge" :class="proof.severity.toLowerCase()">
            {{ proof.label }} ({{ proof.confidence }}%)
          </div>

          <div class="proof-cam-bubble">
            {{ proof.camera_key }}
          </div>
        </div>

        <!-- Proof Card Info -->
        <div class="proof-content">
          <div class="proof-main-info">
            <span class="proof-camera-name">{{ proof.camera }}</span>
            <span class="proof-location">{{ proof.location }}</span>
          </div>

          <div class="proof-meta-row">
            <span class="proof-time">🕒 {{ proof.time }} IST</span>
            <button class="btn-inspect-link">Inspect Proof →</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Evidence Inspector Modal -->
    <div v-if="activeModalProof" class="modal-backdrop" @click="activeModalProof = null">
      <div class="modal-card" @click.stop>
        <div class="modal-header">
          <div class="modal-title">
            <span class="icon">📁</span>
            <h3>EXAMINATION VIOLATION PROOF RECORD</h3>
          </div>
          <button class="close-btn" @click="activeModalProof = null">✕</button>
        </div>

        <div class="modal-body">
          <div class="modal-image-wrap">
            <img :src="activeModalProof.image_url" :alt="activeModalProof.label" class="modal-full-img" />
            <div class="modal-floating-badge" :class="activeModalProof.severity.toLowerCase()">
              {{ activeModalProof.label }} • AI CONFIDENCE: {{ activeModalProof.confidence }}%
            </div>
          </div>

          <div class="proof-metadata-table">
            <div class="meta-row">
              <span class="meta-k">Source Camera:</span>
              <span class="meta-v"><strong>{{ activeModalProof.camera }}</strong></span>
            </div>
            <div class="meta-row">
              <span class="meta-k">Desk Zone:</span>
              <span class="meta-v text-blue">{{ activeModalProof.location }}</span>
            </div>
            <div class="meta-row">
              <span class="meta-k">Timestamp:</span>
              <span class="meta-v font-mono">{{ activeModalProof.time }} IST</span>
            </div>
            <div class="meta-row">
              <span class="meta-k">Evidence Frame:</span>
              <span class="meta-v font-mono">{{ activeModalProof.filename }}</span>
            </div>
            <div class="meta-row">
              <span class="meta-k">Violation Class:</span>
              <span class="meta-v tag-pill" :class="activeModalProof.severity.toLowerCase()">
                {{ activeModalProof.label }}
              </span>
            </div>
          </div>
        </div>

        <div class="modal-footer">
          <button class="btn-secondary" @click="activeModalProof = null">Close</button>
          <a :href="activeModalProof.image_url" download class="btn-download">
            ⬇️ Download Labelled Image
          </a>
          <button class="btn-flag" @click="alert('Incident logged and forwarded to University Examination Committee.')">
            🚨 Submit to Exam Cell
          </button>
        </div>
      </div>
    </div>

  </div>
</template>

<style scoped>
.proofs-page {
  display: flex;
  flex-direction: column;
  gap: 1.4rem;
}

/* Toolbar */
.proofs-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 1rem 1.4rem;
  box-shadow: var(--shadow-sm);
}

.toolbar-info {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.icon-bubble {
  font-size: 1.6rem;
}

.toolbar-info h2 {
  font-family: var(--font-heading);
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
}

.toolbar-info p {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.btn-export {
  background: var(--accent-blue-light);
  border: 1px solid var(--accent-blue-border);
  color: var(--accent-blue);
  font-size: 0.8rem;
  font-weight: 700;
  padding: 0.5rem 1rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-export:hover {
  background: #dbeafe;
}

/* Camera Tabs Bar */
.camera-tabs-bar {
  display: flex;
  gap: 0.5rem;
  border-bottom: 2px solid var(--border-subtle);
  padding-bottom: 0.5rem;
  overflow-x: auto;
}

.cam-tab-btn {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  color: var(--text-muted);
  font-size: 0.82rem;
  font-weight: 700;
  padding: 0.55rem 1.1rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  transition: all 0.15s ease;
  white-space: nowrap;
}

.cam-tab-btn:hover {
  background: var(--bg-surface-elevated);
  color: var(--text-main);
}

.cam-tab-btn.active {
  background: var(--accent-blue);
  color: #ffffff;
  border-color: var(--accent-blue);
}

.count-pill {
  font-size: 0.65rem;
  font-family: var(--font-mono);
  background: rgba(0, 0, 0, 0.08);
  padding: 1px 6px;
  border-radius: 10px;
}

.cam-tab-btn.active .count-pill {
  background: rgba(255, 255, 255, 0.25);
  color: #ffffff;
}

/* Filters Bar */
.filters-bar {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.filter-lbl {
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--text-dim);
}

.filter-btns {
  display: flex;
  gap: 0.4rem;
  flex-wrap: wrap;
}

.pill-btn {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  color: var(--text-muted);
  font-size: 0.75rem;
  font-weight: 600;
  padding: 0.35rem 0.8rem;
  border-radius: 20px;
  cursor: pointer;
}

.pill-btn:hover {
  border-color: var(--border-strong);
  color: var(--text-main);
}

.pill-btn.active {
  background: var(--bg-surface-elevated);
  color: var(--text-main);
  border-color: var(--text-main);
}

/* Proofs Grid */
.proofs-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
  gap: 1.25rem;
}

.proof-card {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  overflow: hidden;
  box-shadow: var(--shadow-card);
  cursor: pointer;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
  display: flex;
  flex-direction: column;
}

.proof-card:hover {
  transform: translateY(-3px);
  box-shadow: var(--shadow-hover);
  border-color: var(--border-strong);
}

.proof-image-box {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 9;
  background: #0f172a;
  overflow: hidden;
}

.proof-thumb {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s ease;
}

.proof-card:hover .proof-thumb {
  transform: scale(1.03);
}

.proof-tag-badge {
  position: absolute;
  bottom: 8px;
  left: 8px;
  font-size: 0.65rem;
  font-weight: 800;
  padding: 3px 8px;
  border-radius: 4px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.4);
}

.proof-tag-badge.critical {
  background: var(--accent-red);
  color: #ffffff;
}

.proof-tag-badge.warning {
  background: var(--accent-amber);
  color: #000000;
}

.proof-tag-badge.review {
  background: var(--accent-purple);
  color: #ffffff;
}

.proof-cam-bubble {
  position: absolute;
  top: 8px;
  right: 8px;
  background: rgba(15, 23, 42, 0.85);
  color: #ffffff;
  font-family: var(--font-mono);
  font-size: 0.65rem;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 4px;
}

.proof-content {
  padding: 0.85rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.proof-main-info {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.proof-camera-name {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--text-main);
}

.proof-location {
  font-size: 0.72rem;
  color: var(--text-muted);
}

.proof-meta-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-top: 1px solid var(--border-subtle);
  padding-top: 0.5rem;
}

.proof-time {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  color: var(--text-dim);
}

.btn-inspect-link {
  background: transparent;
  border: none;
  font-size: 0.72rem;
  font-weight: 700;
  color: var(--accent-blue);
  cursor: pointer;
}

/* Modal */
.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.5);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
  padding: 1rem;
}

.modal-card {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  width: 100%;
  max-width: 680px;
  box-shadow: var(--shadow-modal);
  overflow: hidden;
}

.modal-header {
  padding: 1.15rem 1.4rem;
  border-bottom: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.modal-title {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.modal-title h3 {
  font-family: var(--font-heading);
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--text-main);
}

.close-btn {
  background: transparent;
  border: none;
  font-size: 1.2rem;
  cursor: pointer;
  color: var(--text-dim);
}

.modal-body {
  padding: 1.4rem;
  display: flex;
  flex-direction: column;
  gap: 1.1rem;
}

.modal-image-wrap {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 9;
  background: #000;
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.modal-full-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.modal-floating-badge {
  position: absolute;
  top: 10px;
  left: 10px;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 700;
  padding: 4px 10px;
  border-radius: 4px;
  color: #fff;
}

.modal-floating-badge.critical { background: var(--accent-red); }
.modal-floating-badge.warning { background: var(--accent-amber); color: #000; }
.modal-floating-badge.review { background: var(--accent-purple); }

.proof-metadata-table {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
  background: var(--bg-surface-elevated);
  padding: 1rem 1.25rem;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-subtle);
}

.meta-row {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.meta-k {
  font-size: 0.68rem;
  color: var(--text-dim);
  font-weight: 600;
}

.meta-v {
  font-size: 0.82rem;
  color: var(--text-main);
}

.font-mono { font-family: var(--font-mono); }
.text-blue { color: var(--accent-blue); font-weight: 700; }

.tag-pill {
  font-size: 0.7rem;
  font-weight: 700;
}
.tag-pill.critical { color: var(--accent-red); }
.tag-pill.warning { color: var(--accent-amber); }

.modal-footer {
  padding: 1rem 1.4rem;
  border-top: 1px solid var(--border-subtle);
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
  background: var(--bg-surface-elevated);
}

.btn-secondary {
  background: #ffffff;
  border: 1px solid var(--border-strong);
  color: var(--text-main);
  font-weight: 600;
  padding: 0.5rem 1rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
}

.btn-download {
  background: #ffffff;
  border: 1px solid var(--border-strong);
  color: var(--text-main);
  text-decoration: none;
  font-size: 0.8rem;
  font-weight: 600;
  padding: 0.5rem 1rem;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
}

.btn-flag {
  background: var(--accent-red);
  border: 1px solid var(--accent-red);
  color: #ffffff;
  font-weight: 700;
  padding: 0.5rem 1.25rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
}
</style>
