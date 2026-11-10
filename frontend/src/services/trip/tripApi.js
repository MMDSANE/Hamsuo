import api, { getErrorMessage } from '../api/client';

// 404 یعنی سفر فعالی نیست؛ خطا حساب نمی‌شود
export async function getCurrentTrip() {
  try {
    return (await api.get('/api/trip/current/')).data;
  } catch (e) {
    if (e.response?.status === 404) return null;
    throw e;
  }
}

export const startTrip = () => api.post('/api/trip/start/', {}).then((r) => r.data);
export const completeTrip = () => api.post('/api/trip/complete/', {}).then((r) => r.data);
// ثبت «مسافر سوار شد»؛ ترتیب و مالکیت را Backend اعتبارسنجی می‌کند
export const pickupPassenger = (passengerId) =>
  api.post('/api/trip/pickup/', {passenger_id: passengerId}).then((r) => r.data);

// آخرین سفر پایان‌یافته/لغوشده؛ وضعیت پرداخت و امتیاز از Backend
export async function getLastTrip() {
  try {
    return (await api.get('/api/trip/last/')).data;
  } catch (e) {
    if (e.response?.status === 404) return null;
    throw e;
  }
}

export const cancelTrip = () => api.post('/api/trip/cancel/', {}).then((r) => r.data);
export const getNavigationUrl = (provider, destination) => api.post('/api/trip/navigation/', {provider, destination,}).then((r) => r.data);

const FA = {
  'No active trip found.': 'سفر فعالی پیدا نشد.',
  'No pending trip found.': 'سفر در انتظار شروعی پیدا نشد.',
  'No ongoing trip found.': 'سفر در حال انجامی پیدا نشد.',
  'Only drivers can start a trip.': 'فقط راننده می‌تواند سفر را شروع کند.',
  'Only drivers can complete a trip.': 'فقط راننده می‌تواند سفر را پایان دهد.',
  'This role cannot cancel a trip.': 'این نقش نمی‌تواند سفر را لغو کند.',
  'This role cannot access trip data.': 'این نقش به اطلاعات سفر دسترسی ندارد.',
};

export const tripErrorText = (e) => {
  const m = getErrorMessage(e);
  return FA[m] || m;
};