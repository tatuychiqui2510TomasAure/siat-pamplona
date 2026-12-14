import { useEffect, useMemo, useRef, useState, type PointerEvent as EventoPuntero, type MouseEvent as EventoRaton } from "react";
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
  /** Si se da, un clic en el mapa entrega la coordenada (lon, lat) en vez de elegir la unidad. */
  onPickPoint?: (lon: number, lat: number) => void;
  /** Puntos extra (reportes ciudadanos, punto elegido...). */
  marcadores?: Marcador[];
  onSelectMarcador?: (id: number) => void;
  /** Color por unidad que reemplaza el de la clase (p. ej. la alerta de hoy en Monitoreo). */
  colores?: Record<number, string>;
  /** Leyenda que acompaña a `colores`. */
  leyenda?: Array<{ texto: string; color: string }>;
  /** Línea extra del recuadro al pasar el cursor, por unidad. */
  detalleHover?: Record<number, string>;
}

export interface Marcador {
  id: number;
  lon: number;
  lat: number;
  color: string;
  titulo: string;
  resaltado?: boolean;
}

interface Vista {
  x: number;
  y: number;
  w: number;
  h: number;
}

const ZOOM_MAX = 8;
const ZOOM_ETIQUETAS = 2.2;

export const CLUSTER_COLORS = ["#DC2626", "#D97706", "#0D9488", "#2563EB", "#7C3AED"];

export function SusceptibilityMap({
  unidades,
  eventos,
  clusters,
  mode,
  showDrainage,
  showEvents,
  selectedId,
  onSelectUnidad,
  onPickPoint,
  marcadores = [],
  onSelectMarcador,
  colores,
  leyenda,
  detalleHover,
}: Props) {
  const [hovered, setHovered] = useState<FeatureUnidad | null>(null);
  // Vista del SVG (viewBox): se mueve arrastrando con el clic sostenido y se acerca con la rueda.
  const [vista, setVista] = useState<Vista | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);
  const arrastre = useRef<{ x: number; y: number; vista: Vista; movido: boolean } | null>(null);
  const [arrastrando, setArrastrando] = useState(false);

  const projection = useMemo(() => {
    const allCoords = unidades.features.flatMap((f) => f.geometry.coordinates[0]);
    const lons = allCoords.map((c) => c[0]);
    const lats = allCoords.map((c) => c[1]);
    const minLon = Math.min(...lons);
    const maxLon = Math.max(...lons);
    const minLat = Math.min(...lats);
    const maxLat = Math.max(...lats);

    const width = 900;
    const height = 560;
    const pad = 42;
    const spanLon = Math.max(maxLon - minLon, 0.001);
    const spanLat = Math.max(maxLat - minLat, 0.001);

    const project = ([lon, lat]: [number, number] | number[]): [number, number] => {
      const x = pad + ((lon - minLon) / spanLon) * (width - pad * 2);
      const y = height - pad - ((lat - minLat) / spanLat) * (height - pad * 2);
      return [x, y];
    };

    const invert = (x: number, y: number): [number, number] => [
      minLon + ((x - pad) / (width - pad * 2)) * spanLon,
      minLat + ((height - pad - y) / (height - pad * 2)) * spanLat,
    ];

    return { width, height, project, invert };
  }, [unidades]);

  const base: Vista = { x: 0, y: 0, w: projection.width, h: projection.height };
  const v = vista ?? base;
  const zoom = base.w / v.w;

  // Convierte un punto de la pantalla a coordenadas del SVG.
  const aSvg = (clientX: number, clientY: number, ref: Vista) => {
    const rect = svgRef.current!.getBoundingClientRect();
    // El SVG usa preserveAspectRatio="xMidYMid meet": misma escala en x e y.
    const escala = Math.min(rect.width / ref.w, rect.height / ref.h);
    const offX = (rect.width - ref.w * escala) / 2;
    const offY = (rect.height - ref.h * escala) / 2;
    return {
      x: ref.x + (clientX - rect.left - offX) / escala,
      y: ref.y + (clientY - rect.top - offY) / escala,
      escala,
    };
  };

  const acotar = (nueva: Vista): Vista => {
    const w = Math.min(base.w, Math.max(base.w / ZOOM_MAX, nueva.w));
    const h = (w * base.h) / base.w;
    // Deja salir el mapa hasta la mitad de la vista, no más.
    const x = Math.min(base.w - w / 2, Math.max(-w / 2, nueva.x));
    const y = Math.min(base.h - h / 2, Math.max(-h / 2, nueva.y));
    return { x, y, w, h };
  };

  const acercar = (factor: number, centro?: { x: number; y: number }) => {
    const c = centro ?? { x: v.x + v.w / 2, y: v.y + v.h / 2 };
    const w = v.w / factor;
    const h = v.h / factor;
    setVista(acotar({ x: c.x - ((c.x - v.x) / v.w) * w, y: c.y - ((c.y - v.y) / v.h) * h, w, h }));
  };

  // La rueda acerca hacia el cursor. Se registra a mano para poder llamar preventDefault (React la marca pasiva).
  useEffect(() => {
    const svg = svgRef.current;
    if (!svg) return;
    const alGirar = (e: WheelEvent) => {
      e.preventDefault();
      setVista((actual) => {
        const ref = actual ?? base;
        const p = aSvg(e.clientX, e.clientY, ref);
        const factor = e.deltaY < 0 ? 1.2 : 1 / 1.2;
        const w = ref.w / factor;
        const h = ref.h / factor;
        return acotar({ x: p.x - ((p.x - ref.x) / ref.w) * w, y: p.y - ((p.y - ref.y) / ref.h) * h, w, h });
      });
    };
    svg.addEventListener("wheel", alGirar, { passive: false });
    return () => svg.removeEventListener("wheel", alGirar);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projection]);

  const alPresionar = (e: EventoPuntero<SVGSVGElement>) => {
    if (e.button !== 0) return;
    arrastre.current = { x: e.clientX, y: e.clientY, vista: v, movido: false };
  };

  const alMover = (e: EventoPuntero<SVGSVGElement>) => {
    const a = arrastre.current;
    if (!a) return;
    const dx = e.clientX - a.x;
    const dy = e.clientY - a.y;
    if (!a.movido && Math.hypot(dx, dy) < 4) return; // umbral: un clic corto sigue seleccionando
    if (!a.movido) {
      a.movido = true;
      setArrastrando(true);
      setHovered(null);
      svgRef.current?.setPointerCapture(e.pointerId);
    }
    const { escala } = aSvg(e.clientX, e.clientY, a.vista);
    setVista(acotar({ ...a.vista, x: a.vista.x - dx / escala, y: a.vista.y - dy / escala }));
  };

  const alSoltar = (e: EventoPuntero<SVGSVGElement>) => {
    if (arrastre.current?.movido) svgRef.current?.releasePointerCapture(e.pointerId);
    // Se limpia después del click, para que el click que cierra un arrastre no seleccione una unidad.
    setTimeout(() => {
      arrastre.current = null;
    }, 0);
    setArrastrando(false);
  };

  const seleccionar = (id: number) => {
    if (arrastre.current?.movido || onPickPoint) return;
    onSelectUnidad(id);
  };

  const alHacerClic = (e: EventoRaton<SVGSVGElement>) => {
    if (!onPickPoint || arrastre.current?.movido) return;
    const p = aSvg(e.clientX, e.clientY, v);
    const [lon, lat] = projection.invert(p.x, p.y);
    onPickPoint(+lon.toFixed(6), +lat.toFixed(6));
  };

  // Los números de unidad solo se ven con zoom (o en la unidad bajo el cursor o seleccionada).
  const mostrarEtiquetas = zoom >= ZOOM_ETIQUETAS;

  const clusterLookup = useMemo(() => {
    const map = new Map<number, { grupo: number; es_anomalia: boolean }>();
    clusters?.unidades.forEach((u) => map.set(u.id_unidad, u));
    return map;
  }, [clusters]);

  const getFill = (f: FeatureUnidad) => {
    if (colores) return colores[f.id] ?? "#CBD5E1";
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
          onClick={() => acercar(1.4)}
          className="rounded-lg p-1.5 text-slate-700 hover:bg-slate-100"
          title="Acercar"
        >
          <ZoomIn className="h-4 w-4" />
        </button>
        <button
          onClick={() => acercar(1 / 1.4)}
          className="rounded-lg p-1.5 text-slate-700 hover:bg-slate-100"
          title="Alejar"
        >
          <ZoomOut className="h-4 w-4" />
        </button>
        <button
          onClick={() => setVista(null)}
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
        {leyenda ? (
          <div className="flex flex-wrap items-center gap-3">
            {leyenda.map((l) => (
              <span key={l.texto} className="inline-flex items-center gap-1.5 font-medium text-slate-700">
                <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: l.color }} />
                {l.texto}
              </span>
            ))}
          </div>
        ) : mode !== "clusters" ? (
          <div className="flex flex-wrap items-center gap-3">
            <span className="font-semibold text-slate-500">Susceptibilidad (qué tan propensa es la zona):</span>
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

      {/* Ayuda de navegación */}
      <div className="pointer-events-none absolute left-3 top-11 z-10 rounded-lg bg-white/80 px-2 py-0.5 text-[10px] font-medium text-slate-500 backdrop-blur">
        Arrastra para mover · rueda para acercar · {zoom.toFixed(1)}×
      </div>

      {/* Nota de esquema */}
      {unidades.meta.geometria_esquematica && (
        <div className="pointer-events-none absolute bottom-3 right-3 z-10 rounded-lg bg-slate-900/75 px-2.5 py-1 text-[10px] font-medium text-white backdrop-blur">
          Geometría esquemática · EPGS:4326
        </div>
      )}

      {/* Canvas SVG GeoJSON */}
      <div className="p-2">
        <svg
          ref={svgRef}
          viewBox={`${v.x} ${v.y} ${v.w} ${v.h}`}
          preserveAspectRatio="xMidYMid meet"
          onPointerDown={alPresionar}
          onPointerMove={alMover}
          onPointerUp={alSoltar}
          onPointerCancel={alSoltar}
          onClick={alHacerClic}
          className={`h-[480px] w-full touch-none select-none sm:h-[600px] ${arrastrando ? "cursor-grabbing" : onPickPoint ? "cursor-crosshair" : "cursor-grab"}`}
        >
          {/* Cuadrícula topográfica sutil */}
          <defs>
            <pattern id="topo-grid" width="38" height="38" patternUnits="userSpaceOnUse">
              <path d="M 38 0 L 0 0 0 38" fill="none" stroke="#CBD5E1" strokeWidth="0.45" strokeOpacity="0.55" />
            </pattern>
          </defs>
          <rect x={-base.w} y={-base.h} width={base.w * 3} height={base.h * 3} fill="url(#topo-grid)" />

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
                className={arrastrando ? "" : "cursor-pointer"}
                onClick={() => seleccionar(f.id)}
                onMouseEnter={() => !arrastrando && setHovered(f)}
                onMouseLeave={() => setHovered(null)}
              >
                <path
                  d={pathD}
                  fill={getFill(f)}
                  fillOpacity={hovered?.id === f.id || isSelected ? 0.92 : 0.78}
                  stroke={isSelected ? "#0F172A" : "#FFFFFF"}
                  strokeWidth={(isSelected ? 3 : 1.6) / Math.sqrt(zoom)}
                  className="transition-all duration-150"
                />
                {(mostrarEtiquetas || hovered?.id === f.id || isSelected) && (
                  <text
                    x={cx}
                    y={cy}
                    textAnchor="middle"
                    dominantBaseline="central"
                    fontSize={13 / Math.sqrt(zoom)}
                    className="pointer-events-none select-none fill-white font-extrabold drop-shadow"
                  >
                    {f.id}
                  </text>
                )}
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
            <g fill="none" stroke="#0284C7" strokeLinecap="round" strokeOpacity="0.8" transform={`scale(${projection.width / 760} ${projection.height / 470})`}>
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
                  <circle cx={x} cy={y} r={6.5 / Math.sqrt(zoom)} fill="#0F172A" stroke="#FFFFFF" strokeWidth={2 / Math.sqrt(zoom)} />
                </g>
              );
            })}
          {/* Marcadores extra: reportes ciudadanos o punto elegido */}
          {marcadores.map((m) => {
            const [x, y] = projection.project([m.lon, m.lat]);
            const r = (m.resaltado ? 9 : 7) / Math.sqrt(zoom);
            return (
              <g
                key={`m-${m.id}`}
                className={onSelectMarcador ? "cursor-pointer" : "pointer-events-none"}
                onClick={(e) => {
                  if (!onSelectMarcador || arrastre.current?.movido) return;
                  e.stopPropagation();
                  onSelectMarcador(m.id);
                }}
              >
                <title>{m.titulo}</title>
                <path
                  d={`M ${x} ${y} l ${-r * 0.8} ${-r * 1.6} a ${r} ${r} 0 1 1 ${r * 1.6} 0 Z`}
                  fill={m.color}
                  stroke={m.resaltado ? "#0F172A" : "#FFFFFF"}
                  strokeWidth={2 / Math.sqrt(zoom)}
                />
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
          {detalleHover?.[hovered.id] && (
            <p className="mt-1.5 border-t border-slate-100 pt-1.5 text-xs font-semibold text-slate-800">
              {detalleHover[hovered.id]}
            </p>
          )}
        </div>
      )}
    </div>
  );
}