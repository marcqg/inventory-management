<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budgetLabel') }}: {{ money(budget) }}</h3>
        </div>
        <input
          v-model.number="budget"
          type="range"
          class="budget-slider"
          min="0"
          :max="maxBudget"
          :step="BUDGET_STEP"
          :aria-label="t('restocking.budgetLabel')"
          :style="{ '--fill': sliderFill + '%' }"
        />
        <div class="slider-scale">
          <span>{{ money(0) }}</span>
          <span>{{ money(maxBudget) }}</span>
        </div>
        <p class="hint">{{ t('restocking.budgetHint') }}</p>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.stats.budget') }}</div>
          <div class="stat-value">{{ money(budget) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.stats.selectedTotal') }}</div>
          <div class="stat-value">{{ money(selectedTotal) }}</div>
        </div>
        <div :class="['stat-card', remaining < 0 ? 'danger' : 'success']">
          <div class="stat-label">{{ t('restocking.stats.remaining') }}</div>
          <div class="stat-value">{{ money(remaining) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.stats.longestLeadTime') }}</div>
          <div class="stat-value">{{ longestLeadTime === null ? '-' : t('restocking.days', { count: longestLeadTime }) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.tableTitle') }}</h3>
        </div>
        <div v-if="rows.length === 0" class="empty">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th class="col-check"></th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.onHand') }}</th>
                <th class="num">{{ t('restocking.table.forecast') }}</th>
                <th class="num">{{ t('restocking.table.shortage') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in rows" :key="row.item_sku" :class="{ 'row-selected': row.selected }">
                <td class="col-check">
                  <input
                    v-model="row.selected"
                    type="checkbox"
                    :aria-label="t('restocking.table.include')"
                    @change="submitResult = null"
                  />
                </td>
                <td>
                  <strong>{{ row.item_sku }}</strong>
                  <div class="item-name">{{ translateProductName(row.item_name) }}</div>
                </td>
                <td>
                  <span :class="['badge', row.trend]">{{ t(`trends.${row.trend}`) }}</span>
                </td>
                <td class="num">{{ row.quantity_on_hand }}</td>
                <td class="num">{{ row.forecasted_demand }}</td>
                <td class="num" :class="{ 'shortage-text': row.shortage > 0 }">{{ row.shortage }}</td>
                <td class="num">
                  <input
                    v-model.number="row.quantity"
                    type="number"
                    min="1"
                    step="1"
                    :class="['qty-input', { invalid: row.selected && !isValidQty(row.quantity) }]"
                    :aria-label="t('restocking.table.quantity')"
                    @input="submitResult = null"
                  />
                </td>
                <td class="num">{{ unitMoney(row.unit_cost) }}</td>
                <td class="num">{{ isValidQty(row.quantity) ? money(row.quantity * row.unit_cost) : '-' }}</td>
                <td class="num">{{ t('restocking.days', { count: row.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="submit-bar">
        <button
          type="button"
          class="place-order-btn"
          :disabled="!canSubmit"
          @click="placeOrder"
        >
          {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
        </button>
        <span v-if="blockReason && !submitting" class="reason">{{ blockReason }}</span>
      </div>

      <div v-if="submitError" class="error">{{ submitError }}</div>
      <div v-if="submitResult" class="success-box">
        <strong>{{ t('restocking.success.title', { orderNumber: submitResult.order_number }) }}</strong>
        <div>
          {{ t('restocking.success.details', {
            leadTime: submitResult.lead_time_days,
            date: formatDate(submitResult.expected_delivery)
          }) }}
        </div>
        <router-link to="/orders">{{ t('restocking.success.viewOrders') }}</router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals, convertAmount } from '../utils/currency'

const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

// Budget is always held in USD; conversion happens only for display.
const BUDGET_STEP = 100

const loading = ref(true)
const error = ref(null)
const forecasts = ref([])
const budget = ref(0)
// One editable row per forecast item: { ...forecast, shortage, coverage, selected, quantity }
const rows = ref([])
const submitting = ref(false)
const submitError = ref(null)
const submitResult = ref(null)

const money = (usd) => formatCurrency(usd, currentCurrency.value)
// Unit costs are fractional (e.g. $24.50); formatCurrency rounds to whole dollars, which would
// make "unit cost x quantity" look wrong against the line total, so show cents for unit prices.
const unitMoney = (usd) => formatCurrencyWithDecimals(usd, currentCurrency.value, 2)

const formatDate = (dateString) => {
  const d = new Date(dateString)
  if (isNaN(d.getTime())) return dateString
  return d.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
    year: 'numeric', month: 'short', day: 'numeric'
  })
}

const isValidQty = (q) => Number.isInteger(q) && q >= 1

// Round to cents to avoid floating point noise in sums/comparisons.
const roundCents = (n) => Math.round(n * 100) / 100

// Static per-item metrics derived from the forecast data (independent of the budget).
const items = computed(() =>
  forecasts.value
    .filter(f => f && f.item_sku && f.forecasted_demand > 0 && f.unit_cost >= 0)
    .map(f => {
      const onHand = Number(f.quantity_on_hand) || 0
      return {
        ...f,
        quantity_on_hand: onHand,
        shortage: Math.max(f.forecasted_demand - onHand, 0),
        // forecasted_demand > 0 is guaranteed by the filter above, so no division by zero
        coverage: onHand / f.forecasted_demand
      }
    })
)

// Slider max: cost of covering every shortage, rounded up to the next step.
const maxBudget = computed(() => {
  const total = items.value.reduce((sum, i) => sum + i.shortage * i.unit_cost, 0)
  return Math.max(Math.ceil(total / BUDGET_STEP) * BUDGET_STEP, BUDGET_STEP)
})

const sliderFill = computed(() => (maxBudget.value ? (budget.value / maxBudget.value) * 100 : 0))

// Priority-ranked greedy recommendation: lowest coverage first; include an item
// (full shortage) only if it fits in the remaining budget, otherwise skip it and
// keep going since later (cheaper) items may still fit.
const recommendation = computed(() => {
  const picked = new Map()
  let remainingBudget = budget.value
  const ranked = items.value
    .filter(i => i.shortage > 0)
    .sort((a, b) => a.coverage - b.coverage)
  for (const item of ranked) {
    const cost = item.shortage * item.unit_cost
    if (cost <= remainingBudget) {
      picked.set(item.item_sku, item.shortage)
      remainingBudget = roundCents(remainingBudget - cost)
    }
  }
  return picked
})

// Rebuild the editable rows from the recommendation. Called only when the budget
// or the underlying data changes, so unrelated re-renders never wipe user edits.
const resetRows = () => {
  rows.value = items.value.map(item => {
    const qty = recommendation.value.get(item.item_sku)
    return {
      ...item,
      selected: qty !== undefined,
      // Non-recommended rows get a default quantity so they can be added manually.
      quantity: qty !== undefined ? qty : Math.max(item.shortage, 1)
    }
  })
  submitResult.value = null
}

watch(budget, resetRows)

const checkedRows = computed(() => rows.value.filter(r => r.selected))
const selectedTotal = computed(() =>
  roundCents(checkedRows.value.reduce(
    (sum, r) => sum + (isValidQty(r.quantity) ? r.quantity * r.unit_cost : 0), 0))
)
const remaining = computed(() => roundCents(budget.value - selectedTotal.value))
const longestLeadTime = computed(() =>
  checkedRows.value.length ? Math.max(...checkedRows.value.map(r => r.lead_time_days)) : null
)

// Why the order cannot be placed right now (null when it can).
const blockReason = computed(() => {
  if (checkedRows.value.length === 0) return t('restocking.reasons.nothingSelected')
  if (checkedRows.value.some(r => !isValidQty(r.quantity))) return t('restocking.reasons.invalidQuantity')
  if (selectedTotal.value > budget.value) {
    return t('restocking.reasons.overBudget', { amount: money(selectedTotal.value - budget.value) })
  }
  return null
})
const canSubmit = computed(() => !blockReason.value && !submitting.value)

const placeOrder = async () => {
  // Guard against double submits (button is disabled too, but be defensive).
  if (!canSubmit.value) return
  submitting.value = true
  submitError.value = null
  submitResult.value = null
  try {
    submitResult.value = await api.createRestockOrder({
      budget: budget.value,
      items: checkedRows.value.map(r => ({ item_sku: r.item_sku, quantity: r.quantity }))
    })
  } catch (err) {
    const detail = err.response?.data?.detail
    // FastAPI validation errors can be arrays of objects; fall back to a generic message.
    submitError.value = typeof detail === 'string' ? detail : t('restocking.submitFailed')
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  try {
    forecasts.value = await api.getDemandForecasts()
    // Start at roughly half of the full-coverage budget so the ranking is visible.
    budget.value = Math.round(maxBudget.value / 2 / BUDGET_STEP) * BUDGET_STEP
    resetRows()
  } catch (err) {
    error.value = t('restocking.loadFailed') + ': ' + err.message
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.budget-card { padding-bottom: 1rem; }
.budget-slider {
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: 8px;
  border-radius: 4px;
  outline: none;
  cursor: pointer;
  /* --fill paints the filled (left) portion of the track blue */
  background: linear-gradient(to right, #3b82f6 var(--fill), var(--c-border, #e2e8f0) var(--fill));
}
.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 20px; height: 20px; border-radius: 50%;
  background: var(--c-surface, white); border: 2px solid #3b82f6;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.2);
}
.budget-slider::-moz-range-thumb {
  width: 16px; height: 16px; border-radius: 50%;
  background: var(--c-surface, white); border: 2px solid #3b82f6;
}
.budget-slider:focus-visible { box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.3); }
.slider-scale {
  display: flex; justify-content: space-between;
  margin-top: 0.5rem; font-size: 0.813rem; color: var(--c-text-muted, #64748b);
}
.hint { margin: 0.5rem 0 0; font-size: 0.813rem; color: var(--c-text-muted, #64748b); }
.num { text-align: right; }
.col-check { width: 40px; }
.item-name { font-size: 0.813rem; color: var(--c-text-muted, #64748b); }
.shortage-text { color: var(--c-orange-strong-text, #ea580c); font-weight: 600; }
.row-selected { background: var(--c-page, #f8fafc); }
.qty-input {
  width: 80px; padding: 0.375rem 0.5rem; text-align: right;
  border: 1px solid var(--c-border-strong, #cbd5e1); border-radius: 6px; color: var(--c-text, #0f172a); font-size: 0.875rem;
}
.qty-input:focus { outline: none; border-color: #3b82f6; box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.2); }
.qty-input.invalid { border-color: #dc2626; background: var(--c-red-tint, #fef2f2); }
.empty { padding: 2rem; text-align: center; color: var(--c-text-muted, #64748b); }
.submit-bar { display: flex; align-items: center; gap: 1rem; margin: 1.5rem 0 1rem; }
.place-order-btn {
  padding: 0.75rem 1.75rem; background: #3b82f6; color: white; border: none;
  border-radius: 8px; font-weight: 600; font-size: 0.938rem; cursor: pointer;
  transition: background 0.2s ease;
}
.place-order-btn:hover:not(:disabled) { background: #2563eb; }
.place-order-btn:disabled { opacity: 0.5; cursor: not-allowed; }
.reason { font-size: 0.875rem; color: var(--c-text-muted, #64748b); }
.success-box {
  background: var(--c-green-tint, #ecfdf5); border: 1px solid var(--c-green-border, #a7f3d0); color: var(--c-green-text, #065f46);
  padding: 1rem; border-radius: 8px; font-size: 0.938rem;
  display: flex; flex-direction: column; gap: 0.375rem;
}
.success-box a { color: var(--c-accent-text, #2563eb); font-weight: 500; }
</style>
