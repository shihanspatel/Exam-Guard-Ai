<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue'

const cameras = ref([
  {
    id: 1,
    name: 'CAM 01 - FRONT HALL',
    type: 'NVR RTSP • Ch 01',
    source: 'rtsp://admin:One%401234@192.168.1.200:554/cam/realmonitor?channel=1&subtype=1',
    status: 'ONLINE',
    streamUrl: '/api/stream/1',
    streamError: false,
    retrying: false
  },
  {
    id: 2,
    name: 'CAM 02 - SIDE AISLE',
    type: 'NVR RTSP • Ch 02',
    source: 'rtsp://admin:One%401234@192.168.1.200:554/cam/realmonitor?channel=2&subtype=1',
    status: 'ONLINE',
    streamUrl: '/api/stream/2',
    streamError: false,
    retrying: false
  },
  {
    id: 3,
    name: 'CAM 03 - REAR VIEW',
    type: 'NVR RTSP • Ch 03',
    source: 'rtsp://admin:One%401234@192.168.1.200:554/cam/realmonitor?channel=3&subtype=1',
    status: 'ONLINE',
    streamUrl: '/api/stream/3',
    streamError: false,
    retrying: false
  }
])

// Layout Modes: 'master' (1 large + 2 stacked), 'columns' (3 side-by-side), 'grid21' (2 top + 1 bottom)
const layoutMode = ref('master')
const focusedCamId = ref(null)
const objectFitMode = ref('cover') // 'cover' or 'contain'
const isNativeFullscreen = ref(false)
const showNvrSettings = ref(false)
const isSavingSettings = ref(false)
const settingsSuccessMsg = ref('')
const wallRef = ref(null)

const liveClock = ref('')
const updateClock = () => {
  const d = new Date()
  liveClock.value = d.toLocaleTimeString('en-US', { hour12: false })
}

const nvrForm = ref({
  nvrIp: '192.168.1.200',
  brandPreset: 'cpplus',
  cam1_source: 'rtsp://admin:One%401234@192.168.1.200:554/cam/realmonitor?channel=1&subtype=1',
  cam2_source: 'rtsp://admin:One%401234@192.168.1.200:554/cam/realmonitor?channel=2&subtype=1',
  cam3_source: 'rtsp://admin:One%401234@192.168.1.200:554/cam/realmonitor?channel=3&subtype=1'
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
          type: c.type || `NVR RTSP • Ch 0${c.id}`,
          status: c.status || 'ONLINE',
          streamUrl: `/api/stream/${c.id}?t=${Date.now()}`
        }))
        nvrForm.value.cam1_source = String(data.cameras[0]?.source || '')
        nvrForm.value.cam2_source = String(data.cameras[1]?.source || '')
        nvrForm.value.cam3_source = String(data.cameras[2]?.source || '')
      }
    }
  } catch (e) {
    // offline
  }
}

let timer = null
let clockTimer = null

onMounted(() => {
  fetchCameras()
  updateClock()
  timer = setInterval(fetchCameras, 8000)
  clockTimer = setInterval(updateClock, 1000)

  document.addEventListener('fullscreenchange', handleFullscreenChange)
  window.addEventListener('keydown', handleKeydown)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
  if (clockTimer) clearInterval(clockTimer)
  document.removeEventListener('fullscreenchange', handleFullscreenChange)
  window.removeEventListener('keydown', handleKeydown)
})

const handleFullscreenChange = () => {
  isNativeFullscreen.value = !!document.fullscreenElement
}

const handleKeydown = (e) => {
  if (e.key === 'Escape' && focusedCamId.value !== null) {
    focusedCamId.value = null
  }
}

const toggleFullscreen = () => {
  if (!document.fullscreenElement) {
    const el = wallRef.value || document.documentElement
    if (el.requestFullscreen) {
      el.requestFullscreen().catch(() => {})
    }
  } else {
    if (document.exitFullscreen) {
      document.exitFullscreen().catch(() => {})
    }
  }
}

const toggleFitMode = () => {
  objectFitMode.value = objectFitMode.value === 'cover' ? 'contain' : 'cover'
}

const toggleTheater = () => {
  window.dispatchEvent(new CustomEvent('toggle-theater'))
}

const focusCam = (camId) => {
  if (focusedCamId.value === camId) {
    focusedCamId.value = null
  } else {
    focusedCamId.value = camId
  }
}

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

const refreshAllFeeds = () => {
  const t = Date.now()
  cameras.value.forEach(cam => {
    cam.streamError = false
    cam.retrying = true
    cam.streamUrl = `/api/stream/${cam.id}?refresh=${t}`
  })
}

const applyNvrPreset = () => {
  const ip = nvrForm.value.nvrIp || '192.168.1.200'
  if (nvrForm.value.brandPreset === 'cpplus') {
    nvrForm.value.cam1_source = `rtsp://admin:One%401234@${ip}:554/cam/realmonitor?channel=1&subtype=1`
    nvrForm.value.cam2_source = `rtsp://admin:One%401234@${ip}:554/cam/realmonitor?channel=2&subtype=1`
    nvrForm.value.cam3_source = `rtsp://admin:One%401234@${ip}:554/cam/realmonitor?channel=3&subtype=1`
  } else if (nvrForm.value.brandPreset === 'hikvision') {
    nvrForm.value.cam1_source = `rtsp://admin:One%401234@${ip}:554/Streaming/Channels/102`
    nvrForm.value.cam2_source = `rtsp://admin:One%401234@${ip}:554/Streaming/Channels/202`
    nvrForm.value.cam3_source = `rtsp://admin:One%401234@${ip}:554/Streaming/Channels/302`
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
      settingsSuccessMsg.value = 'Config saved! Reloading feeds...'
      setTimeout(() => {
        showNvrSettings.value = false
        settingsSuccessMsg.value = ''
        fetchCameras()
      }, 1000)
    }
  } catch (e) {
    alert('Failed to connect to backend server.')
  } finally {
    isSavingSettings.value = false
  }
}
</script>

<template>
  <div 
    ref="wallRef"
    class="full-cctv-wall"
    :class="[
      `layout-${layoutMode}`,
      { 'is-focused': focusedCamId !== null },
      { 'is-fullscreen': isNativeFullscreen }
    ]"
  >

    <!-- Focused Exit Bar -->
    <div v-if="focusedCamId !== null" class="focus-top-bar">
      <span class="focus-title">
        🔍 FOCUS VIEW: {{ cameras.find(c => c.id === focusedCamId)?.name }}
      </span>
      <button class="btn-exit-focus" @click="focusedCamId = null">
        ✕ Return to 3-Camera Grid (Esc)
      </button>
    </div>

    <!-- 3 Camera Video Matrix Container -->
    <div class="cctv-screen-matrix">
      
      <div 
        v-for="(cam, idx) in cameras" 
        :key="cam.id"
        class="cam-tile"
        :class="[
          `tile-${cam.id}`,
          { 'tile-focused': focusedCamId === cam.id },
          { 'tile-hidden': focusedCamId !== null && focusedCamId !== cam.id }
        ]"
        @dblclick="focusCam(cam.id)"
      >
        <!-- The Live Video Stream Feed -->
        <div class="stream-viewport">
          <img 
            v-if="!cam.streamError && cam.status !== 'OFFLINE'"
            :src="cam.streamUrl" 
            class="cctv-live-feed"
            :style="{ objectFit: objectFitMode }"
            @load="handleStreamLoad(cam.id)"
            @error="handleStreamError(cam.id)"
            alt="Camera Live Stream"
          />

          <!-- Offline Standby Screen -->
          <div v-else class="tile-standby">
            <div class="standby-radar-circle">
              <span class="radar-sweep"></span>
              <span class="standby-icon">📹</span>
            </div>
            <h4 class="standby-heading">SIGNAL STANDBY: {{ cam.name }}</h4>
            <p class="standby-sub">RTSP channel unreachable or reconnecting</p>
            <div class="standby-actions">
              <button 
                class="standby-btn reconnect"
                :disabled="cam.retrying"
                @click="retryFeed(cam.id)"
              >
                <span v-if="cam.retrying">⏳ Connecting...</span>
                <span v-else>🔄 Reconnect Feed</span>
              </button>
              <button class="standby-btn edit" @click="showNvrSettings = true">
                ⚙️ Config
              </button>
            </div>
          </div>

          <!-- Professional CCTV HUD Overlay (Always Visible on Top of Video) -->
          <div class="hud-layer">
            
            <!-- Top HUD Bar -->
            <div class="hud-top">
              <div class="hud-left-pill">
                <span class="live-dot" :class="{ 'live-online': cam.status === 'ONLINE' }"></span>
                <span class="hud-cam-name">{{ cam.name }}</span>
                <span class="hud-rec-tag">REC</span>
              </div>

              <div class="hud-right-pill">
                <span class="hud-ch-tag">CH 0{{ cam.id }}</span>
                <span class="hud-fps-tag">25.0 FPS</span>
                <button 
                  class="hud-focus-btn" 
                  :title="focusedCamId === cam.id ? 'Exit Full Screen' : 'Focus Full Screen'"
                  @click.stop="focusCam(cam.id)"
                >
                  <span v-if="focusedCamId === cam.id">⊡</span>
                  <span v-else>⛶</span>
                </button>
              </div>
            </div>

            <!-- Bottom HUD Bar -->
            <div class="hud-bottom">
              <div class="hud-bottom-left">
                <span class="ai-status-pill green">
                  <span class="ai-spark">⚡</span>
                  AI SURVEILLANCE ACTIVE • 0 VIOLATIONS
                </span>
              </div>

              <div class="hud-bottom-right">
                <span class="hud-clock">{{ liveClock }} IST</span>
                <span class="hud-res">720p HD</span>
              </div>
            </div>

          </div>
        </div>
      </div>

    </div>

    <!-- Floating Master Control Dock (Discreet Glass Pill) -->
    <div class="floating-control-dock">
      
      <!-- Layout Modes -->
      <div class="dock-segment">
        <span class="dock-label">LAYOUT:</span>
        <button 
          class="dock-btn" 
          :class="{ active: layoutMode === 'master' && focusedCamId === null }"
          @click="layoutMode = 'master'; focusedCamId = null"
          title="1 Master Screen + 2 Stacked Screens"
        >
          ◫ 1+2 Master
        </button>
        <button 
          class="dock-btn" 
          :class="{ active: layoutMode === 'columns' && focusedCamId === null }"
          @click="layoutMode = 'columns'; focusedCamId = null"
          title="3 Equal Columns Grid"
        >
          ▥ 3 Columns
        </button>
        <button 
          class="dock-btn" 
          :class="{ active: layoutMode === 'grid21' && focusedCamId === null }"
          @click="layoutMode = 'grid21'; focusedCamId = null"
          title="2 Top + 1 Bottom Wide"
        >
          ⊞ 2+1 Grid
        </button>
      </div>

      <div class="dock-divider"></div>

      <!-- Quick Toggles -->
      <div class="dock-segment">
        <button 
          class="dock-btn" 
          @click="toggleFitMode"
          :title="objectFitMode === 'cover' ? 'Switch to Contain (Letterbox)' : 'Switch to Cover (Fill Screen)'"
        >
          ⊡ {{ objectFitMode === 'cover' ? 'Fit: Fill' : 'Fit: Box' }}
        </button>

        <button 
          class="dock-btn" 
          @click="refreshAllFeeds"
          title="Reload All Camera Streams"
        >
          🔄 Refresh
        </button>

        <button 
          class="dock-btn" 
          @click="toggleTheater"
          title="Toggle Full Window Mode (Hide Sidebar & Header)"
        >
          🗖 Window Wall
        </button>

        <button 
          class="dock-btn highlight" 
          @click="toggleFullscreen"
          title="Full Screen CCTV Monitor Wall"
        >
          ⛶ {{ isNativeFullscreen ? 'Exit Full' : 'Full Screen' }}
        </button>

        <button 
          class="dock-btn" 
          @click="showNvrSettings = true"
          title="NVR & Camera Settings"
        >
          ⚙️ NVR
        </button>
      </div>

    </div>

    <!-- NVR Configuration Modal -->
    <div v-if="showNvrSettings" class="modal-backdrop" @click="showNvrSettings = false">
      <div class="modal-card" @click.stop>
        <div class="modal-header">
          <div class="modal-title">
            <span>⚙️</span>
            <h3>CP PLUS / NVR CAMERA CONFIGURATION</h3>
          </div>
          <button class="close-btn" @click="showNvrSettings = false">✕</button>
        </div>

        <div class="modal-body">
          <p class="modal-intro">
            CP Plus NVR and cameras connected via fiber switch. Configured to substream (<code>subtype=1</code>) for 25 FPS live AI proctoring.
          </p>

          <div class="preset-row">
            <span class="lbl">Quick Presets:</span>
            <div class="preset-btns">
              <button 
                class="btn-preset" 
                :class="{ 'active': nvrForm.brandPreset === 'cpplus' }" 
                @click="nvrForm.brandPreset = 'cpplus'; applyNvrPreset()"
              >
                CP Plus / Dahua (192.168.1.200)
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
              placeholder="e.g. 192.168.1.200" 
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
/* ==========================================================================
   PURE FULL-SCREEN CCTV WALL STYLES
   ========================================================================== */

.full-cctv-wall {
  position: relative;
  width: 100%;
  height: 100%;
  min-height: calc(100vh - 64px);
  background: #020617;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.full-cctv-wall.is-fullscreen {
  position: fixed;
  inset: 0;
  width: 100vw;
  height: 100vh;
  z-index: 99999;
}

/* Focused Top Banner */
.focus-top-bar {
  background: rgba(15, 23, 42, 0.95);
  border-bottom: 1px solid rgba(56, 189, 248, 0.3);
  padding: 0.5rem 1.25rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  z-index: 10;
}

.focus-title {
  font-family: var(--font-heading);
  font-size: 0.85rem;
  font-weight: 700;
  color: #38bdf8;
  letter-spacing: 0.05em;
}

.btn-exit-focus {
  background: rgba(239, 68, 68, 0.2);
  border: 1px solid rgba(239, 68, 68, 0.4);
  color: #fca5a5;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.3rem 0.85rem;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-exit-focus:hover {
  background: #ef4444;
  color: #ffffff;
}

/* ==========================================================================
   DYNAMIC 3-CAMERA MATRIX LAYOUTS
   ========================================================================== */

.cctv-screen-matrix {
  flex: 1;
  width: 100%;
  height: 100%;
  display: grid;
  gap: 3px;
  background: #000000;
  padding: 3px;
}

/* --- Layout 1: Master (1 Big Left + 2 Stacked Right) --- */
.layout-master .cctv-screen-matrix {
  grid-template-columns: 62% 38%;
  grid-template-rows: 50% 50%;
}

.layout-master .tile-1 {
  grid-column: 1 / 2;
  grid-row: 1 / 3;
}

.layout-master .tile-2 {
  grid-column: 2 / 3;
  grid-row: 1 / 2;
}

.layout-master .tile-3 {
  grid-column: 2 / 3;
  grid-row: 2 / 3;
}

/* --- Layout 2: 3 Equal Columns Side-by-Side --- */
.layout-columns .cctv-screen-matrix {
  grid-template-columns: repeat(3, 1fr);
  grid-template-rows: 100%;
}

.layout-columns .tile-1,
.layout-columns .tile-2,
.layout-columns .tile-3 {
  grid-column: auto;
  grid-row: auto;
}

/* --- Layout 3: 2 Top + 1 Bottom Wide --- */
.layout-grid21 .cctv-screen-matrix {
  grid-template-columns: 50% 50%;
  grid-template-rows: 50% 50%;
}

.layout-grid21 .tile-1 {
  grid-column: 1 / 2;
  grid-row: 1 / 2;
}

.layout-grid21 .tile-2 {
  grid-column: 2 / 3;
  grid-row: 1 / 2;
}

.layout-grid21 .tile-3 {
  grid-column: 1 / 3;
  grid-row: 2 / 3;
}

/* --- Focused Single Camera State --- */
.is-focused .cctv-screen-matrix {
  display: flex !important;
}

.tile-hidden {
  display: none !important;
}

.tile-focused {
  width: 100% !important;
  height: 100% !important;
  flex: 1 !important;
}

/* ==========================================================================
   CAMERA TILE & VIDEO STYLING
   ========================================================================== */

.cam-tile {
  position: relative;
  background: #060911;
  overflow: hidden;
  border: 1px solid rgba(255, 255, 255, 0.08);
  transition: border-color 0.2s ease;
}

.cam-tile:hover {
  border-color: rgba(56, 189, 248, 0.4);
}

.stream-viewport {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #020617;
}

.cctv-live-feed {
  width: 100%;
  height: 100%;
  display: block;
  user-select: none;
}

/* Offline Standby Screen */
.tile-standby {
  width: 100%;
  height: 100%;
  background: radial-gradient(circle at center, #0f172a 0%, #020617 80%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 1rem;
}

.standby-radar-circle {
  position: relative;
  width: 56px;
  height: 56px;
  border-radius: 50%;
  border: 1px dashed rgba(56, 189, 248, 0.3);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 0.75rem;
}

.standby-icon {
  font-size: 1.5rem;
}

.standby-heading {
  font-family: var(--font-heading);
  font-size: 0.85rem;
  font-weight: 700;
  color: #f8fafc;
  margin-bottom: 0.25rem;
}

.standby-sub {
  font-size: 0.7rem;
  color: #64748b;
  margin-bottom: 0.85rem;
}

.standby-actions {
  display: flex;
  gap: 0.5rem;
}

.standby-btn {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 700;
  padding: 0.35rem 0.8rem;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.standby-btn.reconnect {
  background: #38bdf8;
  border: 1px solid #38bdf8;
  color: #020617;
}

.standby-btn.reconnect:hover {
  background: #7dd3fc;
}

.standby-btn.edit {
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: #e2e8f0;
}

.standby-btn.edit:hover {
  background: rgba(255, 255, 255, 0.18);
}

/* ==========================================================================
   CCTV ON-SCREEN DISPLAY (HUD) OVERLAYS
   ========================================================================== */

.hud-layer {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 0.65rem 0.85rem;
  pointer-events: none;
}

.hud-top,
.hud-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

/* Top HUD */
.hud-left-pill,
.hud-right-pill {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  background: rgba(2, 6, 23, 0.75);
  backdrop-filter: blur(6px);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 4px;
  padding: 0.25rem 0.6rem;
  pointer-events: auto;
}

.live-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #ef4444;
}

.live-dot.live-online {
  background: #22c55e;
  box-shadow: 0 0 6px #22c55e;
  animation: pulse-live 1.8s infinite;
}

@keyframes pulse-live {
  0% { opacity: 1; }
  50% { opacity: 0.3; }
  100% { opacity: 1; }
}

.hud-cam-name {
  font-family: var(--font-heading);
  font-size: 0.75rem;
  font-weight: 700;
  color: #ffffff;
  letter-spacing: 0.03em;
}

.hud-rec-tag {
  font-family: var(--font-mono);
  font-size: 0.6rem;
  font-weight: 800;
  color: #ef4444;
  background: rgba(239, 68, 68, 0.15);
  padding: 1px 4px;
  border-radius: 2px;
}

.hud-ch-tag {
  font-family: var(--font-mono);
  font-size: 0.65rem;
  font-weight: 700;
  color: #38bdf8;
}

.hud-fps-tag {
  font-family: var(--font-mono);
  font-size: 0.65rem;
  color: #94a3b8;
}

.hud-focus-btn {
  background: transparent;
  border: none;
  color: #ffffff;
  cursor: pointer;
  font-size: 0.85rem;
  padding: 0 2px;
  opacity: 0.8;
  transition: opacity 0.15s;
}

.hud-focus-btn:hover {
  opacity: 1;
}

/* Bottom HUD */
.ai-status-pill {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  background: rgba(2, 6, 23, 0.75);
  backdrop-filter: blur(6px);
  border: 1px solid rgba(34, 197, 94, 0.3);
  color: #4ade80;
  font-family: var(--font-mono);
  font-size: 0.65rem;
  font-weight: 700;
  padding: 0.2rem 0.55rem;
  border-radius: 4px;
}

.ai-spark {
  color: #22c55e;
}

.hud-bottom-right {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  background: rgba(2, 6, 23, 0.75);
  backdrop-filter: blur(6px);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 4px;
  padding: 0.2rem 0.55rem;
  font-family: var(--font-mono);
  font-size: 0.65rem;
  color: #cbd5e1;
}

.hud-res {
  color: #38bdf8;
  font-weight: 700;
}

/* ==========================================================================
   FLOATING MASTER CONTROL DOCK
   ========================================================================== */

.floating-control-dock {
  position: absolute;
  bottom: 1rem;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(15, 23, 42, 0.85);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.18);
  box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.8);
  border-radius: 30px;
  padding: 0.4rem 0.9rem;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  z-index: 50;
  opacity: 0.92;
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.floating-control-dock:hover {
  opacity: 1;
  transform: translateX(-50%) translateY(-2px);
}

.dock-segment {
  display: flex;
  align-items: center;
  gap: 0.35rem;
}

.dock-label {
  font-family: var(--font-mono);
  font-size: 0.62rem;
  font-weight: 800;
  color: #64748b;
  margin-right: 0.2rem;
}

.dock-btn {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.12);
  color: #cbd5e1;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.35rem 0.75rem;
  border-radius: 16px;
  cursor: pointer;
  transition: all 0.15s ease;
  white-space: nowrap;
}

.dock-btn:hover {
  background: rgba(255, 255, 255, 0.18);
  color: #ffffff;
}

.dock-btn.active {
  background: #38bdf8;
  border-color: #38bdf8;
  color: #020617;
}

.dock-btn.highlight {
  background: #2563eb;
  border-color: #3b82f6;
  color: #ffffff;
}

.dock-btn.highlight:hover {
  background: #1d4ed8;
}

.dock-divider {
  width: 1px;
  height: 20px;
  background: rgba(255, 255, 255, 0.15);
}

/* ==========================================================================
   MODAL CONFIGURATION
   ========================================================================== */

.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(2, 6, 23, 0.75);
  backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 10000;
  padding: 1rem;
}

.modal-card {
  background: #0f172a;
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 12px;
  width: 100%;
  max-width: 620px;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.8);
  color: #f8fafc;
  overflow: hidden;
}

.modal-header {
  padding: 1.15rem 1.4rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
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
  color: #ffffff;
}

.close-btn {
  background: transparent;
  border: none;
  font-size: 1.2rem;
  cursor: pointer;
  color: #94a3b8;
}

.close-btn:hover {
  color: #ffffff;
}

.modal-body {
  padding: 1.4rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.modal-intro {
  font-size: 0.8rem;
  color: #94a3b8;
}

.modal-intro code {
  color: #38bdf8;
}

.preset-row {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.preset-row .lbl {
  font-size: 0.72rem;
  font-weight: 600;
  color: #64748b;
}

.preset-btns {
  display: flex;
  gap: 0.4rem;
  flex-wrap: wrap;
}

.btn-preset {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.12);
  color: #cbd5e1;
  font-size: 0.72rem;
  font-weight: 600;
  padding: 0.4rem 0.75rem;
  border-radius: 4px;
  cursor: pointer;
}

.btn-preset.active {
  background: #0284c7;
  border-color: #38bdf8;
  color: #ffffff;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.form-group label {
  font-size: 0.75rem;
  font-weight: 700;
  color: #e2e8f0;
}

.form-input {
  background: #020617;
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: #f8fafc;
  padding: 0.6rem 0.85rem;
  border-radius: 4px;
  font-size: 0.82rem;
}

.form-input.mono {
  font-family: var(--font-mono);
  font-size: 0.72rem;
}

.form-input:focus {
  outline: none;
  border-color: #38bdf8;
}

.success-banner {
  background: rgba(34, 197, 94, 0.2);
  border: 1px solid #22c55e;
  color: #4ade80;
  font-size: 0.78rem;
  font-weight: 600;
  padding: 0.6rem 0.85rem;
  border-radius: 4px;
}

.modal-footer {
  padding: 1rem 1.4rem;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
  background: #090d16;
}

.btn-secondary {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.15);
  color: #e2e8f0;
  font-weight: 600;
  padding: 0.5rem 1rem;
  border-radius: 4px;
  cursor: pointer;
}

.btn-primary {
  background: #2563eb;
  border: 1px solid #3b82f6;
  color: #ffffff;
  font-weight: 700;
  padding: 0.5rem 1.25rem;
  border-radius: 4px;
  cursor: pointer;
}

.btn-primary:hover {
  background: #1d4ed8;
}

@media (max-width: 900px) {
  .layout-master .cctv-screen-matrix {
    grid-template-columns: 100%;
    grid-template-rows: 40% 30% 30%;
  }
  .layout-master .tile-1 { grid-column: 1; grid-row: 1; }
  .layout-master .tile-2 { grid-column: 1; grid-row: 2; }
  .layout-master .tile-3 { grid-column: 1; grid-row: 3; }
  .floating-control-dock {
    width: 95%;
    overflow-x: auto;
    border-radius: 12px;
  }
}
</style>
