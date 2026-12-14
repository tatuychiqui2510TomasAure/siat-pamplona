import type { NivelAlerta } from "../types/api";

/** Qué significa cada nivel de alerta y qué hacer. Inspirado en la escala de la UNGRD. */
export const SIGNIFICADO_NIVEL: Record<NivelAlerta, { titulo: string; que: string; hacer: string }> = {
  Verde: {
    titulo: "Normal",
    que: "La lluvia está dentro de lo habitual para lo propensa que es la zona.",
    hacer: "Seguir pendientes de los reportes del clima.",
  },
  Amarillo: {
    titulo: "Precaución",
    que: "Zona de susceptibilidad Alta en un día normal, zona Media con lluvia alta (10 % de días más lluviosos) o zona Baja con lluvia muy alta.",
    hacer: "Vigilar quebradas, grietas y cambios en el terreno; reportar lo que se vea.",
  },
  Naranja: {
    titulo: "Preparación",
    que: "Zona Alta con lluvia alta, zona Media con lluvia muy alta (3 % de días) o zona Baja con lluvia extrema.",
    hacer: "Alistar la evacuación y evitar los cauces y las laderas empinadas.",
  },
  Rojo: {
    titulo: "Peligro",
    que: "Zona Alta con lluvia muy alta o extrema, o zona Media con lluvia extrema (1 % de días).",
    hacer: "Alejarse de cauces y laderas y seguir las instrucciones de los organismos de socorro.",
  },
};

const ESTILO: Record<NivelAlerta, { borde: string; punto: string; texto: string }> = {
  Verde: { borde: "border-emerald-200 bg-emerald-50", punto: "bg-emerald-500", texto: "text-emerald-800" },
  Amarillo: { borde: "border-yellow-200 bg-yellow-50", punto: "bg-yellow-400", texto: "text-yellow-800" },
  Naranja: { borde: "border-orange-200 bg-orange-50", punto: "bg-orange-500", texto: "text-orange-800" },
  Rojo: { borde: "border-red-200 bg-red-50", punto: "bg-red-600", texto: "text-red-800" },
};

const ORDEN: NivelAlerta[] = ["Verde", "Amarillo", "Naranja", "Rojo"];

/** Panel con los cuatro niveles de alerta, qué significan y qué hacer. */
export function SignificadoNiveles({ compacto = false }: { compacto?: boolean }) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-bento">
      <h3 className="text-sm font-bold text-slate-900">¿Qué significa cada nivel de alerta?</h3>
      <div className={`mt-3 grid gap-3 ${compacto ? "grid-cols-1 sm:grid-cols-2" : "grid-cols-1 sm:grid-cols-2 xl:grid-cols-4"}`}>
        {ORDEN.map((n) => (
          <div key={n} className={`rounded-xl border p-3 ${ESTILO[n].borde}`}>
            <p className={`flex items-center gap-2 text-sm font-extrabold ${ESTILO[n].texto}`}>
              <span className={`h-2.5 w-2.5 rounded-full ${ESTILO[n].punto}`} />
              {n} · {SIGNIFICADO_NIVEL[n].titulo}
            </p>
            <p className="mt-1 text-xs text-slate-700">{SIGNIFICADO_NIVEL[n].que}</p>
            <p className="mt-1 text-xs font-semibold text-slate-800">Qué hacer: {SIGNIFICADO_NIVEL[n].hacer}</p>
          </div>
        ))}
      </div>
      <p className="mt-3 text-[11px] text-slate-500">
        La alerta cruza la susceptibilidad de la unidad (Baja, Media o Alta) con la lluvia de los días anteriores. Es
        una herramienta de apoyo: las alertas oficiales las dan el IDEAM, el SGC, la UNGRD y la Alcaldía.
      </p>
    </section>
  );
}
