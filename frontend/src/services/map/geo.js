const NOMINATIM = import.meta.env?.VITE_NOMINATIM_URL || 'https://nominatim.openstreetmap.org';
const PHOTON = import.meta.env?.VITE_PHOTON_URL || 'https://photon.komoot.io';
const OSRM = 'https://router.project-osrm.org';
const COUNTRY = 'ir'; // برای جستجو در همه‌ی دنیا این خط و پارامترش را حذف کن

const TIMEOUT_MS = 8000;
const MIN_GAP_MS = 1100; // سیاست Nominatim: حداکثر یک درخواست در ثانیه

/* ------------------------------------------------------------------ */
/* زیرساخت مشترک: صف با فاصله، timeout، کش                              */
/* ------------------------------------------------------------------ */

let chain = Promise.resolve();
let lastAt = 0;

// تمام درخواست‌های geocoding (جستجو، آدرس نقطه، کارت پیشنهاد، صفحه‌ی سفر) از
// یک صف رد می‌شوند تا Nominatim با ۴۲۹ آن‌ها را رد نکند.
function throttled(task, signal) {
  const run = async () => {
    if (signal?.aborted) throw new DOMException('aborted', 'AbortError');
    const wait = Math.max(0, lastAt + MIN_GAP_MS - Date.now());
    if (wait) await new Promise((r) => setTimeout(r, wait));
    if (signal?.aborted) throw new DOMException('aborted', 'AbortError');
    lastAt = Date.now();
    return task();
  };
  const result = chain.then(run, run);
  chain = result.catch(() => {});
  return result;
}

async function getJson(url, signal) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  const onAbort = () => ctrl.abort();
  signal?.addEventListener('abort', onAbort);
  try {
    const res = await fetch(url, { signal: ctrl.signal, headers: { Accept: 'application/json' } });
    if (!res.ok) throw new Error(`http ${res.status}`);
    return await res.json();
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener('abort', onAbort);
  }
}

const memory = new Map();

function cacheGet(key) {
  if (memory.has(key)) return memory.get(key);
  try {
    const v = sessionStorage.getItem(`geo:${key}`);
    if (v !== null) {
      memory.set(key, v);
      return v;
    }
  } catch {
    // کش اختیاری است
  }
  return undefined;
}

function cacheSet(key, value) {
  memory.set(key, value);
  try {
    sessionStorage.setItem(`geo:${key}`, value);
  } catch {
    // کش اختیاری است
  }
}

const photonLabel = (p = {}) =>
  [p.name, p.housenumber && p.street ? `${p.street} ${p.housenumber}` : p.street, p.district || p.locality, p.city, p.state]
    .filter(Boolean)
    .filter((v, i, a) => a.indexOf(v) === i)
    .join('، ');

/* ------------------------------------------------------------------ */
/* جستجوی آدرس                                                         */
/* ------------------------------------------------------------------ */

async function searchNominatim(query, signal) {
  const data = await getJson(
    `${NOMINATIM}/search?q=${encodeURIComponent(query)}` +
      `&format=jsonv2&limit=5&accept-language=fa&countrycodes=${COUNTRY}`,
    signal
  );
  return data.map((d) => ({
    label: d.display_name,
    latitude: Number(d.lat),
    longitude: Number(d.lon),
  }));
}

async function searchPhoton(query, signal) {
  const data = await getJson(
    `${PHOTON}/api/?q=${encodeURIComponent(query)}&limit=5` +
      // مستطیل ایران (غرب، جنوب، شرق، شمال)
      '&bbox=44,25,63.5,39.8',
    signal
  );
  return (data.features || []).map((f) => ({
    label: photonLabel(f.properties) || query,
    latitude: Number(f.geometry.coordinates[1]),
    longitude: Number(f.geometry.coordinates[0]),
  }));
}

export async function searchAddress(query, signal) {
  const key = `s:${query.trim().toLowerCase()}`;
  const cached = cacheGet(key);
  if (cached) return JSON.parse(cached);

  let lastError;
  for (const provider of [searchNominatim, searchPhoton]) {
    try {
      const out = await throttled(() => provider(query, signal), signal);
      if (out.length) {
        cacheSet(key, JSON.stringify(out));
        return out;
      }
      lastError = null; // پاسخ معتبرِ خالی؛ ارائه‌دهنده‌ی بعدی را هم امتحان کن
    } catch (e) {
      if (e?.name === 'AbortError' && signal?.aborted) throw e;
      lastError = e;
    }
  }
  if (lastError) throw lastError;
  return [];
}

/* ------------------------------------------------------------------ */
/* آدرس متنی یک نقطه                                                    */
/* ------------------------------------------------------------------ */

async function reverseNominatim(lat, lon, signal) {
  const data = await getJson(
    `${NOMINATIM}/reverse?lat=${lat}&lon=${lon}&format=jsonv2&zoom=18&accept-language=fa`,
    signal
  );
  return data.display_name || '';
}

async function reversePhoton(lat, lon, signal) {
  const data = await getJson(`${PHOTON}/reverse?lat=${lat}&lon=${lon}`, signal);
  return photonLabel(data.features?.[0]?.properties);
}

export async function reverseGeocode({ latitude, longitude }, signal) {
  const lat = Number(latitude).toFixed(5);
  const lon = Number(longitude).toFixed(5);
  const key = `r:${lat},${lon}`;
  const cached = cacheGet(key);
  if (cached) return cached;

  let lastError;
  for (const provider of [reverseNominatim, reversePhoton]) {
    try {
      const label = await throttled(() => provider(lat, lon, signal), signal);
      if (label) {
        cacheSet(key, label);
        return label;
      }
    } catch (e) {
      if (e?.name === 'AbortError' && signal?.aborted) throw e;
      lastError = e;
    }
  }
  if (lastError) throw lastError;
  return '';
}

/* ------------------------------------------------------------------ */
/* مسیر                                                                */
/* ------------------------------------------------------------------ */

export async function getRoute(origin, destination, signal) {
  const url =
    `${OSRM}/route/v1/driving/` +
    `${origin.longitude},${origin.latitude};${destination.longitude},${destination.latitude}` +
    `?overview=full&geometries=geojson`;
  const data = await getJson(url, signal);
  if (data.code !== 'Ok' || !data.routes?.length) throw new Error('no route');
  const r = data.routes[0];
  return {
    distanceKm: r.distance / 1000,
    durationMin: r.duration / 60,
    // GeoJSON به شکل [lng, lat] است ولی Leaflet [lat, lng] می‌خواهد
    positions: r.geometry.coordinates.map(([lng, lat]) => [lat, lng]),
  };
}
