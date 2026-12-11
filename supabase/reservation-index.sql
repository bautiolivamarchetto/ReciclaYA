-- The admin panel numbers weekdays Monday=0 through Sunday=6.
create unique index if not exists horarios_dia_semana_unico
  on public.horarios (dia_semana);

create unique index if not exists reservas_horario_activo_unico
  on public.reservas (fecha, hora_inicio)
  where estado <> 'cancelada';
