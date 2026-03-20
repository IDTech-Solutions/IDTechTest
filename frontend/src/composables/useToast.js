import { ref } from 'vue'

const toasts = ref([])
let nextId = 0

export function useToast() {
  const addToast = (message, variant = 'success', duration = 3000) => {
    const id = nextId++
    toasts.value.push({ id, message, variant })
    setTimeout(() => {
      toasts.value = toasts.value.filter((t) => t.id !== id)
    }, duration)
  }

  const success = (message) => addToast(message, 'success')
  const error = (message) => addToast(message, 'danger', 5000)
  const warning = (message) => addToast(message, 'warning', 4000)

  return { toasts, success, error, warning }
}
