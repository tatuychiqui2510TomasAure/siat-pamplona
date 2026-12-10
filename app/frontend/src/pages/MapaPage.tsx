import { useMemo, useState } from "react";
import { Download, FileDown, Filter, Layers, MapPin, ShieldAlert } from "lucide-react";
import { descargarReporte } from "../api/client";
import { RISK_STYLES, RiskBadge } from "../components/RiskBadge";
import { type MapMode, SusceptibilityMap } from "../components/SusceptibilityMap";
import { TopBar } from "../components/TopBar";
import type { Clase, ClustersOut, ColeccionEventos, ColeccionUnidades } from "../types/api";

interface Props {
  unidades: ColeccionUnidades;
  eventos: ColeccionEventos;
  clusters: ClustersOut | null;
  onOpenMenu: () => void;
  onOpenFicha: (id: number) => void;
}

export function MapaPage({ unidades, eventos, clusters, onOpenMenu, onOpenFicha }: Props) {
  const [mode, setMode] = useState<MapMode>("predicha");
  const [showDrainage, setShowDrainage] = useState(true);
  const [showEvents, setShowEvents] = useState(true);
  const [filterClase, setFilterClase] = useState<Clase | "Todas">("Todas");
  const [selectedId, setSelectedId] = useState<number | null>(2);

  const sortedFeatures = useMemo(() => {
    return [...unidades.features]
      .filter((f) => filterClase === "Todas" || f.properties.clase_predicha === filterClase)
      .sort((a, b) => b.properties.prob_alta - a.properties.prob_alta);
  }, [unidades, filterClase]);

  const manualAltaCount = unidades.features.filter((f) => f.properties.clase_manual === "Alta").length;

  return (
    <div className="min-h-screen">
      <TopBar
        eyebrow="Subcuenca Monteadentro · Río Pamplonita"
        title="Mapa de susceptibilidad"
        onOpenMenu={onOpenMenu}
        actions={
          <>
            <button
              onClick={() => descargarReporte("geojson")}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50"
            >
              <Download className="h-3.5 w-3.5" />
              Exportar GeoJSON
            </button>
            <button
              onClick={() => descargarReporte("csv")}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50"
            >
              <Download className="h-3.5 w-3.5" />
              CSV
            </button>
            <button
              onClick={() => descargarReporte("pdf")}
              className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-forest-800"
            >
              <FileDown className="h-3.5 w-3.5" />
              Reporte PDF
            </button>
          </>
        }
      />

      <main className="mx-auto max-w-7xl space-y-5 p-4 sm:p-6">
        {/* 4 Tarjetas KPI Bento */}
        <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-bento">
            <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              Unidades evaluadas
            </p>
            <p className="mt-1 text-3xl font-extrabold tabular-nums text-slate-900">
              {unidades.meta.total_unidades}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              {unidades.meta.geometria_esquematica
                ? "10,75 km² en subcuenca Monteadentro"
                : "80,8 km² de la Alta Pamplonita (21 en Monteadentro)"}
            </p>
          </div>

          <div className="rounded-2xl border border-red-200/80 bg-white p-4 shadow-bento">
            <div className="flex items-center justify-between">
              <p className="text-[11px] font-bold uppercase tracking-wider text-red-600">
                Clase Alta predicha
              </p>
              <ShieldAlert className="h-4 w-4 text-red-500" />
            </div>
            <p className="mt-1 text-3xl font-extrabold tabular-nums text-red-600">
              {unidades.meta.unidades_alta}
            </p>
            <p className="mt-1 text-xs text-slate-500">Método manual: {manualAltaCount} unidades</p>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-bento">
            <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              F1 Macro (CV Espacial)
            </p>
            <p className="mt-1 text-3xl font-extrabold tabular-nums text-emerald-700">
              {unidades.meta.f1_macro.toFixed(2).replace(".", ",")}
            </p>
            <p className="mt-1 text-xs text-slate-500">{unidades.meta.modelo_version} · 5 particiones</p>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-bento">
            <div className="flex items-center justify-between">
              <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                Eventos registrados
              </p>
              <MapPin className="h-4 w-4 text-slate-400" />
            </div>
            <p className="mt-1 text-3xl font-extrabold tabular-nums text-slate-900">
              {eventos.features.length}
            </p>
            <p className="mt-1 text-xs text-slate-500">SIT-NORTE · SGC · Alcaldía de Pamplona</p>
          </div>
        </section>

        {/* Controles de capa y filtro */}
        <section className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-bento">
          <div className="flex flex-wrap items-center gap-2">
            <span className="mr-1 inline-flex items-center gap-1.5 text-xs font-bold text-slate-500">
              <Layers className="h-3.5 w-3.5" /> Vista:
            </span>
            {(
              [
                ["predicha", "Clase predicha"],
                ["manual", "Método manual"],
                ["clusters", "Grupo k-means"],
              ] as const
            ).map(([val, label]) => (
              <button
                key={val}
                onClick={() => setMode(val)}
                className={`rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                  mode === val
                    ? "bg-forest-900 text-white shadow-sm"
                    : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-4 text-xs font-medium text-slate-700">
            <label className="flex cursor-pointer items-center gap-1.5">
              <input
                type="checkbox"
                checked={showDrainage}
                onChange={(e) => setShowDrainage(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-emerald-700 focus:ring-emerald-600"
              />
              Red de drenaje
            </label>
            <label className="flex cursor-pointer items-center gap-1.5">
              <input
                type="checkbox"
                checked={showEvents}
                onChange={(e) => setShowEvents(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-emerald-700 focus:ring-emerald-600"
              />
              Eventos históricos
            </label>
          </div>
        </section>

        {/* Mapa + Tabla de prioridad */}
        <section className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <SusceptibilityMap
              unidades={unidades}
              eventos={eventos}
              clusters={clusters}
              mode={mode}
              showDrainage={showDrainage}
              showEvents={showEvents}
              selectedId={selectedId}
              onSelectUnidad={(id) => {
                setSelectedId(id);
                onOpenFicha(id);
              }}
            />
          </div>

          <div className="flex flex-col rounded-2xl border border-slate-200 bg-white p-5 shadow-bento lg:col-span-5">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-bold text-slate-900">
                  Prioridad por probabilidad de clase Alta
                </h3>
                <p className="text-xs text-slate-500">Clic en una fila para abrir su ficha SHAP</p>
              </div>
              <div className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-slate-50 px-2 py-1">
                <Filter className="h-3 w-3 text-slate-400" />
                <select
                  value={filterClase}
                  onChange={(e) => setFilterClase(e.target.value as Clase | "Todas")}
                  className="bg-transparent text-xs font-semibold text-slate-700 outline-none"
                >
                  <option value="Todas">Todas las clases</option>
                  <option value="Alta">Solo Alta</option>
                  <option value="Media">Solo Media</option>
                  <option value="Baja">Solo Baja</option>
                </select>
              </div>
            </div>

            <div className="flex-1 divide-y divide-slate-100 overflow-y-auto">
              {sortedFeatures.map((f) => {
                const p = f.properties;
                const pct = Math.round(p.prob_alta * 100);
                const style = RISK_STYLES[p.clase_predicha];
                return (
                  <button
                    key={f.id}
                    onClick={() => onOpenFicha(f.id)}
                    onMouseEnter={() => setSelectedId(f.id)}
                    className="grid w-full grid-cols-12 items-center gap-2 py-2.5 text-left transition hover:bg-slate-50"
                  >
                    <div className="col-span-5 truncate pr-1">
                      <p className="truncate text-xs font-bold text-slate-900">{p.nombre}</p>
                      <p className="text-[10px] text-slate-400">
                        Manual: {p.clase_manual} ({p.indice_manual.toFixed(2)})
                      </p>
                    </div>
                    <div className="col-span-3">
                      <RiskBadge clase={p.clase_predicha} />
                    </div>
                    <div className="col-span-3">
                      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                        <div className={`h-full rounded-full ${style.bar}`} style={{ width: `${pct}%` }} />
                      </div>
                    </div>
                    <div className="col-span-1 text-right text-xs font-extrabold tabular-nums text-slate-800">
                      {pct}%
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}