import { useEffect, useState } from "react";
import { CloudRain, RotateCcw } from "lucide-react";
import { getFichaUnidad, simularEscenario } from "../api/client";
import { RISK_STYLES, RiskBadge } from "../components/RiskBadge";
import { TopBar } from "../components/TopBar";
import type {
  AtributosSimulacion,
  ColeccionUnidades,
  SeriePrecipitacion,
  SimulacionOut,
} from "../types/api";

interface Props {
  unidades: ColeccionUnidades;
  serieLluvia: SeriePrecipitacion | null;
  initialUnidadId?: number;
  onOpenMenu: () => void;
}

const SLIDERS: Array<{
  key: keyof AtributosSimulacion;
  label: string;
  min: number;
  max: number;
  step: number;
  unit: string;
}> = [
  { key: "pendiente_media", label: "Pendiente media", min: 0, max: 100, step: 0.5, unit: "%" },
  { key: "melton", label: "Índice de Melton", min: 0, max: 5, step: 0.01, unit: "" },
  { key: "densidad_drenaje", label: "Densidad de drenaje", min: 0, max: 10, step: 0.05, unit: "km/km²" },
  { key: "precip_max_diaria_mm", label: "Precipitación máx. diaria", min: 0, max: 500, step: 1, unit: "mm" },
  { key: "cobertura_boscosa_pct", label: "Cobertura boscosa", min: 0, max: 100, step: 1, unit: "%" },
];

export function SimuladorPage({
  unidades,
  serieLluvia,
  initialUnidadId = 2,
  onOpenMenu,
}: Props) {
  const [unidadId, setUnidadId] = useState<number>(initialUnidadId);
  const [baseAttrs, setBaseAttrs] = useState<AtributosSimulacion>({
    pendiente_media: 47.5,
    melton: 0.98,
    densidad_drenaje: 2.17,
    precip_max_diaria_mm: 118.4,
    cobertura_boscosa_pct: 28,
  });
  const [attrs, setAttrs] = useState<AtributosSimulacion>(baseAttrs);
  const [result, setResult] = useState<SimulacionOut | null>(null);

  // Cargar atributos reales de la unidad elegida
  useEffect(() => {
    let active = true;
    getFichaUnidad(unidadId).then((f) => {
      if (!active) return;
      const loaded: AtributosSimulacion = {
        pendiente_media: f.atributos.pendiente_media,
        melton: f.atributos.melton,
        densidad_drenaje: f.atributos.densidad_drenaje,
        precip_max_diaria_mm: f.ambientales.precip_max_diaria_mm,
        cobertura_boscosa_pct: f.ambientales.cobertura_boscosa_pct,
      };
      setBaseAttrs(loaded);
      setAttrs(loaded);
    });
    return () => {
      active = false;
    };
  }, [unidadId]);

  // Recalcular simulación al mover cualquier control
  useEffect(() => {
    let active = true;
    simularEscenario({ id_unidad: unidadId, atributos: attrs }).then((res) => {
      if (active) setResult(res);
    });
    return () => {
      active = false;
    };
  }, [unidadId, attrs]);

  const maxRain = Math.max(...(serieLluvia?.serie.map((p) => p.valor_mm) ?? [1]), 1);

  return (
    <div className="min-h-screen">
      <TopBar
        eyebrow="Análisis de escenarios · POST /api/prediccion/simular"
        title="Simulador de susceptibilidad"
        onOpenMenu={onOpenMenu}
        actions={
          <button
            onClick={() => setAttrs(baseAttrs)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Restablecer valores
          </button>
        }
      />

      <main className="mx-auto max-w-7xl space-y-5 p-4 sm:p-6">
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Controles deslizantes */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-bento lg:col-span-6">
            <div>
              <label className="block text-xs font-bold text-slate-700">Unidad base</label>
              <select
                value={unidadId}
                onChange={(e) => setUnidadId(Number(e.target.value))}
                className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm font-semibold text-slate-900 outline-none focus:border-emerald-600"
              >
                {unidades.features.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.properties.nombre}
                  </option>
                ))}
              </select>
            </div>

            <div className="mt-6 space-y-5">
              {SLIDERS.map((s) => (
                <div key={s.key} className="space-y-2">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-700">{s.label}</span>
                    <span className="rounded-lg bg-slate-100 px-2 py-0.5 font-bold tabular-nums text-slate-900">
                      {attrs[s.key]} {s.unit}
                    </span>
                  </div>
                  <input
                    type="range"
                    min={s.min}
                    max={s.max}
                    step={s.step}
                    value={attrs[s.key]}
                    onChange={(e) =>
                      setAttrs((prev) => ({ ...prev, [s.key]: Number(e.target.value) }))
                    }
                    className="siat-slider w-full"
                  />
                </div>
              ))}
            </div>
          </section>

          {/* Resultado en tiempo real + Serie IDEAM */}
          <div className="space-y-5 lg:col-span-6">
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-bento">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                    Resultado del escenario
                  </p>
                  {result && (
                    <p
                      className={`mt-1 text-4xl font-extrabold ${
                        RISK_STYLES[result.escenario.clase_predicha].text
                      }`}
                    >
                      {result.escenario.clase_predicha}
                    </p>
                  )}
                </div>
                {result?.base && (
                  <div className="text-right">
                    <p className="text-[11px] font-semibold text-slate-400">Escenario base</p>
                    <div className="mt-1">
                      <RiskBadge clase={result.base.clase_predicha} size="md" />
                    </div>
                  </div>
                )}
              </div>

              {result && (
                <div className="mt-6 space-y-3">
                  {(["Baja", "Media", "Alta"] as const).map((c) => {
                    const pct = Math.round(result.escenario.probabilidades[c] * 100);
                    const delta = result.diferencia_puntos?.[c] ?? 0;
                    return (
                      <div key={c} className="grid grid-cols-12 items-center gap-2 text-xs">
                        <span className="col-span-2 font-semibold text-slate-600">{c}</span>
                        <div className="col-span-6 h-2.5 overflow-hidden rounded-full bg-slate-100">
                          <div
                            className={`h-full rounded-full ${RISK_STYLES[c].bar} transition-all duration-200`}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <span className="col-span-2 text-right font-bold tabular-nums text-slate-900">
                          {pct} %
                        </span>
                        <span
                          className={`col-span-2 text-right font-bold tabular-nums ${
                            delta > 0
                              ? "text-red-600"
                              : delta < 0
                                ? "text-emerald-600"
                                : "text-slate-400"
                          }`}
                        >
                          {delta > 0 ? `+${delta}` : delta} pp
                        </span>
                      </div>
                    );
                  })}
                </div>
              )}

              <p className="mt-5 rounded-xl bg-slate-50 px-3.5 py-2.5 text-[11px] leading-relaxed text-slate-500">
                Los cambios no modifican la base de datos guardada. Usa este análisis para evaluar el
                impacto de procesos de reforestación o eventos extremos de precipitación.
              </p>
            </section>

            {/* Contexto climático (SeriePrecipitacion) */}
            {serieLluvia && (
              <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-bento">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <CloudRain className="h-4 w-4 text-sky-600" />
                    <div>
                      <h3 className="text-xs font-bold text-slate-900">
                        Referencia climática · Estación {serieLluvia.estacion.nombre} (
                        {serieLluvia.estacion.codigo})
                      </h3>
                      <p className="text-[11px] text-slate-500">
                        {serieLluvia.estacion.fuente} · Máx. mensual: {serieLluvia.resumen.maximo_mm} mm
                      </p>
                    </div>
                  </div>
                </div>
                <div className="mt-4 flex h-24 items-end gap-1.5">
                  {serieLluvia.serie.map((pt) => (
                    <div key={pt.fecha} className="group flex flex-1 flex-col items-center gap-1">
                      <div
                        className="w-full rounded-t-md bg-sky-500/80 transition group-hover:bg-sky-600"
                        style={{ height: `${Math.max(8, (pt.valor_mm / maxRain) * 76)}px` }}
                        title={`${pt.fecha}: ${pt.valor_mm} mm`}
                      />
                      <span className="text-[9px] font-medium text-slate-400">
                        {pt.fecha.slice(5)}
                      </span>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}