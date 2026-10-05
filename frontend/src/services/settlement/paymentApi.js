import api from '../api/client';

// Body نمی‌خواهد؛ مبلغ را سرور از trip.final_fare می‌خواند
export const startPayment = (tripId) =>
  api.post(`/api/settlement/trips/${tripId}/payment/`, {}).then((r) => r.data);
// → { payment_id, authority, payment_url }