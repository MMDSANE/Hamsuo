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

// کاربران (GET + Query String) → { count, page, page_size, results }
export const listUsers = ({ role, search, page = 1, page_size = 20 } = {}) =>
  api
    .get(`${ACC}/admin/users/`, {
      params: { ...(role ? { role } : {}), ...(search ? { search } : {}), page, page_size },
    })
    .then((r) => r.data);

export const getUserDetail = (user_id) =>
  api.post(`${ACC}/admin/users/detail/`, { user_id }).then((r) => r.data);

// سفرها → { count, page, page_size, total_pages, has_next, has_previous, results }
export const listTrips = ({ page = 1, page_size = 20 } = {}) =>
  api.post('/api/trip/admin/list/', { page, page_size }).then((r) => r.data);

// SOS → { page, page_size, total, results }   ⚠️ فیلد total
export const listSos = ({ page = 1, page_size = 20 } = {}) =>
  api.post(`${SAFETY}/admin/sos/list/`, { page, page_size }).then((r) => r.data);

export const resolveSos = (sos_id) =>
  api.post(`${SAFETY}/admin/sos/resolve/`, { sos_id }).then((r) => r.data);