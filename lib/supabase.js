const SUPABASE_URL = process.env.SUPABASE_URL;
const SUPABASE_SERVICE_ROLE_KEY = process.env.SUPABASE_SERVICE_ROLE_KEY;
const SUPABASE_STORAGE_BUCKET = process.env.SUPABASE_STORAGE_BUCKET;

class SupabaseError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function assertSupabaseConfigured() {
  if (!SUPABASE_URL || !SUPABASE_SERVICE_ROLE_KEY) {
    throw new SupabaseError(503, "Falta configurar SUPABASE_URL y SUPABASE_SERVICE_ROLE_KEY en Vercel.");
  }
}

function assertStorageConfigured() {
  assertSupabaseConfigured();
  if (!SUPABASE_STORAGE_BUCKET || !/^[a-z0-9][a-z0-9._-]{1,61}[a-z0-9]$/i.test(SUPABASE_STORAGE_BUCKET)) {
    throw new SupabaseError(503, "Falta configurar SUPABASE_STORAGE_BUCKET con el nombre válido del bucket público.");
  }
}

function encodeObjectPath(objectPath) {
  return objectPath.split("/").map(encodeURIComponent).join("/");
}

async function supabase(table, { method = "GET", query = {}, body, prefer } = {}) {
  assertSupabaseConfigured();
  const url = new URL(`${SUPABASE_URL.replace(/\/+$/, "")}/rest/v1/${table}`);
  Object.entries(query).forEach(([key, value]) => url.searchParams.set(key, String(value)));
  const headers = {
    apikey: SUPABASE_SERVICE_ROLE_KEY,
    Authorization: `Bearer ${SUPABASE_SERVICE_ROLE_KEY}`,
    Accept: "application/json",
  };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (prefer) headers.Prefer = prefer;
  const response = await fetch(url, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const responseText = await response.text();
  let payload = null;
  if (responseText) {
    try {
      payload = JSON.parse(responseText);
    } catch {
      throw new SupabaseError(502, "Supabase devolvió una respuesta inválida.");
    }
  }
  if (!response.ok) {
    console.error("Supabase request failed", response.status, payload);
    const status = response.status === 401 || response.status === 403 ? 502 : response.status;
    throw new SupabaseError(status, "No se pudo completar la operación en Supabase.");
  }
  return payload;
}

async function supabaseStorage(path, { method = "GET", headers = {}, body } = {}) {
  assertStorageConfigured();
  const url = new URL(`${SUPABASE_URL.replace(/\/+$/, "")}/storage/v1${path}`);
  const response = await fetch(url, {
    method,
    headers: {
      apikey: SUPABASE_SERVICE_ROLE_KEY,
      Authorization: `Bearer ${SUPABASE_SERVICE_ROLE_KEY}`,
      ...headers,
    },
    body,
  });
  const responseText = await response.text();
  let payload = null;
  if (responseText) {
    try {
      payload = JSON.parse(responseText);
    } catch {
      payload = responseText;
    }
  }
  if (!response.ok) {
    console.error("Supabase Storage request failed", response.status, payload);
    const status = response.status === 401 || response.status === 403 ? 502 : response.status;
    throw new SupabaseError(status, "No se pudo completar la operación de almacenamiento.");
  }
  return payload;
}

function storageObjectPath(objectPath) {
  assertStorageConfigured();
  return `/object/${encodeURIComponent(SUPABASE_STORAGE_BUCKET)}/${encodeObjectPath(objectPath)}`;
}

function storageListPath() {
  assertStorageConfigured();
  return `/object/list/${encodeURIComponent(SUPABASE_STORAGE_BUCKET)}`;
}

function storageObjectUrl(objectPath) {
  assertStorageConfigured();
  return `${SUPABASE_URL.replace(/\/+$/, "")}/storage/v1/object/public/${encodeURIComponent(SUPABASE_STORAGE_BUCKET)}/${encodeObjectPath(objectPath)}`;
}

module.exports = {
  SupabaseError,
  storageListPath,
  storageObjectPath,
  storageObjectUrl,
  supabase,
  supabaseStorage,
};
