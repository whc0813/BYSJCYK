import axios from 'axios'
import { ElMessage } from 'element-plus'

const http = axios.create({
  baseURL: '/api',
  timeout: 60000,
})

http.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const msg = err.response?.data?.detail || err.message || '请求失败'
    ElMessage.error(msg)
    return Promise.reject(err)
  }
)

export const paperApi = {
  upload: (formData, onProgress) =>
    http.post('/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: onProgress,
    }),
  getStatus: (id) => http.get(`/paper/${id}`),
  list: () => http.get('/papers'),
  delete: (id) => http.delete(`/paper/${id}`),
  reparse: (id) => http.post(`/paper/${id}/reparse`),
  getRawText: (id) => http.get(`/paper/${id}/rawtext`),
}

export const summaryApi = {
  get: (id) => http.get(`/summary/${id}`),
}

export const chatApi = {
  createSession: (paperId, name) =>
    http.post('/chat/session', { paper_id: paperId, session_name: name }),
  getSessions: (paperId) => http.get(`/chat/sessions/${paperId}`),
  getHistory: (sessionId) => http.get(`/chat/history/${sessionId}`),
  deleteSession: (sessionId) => http.delete(`/chat/session/${sessionId}`),
}

export const recApi = {
  generate: (paperId) => http.post(`/recommendations/${paperId}`),
  get: (paperId) => http.get(`/recommendations/${paperId}`),
  clear: (paperId) => http.delete(`/recommendations/${paperId}`),
}

export default http
