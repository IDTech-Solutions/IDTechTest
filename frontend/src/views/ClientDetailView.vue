<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getClient, deleteClient } from '../api/index.js'
import StatusBadge from '../components/StatusBadge.vue'
import ConfirmModal from '../components/ConfirmModal.vue'
import { useToast } from '../composables/useToast.js'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const client = ref(null)
const loading = ref(true)
const error = ref(null)
const showDeleteModal = ref(false)

const loadClient = async () => {
  loading.value = true
  try {
    client.value = await getClient(route.params.id)
  } catch (err) {
    error.value = err.response?.status === 404 ? 'Client not found.' : 'Failed to load client.'
  } finally {
    loading.value = false
  }
}

const confirmDelete = async () => {
  showDeleteModal.value = false
  try {
    await deleteClient(client.value.id)
    toast.success(`"${client.value.name}" deleted.`)
    router.push('/clients')
  } catch (err) {
    toast.error(err.response?.data?.error || 'Could not delete client.')
  }
}

const formatDate = (iso) => {
  if (!iso) return 'N/A'
  return new Date(iso).toLocaleString()
}

onMounted(loadClient)
</script>

<template>
  <div>
    <div class="mb-3">
      <router-link to="/clients" class="text-muted text-decoration-none small">
        <i class="bi bi-arrow-left me-1"></i>Back to Clients
      </router-link>
    </div>

    <div v-if="loading" class="text-center py-5 text-muted">
      <div class="spinner-border spinner-border-sm me-2"></div>
      Loading…
    </div>

    <div v-else-if="error" class="alert alert-danger">{{ error }}</div>

    <div v-else-if="client">
      <div class="d-flex align-items-start mb-4 gap-3">
        <div class="flex-grow-1">
          <h1 class="h3 mb-1">
            <i class="bi bi-building me-2 text-muted"></i>{{ client.name }}
          </h1>
        </div>
        <button class="btn btn-outline-danger" @click="showDeleteModal = true">
          <i class="bi bi-trash me-1"></i>Delete
        </button>
      </div>

      <ConfirmModal
        :show="showDeleteModal"
        title="Delete Client"
        :message="`Delete &quot;${client.name}&quot;?`"
        confirm-text="Delete"
        @confirm="confirmDelete"
        @cancel="showDeleteModal = false"
      />

      <div class="row g-3 mb-4">
        <div class="col-md-6">
          <div class="card h-100">
            <div class="card-header fw-semibold">Contact Info</div>
            <ul class="list-group list-group-flush">
              <li class="list-group-item d-flex justify-content-between">
                <span class="text-muted">Email</span>
                <span>{{ client.contact_email || '—' }}</span>
              </li>
              <li class="list-group-item d-flex justify-content-between">
                <span class="text-muted">Phone</span>
                <span>{{ client.phone || '—' }}</span>
              </li>
              <li class="list-group-item d-flex justify-content-between">
                <span class="text-muted">Created</span>
                <span>{{ formatDate(client.created_at) }}</span>
              </li>
            </ul>
          </div>
        </div>

        <div class="col-md-6">
          <div class="card h-100">
            <div class="card-header fw-semibold">
              Assets
              <span class="badge bg-primary ms-2">{{ client.assets?.length || 0 }}</span>
            </div>
            <div v-if="!client.assets || client.assets.length === 0" class="card-body text-muted">
              No assets assigned.
            </div>
            <ul v-else class="list-group list-group-flush">
              <li v-for="asset in client.assets" :key="asset.id"
                class="list-group-item d-flex justify-content-between align-items-center">
                <router-link :to="`/assets/${asset.id}`" class="text-decoration-none">
                  {{ asset.name }}
                </router-link>
                <StatusBadge :status="asset.status" />
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
