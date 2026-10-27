<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'

const route = useRoute()
const currentTime = ref('')
const isSoundEnabled = ref(true)
const backendConnected = ref(false)
const isTheaterMode = ref(false)

const handleTheaterToggle = () => {
  isTheaterMode.value = !isTheaterMode.value
}

const updateTime = () => {
  const now = new Date()
  currentTime.value = now.toLocaleTimeString('en-US', { hour12: false })
}

let timer = null
onMounted(() => {
  updateTime()
  timer = setInterval(updateTime, 1000)
  checkBackend()
  window.addEventListener('toggle-theater', handleTheaterToggle)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
  window.removeEventListener('toggle-theater', handleTheaterToggle)
})

const checkBackend = async () => {
  try {
    const res = await fetch('/api/status')
    if (res.ok) {
      backendConnected.value = true
    } else {
      backendConnected.value = false
    }
  } catch (e) {
    backendConnected.value = false
  }
}

const toggleSound = () => {
  isSoundEnabled.value = !isSoundEnabled.value
}

const pageTitle = computed(() => {
  if (route.path === '/') return 'Dashboard Overview'
  if (route.path === '/cameras') return 'Live CCTV Surveillance (3 Cameras)'
  if (route.path === '/proofs') return 'Camera-wise Violation Proofs (Labelled Evidence)'
  if (route.path === '/about') return 'About ExamGuard AI'
  return 'ExamGuard Portal'
})
</script>

<template>
  <div 
    class="portal-layout" 
    :class="{ 
      'cameras-mode': route.path === '/cameras', 
      'theater-mode': isTheaterMode && route.path === '/cameras' 
    }"
  >
    
    <!-- Left Sidebar Navigation -->
    <aside class="sidebar">
      <!-- Brand Header -->
      <div class="sidebar-brand">
        <div class="brand-shield-icon">
          <svg viewBox="0 0 24 24" fill="none" class="shield-svg">
            <path d="M12 2L4 5v6.09c0 5.05 3.41 9.76 8 10.91 4.59-1.15 8-5.86 8-10.91V5l-8-3z" fill="#2563eb" />
            <path d="M12 6a3 3 0 100 6 3 3 0 000-6zm0 1.5a1.5 1.5 0 110 3 1.5 1.5 0 010-3z" fill="#ffffff" />
          </svg>
        </div>
        <div class="brand-titles">
          <div class="brand-main">
            <span>EXAMGUARD</span>
            <span class="badge-tag">AI</span>
          </div>
          <span class="brand-sub">PROCTORING PORTAL</span>
        </div>
      </div>

      <!-- Navigation Links -->
      <nav class="sidebar-nav">
        <span class="nav-section-title">SURVEILLANCE MENU</span>
        
        <RouterLink to="/" class="nav-item" active-class="active" exact>
          <span class="nav-icon">📊</span>
          <span class="nav-label">Dashboard</span>
        </RouterLink>

        <RouterLink to="/cameras" class="nav-item" active-class="active">
          <span class="nav-icon">📹</span>
          <span class="nav-label">Live Cameras</span>
          <span class="nav-badge-pill">3 Feeds</span>
        </RouterLink>

        <RouterLink to="/proofs" class="nav-item" active-class="active">
          <span class="nav-icon">📁</span>
          <span class="nav-label">Violation Proofs</span>
          <span class="nav-badge-pill new">Evidence</span>
        </RouterLink>

        <RouterLink to="/about" class="nav-item" active-class="active">
          <span class="nav-icon">ℹ️</span>
          <span class="nav-label">About Us</span>
        </RouterLink>
      </nav>

      <!-- Sidebar Bottom System Info Card -->
      <div class="sidebar-footer-card">
        <div class="hardware-status-row">
          <span class="status-dot" :class="{ 'connected': backendConnected }"></span>
          <span class="hardware-name">Raspberry Pi 5 ARM64</span>
        </div>
        <p class="exam-session-text">Session: CS-402 • Hall A-104</p>
        <div class="hardware-spec-badge">
          <span>Quad Cortex-A76</span>
          <span class="engine-tag">YOLO11</span>
        </div>
      </div>
    </aside>

    <!-- Main Content Area -->
    <div class="main-wrapper">
      
      <!-- Top Bar -->
      <header class="top-header">
        <div class="header-left">
          <span class="breadcrumb-prefix">Portal /</span>
          <h1 class="header-title">{{ pageTitle }}</h1>
        </div>

        <div class="header-right">
          <!-- Live Time Display -->
          <div class="time-box">
            <span class="time-label">LIVE IST</span>
            <span class="time-value">{{ currentTime }}</span>
          </div>

          <!-- Theater / Full Screen Wall Toggle (When on /cameras) -->
          <button 
            v-if="route.path === '/cameras'"
            class="header-icon-btn cinema-btn" 
            :class="{ 'active': isTheaterMode }"
            @click="isTheaterMode = !isTheaterMode"
            :title="isTheaterMode ? 'Show Portal Navigation' : 'Hide Navigation & Expand Feeds to Full Screen'"
          >
            <span v-if="isTheaterMode">🗗</span>
            <span v-else>⛶</span>
          </button>

          <!-- Sound Alarm Button -->
          <button 
            class="header-icon-btn" 
            :class="{ 'muted': !isSoundEnabled }" 
            @click="toggleSound"
            :title="isSoundEnabled ? 'Audio Alarms Enabled' : 'Audio Alarms Muted'"
          >
            <span v-if="isSoundEnabled">🔔</span>
            <span v-else>🔕</span>
          </button>

          <!-- Invigilator Profile Badge -->
          <div class="admin-badge">
            <span class="admin-avatar">👤</span>
            <div class="admin-details">
              <span class="admin-name">Exam Invigilator</span>
              <span class="admin-role">Exam Cell Admin</span>
            </div>
          </div>
        </div>
      </header>

      <!-- Routed Page View -->
      <main class="page-body">
        <RouterView />
      </main>

    </div>

  </div>
</template>

<style scoped>
.portal-layout {
  display: flex;
  min-height: 100vh;
  background: var(--bg-body);
}

/* --- Left Sidebar --- */
.sidebar {
  width: 260px;
  background: #ffffff;
  border-right: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  position: sticky;
  top: 0;
  height: 100vh;
  z-index: 40;
}

.sidebar-brand {
  padding: 1.25rem 1.4rem;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  border-bottom: 1px solid var(--border-subtle);
}

.brand-shield-icon {
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.shield-svg {
  width: 100%;
  height: 100%;
}

.brand-titles {
  display: flex;
  flex-direction: column;
}

.brand-main {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  font-family: var(--font-heading);
  font-size: 1.15rem;
  font-weight: 800;
  color: var(--text-main);
  letter-spacing: 0.04em;
}

.badge-tag {
  background: var(--accent-blue);
  color: #fff;
  font-size: 0.65rem;
  font-weight: 800;
  padding: 1px 6px;
  border-radius: 4px;
}

.brand-sub {
  font-size: 0.62rem;
  font-family: var(--font-mono);
  color: var(--text-dim);
  font-weight: 600;
  letter-spacing: 0.06em;
}

.sidebar-nav {
  padding: 1.25rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  flex: 1;
}

.nav-section-title {
  font-size: 0.65rem;
  font-family: var(--font-mono);
  font-weight: 700;
  color: var(--text-dim);
  padding: 0 0.75rem 0.6rem;
  letter-spacing: 0.08em;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.65rem 0.85rem;
  border-radius: var(--radius-sm);
  color: var(--text-muted);
  text-decoration: none;
  font-size: 0.85rem;
  font-weight: 600;
  transition: all 0.15s ease;
}

.nav-item:hover {
  background: var(--bg-surface-elevated);
  color: var(--text-main);
}

.nav-item.active {
  background: var(--accent-blue-light);
  color: var(--accent-blue);
}

.nav-icon {
  font-size: 1.05rem;
}

.nav-label {
  flex: 1;
}

.nav-badge-pill {
  font-size: 0.65rem;
  font-family: var(--font-mono);
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 12px;
  background: var(--bg-surface-elevated);
  color: var(--text-muted);
}

.nav-badge-pill.new {
  background: var(--accent-amber-light);
  color: var(--accent-amber);
}

.sidebar-footer-card {
  margin: 1rem;
  padding: 1rem;
  background: var(--bg-surface-elevated);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.hardware-status-row {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--text-main);
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--accent-red);
}

.status-dot.connected {
  background: var(--accent-green);
  box-shadow: 0 0 6px var(--accent-green);
}

.exam-session-text {
  font-size: 0.68rem;
  color: var(--text-muted);
}

.hardware-spec-badge {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.65rem;
  font-family: var(--font-mono);
  color: var(--text-dim);
  border-top: 1px solid var(--border-subtle);
  padding-top: 0.4rem;
  margin-top: 0.2rem;
}

.engine-tag {
  background: #ffffff;
  border: 1px solid var(--border-subtle);
  padding: 1px 5px;
  border-radius: 3px;
  color: var(--accent-blue);
  font-weight: 700;
}

/* --- Main Content Area --- */
.main-wrapper {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.top-header {
  height: 64px;
  background: #ffffff;
  border-bottom: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 2rem;
  position: sticky;
  top: 0;
  z-index: 30;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.breadcrumb-prefix {
  font-size: 0.85rem;
  color: var(--text-dim);
  font-weight: 500;
}

.header-title {
  font-family: var(--font-heading);
  font-size: 1.1rem;
  font-weight: 700;
  color: var(--text-main);
}

.header-right {
  display: flex;
  align-items: center;
  gap: 1.25rem;
}

.time-box {
  display: flex;
  flex-direction: column;
  text-align: right;
}

.time-label {
  font-size: 0.58rem;
  font-family: var(--font-mono);
  color: var(--text-dim);
  font-weight: 700;
}

.time-value {
  font-family: var(--font-mono);
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--text-main);
}

.header-icon-btn {
  background: var(--bg-surface-elevated);
  border: 1px solid var(--border-subtle);
  font-size: 1rem;
  width: 36px;
  height: 36px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.15s ease;
}

.header-icon-btn:hover {
  background: #e2e8f0;
}

.admin-badge {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding-left: 1rem;
  border-left: 1px solid var(--border-subtle);
}

.admin-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--bg-surface-elevated);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.95rem;
}

.admin-details {
  display: flex;
  flex-direction: column;
}

.admin-name {
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--text-main);
}

.admin-role {
  font-size: 0.65rem;
  color: var(--text-muted);
}

.cinema-btn.active {
  background: var(--accent-blue-light);
  border-color: var(--accent-blue);
  color: var(--accent-blue);
}

.page-body {
  flex: 1;
  padding: 1.75rem 2rem;
}

.portal-layout.cameras-mode .page-body {
  padding: 0;
  height: calc(100vh - 64px);
  overflow: hidden;
  background: #030712;
}

.portal-layout.theater-mode .sidebar {
  display: none;
}

.portal-layout.theater-mode .top-header {
  display: none;
}

.portal-layout.theater-mode .page-body {
  height: 100vh;
}
</style>
