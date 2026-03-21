<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getAssets, toggleAsset, deleteAsset } from '../api/index.js'
import AssetTable from '../components/AssetTable.vue'
import ConfirmModal from '../components/ConfirmModal.vue'
import { useToast } from '../composables/useToast.js'

const route = useRoute()
const router = useRouter()
const toast = useToast()

const assets = ref([])
const total = ref(0)
const currentPage = ref(Number(route.query.page) || 1)
const totalPages = ref(1)
const search = ref(route.query.search || '')
const filterType = ref(route.query.type || '')
const filterStatus = ref(route.query.status || '')
const loading = ref(false)
const error = ref(null)

const showDeleteModal = ref(false)
const assetToDelete = ref(null)

const formatDate = (dateStr) => dateStr ? dateStr.split('T')[0] : 'Never'

let debounceTimer = null
const debouncedFetch = () => {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => {
    currentPage.value = 1
    fetchAssets()
  }, 300)
}

const updateQuery = () => {
  const query = {}
  if (search.value) query.search = search.value
  if (filterType.value) query.type = filterType.value
  if (filterStatus.value) query.status = filterStatus.value
  if (currentPage.value > 1) query.page = currentPage.value
  router.replace({ query })
}

const fetchAssets = async () => {
  loading.value = true
  error.value = null
  updateQuery()
  try {
    const data = await getAssets({
      search: search.value,
      page: currentPage.value,
      type: filterType.value,
      status: filterStatus.value,
    })
    assets.value = data.assets.map((a) => ({
      ...a,
      last_seen_formatted: formatDate(a.last_seen),
    }))
    total.value = data.total
    totalPages.value = data.pages
  } catch (err) {
    error.value = 'Failed to load assets. Is the backend running?'
    console.error(err)
  } finally {
    loading.value = false
  }
}

const handleToggle = async (asset) => {
  try {
    await toggleAsset(asset.id)
    toast.success(`"${asset.name}" status toggled.`)
    fetchAssets()
  } catch (err) {
    toast.error(err.response?.data?.error || 'Failed to toggle status.')
  }
}

const promptDelete = (asset) => {
  assetToDelete.value = asset
  showDeleteModal.value = true
}

const confirmDelete = async () => {
  const asset = assetToDelete.value
  showDeleteModal.value = false
  try {
    await deleteAsset(asset.id)
    toast.success(`"${asset.name}" deleted.`)
    fetchAssets()
  } catch (err) {
    toast.error(err.response?.data?.error || 'Failed to delete asset.')
  }
}

const goToPage = (page) => {
  if (page < 1 || page > totalPages.value) return
  currentPage.value = page
  fetchAssets()
}

watch(search, debouncedFetch)

watch([filterType, filterStatus], () => {
  currentPage.value = 1
  fetchAssets()
})

onMounted(fetchAssets)
</script>

<template>
  <div>
    <div class="d-flex align-items-center mb-4">
      <div>
        <h1 class="h3 mb-0">Assets</h1>
        <p class="text-muted mb-0">{{ total }} total asset{{ total !== 1 ? 's' : '' }}</p>
      </div>
      <div class="ms-auto d-flex gap-2">
        <a :href="`/api/assets/export?search=${search}&type=${filterType}&status=${filterStatus}`"
          class="btn btn-outline-secondary">
          <i class="bi bi-download me-1"></i>Export CSV
        </a>
        <router-link to="/assets/new" class="btn btn-primary">
          <i class="bi bi-plus-lg me-1"></i>Add Asset
        </router-link>
      </div>
    </div>

    <!-- Search -->
    <div class="card mb-3">
      <div class="card-body py-2">
        <div class="row g-2 align-items-center">
          <div class="col">
            <div class="input-group">
              <span class="input-group-text bg-transparent border-end-0">
                <i class="bi bi-search text-muted"></i>
              </span>
              <input v-model="search" type="text" class="form-control border-start-0 ps-0"
                placeholder="Search assets…" />
            </div>
          </div>
          <div class="col-auto">
            <select v-model="filterType" class="form-select">
              <option value="">All Types</option>
              <option value="workstation">Workstation</option>
              <option value="server">Server</option>
              <option value="network">Network</option>
              <option value="peripheral">Peripheral</option>
            </select>
          </div>
          <div class="col-auto">
            <select v-model="filterStatus" class="form-select">
              <option value="">All Statuses</option>
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
              <option value="retired">Retired</option>
            </select>
          </div>
        </div>
      </div>
    </div>

    <!-- Error -->
    <div v-if="error" class="alert alert-danger">{{ error }}</div>

    <!-- Loading -->
    <div v-if="loading" class="text-center py-5 text-muted">
      <div class="spinner-border spinner-border-sm me-2"></div>
      Loading…
    </div>

    <!-- Table -->
    <div v-else class="card">
      <div class="card-body p-0">
        <AssetTable :assets="assets" @toggle="handleToggle" @delete="promptDelete" />
      </div>
    </div>

    <ConfirmModal
      :show="showDeleteModal"
      title="Delete Asset"
      :message="`Permanently delete &quot;${assetToDelete?.name}&quot;? This cannot be undone.`"
      confirm-text="Delete"
      @confirm="confirmDelete"
      @cancel="showDeleteModal = false"
    />

    <!-- Pagination -->
    <nav v-if="totalPages > 1" class="mt-3" aria-label="Asset pages">
      <ul class="pagination justify-content-center mb-0">
        <li class="page-item" :class="{ disabled: currentPage === 1 }">
          <button class="page-link" @click="goToPage(currentPage - 1)">
            <i class="bi bi-chevron-left"></i>
          </button>
        </li>
        <li v-for="p in totalPages" :key="p" class="page-item" :class="{ active: p === currentPage }">
          <button class="page-link" @click="goToPage(p)">{{ p }}</button>
        </li>
        <li class="page-item" :class="{ disabled: currentPage === totalPages }">
          <button class="page-link" @click="goToPage(currentPage + 1)">
            <i class="bi bi-chevron-right"></i>
          </button>
        </li>
      </ul>
    </nav>
  </div>
</template>
