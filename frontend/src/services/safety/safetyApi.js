import api from '../api/client';

const BASE = '/api/safety';

// location اختیاری: { type: 'Point', coordinates: [longitude, latitude] }
export const activateSos = ({ tripId, note, location }) =>
  api
    .post(`${BASE}/sos/`, {
      trip_id: tripId,
      note: note || '',
      ...(location ? { location } : {}),
    })
    .then((r) => r.data);