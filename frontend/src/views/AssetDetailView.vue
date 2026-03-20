<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getAsset, getAssetAudit, toggleAsset, decommissionAsset, deleteAsset } from '../api/index.js'
import StatusBadge from '../components/StatusBadge.vue'
import ConfirmModal from '../components/ConfirmModal.vue'
import { useToast } from '../composables/useToast.js'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const asset = ref(null)
const auditLogs = ref([])
const loading = ref(true)
const error = ref(null)

const showDeleteModal = ref(false)
const showDecommissionModal = ref(false)

const loadAsset = async () => {
  loading.value = true
  try {
    asset.value = await getAsset(route.params.id)
    const audit = await getAssetAudit(route.params.id)
    auditLogs.value = audit.audit_logs
  } catch (err) {
    error.value = err.response?.status === 404 ? 'Asset not found.' : 'Failed to load asset.'
  } finally {
    loading.value = false
  }
}

const handleToggle = async () => {
  try {
    await toggleAsset(asset.value.id)
    toast.success(`"${asset.value.name}" status toggled.`)
    loadAsset()
  } catch (err) {
    toast.error(err.response?.data?.error || 'Failed to toggle status.')
  }
}

const confirmDecommission = async () => {
  showDecommissionModal.value = false
  try {
    await decommissionAsset(asset.value.id)
    toast.warning(`"${asset.value.name}" has been decommissioned.`)
    loadAsset()
  } catch (err) {
    toast.error(err.response?.data?.error || 'Failed to decommission asset.')
  }
}

const confirmDelete = async () => {
  showDeleteModal.value = false
  try {
    await deleteAsset(asset.value.id)
    toast.success(`"${asset.value.name}" deleted.`)
    router.push('/assets')
  } catch (err) {
    toast.error(err.response?.data?.error || 'Failed to delete asset.')
  }
}

const formatDate = (iso) => {
  if (!iso) return 'Never'
  return new Date(iso).toLocaleString()
}

onMounted(loadAsset)
</script>

<template>
  <div>
    <div class="mb-3">
      <router-link to="/assets" class="text-muted text-decoration-none small">
        <i class="bi bi-arrow-left me-1"></i>Back to Assets
      </router-link>
    </div>

    <div v-if="loading" class="text-center py-5 text-muted">
      <div class="spinner-border spinner-border-sm me-2"></div>
      Loading…
    </div>

    <div v-else-if="error" class="alert alert-danger">{{ error }}</div>

    <div v-else-if="asset">
      <div class="d-flex align-items-start mb-4 gap-3">
        <div class="flex-grow-1">
          <h1 class="h3 mb-1">{{ asset.name }}</h1>
          <p class="text-muted mb-0">{{ asset.serial_number || 'No serial number recorded' }}</p>
        </div>
        <StatusBadge :status="asset.status" />
      </div>

      <div class="row g-3 mb-4">
        <div class="col-md-6">
          <div class="card h-100">
            <div class="card-header fw-semibold">Details</div>
            <ul class="list-group list-group-flush">
              <li class="list-group-item d-flex justify-content-between">
                <span class="text-muted">Type</span>
                <span class="text-capitalize">{{ asset.asset_type }}</span>
              </li>
              <li class="list-group-item d-flex justify-content-between">
                <span class="text-muted">Client</span>
                <router-link :to="`/clients/${asset.client_id}`">{{ asset.client_name }}</router-link>
              </li>
              <li class="list-group-item d-flex justify-content-between">
                <span class="text-muted">Assigned To</span>
                <span>{{ asset.assigned_to || '—' }}</span>
              </li>
              <li class="list-group-item d-flex justify-content-between">
                <span class="text-muted">Last Seen</span>
                <span>{{ formatDate(asset.last_seen) }}</span>
              </li>
              <li class="list-group-item d-flex justify-content-between">
                <span class="text-muted">Added</span>
                <span>{{ formatDate(asset.created_at) }}</span>
              </li>
            </ul>
          </div>
        </div>

        <div class="col-md-6">
          <div class="card h-100">
            <div class="card-header fw-semibold">Notes</div>
            <div class="card-body">
              <p class="mb-0 text-muted" style="white-space: pre-wrap">
                {{ asset.notes || 'No notes recorded.' }}
              </p>
            </div>
          </div>
        </div>
      </div>

      <!-- Audit Log -->
      <div class="card mb-4">
        <div class="card-header fw-semibold">Audit Log</div>
        <div v-if="auditLogs.length === 0" class="card-body text-muted">
          No status changes recorded yet.
        </div>
        <ul v-else class="list-group list-group-flush">
          <li v-for="log in auditLogs" :key="log.id" class="list-group-item d-flex justify-content-between align-items-center">
            <div>
              <span class="text-capitalize">{{ log.previous_status }}</span>
              <i class="bi bi-arrow-right mx-1"></i>
              <span class="text-capitalize">{{ log.new_status }}</span>
              <small class="text-muted ms-2">from {{ log.requester_ip }}</small>
            </div>
            <small class="text-muted">{{ formatDate(log.timestamp) }}</small>
          </li>
        </ul>
      </div>

      <div class="d-flex gap-2 flex-wrap">
        <button
          v-if="asset.status !== 'retired'"
          class="btn btn-outline-warning"
          @click="handleToggle"
        >
          <i class="bi bi-arrow-repeat me-1"></i>
          {{ asset.status === 'active' ? 'Mark Inactive' : 'Mark Active' }}
        </button>
        <button
          v-if="asset.status !== 'retired'"
          class="btn btn-outline-secondary"
          @click="showDecommissionModal = true"
        >
          <i class="bi bi-archive me-1"></i>Decommission
        </button>
        <button class="btn btn-outline-danger ms-auto" @click="showDeleteModal = true">
          <i class="bi bi-trash me-1"></i>Delete Asset
        </button>
      </div>

      <ConfirmModal
        :show="showDecommissionModal"
        title="Decommission Asset"
        message="Mark this asset as retired? This should only be done when the device is being removed from service."
        confirm-text="Decommission"
        confirm-variant="warning"
        @confirm="confirmDecommission"
        @cancel="showDecommissionModal = false"
      />

      <ConfirmModal
        :show="showDeleteModal"
        title="Delete Asset"
        :message="`Permanently delete &quot;${asset.name}&quot;? This cannot be undone.`"
        confirm-text="Delete"
        @confirm="confirmDelete"
        @cancel="showDeleteModal = false"
      />
    </div>
  </div>
</template>
