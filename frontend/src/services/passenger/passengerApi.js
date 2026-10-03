import api from '../api/client';

export const requestRide = (origin, destination) =>
  api.post('/api/matching/request/', { origin, destination }).then((r) => r.data);

export const cancelRequest = (request_id) =>
  api.post('/api/matching/cancel/', { request_id }).then((r) => r.data);

export const acceptOffer = (auction_id) =>
  api.post('/api/auction/accept/', { auction_id }).then((r) => r.data);

export const rejectOffer = (auction_id) =>
  api.post('/api/auction/reject/', { auction_id }).then((r) => r.data);

export const cancelTrip = () =>
  api.post('/api/trip/cancel/', {}).then((r) => r.data);