<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const cameras = ref([
  {
    id: 1,
    name: 'CAM 01 - FRONT HALL',
    type: 'NVR RTSP • Ch 01',
    source: 'rtsp://admin:admin123@192.168.1.100:554/cam/realmonitor?channel=1&subtype=1',
    status: 'OFFLINE',
    streamUrl: '/api/stream/1',
    streamError: false,
    retrying: false
  },
  {
    id: 2,
    name: 'CAM 02 - SIDE AISLE',
    type: 'NVR RTSP • Ch 02',
    source: 'rtsp://admin:admin123@192.168.1.100:554/cam/realmonitor?channel=2&subtype=1',
    status: 'OFFLINE',
    streamUrl: '/api/stream/2',
    streamError: false,
    retrying: false
  },
  {
    id: 3,
    name: 'CAM 03 - REAR VIEW',
    type: 'NVR RTSP • Ch 03',
    source: 'rtsp://admin:admin123@192.168.1.100:554/cam/realmonitor?channel=3&subtype=1',
    status: 'OFFLINE',
    streamUrl: '/api/stream/3',
    streamError: false,
    retrying: false
  }
])

const showNvrSettings = ref(false)
const showFullscreenCam = ref(null)
const isSavingSettings = ref(false)
const settingsSuccessMsg = ref('')

const nvrForm = ref({
  nvrIp: '192.168.1.100',
  brandPreset: 'cpplus',
  cam1_source: '0',
  cam2_source: '1',
  cam3_source: '2'
})

const fetchCameras = async () => {
  try {
    const res = await fetch('/api/cameras')
    if (res.ok) {
      const data = await res.json()
      if (data.cameras && data.cameras.length > 0) {
        cameras.value = data.cameras.map((c, i) => ({
          ...cameras.value[i],
          id: c.id,
          name: c.name,
          source: c.source,
          type: c.type,
          status: c.status,
          streamUrl: `/api/stream/${c.id}?t=${Date.now()}`
        }))
        nvrForm.value.cam1_source = String(data.cameras[0]?.source || '0')
        nvrForm.value.cam2_source = String(data.cameras[1]?.source || '1')
        nvrForm.value.cam3_source = String(data.cameras[2]?.source || '2')
      }
    }
  } catch (e) {
    // Offline
  }
}

let timer = null
onMounted(() => {
  fetchCameras()
  timer = setInterval(fetchCameras, 5000)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})

const handleStreamLoad = (camId) => {
  const cam = cameras.value.find(c => c.id === camId)
  if (cam) {
    cam.status = 'ONLINE'
    cam.streamError = false
    cam.retrying = false
  }
}

const handleStreamError = (camId) => {
  const cam = cameras.value.find(c => c.id === camId)
  if (cam) {
    cam.status = 'OFFLINE'
    cam.streamError = true
    cam.retrying = false
  }
}

const retryFeed = (camId) => {
  const cam = cameras.value.find(c => c.id === camId)
  if (cam) {
    cam.retrying = true
    cam.streamError = false
    cam.streamUrl = `/api/stream/${camId}?retry=${Date.now()}`
  }
}

const applyNvrPreset = () => {
  const ip = nvrForm.value.nvrIp || '192.168.1.100'
  if (nvrForm.value.brandPreset === 'cpplus') {
    nvrForm.value.cam1_source = `rtsp://admin:admin123@${ip}:554/cam/realmonitor?channel=1&subtype=1`
    nvrForm.value.cam2_source = `rtsp://admin:admin123@${ip}:554/cam/realmonitor?channel=2&subtype=1`
    nvrForm.value.cam3_source = `rtsp://admin:admin123@${ip}:554/cam/realmonitor?channel=3&subtype=1`
  } else if (nvrForm.value.brandPreset === 'hikvision') {
    nvrForm.value.cam1_source = `rtsp://admin:admin123@${ip}:554/Streaming/Channels/102`
    nvrForm.value.cam2_source = `rtsp://admin:admin123@${ip}:554/Streaming/Channels/202`
    nvrForm.value.cam3_source = `rtsp://admin:admin123@${ip}:554/Streaming/Channels/302`
  } else if (nvrForm.value.brandPreset === 'usb') {
    nvrForm.value.cam1_source = '0'
    nvrForm.value.cam2_source = '1'
    nvrForm.value.cam3_source = '2'
  }
}

const saveNvrSettings = async () => {
  isSavingSettings.value = true
  settingsSuccessMsg.value = ''
  try {
    const payload = {
      cameras: [
        { id: 1, name: 'CAM 01 - FRONT HALL', source: nvrForm.value.cam1_source },
        { id: 2, name: 'CAM 02 - SIDE AISLE', source: nvrForm.value.cam2_source },
        { id: 3, name: 'CAM 03 - REAR VIEW', source: nvrForm.value.cam3_source }
      ]
    }
    const res = await fetch('/api/cameras/update', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    if (res.ok) {
      settingsSuccessMsg.value = 'Config saved to camera_config.json successfully!'
      setTimeout(() => {
        showNvrSettings.value = false
        settingsSuccessMsg.value = ''
        fetchCameras()
      }, 1200)
    }
  } catch (e) {
    alert('Failed to connect to backend server.')
  } finally {
    isSavingSettings.value = false
  }
}
</script>

<template>
  <div class="cameras-page">
    
    <!-- Toolbar -->
    <div class="cctv-toolbar">
      <div class="toolbar-title-box">
        <span class="radar-dot green"></span>
        <div>
          <h2>Examination Hall Live Surveillance (3 Cameras)</h2>
          <p>Real-time edge video feeds decoded on Raspberry Pi 5</p>
        </div>
      </div>

      <div class="toolbar-btn-group">
        <button class="action-btn" @click="fetchCameras">
          🔄 Refresh Stream
        </button>
        <button class="action-btn primary" @click="showNvrSettings = true">
          ⚙️ NVR Settings
        </button>
      </div>
    </div>

    <!-- 3 Camera Grid -->
    <div class="cameras-grid">
      <div 
        v-for="cam in cameras" 
        :key="cam.id" 
        class="cam-card"
      >
        <!-- Top Header -->
        <div class="cam-top">
          <div class="cam-identity">
            <span class="cam-name">{{ cam.name }}</span>
            <span class="cam-type">{{ cam.type }}</span>
          </div>

          <span 
            class="badge-pill" 
            :class="cam.status === 'ONLINE' ? 'pill-secure' : 'pill-offline'"
          >
            {{ cam.status === 'ONLINE' ? '● LIVE' : '○ NO SIGNAL' }}
          </span>
        </div>

        <!-- Video Screen Container -->
        <div class="screen-box">
          <img 
            v-if="!cam.streamError && cam.status !== 'OFFLINE'"
            :src="cam.streamUrl" 
            class="live-stream-img"
            @load="handleStreamLoad(cam.id)"
            @error="handleStreamError(cam.id)"
            alt="Live Stream"
          />

          <!-- Clean Studio Standby when Offline -->
          <div v-else class="clean-standby">
            <div class="standby-center">
              <span class="standby-cam-icon">📹</span>
              <h4>FEED OFFLINE: NO SIGNAL</h4>
              <p>Camera source unreachable or standby.</p>
              <div class="source-bubble">
                <code>{{ cam.source }}</code>
              </div>

              <div class="standby-btns">
                <button 
                  class="btn-retry" 
                  :disabled="cam.retrying" 
                  @click="retryFeed(cam.id)"
                >
                  <span v-if="cam.retrying">⏳ Connecting...</span>
                  <span v-else>🔄 Reconnect Feed</span>
                </button>
                <button class="btn-config" @click="showNvrSettings = true">
                  ⚙️ Edit RTSP / IP
                </button>
              </div>
            </div>

            <div class="standby-footer-bar">
              <span>Channel: 0{{ cam.id }}</span>
              <span>Sub-stream: 640x360</span>
              <span>Status: Standby</span>
            </div>
          </div>

          <!-- Video Overlays -->
          <div v-if="cam.status === 'ONLINE'" class="stream-controls-overlay">
            <span class="rec-badge"><span class="rec-dot"></span> REC 1080p</span>
            <button class="fs-btn" @click="showFullscreenCam = cam" title="Fullscreen">⛶</button>
          </div>
        </div>

        <!-- Footer -->
        <div class="cam-bottom">
          <span class="source-tag">Source: <code>{{ cam.source }}</code></span>
          <span class="status-indicator" :class="cam.status.toLowerCase()">
            {{ cam.status === 'ONLINE' ? 'Connected' : 'Offline' }}
          </span>
        </div>
      </div>
    </div>

    <!-- NVR Modal -->
    <div v-if="showNvrSettings" class="modal-backdrop" @click="showNvrSettings = false">
      <div class="modal-card" @click.stop>
        <div class="modal-header">
          <div class="modal-title">
            <span>⚙️</span>
            <h3>NVR CAMERA CONFIGURATION</h3>
          </div>
          <button class="close-btn" @click="showNvrSettings = false">✕</button>
        </div>

        <div class="modal-body">
          <p class="modal-intro">
            Connect your 3 exam hall cameras via your college NVR IP. Always use <strong>Sub-stream (640x360)</strong> for optimal Raspberry Pi 5 speed.
          </p>

          <div class="preset-row">
            <span class="lbl">Quick Presets:</span>
            <div class="preset-btns">
              <button 
                class="btn-preset" 
                :class="{ 'active': nvrForm.brandPreset === 'cpplus' }" 
                @click="nvrForm.brandPreset = 'cpplus'; applyNvrPreset()"
              >
                CP Plus / Dahua
              </button>
              <button 
                class="btn-preset" 
                :class="{ 'active': nvrForm.brandPreset === 'hikvision' }" 
                @click="nvrForm.brandPreset = 'hikvision'; applyNvrPreset()"
              >
                Hikvision / HiLook
              </button>
              <button 
                class="btn-preset" 
                :class="{ 'active': nvrForm.brandPreset === 'usb' }" 
                @click="nvrForm.brandPreset = 'usb'; applyNvrPreset()"
              >
                USB Webcams (0, 1, 2)
              </button>
            </div>
          </div>

          <div class="form-group">
            <label>NVR IP Address</label>
            <input 
              v-model="nvrForm.nvrIp" 
              type="text" 
              placeholder="e.g. 192.168.1.100" 
              class="form-input" 
              @input="applyNvrPreset"
            />
          </div>

          <div class="form-group">
            <label>CAM 01 RTSP URL (Front Hall)</label>
            <input v-model="nvrForm.cam1_source" type="text" class="form-input mono" />
          </div>

          <div class="form-group">
            <label>CAM 02 RTSP URL (Side Aisle)</label>
            <input v-model="nvrForm.cam2_source" type="text" class="form-input mono" />
          </div>

          <div class="form-group">
            <label>CAM 03 RTSP URL (Rear View)</label>
            <input v-model="nvrForm.cam3_source" type="text" class="form-input mono" />
          </div>

          <div v-if="settingsSuccessMsg" class="success-banner">
            ✓ {{ settingsSuccessMsg }}
          </div>
        </div>

        <div class="modal-footer">
          <button class="btn-secondary" @click="showNvrSettings = false">Cancel</button>
          <button class="btn-primary" :disabled="isSavingSettings" @click="saveNvrSettings">
            <span v-if="isSavingSettings">Saving...</span>
            <span v-else>Save &amp; Apply Changes</span>
          </button>
        </div>
      </div>
    </div>

  </div>
</template>

<style scoped>
.cameras-page {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.cctv-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 1rem 1.4rem;
  box-shadow: var(--shadow-sm);
}

.toolbar-title-box {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.toolbar-title-box h2 {
  font-family: var(--font-heading);
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
}

.toolbar-title-box p {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.toolbar-btn-group {
  display: flex;
  gap: 0.75rem;
}

.action-btn {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  color: var(--text-main);
  font-size: 0.8rem;
  font-family: var(--font-mono);
  font-weight: 700;
  padding: 0.5rem 1rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all 0.15s ease;
}

.action-btn:hover {
  background: var(--bg-surface-elevated);
}

.action-btn.primary {
  background: var(--accent-blue-light);
  border-color: var(--accent-blue-border);
  color: var(--accent-blue);
}

.action-btn.primary:hover {
  background: #dbeafe;
}

/* 3 Camera Cards Grid */
.cameras-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
  gap: 1.25rem;
}

.cam-card {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  box-shadow: var(--shadow-card);
  transition: box-shadow 0.2s ease;
}

.cam-card:hover {
  box-shadow: var(--shadow-hover);
}

.cam-top {
  padding: 0.85rem 1.1rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid var(--border-subtle);
}

.cam-identity {
  display: flex;
  flex-direction: column;
}

.cam-name {
  font-family: var(--font-heading);
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--text-main);
}

.cam-type {
  font-size: 0.68rem;
  font-family: var(--font-mono);
  color: var(--text-dim);
}

.badge-pill {
  font-size: 0.68rem;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 4px;
}

.pill-secure {
  background: #dcfce7;
  color: #15803d;
  border: 1px solid #bbf7d0;
}

.pill-offline {
  background: #fee2e2;
  color: #b91c1c;
  border: 1px solid #fecaca;
}

.screen-box {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 9;
  background: #0b0f19;
  overflow: hidden;
}

.live-stream-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}

/* Clean Studio Standby Screen */
.clean-standby {
  width: 100%;
  height: 100%;
  background: radial-gradient(circle at center, #172033 0%, #0b0f19 85%);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 1.25rem;
}

.standby-center {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  margin: auto 0;
}

.standby-cam-icon {
  font-size: 1.4rem;
  margin-bottom: 0.5rem;
}

.clean-standby h4 {
  font-family: var(--font-heading);
  font-size: 0.88rem;
  font-weight: 700;
  color: #ffffff;
  letter-spacing: 0.04em;
  margin-bottom: 0.2rem;
}

.clean-standby p {
  font-size: 0.72rem;
  color: #94a3b8;
  margin-bottom: 0.65rem;
}

.source-bubble {
  background: rgba(0, 0, 0, 0.6);
  border: 1px solid rgba(255, 255, 255, 0.12);
  padding: 3px 8px;
  border-radius: 4px;
  margin-bottom: 0.85rem;
  max-width: 90%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.source-bubble code {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  color: #38bdf8;
}

.standby-btns {
  display: flex;
  gap: 0.5rem;
}

.btn-retry {
  background: #ffffff;
  border: 1px solid #ffffff;
  color: #0f172a;
  font-size: 0.72rem;
  font-family: var(--font-mono);
  font-weight: 700;
  padding: 0.4rem 0.85rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
}

.btn-config {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: #e2e8f0;
  font-size: 0.72rem;
  font-weight: 600;
  padding: 0.4rem 0.85rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
}

.standby-footer-bar {
  display: flex;
  justify-content: space-between;
  font-family: var(--font-mono);
  font-size: 0.65rem;
  color: #64748b;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
  padding-top: 0.5rem;
}

.cam-bottom {
  padding: 0.65rem 1rem;
  background: var(--bg-surface-elevated);
  border-top: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.72rem;
}

.source-tag code {
  font-family: var(--font-mono);
  color: var(--text-muted);
}

.status-indicator {
  font-weight: 700;
  font-size: 0.68rem;
  text-transform: uppercase;
}

.status-indicator.online { color: var(--accent-green); }
.status-indicator.offline { color: var(--accent-red); }

/* Overlays */
.stream-controls-overlay {
  position: absolute;
  top: 8px;
  left: 8px;
  right: 8px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  pointer-events: none;
}

.rec-badge {
  background: rgba(15, 23, 42, 0.85);
  backdrop-filter: blur(6px);
  color: #fff;
  font-family: var(--font-mono);
  font-size: 0.65rem;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  gap: 0.35rem;
}

.rec-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #ef4444;
}

.fs-btn {
  pointer-events: auto;
  background: rgba(15, 23, 42, 0.85);
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: #fff;
  width: 28px;
  height: 28px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

/* Modal */
.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.45);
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
  max-width: 620px;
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
  gap: 1rem;
}

.modal-intro {
  font-size: 0.8rem;
  color: var(--text-muted);
}

.preset-row {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.preset-row .lbl {
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-dim);
}

.preset-btns {
  display: flex;
  gap: 0.4rem;
  flex-wrap: wrap;
}

.btn-preset {
  background: var(--bg-surface-elevated);
  border: 1px solid var(--border-subtle);
  color: var(--text-muted);
  font-size: 0.72rem;
  font-weight: 600;
  padding: 0.4rem 0.75rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
}

.btn-preset.active {
  background: var(--accent-blue-light);
  border-color: var(--accent-blue-border);
  color: var(--accent-blue);
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.form-group label {
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--text-main);
}

.form-input {
  background: #ffffff;
  border: 1px solid var(--border-strong);
  color: var(--text-main);
  padding: 0.6rem 0.85rem;
  border-radius: var(--radius-sm);
  font-size: 0.82rem;
}

.form-input.mono {
  font-family: var(--font-mono);
  font-size: 0.72rem;
}

.form-input:focus {
  outline: none;
  border-color: var(--accent-blue);
}

.success-banner {
  background: var(--accent-green-light);
  border: 1px solid var(--accent-green-border);
  color: var(--accent-green);
  font-size: 0.78rem;
  font-weight: 600;
  padding: 0.6rem 0.85rem;
  border-radius: var(--radius-sm);
}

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

.btn-primary {
  background: var(--accent-blue);
  border: 1px solid var(--accent-blue);
  color: #ffffff;
  font-weight: 700;
  padding: 0.5rem 1.25rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
}
</style>
