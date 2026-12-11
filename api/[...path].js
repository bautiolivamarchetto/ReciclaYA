const crypto = require("node:crypto");
const {
  SupabaseError,
  storageListPath,
  storageObjectPath,
  storageObjectUrl,
  supabase,
  supabaseStorage,
} = require("../lib/supabase");

const SESSION_SECONDS = 12 * 60 * 60;
const MAX_UPLOAD_BYTES = 3 * 1024 * 1024;
const MAX_MULTIPART_BYTES = MAX_UPLOAD_BYTES + 32 * 1024;
const DEFAULT_SETTINGS = {
  logo_url: "/assets/criterio-logo.png",
  hero_image_url: "/assets/progreso-profesional.png",
  contact_email: "",
  contact_phone: "",
  contact_whatsapp: "",
  theme_background: "#ffffff",
  theme_ink: "#1d3348",
  theme_text: "#435465",
  theme_muted: "#748292",
  theme_blue: "#3974d4",
  theme_blue_dark: "#285db4",
  theme_blue_pale: "#eff5ff",
  theme_line: "#e6ebf1",
};

const DEFAULT_PLANS = [
  {
    id: "START",
    code: "START",
    name: "CRITERIO START",
    tagline: "De una idea a una empresa.",
    summary: "Convertí una oportunidad en un proyecto claro, validado y listo para empezar.",
    price: "Consultar",
    features: ["Modelo de negocio", "Planificación estratégica", "Estructura societaria y fiscal", "Organización inicial", "Presupuesto y flujo de fondos", "Acompañamiento a emprendedores y startups", "Validación de la idea y del producto mínimo (MVP)"],
    sort_order: 1,
    active: true,
  },
  {
    id: "GROW",
    code: "GROW",
    name: "CRITERIO GROW",
    tagline: "De empresa en marcha a organización profesionalizada.",
    summary: "Ordená la gestión y construí una estructura que no dependa de una sola persona.",
    price: "Consultar",
    features: ["Planificación y objetivos", "Gestión de personas", "Evaluaciones de desempeño", "KPI y tableros", "ERP y procesos", "Gestión contable e impositiva", "Dirección de proyectos e implementaciones"],
    sort_order: 2,
    active: true,
  },
  {
    id: "SCALE",
    code: "SCALE",
    name: "CRITERIO SCALE",
    tagline: "De empresa profesionalizada a empresa preparada para escalar.",
    summary: "Prepará el negocio para crecer con procesos, información y equipos que acompañen.",
    price: "Consultar",
    features: ["Control de gestión", "Proyecciones financieras", "Rentabilidad y flujo de caja", "Estructura organizacional", "Indicadores de desempeño", "Oficina de proyectos y hoja de ruta de crecimiento"],
    sort_order: 3,
    active: true,
  },
  {
    id: "INVEST",
    code: "INVEST",
    name: "CRITERIO INVEST",
    tagline: "Preparación de empresas y proyectos para inversores.",
    summary: "Presentá tu oportunidad con información ordenada, supuestos claros y un plan sólido.",
    price: "Consultar",
    features: ["Business plan", "Proyecciones financieras", "Información contable confiable", "Diagnóstico fiscal y societario", "Presentación de oportunidades de inversión"],
    sort_order: 4,
    active: true,
  },
];

function adminCredentials() {
  return {
    email: process.env.ADMIN_EMAIL || process.env.CRITERIO_ADMIN_EMAIL || "",
    password: process.env.ADMIN_PASSWORD || process.env.CRITERIO_ADMIN_PASSWORD || "",
  };
}

const CONTENT_LABELS = {
  site_title: "Título de la pestaña del navegador",
  brand_name: "Nombre de marca",
  brand_caption: "Bajada junto al logo",
  menu_label: "Botón del menú móvil",
  hero_eyebrow: "Frase superior de inicio",
  hero_title: "Título principal",
  hero_lead: "Texto de presentación",
  solutions_eyebrow: "Frase superior de soluciones",
  solutions_title: "Título de soluciones",
  solutions_lead: "Presentación de soluciones",
  chip_title: "Etiqueta flotante",
  chip_text: "Texto flotante",
  method_eyebrow: "Frase superior de metodología",
  method_title: "Título de metodología",
  method_lead: "Descripción de metodología",
  step1_title: "Paso 1: título",
  step1_text: "Paso 1: descripción",
  step2_title: "Paso 2: título",
  step2_text: "Paso 2: descripción",
  step3_title: "Paso 3: título",
  step3_text: "Paso 3: descripción",
  contact_eyebrow: "Frase superior de contacto",
  about_quote: "Frase destacada",
  about_text: "Texto sobre Criterio",
  contact_title: "Título de contacto",
  contact_text: "Texto de contacto",
  footer_note: "Texto del pie de página",
  advisor_title: "Título del chat orientador",
  advisor_welcome: "Bienvenida del chat",
  advisor_start: "Botón para comenzar el chat",
  advisor_question_stage: "Chat: pregunta sobre la etapa",
  advisor_option_stage_start: "Chat: opción etapa START",
  advisor_option_stage_grow: "Chat: opción etapa GROW",
  advisor_option_stage_scale: "Chat: opción etapa SCALE",
  advisor_option_stage_invest: "Chat: opción etapa INVEST",
  advisor_question_challenge: "Chat: pregunta sobre el desafío",
  advisor_option_challenge_start: "Chat: opción desafío START",
  advisor_option_challenge_grow: "Chat: opción desafío GROW",
  advisor_option_challenge_scale: "Chat: opción desafío SCALE",
  advisor_option_challenge_invest: "Chat: opción desafío INVEST",
  advisor_question_goal: "Chat: pregunta sobre el objetivo",
  advisor_option_goal_start: "Chat: opción objetivo START",
  advisor_option_goal_grow: "Chat: opción objetivo GROW",
  advisor_option_goal_scale: "Chat: opción objetivo SCALE",
  advisor_option_goal_invest: "Chat: opción objetivo INVEST",
  advisor_recommendation_reason: "Chat: explicación de la recomendación",
  advisor_recommendation_label: "Chat: etiqueta de recomendación",
  advisor_meeting_label: "Chat: enlace para agendar",
  advisor_reset_label: "Chat: botón para reiniciar",
  advisor_unavailable: "Chat: solución no disponible",
  booking_page_title: "Reserva: título de pestaña",
  booking_eyebrow: "Reserva: frase superior",
  booking_title: "Reserva: título principal",
  booking_intro: "Reserva: descripción",
  booking_back_label: "Reserva: enlace para volver",
  booking_availability_title: "Reserva: título de horarios",
  booking_date_label: "Reserva: etiqueta de fecha",
  booking_loading_dates: "Reserva: carga de fechas",
  booking_no_dates: "Reserva: sin fechas disponibles",
  booking_availability_empty: "Reserva: aviso sin horarios",
  booking_notice: "Reserva: nota de zona horaria y calendario",
  booking_details_title: "Reserva: título de datos",
  booking_name_label: "Reserva: campo de nombre",
  booking_email_label: "Reserva: campo de correo",
  booking_company_label: "Reserva: campo de empresa",
  booking_notes_label: "Reserva: campo de consulta",
  booking_confirm_label: "Reserva: botón de confirmación",
  booking_solution_prefix: "Reserva: etiqueta de solución",
  booking_solution_notes: "Reserva: texto inicial de consulta",
  booking_selected_time: "Reserva: horario seleccionado",
  booking_select_time: "Reserva: instrucción para elegir horario",
  booking_saved: "Reserva: confirmación",
  booking_saved_status: "Reserva: estado de confirmación",
};

function json(res, status, value, headers = {}) {
  res.statusCode = status;
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  res.setHeader("Cache-Control", "no-store");
  Object.entries(headers).forEach(([key, headerValue]) => res.setHeader(key, headerValue));
  res.end(JSON.stringify(value));
}

async function readRequestBuffer(req, maxBytes) {
  if (Buffer.isBuffer(req.body) || req.body instanceof Uint8Array) {
    if (req.body.byteLength > maxBytes) throw new SupabaseError(413, "El archivo supera el tamaño permitido.");
    return Buffer.from(req.body);
  }
  if (typeof req.body === "string") {
    const body = Buffer.from(req.body);
    if (body.length > maxBytes) throw new SupabaseError(413, "La solicitud supera el tamaño permitido.");
    return body;
  }
  const contentLength = Number(req.headers["content-length"] || 0);
  if (contentLength > maxBytes) throw new SupabaseError(413, "La solicitud supera el tamaño permitido.");
  const chunks = [];
  let bytes = 0;
  for await (const chunk of req) {
    bytes += chunk.length;
    if (bytes > maxBytes) throw new SupabaseError(413, "La solicitud supera el tamaño permitido.");
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
}

async function readJson(req) {
  if (req.body && typeof req.body === "object" &&
      !Buffer.isBuffer(req.body) && !(req.body instanceof Uint8Array)) {
    return req.body;
  }
  const body = await readRequestBuffer(req, 65536);
  if (!body.length) return {};
  try {
    return JSON.parse(body.toString("utf8"));
  } catch {
    throw new SupabaseError(400, "El cuerpo de la solicitud no es JSON válido.");
  }
}

function imageExtension(buffer, contentType) {
  if (contentType === "image/png" &&
      buffer.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))) {
    return "png";
  }
  if (contentType === "image/jpeg" && buffer.length >= 3 &&
      buffer[0] === 0xff && buffer[1] === 0xd8 && buffer[2] === 0xff) {
    return "jpg";
  }
  if (contentType === "image/webp" && buffer.length >= 12 &&
      buffer.toString("ascii", 0, 4) === "RIFF" && buffer.toString("ascii", 8, 12) === "WEBP") {
    return "webp";
  }
  return null;
}

async function readUploadedImage(req) {
  const contentType = String(req.headers["content-type"] || "");
  const boundaryMatch = /boundary=(?:"([^"]+)"|([^;]+))/i.exec(contentType);
  if (!/^multipart\/form-data\b/i.test(contentType) || !boundaryMatch) {
    throw new SupabaseError(400, "La solicitud debe incluir un archivo de imagen.");
  }
  const boundary = (boundaryMatch[1] || boundaryMatch[2]).trim();
  if (!boundary || boundary.length > 200) throw new SupabaseError(400, "El formulario de carga no es válido.");
  const body = await readRequestBuffer(req, MAX_MULTIPART_BYTES);
  const delimiter = Buffer.from(`--${boundary}`);
  const separator = Buffer.from("\r\n\r\n");
  const nextDelimiter = Buffer.from(`\r\n--${boundary}`);
  let cursor = body.indexOf(delimiter);
  if (cursor !== 0) throw new SupabaseError(400, "El formulario de carga no es válido.");
  let uploadedImage = null;
  let partCount = 0;

  while (cursor >= 0) {
    cursor += delimiter.length;
    if (body[cursor] === 45 && body[cursor + 1] === 45) break;
    if (body[cursor] === 13 && body[cursor + 1] === 10) cursor += 2;
    const headersEnd = body.indexOf(separator, cursor);
    if (headersEnd < 0) throw new SupabaseError(400, "El formulario de carga no es válido.");
    const partHeaders = body.toString("utf8", cursor, headersEnd);
    const contentStart = headersEnd + separator.length;
    const contentEnd = body.indexOf(nextDelimiter, contentStart);
    if (contentEnd < 0) throw new SupabaseError(400, "El formulario de carga no es válido.");
    partCount += 1;
    if (partCount > 8) throw new SupabaseError(400, "El formulario de carga tiene demasiados campos.");

    const disposition = /content-disposition:\s*form-data;([^\r\n]+)/i.exec(partHeaders);
    const fieldName = disposition && /\bname="([^"]+)"/i.exec(disposition[1]);
    const filename = disposition && /\bfilename="([^"]*)"/i.exec(disposition[1]);
    if (fieldName && fieldName[1] === "file" && filename && filename[1]) {
      if (uploadedImage) throw new SupabaseError(400, "Solo se permite subir una imagen por vez.");
      const partType = /content-type:\s*([^\r\n]+)/i.exec(partHeaders);
      const mimeType = partType ? partType[1].trim().toLowerCase() : "";
      const bytes = body.subarray(contentStart, contentEnd);
      const extension = imageExtension(bytes, mimeType);
      if (!extension) throw new SupabaseError(415, "Usá una imagen PNG, JPG o WebP válida.");
      if (!bytes.length || bytes.length > MAX_UPLOAD_BYTES) {
        throw new SupabaseError(413, "La imagen debe pesar 3 MB o menos.");
      }
      uploadedImage = { bytes, mimeType, extension };
    }
    cursor = contentEnd + 2;
  }

  if (!uploadedImage) throw new SupabaseError(400, "No se encontró el archivo de imagen.");
  return uploadedImage;
}

function toMinutes(value) {
  const match = /^([01]\d|2[0-3]):([0-5]\d)(?::[0-5]\d(?:\.\d+)?)?$/.exec(String(value || ""));
  return match ? Number(match[1]) * 60 + Number(match[2]) : null;
}

function toTime(value) {
  return `${String(Math.floor(value / 60)).padStart(2, "0")}:${String(value % 60).padStart(2, "0")}:00`;
}

function argentinaParts(date) {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Argentina/Buenos_Aires",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(date);
  return Object.fromEntries(parts.map((part) => [part.type, part.value]));
}

function argentinaDate(date) {
  const parts = argentinaParts(date);
  return `${parts.year}-${parts.month}-${parts.day}`;
}

function localDateForOffset(dayOffset) {
  const now = new Date(Date.now() - 3 * 60 * 60 * 1000);
  return new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + dayOffset));
}

function overlap(startA, endA, startB, endB) {
  return startA < endB && startB < endA;
}

function safeHref(value) {
  return (value.startsWith("/") && !value.startsWith("//")) ||
    value.startsWith("#") ||
    /^(?:https:\/\/|mailto:|tel:)/i.test(value);
}

function cookieValue(req, name) {
  const cookie = (req.headers.cookie || "").split(";").map((part) => part.trim());
  const pair = cookie.find((part) => part.startsWith(`${name}=`));
  return pair ? decodeURIComponent(pair.slice(name.length + 1)) : "";
}

function hashToken(token) {
  return crypto.createHash("sha256").update(token).digest("hex");
}

function safeEqual(left, right) {
  const a = Buffer.from(String(left));
  const b = Buffer.from(String(right));
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}

function assertSameOrigin(req) {
  const origin = req.headers.origin;
  const host = String(req.headers["x-forwarded-host"] || req.headers.host || "").split(",")[0].trim();
  if (!origin || !host) throw new SupabaseError(403, "La solicitud no tiene un origen válido.");
  let originHost;
  try {
    originHost = new URL(origin).host;
  } catch {
    throw new SupabaseError(403, "La solicitud no tiene un origen válido.");
  }
  if (originHost.toLowerCase() !== host.toLowerCase()) {
    throw new SupabaseError(403, "La solicitud no tiene un origen válido.");
  }
}

async function requireAdmin(req) {
  const token = cookieValue(req, "criterio_session");
  if (!token) throw new SupabaseError(401, "Iniciá sesión para continuar.");
  const rows = await supabase("sesiones", {
    query: {
      select: "usuario_email",
      token_hash: `eq.${hashToken(token)}`,
      expires_at: `gt.${new Date().toISOString()}`,
      limit: "1",
    },
  });
  if (!rows.length) throw new SupabaseError(401, "La sesión expiró. Iniciá sesión nuevamente.");
  return rows[0].usuario_email;
}

async function getSiteRecords() {
  const [texts, planRows] = await Promise.all([
    supabase("textos", {
      query: { select: "clave,seccion,contenido,imagen_url,borrador,publicado", publicado: "eq.true" },
    }),
    supabase("planes", {
      query: { select: "id,slug,nombre,descripcion,precio,moneda,duracion_minutos,caracteristicas,imagen_url,orden,activo", activo: "eq.true", order: "orden.asc" },
    }),
  ]);
  const content = {};
  const links = {};
  const sections = [];
  const settings = { ...DEFAULT_SETTINGS };
  texts.forEach((row) => {
    if (row.clave.startsWith("setting:")) {
      settings[row.clave.slice(8)] = row.imagen_url || row.contenido || "";
    } else if (row.clave.startsWith("link:")) {
      try {
        links[row.clave.slice(5)] = JSON.parse(row.contenido || "{}");
      } catch {
        throw new SupabaseError(500, "Hay un enlace publicado con un formato inválido.");
      }
    } else if (row.clave.startsWith("section:")) {
      try {
        const section = JSON.parse(row.contenido || "{}");
        if (section.active) sections.push(section);
      } catch {
        throw new SupabaseError(500, "Hay una sección publicada con un formato inválido.");
      }
    } else {
      content[row.clave] = row.contenido || "";
    }
  });
  const plans = planRows.length
    ? planRows.map((row) => ({
        id: row.id,
        code: row.slug.toUpperCase(),
        name: row.nombre,
        tagline: row.descripcion || "",
        summary: row.descripcion || "",
        price: row.precio === null ? "Consultar" : String(row.precio),
        features: Array.isArray(row.caracteristicas) ? row.caracteristicas : [],
        sort_order: row.orden,
        active: row.activo,
      }))
    : DEFAULT_PLANS;
  return { content, links, sections, settings, plans };
}

async function listAvailability(days, planSlug) {
  const start = localDateForOffset(0);
  const startDate = start.toISOString().slice(0, 10);
  const endDate = localDateForOffset(days - 1).toISOString().slice(0, 10);
  const [schedule, reservations, planRows] = await Promise.all([
    supabase("horarios", {
      query: { select: "dia_semana,hora_inicio,hora_fin,intervalo_minutos", activo: "eq.true" },
    }),
    supabase("reservas", {
      query: {
        select: "fecha,hora_inicio,hora_fin",
        and: `(fecha.gte.${startDate},fecha.lte.${endDate})`,
        estado: "neq.cancelada",
      },
    }),
    planSlug
      ? supabase("planes", {
          query: { select: "duracion_minutos", slug: `eq.${planSlug}`, activo: "eq.true", limit: "1" },
        })
      : Promise.resolve([]),
  ]);
  const planDuration = Number(planRows[0] && planRows[0].duracion_minutos);
  const slots = [];
  const now = Date.now();
  for (let offset = 0; offset < days; offset += 1) {
    const date = localDateForOffset(offset);
    const dateKey = date.toISOString().slice(0, 10);
    const weekday = (date.getUTCDay() + 6) % 7;
    schedule.filter((window) => Number(window.dia_semana) === weekday).forEach((window) => {
      const startMinute = toMinutes(window.hora_inicio);
      const endMinute = toMinutes(window.hora_fin);
      const interval = Number(window.intervalo_minutos);
      if (startMinute === null || endMinute === null || !Number.isInteger(interval) || interval < 15) return;
      const duration = Number.isInteger(planDuration) && planDuration >= 15 ? planDuration : interval;
      for (let minute = startMinute; minute + duration <= endMinute; minute += interval) {
        const startsAt = new Date(`${dateKey}T${toTime(minute)}-03:00`);
        if (startsAt.getTime() <= now) continue;
        const blocked = reservations.some((reservation) => {
          if (reservation.fecha !== dateKey) return false;
          const reservedStart = toMinutes(reservation.hora_inicio);
          const reservedEnd = toMinutes(reservation.hora_fin);
          return reservedStart !== null && reservedEnd !== null &&
            overlap(minute, minute + duration, reservedStart, reservedEnd);
        });
        if (!blocked) {
          slots.push({
            date: dateKey,
            time: toTime(minute).slice(0, 5),
            starts_at: startsAt.toISOString(),
          });
        }
      }
    });
  }
  return { slots, timezone: "America/Argentina/Buenos_Aires", range: { from: startDate, to: endDate } };
}

async function createBooking(data) {
  const startsAtDate = new Date(data.starts_at);
  const fullName = typeof data.full_name === "string" ? data.full_name.trim() : "";
  const email = typeof data.email === "string" ? data.email.trim().toLowerCase() : "";
  if (!Number.isFinite(startsAtDate.getTime()) || startsAtDate.getSeconds() !== 0 ||
      !fullName || fullName.length > 200 ||
      !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email) || email.length > 254) {
    throw new SupabaseError(400, "Completá un nombre, correo y horario válidos.");
  }
  if (startsAtDate.getTime() <= Date.now()) {
    throw new SupabaseError(409, "Elegí un horario futuro.");
  }
  const parts = argentinaParts(startsAtDate);
  const date = `${parts.year}-${parts.month}-${parts.day}`;
  const startMinute = Number(parts.hour) * 60 + Number(parts.minute);
  const weekday = (new Date(`${date}T12:00:00-03:00`).getDay() + 6) % 7;
  const planSlug = typeof data.plan_slug === "string" ? data.plan_slug.trim().toLowerCase() : "";
  const [schedules, existing, plans] = await Promise.all([
    supabase("horarios", {
      query: { select: "dia_semana,hora_inicio,hora_fin,intervalo_minutos", dia_semana: `eq.${weekday}`, activo: "eq.true" },
    }),
    supabase("reservas", {
      query: { select: "hora_inicio,hora_fin", fecha: `eq.${date}`, estado: "neq.cancelada" },
    }),
    planSlug
      ? supabase("planes", {
          query: { select: "id,duracion_minutos", slug: `eq.${planSlug}`, activo: "eq.true", limit: "1" },
        })
      : Promise.resolve([]),
  ]);
  if (planSlug && !plans.length) throw new SupabaseError(404, "La solución seleccionada ya no está disponible.");
  const schedule = schedules.find((window) => {
    const open = toMinutes(window.hora_inicio);
    const close = toMinutes(window.hora_fin);
    const interval = Number(window.intervalo_minutos);
    const duration = Number(plans[0] && plans[0].duracion_minutos) || interval;
    return open !== null && close !== null && Number.isInteger(interval) &&
      startMinute >= open && startMinute + duration <= close &&
      (startMinute - open) % interval === 0;
  });
  if (!schedule) throw new SupabaseError(409, "Ese horario ya no está disponible. Elegí otro.");
  const duration = Number(plans[0] && plans[0].duracion_minutos) || Number(schedule.intervalo_minutos);
  if (existing.some((reservation) => {
    const reservedStart = toMinutes(reservation.hora_inicio);
    const reservedEnd = toMinutes(reservation.hora_fin);
    return reservedStart !== null && reservedEnd !== null &&
      overlap(startMinute, startMinute + duration, reservedStart, reservedEnd);
  })) {
    throw new SupabaseError(409, "Ese horario acaba de reservarse. Elegí otro.");
  }
  const planId = plans[0] ? plans[0].id : null;
  const company = typeof data.company === "string" ? data.company.trim().slice(0, 200) : "";
  const notes = typeof data.notes === "string" ? data.notes.trim().slice(0, 2000) : "";
  const details = [company ? `Empresa: ${company}` : "", notes].filter(Boolean).join("\n");
  let rows;
  try {
    rows = await supabase("reservas", {
      method: "POST",
      query: { select: "id" },
      prefer: "return=representation",
      body: {
        plan_id: planId,
        cliente_nombre: fullName,
        cliente_email: email,
        fecha: date,
        hora_inicio: toTime(startMinute),
        hora_fin: toTime(startMinute + duration),
        estado: "pendiente",
        notas: details || null,
      },
    });
  } catch (error) {
    if (error instanceof SupabaseError && error.status === 409) {
      throw new SupabaseError(409, "Ese horario acaba de reservarse. Elegí otro.");
    }
    throw error;
  }
  return { booking_id: rows[0] && rows[0].id, starts_at: startsAtDate.toISOString() };
}

async function upsertTexts(entries) {
  if (!entries.length) return;
  await supabase("textos", {
    method: "POST",
    query: { on_conflict: "clave" },
    prefer: "resolution=merge-duplicates,return=minimal",
    body: entries.map((entry) => ({
      clave: entry.clave,
      seccion: entry.seccion || "general",
      contenido: entry.contenido ?? null,
      imagen_url: entry.imagen_url || null,
      borrador: entry.borrador || null,
      publicado: true,
      updated_at: new Date().toISOString(),
    })),
  });
}

function validateContent(content) {
  if (!content || typeof content !== "object" || Array.isArray(content)) {
    throw new SupabaseError(400, "El contenido no tiene un formato válido.");
  }
  const entries = [];
  Object.entries(content).forEach(([key, value]) => {
    if (!/^[a-zA-Z0-9_-]{1,100}$/.test(key) || typeof value !== "string" || value.length > 1200) {
      throw new SupabaseError(400, "Uno de los textos no es válido.");
    }
    entries.push({ clave: key, seccion: key.split("_")[0], contenido: value });
  });
  return entries;
}

function validateSettings(settings) {
  const allowed = new Set([
    "logo_url", "hero_image_url", "contact_email", "contact_phone", "contact_whatsapp",
    "theme_background", "theme_ink", "theme_text", "theme_muted",
    "theme_blue", "theme_blue_dark", "theme_blue_pale", "theme_line",
  ]);
  const themeKeys = new Set([
    "theme_background", "theme_ink", "theme_text", "theme_muted",
    "theme_blue", "theme_blue_dark", "theme_blue_pale", "theme_line",
  ]);
  if (!settings || typeof settings !== "object" || Array.isArray(settings)) {
    throw new SupabaseError(400, "La configuración no tiene un formato válido.");
  }
  const entries = [];
  Object.entries(settings).forEach(([key, value]) => {
    if (!allowed.has(key) || typeof value !== "string" || value.length > 500) {
      throw new SupabaseError(400, "Uno de los datos de contacto o imágenes no es válido.");
    }
    if (themeKeys.has(key) && !/^#[0-9a-f]{6}$/i.test(value)) {
      throw new SupabaseError(400, "Los colores deben usar el formato hexadecimal de seis dígitos.");
    }
    if (key.endsWith("_url") && !value.startsWith("/assets/") && !/^https:\/\//i.test(value)) {
      throw new SupabaseError(400, "La imagen debe ser una ruta publicada o una URL HTTPS.");
    }
    entries.push({
      clave: `setting:${key}`,
      seccion: "settings",
      contenido: key.endsWith("_url") ? null : value,
      imagen_url: key.endsWith("_url") ? value : null,
    });
  });
  return entries;
}

function normalizePlan(data) {
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    throw new SupabaseError(400, "El plan no tiene un formato válido.");
  }
  const slug = String(data.code || data.slug || "").trim().toLowerCase();
  const name = String(data.name || data.nombre || "").trim();
  const description = String(data.summary || data.descripcion || "").trim();
  const priceText = String(data.price ?? "").trim();
  const price = priceText && priceText.toLowerCase() !== "consultar" ? Number(priceText.replace(",", ".")) : null;
  const features = Array.isArray(data.features)
    ? data.features.filter((item) => typeof item === "string").map((item) => item.trim()).filter(Boolean).slice(0, 20)
    : Array.isArray(data.caracteristicas) ? data.caracteristicas : [];
  const order = Number(data.sort_order ?? data.orden ?? 0);
  const duration = Number(data.duracion_minutos) || 60;
  if (!/^[a-z0-9_-]{2,40}$/.test(slug) || !name || name.length > 120 ||
      description.length > 1200 || (price !== null && (!Number.isFinite(price) || price < 0)) ||
      !Number.isInteger(order) || order < 0 || !Number.isInteger(duration) || duration < 15 || duration > 480 ||
      features.some((item) => typeof item !== "string" || item.length > 200)) {
    throw new SupabaseError(400, "Revisá el nombre, precio, características y orden del plan.");
  }
  return {
    slug,
    nombre: name,
    descripcion: description,
    precio: price,
    moneda: "ARS",
    duracion_minutos: duration,
    caracteristicas: features,
    imagen_url: typeof data.imagen_url === "string" ? data.imagen_url : null,
    orden: order,
    activo: data.active !== false,
  };
}

function normalizeSection(data, id) {
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    throw new SupabaseError(400, "La sección no tiene un formato válido.");
  }
  const title = typeof data.title === "string" ? data.title.trim() : "";
  const body = typeof data.body === "string" ? data.body.trim() : "";
  const buttonLabel = typeof data.button_label === "string" ? data.button_label.trim() : "";
  const buttonHref = typeof data.button_href === "string" ? data.button_href.trim() : "";
  const order = Number(data.sort_order);
  if (!title || title.length > 120 || body.length > 2000 ||
      buttonLabel.length > 100 || buttonHref.length > 1000 ||
      !Number.isInteger(order) || order < 0 ||
      ((buttonLabel && !buttonHref) || (!buttonLabel && buttonHref)) ||
      (buttonHref && !safeHref(buttonHref))) {
    throw new SupabaseError(400, "Revisá el título, texto, botón y orden de la sección.");
  }
  return {
    id,
    title,
    body,
    button_label: buttonLabel,
    button_href: buttonHref,
    sort_order: order,
    active: data.active !== false,
  };
}

async function adminState() {
  const site = await getSiteRecords();
  const [textRows, schedule, reservations, uploads] = await Promise.all([
    supabase("textos", { query: { select: "clave,seccion,contenido,imagen_url,publicado" } }),
    supabase("horarios", { query: { select: "dia_semana,hora_inicio,hora_fin,intervalo_minutos,activo", order: "dia_semana.asc" } }),
    supabase("reservas", { query: { select: "id,cliente_nombre,cliente_email,cliente_telefono,fecha,hora_inicio,hora_fin,estado,notas,created_at", order: "fecha.desc,hora_inicio.desc", limit: "200" } }),
    listStorageUploads(),
  ]);
  const contentLabels = {};
  const content = { ...site.content };
  const sections = [];
  textRows.forEach((row) => {
    if (row.clave.startsWith("section:")) {
      try {
        sections.push({ ...JSON.parse(row.contenido || "{}"), id: row.clave.slice(8) });
      } catch {
        throw new SupabaseError(500, "Hay una sección guardada con un formato inválido.");
      }
    } else if (!row.clave.startsWith("setting:") && !row.clave.startsWith("link:")) {
      contentLabels[row.clave] = CONTENT_LABELS[row.clave] || row.clave.replace(/[_-]/g, " ");
      content[row.clave] = row.contenido || "";
    }
  });
  return {
    admin_email: adminCredentials().email,
    content,
    content_labels: contentLabels,
    links: site.links,
    plans: site.plans,
    sections: sections.sort((left, right) => left.sort_order - right.sort_order),
    settings: site.settings,
    availability: Array.from({ length: 7 }, (_, weekday) => {
      const row = schedule.find((item) => Number(item.dia_semana) === weekday);
      return {
        weekday,
        active: row ? row.activo : false,
        start_time: row ? String(row.hora_inicio).slice(0, 5) : "09:00",
        end_time: row ? String(row.hora_fin).slice(0, 5) : "17:00",
        interval_minutes: row ? row.intervalo_minutos : 60,
      };
    }),
    slot_minutes: schedule.length ? schedule[0].intervalo_minutos : 60,
    bookings: reservations.map((row) => ({
      id: row.id,
      full_name: row.cliente_nombre,
      email: row.cliente_email,
      company: "",
      notes: row.notas || "",
      status: row.estado,
      starts_at: new Date(`${row.fecha}T${String(row.hora_inicio).slice(0, 8)}-03:00`).toISOString(),
      ends_at: new Date(`${row.fecha}T${String(row.hora_fin).slice(0, 8)}-03:00`).toISOString(),
      created_at: row.created_at,
    })),
    uploads,
    previous_version: { available: false, created_at: null },
  };
}

async function listStorageUploads() {
  const objects = await supabaseStorage(storageListPath(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      prefix: "uploads",
      limit: 100,
      offset: 0,
      sortBy: { column: "created_at", order: "desc" },
    }),
  });
  if (!Array.isArray(objects)) throw new SupabaseError(502, "Supabase Storage devolvió una lista inválida.");
  return objects.flatMap((object) => {
    const filename = typeof object.name === "string" ? object.name.split("/").pop() : "";
    if (!/^[a-f0-9-]{36}\.(?:png|jpg|webp)$/i.test(filename)) return [];
    return [{
      id: filename,
      filename,
      url: storageObjectUrl(`uploads/${filename}`),
    }];
  });
}

async function adminRoute(req, pathname, method) {
  await requireAdmin(req);
  if (method !== "GET") assertSameOrigin(req);
  if (pathname === "/api/admin/state" && method === "GET") return adminState();
  if (pathname === "/api/admin/content" && method === "PUT") {
    const data = await readJson(req);
    await upsertTexts(validateContent(data.content));
    return { ok: true };
  }
  if (pathname === "/api/admin/settings" && method === "PUT") {
    const data = await readJson(req);
    await upsertTexts(validateSettings(data.settings));
    return { ok: true };
  }
  if (pathname === "/api/admin/links" && method === "PUT") {
    const data = await readJson(req);
    if (!data.links || typeof data.links !== "object" || Array.isArray(data.links)) {
      throw new SupabaseError(400, "Los enlaces no tienen un formato válido.");
    }
    const entries = Object.entries(data.links).map(([key, link]) => {
      if (!/^[a-zA-Z0-9_-]{1,80}$/.test(key) || !link || typeof link.label !== "string" ||
          typeof link.href !== "string" || link.label.length > 120 || link.href.length > 500 ||
          !safeHref(link.href)) {
        throw new SupabaseError(400, "Uno de los enlaces no es válido.");
      }
      return { clave: `link:${key}`, seccion: "links", contenido: JSON.stringify(link) };
    });
    await upsertTexts(entries);
    return { ok: true };
  }
  if (pathname === "/api/admin/sections" && method === "POST") {
    const data = await readJson(req);
    const section = normalizeSection(data.section, crypto.randomUUID());
    await upsertTexts([{
      clave: `section:${section.id}`,
      seccion: "sections",
      contenido: JSON.stringify(section),
    }]);
    return section;
  }
  const sectionMatch = /^\/api\/admin\/sections\/([a-f0-9-]{36})$/i.exec(pathname);
  if (sectionMatch && ["PUT", "DELETE"].includes(method)) {
    const key = `section:${sectionMatch[1]}`;
    if (method === "DELETE") {
      const deleted = await supabase("textos", {
        method: "DELETE",
        query: { clave: `eq.${key}`, select: "id" },
        prefer: "return=representation",
      });
      if (!deleted.length) throw new SupabaseError(404, "No se encontró esa sección.");
      return { ok: true };
    }
    const data = await readJson(req);
    const section = normalizeSection(data.section, sectionMatch[1]);
    await upsertTexts([{
      clave: key,
      seccion: "sections",
      contenido: JSON.stringify(section),
    }]);
    return { ok: true };
  }
  if (pathname === "/api/admin/plans" && method === "POST") {
    const data = await readJson(req);
    const plan = normalizePlan(data.plan);
    const rows = await supabase("planes", {
      method: "POST",
      query: { select: "id" },
      prefer: "return=representation",
      body: plan,
    });
    return rows[0] || { ok: true };
  }
  const planMatch = /^\/api\/admin\/plans\/([a-z0-9_-]+)$/i.exec(pathname);
  if (planMatch && ["PUT", "DELETE"].includes(method)) {
    const isUuid = /^[a-f0-9]{8}-[a-f0-9-]{27}$/i.test(planMatch[1]);
    const query = isUuid
      ? { id: `eq.${planMatch[1]}` }
      : { slug: `eq.${planMatch[1].toLowerCase()}` };
    if (method === "DELETE") {
      const deleted = await supabase("planes", {
        method: "DELETE",
        query: { ...query, select: "id" },
        prefer: "return=representation",
      });
      if (!deleted.length) throw new SupabaseError(404, "No se encontró ese plan.");
      return { ok: true };
    }
    const data = await readJson(req);
    const plan = normalizePlan(data.plan);
    if (isUuid) {
      const updated = await supabase("planes", {
        method: "PATCH",
        query,
        body: plan,
        prefer: "return=representation",
      });
      if (!updated.length) throw new SupabaseError(404, "No se encontró ese plan.");
    } else {
      await supabase("planes", {
        method: "POST",
        query: { on_conflict: "slug" },
        body: plan,
        prefer: "resolution=merge-duplicates,return=minimal",
      });
    }
    return { ok: true };
  }
  if (pathname === "/api/admin/availability" && method === "PUT") {
    const data = await readJson(req);
    if (!Array.isArray(data.windows) || data.windows.length !== 7) {
      throw new SupabaseError(400, "La disponibilidad debe incluir los siete días de la semana.");
    }
    const interval = Number(data.slot_minutes);
    if (!Number.isInteger(interval) || interval < 15 || interval > 240) {
      throw new SupabaseError(400, "El intervalo debe estar entre 15 y 240 minutos.");
    }
    const seenWeekdays = new Set();
    const rows = data.windows.map((window) => {
      const start = toMinutes(window.start_time);
      const end = toMinutes(window.end_time);
      if (!Number.isInteger(window.weekday) || window.weekday < 0 || window.weekday > 6 ||
          seenWeekdays.has(window.weekday) ||
          start === null || end === null || end <= start || end - start < interval) {
        throw new SupabaseError(400, "Revisá los días y horarios disponibles.");
      }
      seenWeekdays.add(window.weekday);
      return {
        dia_semana: window.weekday,
        hora_inicio: toTime(start),
        hora_fin: toTime(end),
        intervalo_minutos: interval,
        activo: Boolean(window.active),
      };
    });
    await supabase("horarios", {
      method: "POST",
      query: { on_conflict: "dia_semana" },
      body: rows,
      prefer: "resolution=merge-duplicates,return=minimal",
    });
    return { ok: true };
  }
  const bookingMatch = /^\/api\/admin\/bookings\/([a-f0-9-]+)$/i.exec(pathname);
  if (bookingMatch && method === "DELETE") {
    const updated = await supabase("reservas", {
      method: "PATCH",
      query: { id: `eq.${bookingMatch[1]}` },
      body: { estado: "cancelada" },
      prefer: "return=representation",
    });
    if (!updated.length) throw new SupabaseError(404, "No se encontró esa reserva.");
    return { ok: true };
  }
  if (pathname === "/api/admin/uploads" && method === "POST") {
    const image = await readUploadedImage(req);
    const filename = `${crypto.randomUUID()}.${image.extension}`;
    const objectPath = `uploads/${filename}`;
    await supabaseStorage(storageObjectPath(objectPath), {
      method: "POST",
      headers: {
        "Content-Type": image.mimeType,
        "Cache-Control": "max-age=31536000",
      },
      body: image.bytes,
    });
    return { id: filename, filename, url: storageObjectUrl(objectPath) };
  }
  const uploadMatch = /^\/api\/admin\/uploads\/([a-f0-9-]{36}\.(?:png|jpg|webp))$/i.exec(pathname);
  if (uploadMatch && method === "DELETE") {
    await supabaseStorage(storageObjectPath(`uploads/${uploadMatch[1]}`), { method: "DELETE" });
    return { ok: true };
  }
  if (pathname === "/api/admin/restore-previous") {
    throw new SupabaseError(501, "Esta función requiere tablas o almacenamiento que todavía no están configurados en Supabase.");
  }
  throw new SupabaseError(404, "No se encontró esa ruta de administración.");
}

async function handler(req, res) {
  try {
    const url = new URL(req.url, "https://criterio.invalid");
    const { pathname, searchParams } = url;
    const method = req.method || "GET";
    if (pathname === "/api/site" && method === "GET") return json(res, 200, await getSiteRecords());
    if (pathname === "/api/availability" && method === "GET") {
      const days = Number(searchParams.get("days") || "30");
      if (!Number.isInteger(days) || days < 1 || days > 45) {
        throw new SupabaseError(400, "El rango debe ser de 1 a 45 días.");
      }
      const planSlug = (searchParams.get("plan") || "").trim().toLowerCase();
      if (planSlug && !/^[a-z0-9_-]{2,40}$/.test(planSlug)) {
        throw new SupabaseError(400, "La solución seleccionada no es válida.");
      }
      const { slots, timezone } = await listAvailability(days, planSlug);
      return json(res, 200, { slots, timezone });
    }
    if (pathname === "/api/bookings" && method === "POST") {
      const result = await createBooking(await readJson(req));
      return json(res, 201, { ok: true, ...result, message: "La reunión quedó registrada." });
    }
    if (pathname === "/api/setup-status" && method === "GET") {
      const { email, password } = adminCredentials();
      return json(res, 200, {
        configured: Boolean(email && password),
        environment_required: true,
      });
    }
    if (pathname === "/api/session" && method === "GET") {
      try {
        const email = await requireAdmin(req);
        return json(res, 200, { authenticated: true, email });
      } catch (error) {
        if (error instanceof SupabaseError && error.status === 401) return json(res, 200, { authenticated: false });
        throw error;
      }
    }
    if (pathname === "/api/auth/login" && method === "POST") {
      const { email, password } = adminCredentials();
      if (!email || !password) {
        throw new SupabaseError(503, "Configurá ADMIN_EMAIL y ADMIN_PASSWORD en Vercel.");
      }
      const data = await readJson(req);
      if (!safeEqual(String(data.email || "").trim().toLowerCase(), email.trim().toLowerCase()) ||
          !safeEqual(String(data.password || ""), password)) {
        throw new SupabaseError(401, "El correo o la contraseña no coinciden.");
      }
      const token = crypto.randomBytes(32).toString("base64url");
      const expiresAt = new Date(Date.now() + SESSION_SECONDS * 1000).toISOString();
      await supabase("sesiones", {
        method: "DELETE",
        query: { expires_at: `lt.${new Date().toISOString()}` },
      });
      await supabase("sesiones", {
        method: "POST",
        body: { usuario_email: email.trim().toLowerCase(), token_hash: hashToken(token), expires_at: expiresAt },
        prefer: "return=minimal",
      });
      return json(res, 200, { ok: true }, {
        "Set-Cookie": `criterio_session=${encodeURIComponent(token)}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=${SESSION_SECONDS}`,
      });
    }
    if (pathname === "/api/auth/setup" && method === "POST") {
      throw new SupabaseError(409, "El acceso se configura con ADMIN_EMAIL y ADMIN_PASSWORD en Vercel; no ingreses la contraseña aquí.");
    }
    if (pathname === "/api/auth/logout" && method === "POST") {
      const token = cookieValue(req, "criterio_session");
      if (token) {
        await supabase("sesiones", { method: "DELETE", query: { token_hash: `eq.${hashToken(token)}` } });
      }
      return json(res, 200, { ok: true }, {
        "Set-Cookie": "criterio_session=; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=0",
      });
    }
    if (pathname.startsWith("/api/admin/")) {
      return json(res, 200, await adminRoute(req, pathname, method));
    }
    return json(res, 404, { error: "No se encontró ese recurso." });
  } catch (error) {
    if (error instanceof SupabaseError) return json(res, error.status, { error: error.message });
    console.error("Vercel API failed", error);
    return json(res, 500, { error: "Ocurrió un error interno. Intentá nuevamente." });
  }
}

module.exports = handler;
module.exports.config = { api: { bodyParser: false } };
module.exports._test = {
  argentinaDate,
  argentinaParts,
  createBooking,
  getSiteRecords,
  imageExtension,
  listAvailability,
  listStorageUploads,
  normalizePlan,
  readUploadedImage,
  toMinutes,
};
