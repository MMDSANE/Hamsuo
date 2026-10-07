import api from '../api/client';

const ACC = '/api/accounts';
const SAFETY = '/api/safety';

// درخواست‌های راننده (POST + Body)  → { count, page, page_size, results }
export const listDriverApplications = ({ page = 1, page_size = 20 } = {}) =>
  api.post(`${ACC}/admin/driver-applications/`, { page, page_size }).then((r) => r.data);

export const reviewDriverApplication = ({ application_id, status, rejection_reason }) =>
  api
    .post(`${ACC}/admin/driver-applications/review/`, {
      application_id,
      status,
      ...(status === 'rejected' ? { rejection_reason } : {}),
    })
    .then((r) => r.data);

// کاربران → POST با بدنه‌ی فیلتر → { count, page, page_size, total_pages, results }
// body: page, page_size, search, role[], is_active, is_phone_verified,
//       driver_verified, driver_active, created_from/to, ordering
export const listUsers = (body = {}) =>
  api.post(`${ACC}/admin/users/`, { page: 1, page_size: 20, ...body }).then((r) => r.data);

// POST که فایل (Blob) برمی‌گرداند؛ خطای JSON بک‌اند هم برای getErrorMessage باز می‌شود
const postForBlob = async (url, body) => {
  try {
    const res = await api.post(url, body, { responseType: 'blob', timeout: 120000 });
    return res.data;
  } catch (e) {
    const data = e?.response?.data;
    if (data instanceof Blob) {
      try {
        e.response.data = JSON.parse(await data.text());
      } catch {
        /* ignore */
      }
    }
    throw e;
  }
};

export const getUserDetail = (user_id) =>
  api.post(`${ACC}/admin/users/detail/`, { user_id }).then((r) => r.data);

// سفرها → { count, page, page_size, total_pages, has_next, has_previous, results }
// body: page, page_size, search, status[], created_from/to, started_from/to,
//       min/max_fare, min/max_discount, has_passengers, ordering
export const listTrips = (body = {}) =>
  api.post('/api/trip/admin/list/', { page: 1, page_size: 20, ...body }).then((r) => r.data);

export const exportTrips = (body = {}) => postForBlob('/api/trip/admin/export/', body);
export const exportUsers = (body = {}) => postForBlob(`${ACC}/admin/users/export/`, body);

// SOS → { page, page_size, total, results }   ⚠️ فیلد total
export const listSos = ({ page = 1, page_size = 20 } = {}) =>
  api.post(`${SAFETY}/admin/sos/list/`, { page, page_size }).then((r) => r.data);

export const resolveSos = (sos_id) =>
  api.post(`${SAFETY}/admin/sos/resolve/`, { sos_id }).then((r) => r.data);