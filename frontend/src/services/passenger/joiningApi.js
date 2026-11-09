import api from '../api/client';

// وضعیت پیوستن Auctionهای فعال (همان AuctionSerializer)
export async function getActiveAuctionStates() {
  const { data } = await api.get('/api/auction/active/');
  return Array.isArray(data) ? data : data?.results ?? [];
}