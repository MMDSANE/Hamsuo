import api from '../api/client';

// هر مسافر برای هر سفر فقط یک‌بار؛ تکراری را Backend رد می‌کند
export const rateDriver = (tripId, rating, comment = '') =>
  api.post('/api/trust/rate/', {trip_id: tripId, rating, comment}).then((r) => r.data);
