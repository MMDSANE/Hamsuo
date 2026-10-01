import api from '../api/client';

export const applyForDriver = (body) =>
  api.post('/api/accounts/driver/apply/', body).then((r) => r.data);

export const farePreview = (origin, destination) =>
  api.post('/api/settlement/fare-preview/', { origin, destination }).then((r) => r.data);

export const createIntent = (body) =>
  api.post('/api/intent/create/', body).then((r) => r.data);

export const getMyIntent = () => api.get('/api/intent/me/').then((r) => r.data);

export const cancelIntent = () => api.post('/api/intent/cancel/', {}).then((r) => r.data);