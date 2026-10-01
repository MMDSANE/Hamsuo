import api from '../api/client';

const BASE = '/api/accounts';

export const register = (phone_number) =>
  api.post(`${BASE}/auth/register/`, { phone_number });

export const requestOtp = (phone_number) =>
  api.post(`${BASE}/auth/otp/request/`, { phone_number });

export const verifyOtp = (phone_number, otp) =>
  api.post(`${BASE}/auth/otp/verify/`, { phone_number, otp }).then((r) => r.data);

export const passwordLogin = (phone_number, password) =>
  api.post(`${BASE}/auth/password/login/`, { phone_number, password }).then((r) => r.data);

export const getMe = () => api.get(`${BASE}/me/`).then((r) => r.data);