import { ref, computed } from 'vue'

const STORAGE_KEY = 'app-theme'
const VALID = ['light', 'dark']

// localStorage can throw (private mode, blocked storage), so always guard it
const readStored = () => {
  try {
    const v = localStorage.getItem(STORAGE_KEY)
    return VALID.includes(v) ? v : null
  } catch {
    return null
  }
}

const writeStored = (value) => {
  try {
    localStorage.setItem(STORAGE_KEY, value)
  } catch {
    // Ignore: the theme still applies for this session
  }
}

const mediaQuery =
  typeof window !== 'undefined' && window.matchMedia
    ? window.matchMedia('(prefers-color-scheme: dark)')
    : null

const systemTheme = () => (mediaQuery && mediaQuery.matches ? 'dark' : 'light')

// Whether the user picked a theme explicitly (persisted choice)
let hasExplicitChoice = readStored() !== null

const theme = ref(readStored() || systemTheme())

// CSS tokens in App.vue switch on <html data-theme="...">
const applyTheme = (value) => {
  document.documentElement.dataset.theme = value
}

applyTheme(theme.value)

// Follow OS changes only until the user has chosen explicitly; after that the
// stored choice wins, otherwise an OS switch would override the user's pick.
if (mediaQuery) {
  const onSystemChange = () => {
    if (hasExplicitChoice) return
    theme.value = systemTheme()
    applyTheme(theme.value)
  }
  if (mediaQuery.addEventListener) {
    mediaQuery.addEventListener('change', onSystemChange)
  } else if (mediaQuery.addListener) {
    // Older Safari
    mediaQuery.addListener(onSystemChange)
  }
}

export function useTheme() {
  const isDark = computed(() => theme.value === 'dark')

  const toggleTheme = () => {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
    hasExplicitChoice = true
    writeStored(theme.value)
    applyTheme(theme.value)
  }

  return {
    theme,
    isDark,
    toggleTheme
  }
}
