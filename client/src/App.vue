<template>
  <div class="app">
    <header class="top-nav">
      <div class="nav-container">
        <div class="logo">
          <h1>{{ t('nav.companyName') }}</h1>
          <span class="subtitle">{{ t('nav.subtitle') }}</span>
        </div>
        <nav class="nav-tabs">
          <router-link to="/" :class="{ active: $route.path === '/' }">
            {{ t('nav.overview') }}
          </router-link>
          <router-link to="/inventory" :class="{ active: $route.path === '/inventory' }">
            {{ t('nav.inventory') }}
          </router-link>
          <router-link to="/orders" :class="{ active: $route.path === '/orders' }">
            {{ t('nav.orders') }}
          </router-link>
          <router-link to="/spending" :class="{ active: $route.path === '/spending' }">
            {{ t('nav.finance') }}
          </router-link>
          <router-link to="/demand" :class="{ active: $route.path === '/demand' }">
            {{ t('nav.demandForecast') }}
          </router-link>
          <router-link to="/restocking" :class="{ active: $route.path === '/restocking' }">
            {{ t('nav.restocking') }}
          </router-link>
          <router-link to="/reports" :class="{ active: $route.path === '/reports' }">
            Reports
          </router-link>
        </nav>
        <LanguageSwitcher />
        <ThemeToggle />
        <ProfileMenu
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </div>
    </header>
    <FilterBar />
    <main class="main-content">
      <router-view />
    </main>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, computed } from 'vue'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'
import ThemeToggle from './components/ThemeToggle.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher,
    ThemeToggle
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    return {
      t,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
/*
 * Theme tokens. Light values are the exact original hex colors, so light mode
 * is unchanged. Component styles reference them as var(--token, <original>).
 * Dark values are applied when <html data-theme="dark"> (see useTheme.js).
 */
:root {
  color-scheme: light;
  /* Neutrals */
  --c-page: #f8fafc;
  --c-surface: #ffffff;
  --c-subtle: #f1f5f9;
  --c-border: #e2e8f0;
  --c-border-strong: #cbd5e1;
  --c-text-faint: #94a3b8;
  --c-text-muted: #64748b;
  --c-text-soft: #475569;
  --c-text-body: #334155;
  --c-ink: #1e293b;
  --c-text: #0f172a;
  /* Text-only variants of strong accents (lightened in dark for contrast) */
  --c-accent-text: #2563eb;
  --c-red-strong-text: #dc2626;
  --c-green-strong-text: #059669;
  --c-orange-strong-text: #ea580c;
  /* Revenue series color (near-black in light, must invert in dark) */
  --c-series-ink: #0f172a;
  /* Blue */
  --c-blue-tint: #eff6ff;
  --c-blue-bg: #dbeafe;
  --c-blue-text: #1e40af;
  --c-blue-border: #bfdbfe;
  --c-blue-border-2: #93c5fd;
  /* Red */
  --c-red-tint: #fef2f2;
  --c-red-tint-2: #fee2e2;
  --c-red-bg: #fecaca;
  --c-red-border: #fecaca;
  --c-red-text: #991b1b;
  /* Orange */
  --c-orange-bg: #fed7aa;
  --c-orange-border: #fed7aa;
  --c-orange-text: #92400e;
  /* Green */
  --c-green-tint: #ecfdf5;
  --c-green-tint-2: #f0fdf4;
  --c-green-tint-3: #dcfce7;
  --c-green-bg: #d1fae5;
  --c-green-border: #a7f3d0;
  --c-green-border-2: #86efac;
  --c-green-text: #065f46;
  --c-green-text-2: #166534;
  /* Amber */
  --c-amber-tint: #fffbeb;
  --c-amber-bg: #fef3c7;
  --c-amber-border: #fcd34d;
  /* Indigo / violet */
  --c-indigo-bg: #e0e7ff;
  --c-indigo-text: #3730a3;
  --c-violet-tint: #f5f3ff;
  --c-violet-border: #c4b5fd;
}

:root[data-theme="dark"] {
  color-scheme: dark;
  --c-page: #0f172a;
  --c-surface: #1e293b;
  --c-subtle: #273449;
  --c-border: #334155;
  --c-border-strong: #475569;
  --c-text-faint: #64748b;
  --c-text-muted: #94a3b8;
  --c-text-soft: #cbd5e1;
  --c-text-body: #e2e8f0;
  --c-ink: #e2e8f0;
  --c-text: #f1f5f9;
  --c-accent-text: #60a5fa;
  --c-red-strong-text: #f87171;
  --c-green-strong-text: #34d399;
  --c-orange-strong-text: #fb923c;
  --c-series-ink: #e2e8f0;
  /* Pastel backgrounds become translucent accents so they sit on dark surfaces */
  --c-blue-tint: rgba(59, 130, 246, 0.14);
  --c-blue-bg: rgba(59, 130, 246, 0.18);
  --c-blue-text: #93c5fd;
  --c-blue-border: rgba(59, 130, 246, 0.35);
  --c-blue-border-2: rgba(59, 130, 246, 0.5);
  --c-red-tint: rgba(239, 68, 68, 0.12);
  --c-red-tint-2: rgba(239, 68, 68, 0.15);
  --c-red-bg: rgba(239, 68, 68, 0.18);
  --c-red-border: rgba(239, 68, 68, 0.4);
  --c-red-text: #fca5a5;
  --c-orange-bg: rgba(249, 115, 22, 0.2);
  --c-orange-border: rgba(249, 115, 22, 0.4);
  --c-orange-text: #fdba74;
  --c-green-tint: rgba(16, 185, 129, 0.12);
  --c-green-tint-2: rgba(16, 185, 129, 0.12);
  --c-green-tint-3: rgba(16, 185, 129, 0.15);
  --c-green-bg: rgba(16, 185, 129, 0.18);
  --c-green-border: rgba(16, 185, 129, 0.4);
  --c-green-border-2: rgba(16, 185, 129, 0.5);
  --c-green-text: #6ee7b7;
  --c-green-text-2: #86efac;
  --c-amber-tint: rgba(245, 158, 11, 0.12);
  --c-amber-bg: rgba(245, 158, 11, 0.18);
  --c-amber-border: rgba(245, 158, 11, 0.45);
  --c-indigo-bg: rgba(99, 102, 241, 0.22);
  --c-indigo-text: #a5b4fc;
  --c-violet-tint: rgba(139, 92, 246, 0.14);
  --c-violet-border: rgba(139, 92, 246, 0.45);
}
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background: var(--c-page, #f8fafc);
  color: var(--c-ink, #1e293b);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  /* Soft crossfade when toggling theme; body only (not *) to avoid animating every element */
  transition: background-color 0.2s, color 0.2s;
}

.app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.top-nav {
  background: var(--c-surface, #ffffff);
  border-bottom: 1px solid var(--c-border, #e2e8f0);
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);
  position: sticky;
  top: 0;
  z-index: 100;
}

.nav-container {
  max-width: 1600px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  padding: 0 2rem;
  height: 70px;
}

.nav-container > .nav-tabs {
  margin-left: auto;
  margin-right: 1rem;
}

.nav-container > .language-switcher,
.nav-container > .theme-toggle {
  margin-right: 1rem;
}

.logo {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
}

.logo h1 {
  font-size: 1.375rem;
  font-weight: 700;
  color: var(--c-text, #0f172a);
  letter-spacing: -0.025em;
}

.subtitle {
  font-size: 0.813rem;
  color: var(--c-text-muted, #64748b);
  font-weight: 400;
  padding-left: 0.75rem;
  border-left: 1px solid var(--c-border, #e2e8f0);
}

.nav-tabs {
  display: flex;
  gap: 0.25rem;
}

.nav-tabs a {
  padding: 0.625rem 1.25rem;
  color: var(--c-text-muted, #64748b);
  text-decoration: none;
  font-weight: 500;
  font-size: 0.938rem;
  border-radius: 6px;
  transition: all 0.2s ease;
  position: relative;
}

.nav-tabs a:hover {
  color: var(--c-text, #0f172a);
  background: var(--c-subtle, #f1f5f9);
}

.nav-tabs a.active {
  color: var(--c-accent-text, #2563eb);
  background: var(--c-blue-tint, #eff6ff);
}

.nav-tabs a.active::after {
  content: '';
  position: absolute;
  bottom: -1px;
  left: 0;
  right: 0;
  height: 2px;
  background: #2563eb;
}

.main-content {
  flex: 1;
  max-width: 1600px;
  width: 100%;
  margin: 0 auto;
  padding: 1.5rem 2rem;
}

.page-header {
  margin-bottom: 1.5rem;
}

.page-header h2 {
  font-size: 1.875rem;
  font-weight: 700;
  color: var(--c-text, #0f172a);
  margin-bottom: 0.375rem;
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--c-text-muted, #64748b);
  font-size: 0.938rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 1.25rem;
  margin-bottom: 1.5rem;
}

.stat-card {
  background: var(--c-surface, white);
  padding: 1.25rem;
  border-radius: 10px;
  border: 1px solid var(--c-border, #e2e8f0);
  transition: all 0.2s ease;
}

.stat-card:hover {
  border-color: var(--c-border-strong, #cbd5e1);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
}

.stat-label {
  color: var(--c-text-muted, #64748b);
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 0.625rem;
}

.stat-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: var(--c-text, #0f172a);
  letter-spacing: -0.025em;
}

.stat-card.warning .stat-value {
  color: var(--c-orange-strong-text, #ea580c);
}

.stat-card.success .stat-value {
  color: var(--c-green-strong-text, #059669);
}

.stat-card.danger .stat-value {
  color: var(--c-red-strong-text, #dc2626);
}

.stat-card.info .stat-value {
  color: var(--c-accent-text, #2563eb);
}

.card {
  background: var(--c-surface, white);
  border-radius: 10px;
  padding: 1.25rem;
  border: 1px solid var(--c-border, #e2e8f0);
  margin-bottom: 1.25rem;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  padding-bottom: 0.875rem;
  border-bottom: 1px solid var(--c-border, #e2e8f0);
}

.card-title {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--c-text, #0f172a);
  letter-spacing: -0.025em;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--c-page, #f8fafc);
  border-top: 1px solid var(--c-border, #e2e8f0);
  border-bottom: 1px solid var(--c-border, #e2e8f0);
}

th {
  text-align: left;
  padding: 0.5rem 0.75rem;
  font-weight: 600;
  color: var(--c-text-soft, #475569);
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: 0.5rem 0.75rem;
  border-top: 1px solid var(--c-subtle, #f1f5f9);
  color: var(--c-text-body, #334155);
  font-size: 0.875rem;
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--c-page, #f8fafc);
}

.badge {
  display: inline-block;
  padding: 0.313rem 0.75rem;
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success {
  background: var(--c-green-bg, #d1fae5);
  color: var(--c-green-text, #065f46);
}

.badge.warning {
  background: var(--c-orange-bg, #fed7aa);
  color: var(--c-orange-text, #92400e);
}

.badge.danger {
  background: var(--c-red-bg, #fecaca);
  color: var(--c-red-text, #991b1b);
}

.badge.info {
  background: var(--c-blue-bg, #dbeafe);
  color: var(--c-blue-text, #1e40af);
}

.badge.increasing {
  background: var(--c-green-bg, #d1fae5);
  color: var(--c-green-text, #065f46);
}

.badge.decreasing {
  background: var(--c-red-bg, #fecaca);
  color: var(--c-red-text, #991b1b);
}

.badge.stable {
  background: var(--c-indigo-bg, #e0e7ff);
  color: var(--c-indigo-text, #3730a3);
}

.badge.high {
  background: var(--c-red-bg, #fecaca);
  color: var(--c-red-text, #991b1b);
}

.badge.medium {
  background: var(--c-orange-bg, #fed7aa);
  color: var(--c-orange-text, #92400e);
}

.badge.low {
  background: var(--c-blue-bg, #dbeafe);
  color: var(--c-blue-text, #1e40af);
}

.loading {
  text-align: center;
  padding: 3rem;
  color: var(--c-text-muted, #64748b);
  font-size: 0.938rem;
}

.error {
  background: var(--c-red-tint, #fef2f2);
  border: 1px solid var(--c-red-border, #fecaca);
  color: var(--c-red-text, #991b1b);
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
  font-size: 0.938rem;
}
</style>
