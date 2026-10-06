import api from '../api/client';

const BASE = '/api/policy';

// اگر Pagination سراسری DRF فعال باشد، لیست داخل results می‌آید؛ هر دو حالت پشتیبانی می‌شود
const list = (path, params) =>
  api.get(`${BASE}/${path}/`, { params }).then((r) => (Array.isArray(r.data) ? r.data : r.data?.results ?? []));

// PolicySetting: ساخت و ویرایش با همان Endpoint (key یکتا)
export const listSettings = () => list('settings');
export const saveSetting = ({ key, value, is_active = true }) =>
  api.post(`${BASE}/settings/update/`, { key, value, is_active }).then((r) => r.data);

// DiscountCap
export const listDiscountCaps = () => list('discount-caps');
export const createDiscountCap = (body) => api.post(`${BASE}/discount-caps/`, body).then((r) => r.data);
export const updateDiscountCap = (body) => api.post(`${BASE}/discount-caps/update/`, body).then((r) => r.data);

// TimeWindow
export const listTimeWindows = () => list('time-windows');
export const createTimeWindow = (body) => api.post(`${BASE}/time-windows/`, body).then((r) => r.data);
export const updateTimeWindow = (body) => api.post(`${BASE}/time-windows/update/`, body).then((r) => r.data);

// RegionRule
export const listRegions = () => list('regions');
export const createRegion = (body) => api.post(`${BASE}/regions/`, body).then((r) => r.data);
export const updateRegion = (body) => api.post(`${BASE}/regions/update/`, body).then((r) => r.data);