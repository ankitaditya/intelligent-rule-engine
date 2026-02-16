import toast from 'react-hot-toast'

export type NotificationType = 'success' | 'error' | 'warning' | 'info'

interface UseNotificationReturn {
  success: (message: string) => void
  error: (message: string) => void
  warning: (message: string) => void
  info: (message: string) => void
  loading: (message: string) => string
  dismiss: (toastId: string) => void
}

export function useNotification(): UseNotificationReturn {
  return {
    success: (message: string) => {
      toast.success(message, {
        duration: 4000,
        position: 'bottom-right',
      })
    },
    
    error: (message: string) => {
      toast.error(message, {
        duration: 5000,
        position: 'bottom-right',
      })
    },
    
    warning: (message: string) => {
      toast(message, {
        icon: '⚠️',
        duration: 4000,
        position: 'bottom-right',
      })
    },
    
    info: (message: string) => {
      toast(message, {
        icon: 'ℹ️',
        duration: 3000,
        position: 'bottom-right',
      })
    },
    
    loading: (message: string) => {
      return toast.loading(message, {
        position: 'bottom-right',
      })
    },
    
    dismiss: (toastId: string) => {
      toast.dismiss(toastId)
    },
  }
}
