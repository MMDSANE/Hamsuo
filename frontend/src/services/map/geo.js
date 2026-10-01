const NOMINATIM = 'https://nominatim.openstreetmap.org';
const OSRM = 'https://router.project-osrm.org';
const COUNTRY = 'ir'; // برای جستجو در همه‌ی دنیا این خط و پارامترش را حذف کن

export async function searchAddress(query, signal) {
  const url =
    `${NOMINATIM}/search?q=${encodeURIComponent(query)}` +
    `&format=jsonv2&limit=5&accept-language=fa&countrycodes=${COUNTRY}`;
  const res = await fetch(url, { signal });
  if (!res.ok) throw new Error('nominatim');
  const data = await res.json();
  return data.map((d) => ({
    label: d.display_name,
    latitude: Number(d.lat),
    longitude: Number(d.lon),
  }));
}

export async function reverseGeocode({ latitude, longitude }, signal) {
  const url =
    `${NOMINATIM}/reverse?lat=${latitude}&lon=${longitude}` +
    `&format=jsonv2&zoom=18&accept-language=fa`;
  const res = await fetch(url, { signal });
  if (!res.ok) throw new Error('nominatim');
  const data = await res.json();
  return data.display_name || '';
}

export async function getRoute(origin, destination, signal) {
  const url =
    `${OSRM}/route/v1/driving/` +
    `${origin.longitude},${origin.latitude};${destination.longitude},${destination.latitude}` +
    `?overview=full&geometries=geojson`;
  const res = await fetch(url, { signal });
  if (!res.ok) throw new Error('osrm');
  const data = await res.json();
  if (data.code !== 'Ok' || !data.routes?.length) throw new Error('no route');
  const r = data.routes[0];
  return {
    distanceKm: r.distance / 1000,
    durationMin: r.duration / 60,
    // GeoJSON به شکل [lng, lat] است ولی Leaflet [lat, lng] می‌خواهد
    positions: r.geometry.coordinates.map(([lng, lat]) => [lat, lng]),
  };
}