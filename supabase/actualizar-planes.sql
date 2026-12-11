-- Actualiza los ítems de los planes en Supabase (sitio publicado en Vercel).
-- Pegalo en Supabase → SQL Editor y tocá "Run".
-- Si la columna "caracteristicas" es de tipo text[] en vez de jsonb, usá la versión de abajo.

update planes set caracteristicas = '["Modelo de negocio", "Planificación estratégica", "Estructura societaria y fiscal", "Organización inicial", "Presupuesto y flujo de fondos", "Acompañamiento a emprendedores y startups", "Validación de la idea y del producto mínimo (MVP)"]'::jsonb where slug = 'start';
update planes set caracteristicas = '["Planificación y objetivos", "Gestión de personas", "Evaluaciones de desempeño", "KPI y tableros", "ERP y procesos", "Gestión contable e impositiva", "Dirección de proyectos e implementaciones"]'::jsonb where slug = 'grow';
update planes set caracteristicas = '["Control de gestión", "Proyecciones financieras", "Rentabilidad y flujo de caja", "Estructura organizacional", "Indicadores de desempeño", "Oficina de proyectos y hoja de ruta de crecimiento"]'::jsonb where slug = 'scale';
update planes set caracteristicas = '["Business plan", "Proyecciones financieras", "Información contable confiable", "Diagnóstico fiscal y societario", "Presentación de oportunidades de inversión"]'::jsonb where slug = 'invest';

-- Versión para columna text[]:
-- update planes set caracteristicas = array['Modelo de negocio', 'Planificación estratégica', 'Estructura societaria y fiscal', 'Organización inicial', 'Presupuesto y flujo de fondos', 'Acompañamiento a emprendedores y startups', 'Validación de la idea y del producto mínimo (MVP)'] where slug = 'start';
-- update planes set caracteristicas = array['Planificación y objetivos', 'Gestión de personas', 'Evaluaciones de desempeño', 'KPI y tableros', 'ERP y procesos', 'Gestión contable e impositiva', 'Dirección de proyectos e implementaciones'] where slug = 'grow';
-- update planes set caracteristicas = array['Control de gestión', 'Proyecciones financieras', 'Rentabilidad y flujo de caja', 'Estructura organizacional', 'Indicadores de desempeño', 'Oficina de proyectos y hoja de ruta de crecimiento'] where slug = 'scale';
-- update planes set caracteristicas = array['Business plan', 'Proyecciones financieras', 'Información contable confiable', 'Diagnóstico fiscal y societario', 'Presentación de oportunidades de inversión'] where slug = 'invest';
