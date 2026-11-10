import api from '../api/client';

// Body نمی‌خواهد؛ مبلغ همین مسافر را سرور از TripPassenger.fare می‌خواند
export const startPayment = (tripId) =>
  api.post(`/api/settlement/trips/${tripId}/payment/`, {}).then((r) => r.data);
// → { payment_id, authority, payment_url }