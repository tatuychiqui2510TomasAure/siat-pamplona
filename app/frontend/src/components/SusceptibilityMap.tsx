import { useMemo, useState } from "react";
import { AlertTriangle, Compass, ZoomIn, ZoomOut, RotateCcw } from "lucide-react";
import type {
  ClustersOut,
  ColeccionEventos,
  ColeccionUnidades,
  FeatureUnidad,
} from "../types/api";
import { RISK_STYLES } from "./RiskBadge";

export type MapMode = "predicha" | "manual" | "clusters";

interface Props {
  unidades: ColeccionUnidades;
  eventos: ColeccionEventos;
  clusters: ClustersOut | null;
  mode: MapMode;
  showDrainage: boolean;
  showEvents: boolean;
  selectedId: number | null;
  onSelectUnidad: (id: number) => void;
}

const CLUSTER_COLORS = ["#DC2626", "#D97706", "#0D9488", "#2563EB", "#7C3AED"];

export function SusceptibilityMap({
  unidades,
  eventos,
  clusters,
  mode,
  showDrainage,
  showEvents,
  selectedId,
  onSelectUnidad,
}: Props) {
  const [hovered, setHovered] = useState<FeatureUnidad | null>(null);
  const [zoom, setZoom] = useState(1);

  const projection = useMemo(() => {
    const allCoords = unidades.features.flatMap((f) => f.geometry.coordinates[0]);
    const lons = allCoords.map((c) => c[0]);
    const lats = allCoords.map((c) => c[1]);
    const minLon = Math.min(...lons);
    const maxLon = Math.max(...lons);
    const minLat = Math.min(...lats);
    const maxLat = Math.max(...lats);

    const width = 760;
    const height = 470;
    const pad = 42;
    const spanLon = Math.max(maxLon - minLon, 0.001);
    const spanLat = Math.max(maxLat - minLat, 0.001);

    const project = ([lon, lat]: [number, number] | number[]): [number, number] => {
      const x = pad + ((lon - minLon) / spanLon) * (width - pad * 2);
      const y = height - pad - ((lat - minLat) / spanLat) * (height - pad * 2);
      return [x, y];
    };

    return { width, height, project };
  }, [unidades]);

  const clusterLookup = useMemo(() => {
    const map = new Map<number, { grupo: number; es_anomalia: boolean }>();
    clusters?.unidades.forEach((u) => map.set(u.id_unidad, u));
    return map;
  }, [clusters]);

  const getFill = (f: FeatureUnidad) => {
    if (mode === "predicha") return RISK_STYLES[f.properties.clase_predicha].fill;
    if (mode === "manual") return RISK_STYLES[f.properties.clase_manual].fill;
    const cl = clusterLookup.get(f.id);
    return CLUSTER_COLORS[(cl?.grupo ?? 0) % CLUSTER_COLORS.length];
  };

  return (
    <div className="relative overflow-hidden rounded-2xl border border-slate-200 bg-gradient-to-br from-[#F1F5F3] to-[#E5ECE8] shadow-inner">
      {/* Controles de zoom */}
      <div className="absolute right-3 top-3 z-10 flex flex-col gap-1.5 rounded-xl border border-slate-200/90 bg-white/90 p-1.5 shadow-sm backdrop-blur">
        <button
          onClick={() => setZoom((z) => Math.min(1.6, +(z + 0.15).toFixed(2)))}
          className="rounded-lg p-1.5 text-slate-700 hover:bg-slate-100"
          title="Acercar"
        >
          <ZoomIn className="h-4 w-4" />
        </button>
        <button
          onClick={() => setZoom((z) => Math.max(0.85, +(z - 0.15).toFixed(2)))}
          className="rounded-lg p-1.5 text-slate-700 hover:bg-slate-100"
          title="Alejar"
        >
          <ZoomOut className="h-4 w-4" />
        </button>
        <button
          onClick={() => setZoom(1)}
          className="rounded-lg p-1.5 text-slate-700 hover:bg-slate-100"
          title="Restablecer vista"
        >
          <RotateCcw className="h-4 w-4" />
        </button>
      </div>

      {/* Rosa de los vientos */}
      <div className="pointer-events-none absolute left-3 top-3 z-10 flex items-center gap-1.5 rounded-lg bg-white/85 px-2.5 py-1 text-[11px] font-bold text-slate-700 shadow-sm backdrop-blur">
        <Compass className="h-3.5 w-3.5 text-emerald-700" />
        <span>N · Subcuenca Monteadentro</span>
      </div>

      {/* Leyenda flotante */}
      <div className="absolute bottom-3 left-3 z-10 rounded-xl border border-slate-200/80 bg-white/90 px-3 py-2 text-xs shadow-sm backdrop-blur">
        {mode !== "clusters" ? (
          <div className="flex flex-wrap items-center gap-3">
            {(["Baja", "Media", "Alta"] as const).map((c) => (
              <span key={c} className="inline-flex items-center gap-1.5 font-medium text-slate-700">
                <span
                  className="h-2.5 w-2.5 rounded-sm"
                  style={{ backgroundColor: RISK_STYLES[c].fill }}
                />
                {c}
              </span>
            ))}
            {showEvents && (
              <span className="inline-flex items-center gap-1.5 font-medium text-slate-700">
                <span className="h-2.5 w-2.5 rounded-full border-2 border-white bg-slate-900 shadow" />
                Evento histórico
              </span>
            )}
          </div>
        ) : (
          <div className="flex flex-wrap items-center gap-3">
            {clusters?.grupos.map((g) => (
              <span key={g.grupo} className="inline-flex items-center gap-1.5 font-medium text-slate-700">
                <span
                  className="h-2.5 w-2.5 rounded-sm"
                  style={{ backgroundColor: CLUSTER_COLORS[g.grupo % CLUSTER_COLORS.length] }}
                />
                Grupo {g.grupo} ({g.n_unidades})
              </span>
            ))}
            <span className="inline-flex items-center gap-1 font-semibold text-amber-700">
              <AlertTriangle className="h-3.5 w-3.5" /> Anomalía
            </span>
          </div>
        )}
      </div>

      {/* Nota de esquema */}
      {unidades.meta.geometria_esquematica && (
        <div className="pointer-events-none absolute bottom-3 right-3 z-10 rounded-lg bg-slate-900/75 px-2.5 py-1 text-[10px] font-medium text-white backdrop-blur">
          Geometría esquemática · EPGS:4326
        </div>
      )}

      {/* Canvas SVG GeoJSON */}
      <div className="flex items-center justify-center overflow-auto p-2">
        <svg
          viewBox={`0 0 ${projection.width} ${projection.height}`}
          style={{ transform: `scale(${zoom})`, transformOrigin: "center" }}
          className="h-[380px] w-full transition-transform duration-200 sm:h-[430px]"
        >
          {/* Cuadrícula topográfica sutil */}
          <defs>
            <pattern id="topo-grid" width="38" height="38" patternUnits="userSpaceOnUse">
              <path d="M 38 0 L 0 0 0 38" fill="none" stroke="#CBD5E1" strokeWidth="0.45" strokeOpacity="0.55" />
            </pattern>
          </defs>
          <rect width="100%" height="100%" fill="url(#topo-grid)" />

          {/* Polígonos de microcuencas */}
          {unidades.features.map((f) => {
            const pts = f.geometry.coordinates[0].map((c) => projection.project(c));
            const pathD = pts.map((p, idx) => `${idx === 0 ? "M" : "L"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ") + " Z";
            const cx = pts.reduce((acc, p) => acc + p[0], 0) / pts.length;
            const cy = pts.reduce((acc, p) => acc + p[1], 0) / pts.length;
            const isSelected = selectedId === f.id;
            const isAnomalia = mode === "clusters" && clusterLookup.get(f.id)?.es_anomalia;

            return (
              <g
                key={f.id}
                className="cursor-pointer transition-opacity"
                onClick={() => onSelectUnidad(f.id)}
                onMouseEnter={() => setHovered(f)}
                onMouseLeave={() => setHovered(null)}
              >
                <path
                  d={pathD}
                  fill={getFill(f)}
                  fillOpacity={hovered?.id === f.id || isSelected ? 0.92 : 0.78}
                  stroke={isSelected ? "#0F172A" : "#FFFFFF"}
                  strokeWidth={isSelected ? 3 : 1.6}
                  className="transition-all duration-150"
                />
                <text
                  x={cx}
                  y={cy}
                  textAnchor="middle"
                  dominantBaseline="central"
                  className="pointer-events-none select-none fill-white text-[13px] font-extrabold drop-shadow"
                >
                  {f.id}
                </text>
                {isAnomalia && (
                  <g transform={`translate(${cx + 12}, ${cy - 14})`}>
                    <circle r="9" fill="#FEF3C7" stroke="#D97706" strokeWidth="1.5" />
                    <text textAnchor="middle" dominantBaseline="central" className="fill-amber-800 text-[11px] font-black">
                      !
                    </text>
                  </g>
                )}
              </g>
            );
          })}

          {/* Red de drenaje simulada sobre cauce principal */}
          {showDrainage && (
            <g fill="none" stroke="#0284C7" strokeLinecap="round" strokeOpacity="0.8">
              <path d="M 590 120 Q 480 210 385 260 T 145 390" strokeWidth="3.2" />
              <path d="M 410 150 Q 405 215 385 260" strokeWidth="2" />
              <path d="M 275 190 Q 305 265 260 325" strokeWidth="1.8" />
              <path d="M 550 285 Q 450 295 360 280" strokeWidth="1.8" />
            </g>
          )}

          {/* Marcadores de eventos históricos */}
          {showEvents &&
            eventos.features.map((ev) => {
              const [x, y] = projection.project(ev.geometry.coordinates);
              return (
                <g key={ev.id} className="pointer-events-none">
                  <circle cx={x} cy={y} r="6.5" fill="#0F172A" stroke="#FFFFFF" strokeWidth="2" />
                </g>
              );
            })}
        </svg>
      </div>

      {/* Tooltip al pasar el cursor */}
      {hovered && (
        <div className="pointer-events-none absolute right-3 bottom-12 z-20 w-60 rounded-xl border border-slate-200 bg-white/95 p-3 shadow-lg backdrop-blur">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-bold text-slate-900">{hovered.properties.nombre}</span>
            <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-bold text-slate-600">
              {hovered.properties.codigo}
            </span>
          </div>
          <div className="mt-2 flex items-center justify-between text-xs text-slate-600">
            <span>Prob. clase Alta:</span>
            <span className="font-bold tabular-nums text-slate-900">
              {Math.round(hovered.properties.prob_alta * 100)} %
            </span>
          </div>
          <div className="mt-1 flex items-center justify-between text-xs text-slate-600">
            <span>Manual ({hovered.properties.indice_manual.toFixed(2)}):</span>
            <span className="font-semibold">{hovered.properties.clase_manual}</span>
          </div>
        </div>
      )}
    </div>
  );
}