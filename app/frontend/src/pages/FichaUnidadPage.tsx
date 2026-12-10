import { ArrowUpRight, Calendar, FileDown, Sliders } from "lucide-react";
import { descargarReporte } from "../api/client";
import { RISK_STYLES, RiskBadge } from "../components/RiskBadge";
import { ShapChart } from "../components/ShapChart";
import { TopBar } from "../components/TopBar";
import type { ColeccionUnidades, FichaUnidad } from "../types/api";

interface Props {
  ficha: FichaUnidad | null;
  unidades: ColeccionUnidades;
  onChangeUnidad: (id: number) => void;
  onOpenMenu: () => void;
  onSimular?: (id: number) => void;
  canSimulate: boolean;
}

export function FichaUnidadPage({
  ficha,
  unidades,
  onChangeUnidad,
  onOpenMenu,
  onSimular,
  canSimulate,
}: Props) {
  if (!ficha) {
    return (
      <div className="p-8 text-center text-sm text-slate-500">Cargando ficha de la unidad...</div>
    );
  }

  const pred = ficha.prediccion;
  const style = RISK_STYLES[pred.clase_predicha];
  const cambioClase =
    ficha.prediccion.clase_predicha !== ficha.metodo_manual.clase
      ? pred.clase_predicha === "Alta"
        ? "Sube frente al método manual"
        : "Difiere del método manual"
      : "Coincide con el método manual";

  const morphRows: Array<[string, string]> = [
    ["Área (km²)", ficha.atributos.area_km2.toFixed(2)],
    ["Pendiente media (%)", ficha.atributos.pendiente_media.toFixed(1)],
    ["Índice de Melton", ficha.atributos.melton.toFixed(2)],
    ["Razón de relieve", ficha.atributos.razon_relieve.toFixed(2)],
    ["Densidad de drenaje", `${ficha.atributos.densidad_drenaje.toFixed(2)} km/km²`],
    ["Coef. torrencialidad", ficha.atributos.coef_torrencialidad.toFixed(2)],
    ["Gravelius (Kc)", ficha.atributos.gravelius.toFixed(2)],
    ["Factor de forma (Rf)", ficha.atributos.factor_forma.toFixed(2)],
    ["Long. cauce principal", `${ficha.atributos.long_cauce_km.toFixed(2)} km`],
    ["Tc Kirpich (min)", `${ficha.atributos.tc_kirpich_min.toFixed(2)} min`],
    ["Precip. máx. diaria", `${ficha.ambientales.precip_max_diaria_mm.toFixed(1)} mm`],
    ["Cobertura boscosa", `${ficha.ambientales.cobertura_boscosa_pct.toFixed(0)} %`],
  ];

  return (
    <div className="min-h-screen">
      <TopBar
        eyebrow={`Ficha de unidad · ${ficha.atributos.area_km2.toFixed(2)} km² · ${ficha.cuenca}`}
        title={ficha.nombre}
        onOpenMenu={onOpenMenu}
        actions={
          <>
            <select
              value={ficha.id}
              onChange={(e) => onChangeUnidad(Number(e.target.value))}
              className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-800 shadow-sm outline-none focus:border-emerald-600"
            >
              {unidades.features.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.properties.nombre}
                </option>
              ))}
            </select>
            {canSimulate && onSimular && (
              <button
                onClick={() => onSimular(ficha.id)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-800 transition hover:bg-emerald-100"
              >
                <Sliders className="h-3.5 w-3.5" />
                Simular escenario
              </button>
            )}
            <button
              onClick={() => descargarReporte("pdf", ficha.id)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-forest-800"
            >
              <FileDown className="h-3.5 w-3.5" />
              Exportar ficha PDF
            </button>
          </>
        }
      />

      <main className="mx-auto max-w-7xl space-y-5 p-4 sm:p-6">
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Columna izquierda: Predicción + Comparativa Manual */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-bento lg:col-span-5">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                  Clase predicha
                </p>
                <p className={`mt-1 text-4xl font-extrabold tracking-tight ${style.text}`}>
                  {pred.clase_predicha}
                </p>
              </div>
              <span className="rounded-lg bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-600">
                {pred.modelo_version}
              </span>
            </div>

            {/* Probabilidades por clase */}
            <div className="mt-6 space-y-3">
              {(["Baja", "Media", "Alta"] as const).map((c) => {
                const pct = Math.round(pred.probabilidades[c] * 100);
                return (
                  <div key={c} className="grid grid-cols-12 items-center gap-2 text-xs">
                    <span className="col-span-2 font-semibold text-slate-600">{c}</span>
                    <div className="col-span-8 h-2.5 overflow-hidden rounded-full bg-slate-100">
                      <div
                        className={`h-full rounded-full ${RISK_STYLES[c].bar} transition-all duration-300`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                    <span className="col-span-2 text-right font-bold tabular-nums text-slate-800">
                      {pct} %
                    </span>
                  </div>
                );
              })}
            </div>

            {/* Comparativa con Método Manual */}
            <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50/80 p-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                    Método manual
                  </p>
                  <div className="mt-1.5 flex items-center gap-2">
                    <RiskBadge clase={ficha.metodo_manual.clase} />
                    <span className="text-xs font-bold tabular-nums text-slate-700">
                      I = {ficha.metodo_manual.indice.toFixed(2)}
                    </span>
                  </div>
                </div>
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                    Modelo IA
                  </p>
                  <div className="mt-1.5 flex items-center gap-2">
                    <RiskBadge clase={pred.clase_predicha} />
                    <span className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-slate-600">
                      <ArrowUpRight className="h-3.5 w-3.5 text-red-500" />
                      {cambioClase}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </section>

          {/* Columna derecha: Explicabilidad SHAP */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-bento lg:col-span-7">
            <h3 className="text-base font-bold text-slate-900">
              ¿Por qué esta clase? (valores SHAP)
            </h3>
            <div className="mt-3">
              <ShapChart shap={ficha.shap} />
            </div>
          </section>
        </div>

        {/* Fila inferior: Atributos + Eventos históricos */}
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-bento lg:col-span-7">
            <h3 className="text-sm font-bold text-slate-900">
              Atributos morfométricos y ambientales de la unidad
            </h3>
            <div className="mt-4 grid grid-cols-1 gap-x-8 gap-y-2 sm:grid-cols-2">
              {morphRows.map(([label, value]) => (
                <div
                  key={label}
                  className="flex items-center justify-between border-b border-slate-100 py-2 text-xs"
                >
                  <span className="text-slate-500">{label}</span>
                  <span className="font-bold tabular-nums text-slate-900">{value}</span>
                </div>
              ))}
            </div>
          </section>

          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-bento lg:col-span-5">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900">Eventos históricos asociados</h3>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-bold text-slate-700">
                {ficha.eventos.length}
              </span>
            </div>

            {ficha.eventos.length === 0 ? (
              <div className="mt-6 rounded-xl border border-dashed border-slate-200 p-6 text-center text-xs text-slate-500">
                Sin eventos históricos registrados en esta microcuenca.
              </div>
            ) : (
              <div className="mt-4 space-y-3">
                {ficha.eventos.map((ev) => (
                  <div
                    key={ev.id}
                    className="rounded-xl border border-slate-100 bg-slate-50/70 p-3.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-900">
                        <Calendar className="h-3.5 w-3.5 text-emerald-700" />
                        {ev.fecha}
                      </span>
                      <span className="rounded-md bg-white px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-slate-600 ring-1 ring-slate-200">
                        {ev.tipo}
                      </span>
                    </div>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-700">{ev.descripcion}</p>
                    <p className="mt-1 text-[11px] font-medium text-slate-400">Fuente: {ev.fuente}</p>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </main>
    </div>
  );
}