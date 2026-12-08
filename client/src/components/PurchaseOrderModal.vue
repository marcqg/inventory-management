<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">
              {{ mode === "view" ? "Purchase Order" : "Create Purchase Order" }}
            </h3>
            <button class="close-button" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path
                  d="M15 5L5 15M5 5L15 15"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                />
              </svg>
            </button>
          </div>

          <!-- Create mode -->
          <form
            v-if="mode === 'create'"
            class="modal-form"
            @submit.prevent="submit"
          >
            <div class="modal-body">
              <div class="item-summary">
                <div class="item-name">{{ backlogItem.item_name }}</div>
                <div class="item-sku">SKU: {{ backlogItem.item_sku }}</div>
                <div class="item-shortage">Shortage: {{ shortage }} units</div>
              </div>

              <div class="form-grid">
                <label class="form-field full">
                  <span class="info-label">Supplier Name</span>
                  <input
                    v-model="form.supplier_name"
                    type="text"
                    required
                    :disabled="submitting"
                  />
                </label>

                <label class="form-field">
                  <span class="info-label">Quantity</span>
                  <input
                    v-model.number="form.quantity"
                    type="number"
                    min="1"
                    step="1"
                    required
                    :disabled="submitting"
                  />
                </label>

                <label class="form-field">
                  <span class="info-label">Unit Cost</span>
                  <input
                    v-model.number="form.unit_cost"
                    type="number"
                    min="0"
                    step="0.01"
                    required
                    :disabled="submitting"
                  />
                </label>

                <label class="form-field full">
                  <span class="info-label">Expected Delivery Date</span>
                  <input
                    v-model="form.expected_delivery_date"
                    type="date"
                    required
                    :disabled="submitting"
                  />
                </label>

                <label class="form-field full">
                  <span class="info-label">Notes (optional)</span>
                  <textarea
                    v-model="form.notes"
                    rows="3"
                    :disabled="submitting"
                  ></textarea>
                </label>
              </div>

              <div v-if="submitError" class="error-message">
                {{ submitError }}
              </div>
            </div>

            <div class="modal-footer">
              <button type="button" class="btn-secondary" @click="close">
                Cancel
              </button>
              <button type="submit" class="btn-primary" :disabled="submitting">
                {{ submitting ? "Creating..." : "Create Purchase Order" }}
              </button>
            </div>
          </form>

          <!-- View mode -->
          <template v-else>
            <div class="modal-body">
              <div v-if="loading" class="state-message">
                Loading purchase order...
              </div>
              <div v-else-if="loadError" class="error-message">
                {{ loadError }}
              </div>
              <div v-else-if="purchaseOrder" class="info-grid">
                <div class="info-item">
                  <div class="info-label">PO ID</div>
                  <div class="info-value mono">{{ purchaseOrder.id }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Status</div>
                  <div class="info-value">
                    <span class="badge">{{ purchaseOrder.status }}</span>
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">Supplier</div>
                  <div class="info-value">
                    {{ purchaseOrder.supplier_name }}
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">Quantity</div>
                  <div class="info-value">
                    {{ purchaseOrder.quantity }} units
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">Unit Cost</div>
                  <div class="info-value">
                    {{ formatMoney(purchaseOrder.unit_cost) }}
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">Total</div>
                  <div class="info-value">
                    {{
                      formatMoney(
                        purchaseOrder.quantity * purchaseOrder.unit_cost,
                      )
                    }}
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">Expected Delivery</div>
                  <div class="info-value">
                    {{ formatDate(purchaseOrder.expected_delivery_date) }}
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">Created</div>
                  <div class="info-value">
                    {{ formatDate(purchaseOrder.created_date) }}
                  </div>
                </div>
                <div class="info-item full">
                  <div class="info-label">Notes</div>
                  <div class="info-value">
                    {{ purchaseOrder.notes || "None" }}
                  </div>
                </div>
              </div>
            </div>

            <div class="modal-footer">
              <button class="btn-secondary" @click="close">Close</button>
            </div>
          </template>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch } from "vue";
import { api } from "../api";

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  backlogItem: { type: Object, default: null },
  mode: {
    type: String,
    default: "create",
    validator: (v) => ["create", "view"].includes(v),
  },
});

const emit = defineEmits(["close", "po-created"]);

const form = ref({
  supplier_name: "",
  quantity: 1,
  unit_cost: null,
  expected_delivery_date: "",
  notes: "",
});
const submitting = ref(false);
const submitError = ref(null);

const purchaseOrder = ref(null);
const loading = ref(false);
const loadError = ref(null);

const shortage = computed(() => {
  if (!props.backlogItem) return 0;
  return (
    props.backlogItem.quantity_needed - props.backlogItem.quantity_available
  );
});

const close = () => emit("close");

const resetForm = () => {
  form.value = {
    supplier_name: "",
    // Default order quantity covers the shortage (never below 1)
    quantity: Math.max(shortage.value, 1),
    unit_cost: null,
    expected_delivery_date: "",
    notes: "",
  };
  submitError.value = null;
  submitting.value = false;
};

const loadPurchaseOrder = async () => {
  loading.value = true;
  loadError.value = null;
  purchaseOrder.value = null;
  // Capture id so a stale response from a previously opened item is ignored
  const requestedId = props.backlogItem.id;
  try {
    const po = await api.getPurchaseOrderByBacklogItem(requestedId);
    if (props.backlogItem && props.backlogItem.id === requestedId)
      purchaseOrder.value = po;
  } catch (err) {
    console.error("Failed to load purchase order:", err);
    if (props.backlogItem && props.backlogItem.id === requestedId) {
      loadError.value =
        err?.response?.status === 404
          ? "No purchase order exists for this item."
          : "Failed to load purchase order.";
    }
  } finally {
    loading.value = false;
  }
};

// Run on every open transition (and when the item/mode changes while open)
watch(
  () => [props.isOpen, props.backlogItem?.id, props.mode],
  ([open]) => {
    if (!open || !props.backlogItem) return;
    if (props.mode === "view") loadPurchaseOrder();
    else resetForm();
  },
  { immediate: true },
);

const submit = async () => {
  if (submitting.value || !props.backlogItem) return;
  submitting.value = true;
  submitError.value = null;
  try {
    const po = await api.createPurchaseOrder({
      backlog_item_id: props.backlogItem.id,
      supplier_name: form.value.supplier_name.trim(),
      quantity: form.value.quantity,
      unit_cost: form.value.unit_cost,
      expected_delivery_date: form.value.expected_delivery_date,
      notes: form.value.notes,
    });
    emit("po-created", po);
  } catch (err) {
    console.error("Failed to create purchase order:", err);
    submitError.value =
      err?.response?.data?.detail &&
      typeof err.response.data.detail === "string"
        ? err.response.data.detail
        : "Failed to create purchase order. Please try again.";
  } finally {
    submitting.value = false;
  }
};

const formatMoney = (value) => {
  const n = Number(value);
  if (!Number.isFinite(n)) return "N/A";
  return n.toLocaleString("en-US", { style: "currency", currency: "USD" });
};

const formatDate = (dateString) => {
  if (!dateString) return "N/A";
  const date = new Date(dateString);
  if (isNaN(date.getTime())) return "N/A";
  return date.toLocaleDateString("en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });
};
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 1rem;
}

.modal-container {
  background: white;
  border-radius: 12px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.15);
  max-width: 600px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.modal-form {
  display: flex;
  flex-direction: column;
  min-height: 0;
  flex: 1;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1.5rem;
  border-bottom: 1px solid #e2e8f0;
}

.modal-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
}

.close-button {
  background: none;
  border: none;
  color: #64748b;
  cursor: pointer;
  padding: 0.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  transition: all 0.15s ease;
}

.close-button:hover {
  background: #f1f5f9;
  color: #0f172a;
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 2rem;
}

.item-summary {
  padding-bottom: 1.25rem;
  border-bottom: 1px solid #e2e8f0;
  margin-bottom: 1.5rem;
}

.item-name {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 0.25rem;
}

.item-sku {
  font-size: 0.875rem;
  color: #64748b;
  font-family: "Monaco", "Courier New", monospace;
}

.item-shortage {
  margin-top: 0.5rem;
  font-size: 0.938rem;
  font-weight: 600;
  color: #dc2626;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.25rem;
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.form-field.full,
.info-item.full {
  grid-column: 1 / -1;
}

.form-field input,
.form-field textarea {
  padding: 0.625rem 0.75rem;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  font-size: 0.938rem;
  font-family: inherit;
  color: #0f172a;
  background: white;
  transition: border-color 0.15s ease;
}

.form-field input:focus,
.form-field textarea:focus {
  outline: none;
  border-color: #2563eb;
}

.form-field input:disabled,
.form-field textarea:disabled {
  background: #f8fafc;
  color: #64748b;
}

.form-field textarea {
  resize: vertical;
}

.error-message {
  margin-top: 1.25rem;
  padding: 0.75rem 1rem;
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 8px;
  color: #991b1b;
  font-size: 0.875rem;
}

.state-message {
  text-align: center;
  color: #64748b;
  padding: 1rem 0;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.5rem;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.info-label {
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
}

.info-value {
  font-size: 0.938rem;
  color: #0f172a;
  font-weight: 500;
}

.info-value.mono {
  font-family: "Monaco", "Courier New", monospace;
  color: #2563eb;
}

.badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  border-radius: 6px;
  background: #dbeafe;
  color: #1e40af;
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: capitalize;
}

.modal-footer {
  padding: 1.5rem;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}

.btn-secondary,
.btn-primary {
  padding: 0.625rem 1.25rem;
  border-radius: 8px;
  font-weight: 500;
  font-size: 0.875rem;
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary {
  background: #f1f5f9;
  border: 1px solid #e2e8f0;
  color: #334155;
}

.btn-secondary:hover {
  background: #e2e8f0;
  border-color: #cbd5e1;
}

.btn-primary {
  background: #0f172a;
  border: 1px solid #0f172a;
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background: #1e293b;
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform 0.2s ease;
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}
</style>
