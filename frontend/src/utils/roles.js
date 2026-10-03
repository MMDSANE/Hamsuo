const HOME = { driver: '/driver', passenger: '/passenger', admin: '/admin' };
export const homePath = (role) => HOME[role];
export const isDriverRole = (r) => String(r || '').toLowerCase().includes('driver');