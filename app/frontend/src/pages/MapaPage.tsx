import { useMemo, useState } from "react";
import { Download, FileDown, Filter, Layers, MapPin, ShieldAlert } from "lucide-react";
import { descargarReporte } from "../api/client";
import { RISK_STYLES, RiskBadge } from "../components/RiskBadge";
import { CLUSTER_COLORS, type MapMode, SusceptibilityMap } from "../components/SusceptibilityMap";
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

        {/* Mapa + significado de colores */}
        <section className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <div className="lg:col-span-8">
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

          <aside className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-bento lg:col-span-4">
            <SignificadoColores mode={mode} clusters={clusters} unidades={unidades} />
          </aside>
        </section>

        {/* Lista de unidades con su propio desplazamiento */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-bento">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Unidades ordenadas por probabilidad de clase Alta ({sortedFeatures.length})
              </h3>
              <p className="text-xs text-slate-500">
                Pasa el cursor para resaltarla en el mapa; clic para abrir su ficha con la explicación SHAP.
              </p>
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

          <div className="grid grid-cols-12 gap-2 border-b border-slate-200 pb-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">
            <span className="col-span-3">Unidad</span>
            <span className="col-span-3">Método manual</span>
            <span className="col-span-2">Modelo</span>
            <span className="col-span-4">Probabilidad de Alta</span>
          </div>
          <div className="max-h-[360px] divide-y divide-slate-100 overflow-y-auto pr-1">
            {sortedFeatures.map((f) => {
              const p = f.properties;
              const pct = Math.round(p.prob_alta * 100);
              const style = RISK_STYLES[p.clase_predicha];
              return (
                <button
                  key={f.id}
                  onClick={() => onOpenFicha(f.id)}
                  onMouseEnter={() => setSelectedId(f.id)}
                  className={`grid w-full grid-cols-12 items-center gap-2 py-2 text-left transition hover:bg-slate-50 ${
                    selectedId === f.id ? "bg-slate-50" : ""
                  }`}
                >
                  <p className="col-span-3 truncate text-xs font-bold text-slate-900">{p.nombre}</p>
                  <p className="col-span-3 text-xs text-slate-500">
                    {p.clase_manual} ({p.indice_manual.toFixed(2)})
                  </p>
                  <div className="col-span-2">
                    <RiskBadge clase={p.clase_predicha} />
                  </div>
                  <div className="col-span-4 flex items-center gap-2">
                    <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                      <div className={`h-full rounded-full ${style.bar}`} style={{ width: `${pct}%` }} />
                    </div>
                    <span className="w-10 text-right text-xs font-extrabold tabular-nums text-slate-800">{pct}%</span>
                  </div>
                </button>
              );
            })}
          </div>
        </section>
      </main>
    </div>
  );
}
const SIGNIFICADO_CLASE: Record<Clase, string> = {
  Baja: "Terreno poco propenso: casi sin eventos parecidos registrados. Revisión de rutina.",
  Media: "Terreno con algunas condiciones de riesgo. Vigilar cuando llueva fuerte.",
  Alta: "Terreno muy parecido a donde ya hubo varios eventos. Prioridad para visitas y obras.",
};

function SignificadoColores({
  mode,
  clusters,
  unidades,
}: {
  mode: MapMode;
  clusters: ClustersOut | null;
  unidades: ColeccionUnidades;
}) {
  const cuenta = (campo: "clase_predicha" | "clase_manual", c: Clase) =>
    unidades.features.filter((f) => f.properties[campo] === c).length;

  if (mode === "clusters") {
    const anomalias = clusters?.unidades.filter((u) => u.es_anomalia).length ?? 0;
    return (
      <>
        <div>
          <h3 className="text-sm font-bold text-slate-900">Qué es el grupo k-means</h3>
          <p className="mt-1 text-xs leading-relaxed text-slate-600">
            Aprendizaje no supervisado: el algoritmo junta las unidades que se parecen en su terreno (pendiente, forma,
            área, drenaje) sin mirar los eventos. Sirve para ver qué tipos de terreno hay y si el riesgo se concentra en
            alguno.
          </p>
        </div>
        <div className="space-y-2">
          {clusters?.grupos.map((g) => (
            <div key={g.grupo} className="rounded-xl border border-slate-200 p-3">
              <p className="flex items-center gap-2 text-xs font-bold text-slate-900">
                <span
                  className="h-3 w-3 rounded-sm"
                  style={{ backgroundColor: CLUSTER_COLORS[g.grupo % CLUSTER_COLORS.length] }}
                />
                Grupo {g.grupo} · {g.n_unidades} unidades
              </p>
              <p className="mt-1 text-xs text-slate-600">
                Pendiente media {g.pendiente_media.toFixed(0)} %, área media {g.area_media_km2.toFixed(2)} km²,
                probabilidad media de Alta {Math.round(g.prob_alta_media * 100)} %.
              </p>
            </div>
          ))}
        </div>
        <p className="flex items-start gap-2 text-xs text-slate-600">
          <span className="mt-0.5 inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full border border-amber-600 bg-amber-100 text-[10px] font-black text-amber-800">
            !
          </span>
          Anomalía ({anomalias} unidades): está en el grupo de terreno menos empinado pero sí tuvo eventos. Su terreno parece tranquilo y aun así pasó algo, por eso conviene revisarla en campo.
        </p>
        {clusters && (
          <p className="text-[11px] text-slate-400">
            k = {clusters.k}, silueta {clusters.silueta.toFixed(2).replace(".", ",")} (separación moderada).
          </p>
        )}
      </>
    );
  }

  const manual = mode === "manual";
  const campo = manual ? "clase_manual" : "clase_predicha";
  return (
    <>
      <div>
        <h3 className="text-sm font-bold text-slate-900">
          {manual ? "Qué es el método manual" : "Qué significan los colores"}
        </h3>
        <p className="mt-1 text-xs leading-relaxed text-slate-600">
          {manual
            ? "Es el método del estudio anterior: cada parámetro morfométrico se califica de 1 a 3 y se multiplica por un peso puesto a criterio del experto. Casi todas las unidades quedan en Media, por eso no sirve para priorizar."
            : "Susceptibilidad que predice el modelo (Random Forest): qué tan propensa es la zona a avenidas torrenciales y derrumbes por su terreno, cobertura y exposición. No es la alerta del día; esa está en Simulador › Monitoreo."}
        </p>
      </div>
      <div className="space-y-2">
        {(["Alta", "Media", "Baja"] as const).map((c) => (
          <div key={c} className={`rounded-xl border p-3 ${RISK_STYLES[c].border} ${RISK_STYLES[c].bg}`}>
            <p className={`flex items-center gap-2 text-xs font-bold ${RISK_STYLES[c].text}`}>
              <span className="h-3 w-3 rounded-sm" style={{ backgroundColor: RISK_STYLES[c].fill }} />
              {c} · {cuenta(campo, c)} unidades
            </p>
            <p className="mt-1 text-xs text-slate-700">{SIGNIFICADO_CLASE[c]}</p>
          </div>
        ))}
      </div>
      <p className="flex items-center gap-2 text-xs text-slate-600">
        <span className="h-3 w-3 rounded-full border-2 border-white bg-slate-900 shadow" />
        Punto negro: evento histórico registrado (SIT-NORTE, SGC, Alcaldía).
      </p>
    </>
  );
}
