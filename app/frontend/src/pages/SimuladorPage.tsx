import { useEffect, useMemo, useState } from "react";
import { CloudRain, FlaskConical, Lock, RadioTower, RefreshCw, RotateCcw } from "lucide-react";
import {
  getFichaUnidad,
  getMonitoreo,
  getParametrosAlerta,
  simularEscenario,
  simularLluvia,
} from "../api/client";
import { RISK_STYLES, RiskBadge } from "../components/RiskBadge";
import { SignificadoNiveles } from "../components/SignificadoNiveles";
import { SusceptibilityMap } from "../components/SusceptibilityMap";
import { TopBar } from "../components/TopBar";
import type {
  Clase,
  ColeccionEventos,
  ColeccionUnidades,
  FichaUnidad,
  MonitoreoOut,
  NivelAlerta,
  ParametrosAlerta,
  SeriePrecipitacion,
  SimulacionLluviaOut,
  SimulacionOut,
} from "../types/api";

interface Props {
  unidades: ColeccionUnidades;
  serieLluvia: SeriePrecipitacion | null;
  initialUnidadId?: number;
  onOpenMenu: () => void;
}

type Modo = "simulacion" | "monitoreo";

export const NIVEL_ESTILO: Record<NivelAlerta, { bg: string; text: string; chip: string; hex: string }> = {
  Verde: { bg: "bg-emerald-50", text: "text-emerald-700", chip: "bg-emerald-500", hex: "#16A34A" },
  Amarillo: { bg: "bg-yellow-50", text: "text-yellow-700", chip: "bg-yellow-400", hex: "#EAB308" },
  Naranja: { bg: "bg-orange-50", text: "text-orange-700", chip: "bg-orange-500", hex: "#F97316" },
  Rojo: { bg: "bg-red-50", text: "text-red-700", chip: "bg-red-600", hex: "#DC2626" },
};

const ORDEN_NIVEL: NivelAlerta[] = ["Verde", "Amarillo", "Naranja", "Rojo"];

// Mientras llegan los parámetros reales de la API (estación ISER Pamplona 1981-2026).
const PARAMETROS_INICIALES: ParametrosAlerta["rangos"] = {
  lluvia_24h_mm: { min: 0, max: 77, p99: 29.1, maximo_registrado: 76.2, promedio_dia_lluvioso: 5 },
  lluvia_30d_mm: { min: 0, max: 465, p99: 261.3, maximo_registrado: 464.8, promedio: 78.4 },
};

export function SimuladorPage({ unidades, serieLluvia, initialUnidadId = 2, onOpenMenu }: Props) {
  const [modo, setModo] = useState<Modo>("simulacion");

  return (
    <div className="min-h-screen">
      <TopBar
        eyebrow="Susceptibilidad (dónde) × lluvia (cuándo)"
        title="Simulador y monitoreo"
        onOpenMenu={onOpenMenu}
        actions={
          <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-sm">
            {(
              [
                ["simulacion", "Simulación", FlaskConical],
                ["monitoreo", "Monitoreo", RadioTower],
              ] as const
            ).map(([valor, texto, Icono]) => (
              <button
                key={valor}
                onClick={() => setModo(valor)}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  modo === valor ? "bg-emerald-700 text-white" : "text-slate-600 hover:bg-slate-50"
                }`}
              >
                <Icono className="h-3.5 w-3.5" />
                {texto}
              </button>
            ))}
          </div>
        }
      />
      <main className="mx-auto max-w-7xl space-y-5 p-4 sm:p-6">
        {modo === "simulacion" ? (
          <ModoSimulacion unidades={unidades} serieLluvia={serieLluvia} initialUnidadId={initialUnidadId} />
        ) : (
          <ModoMonitoreo unidades={unidades} />
        )}
      </main>
    </div>
  );
}

// ------------------------------------------------------------------ Simulación ("¿qué pasaría si...?")

function ModoSimulacion({
  unidades,
  serieLluvia,
  initialUnidadId,
}: {
  unidades: ColeccionUnidades;
  serieLluvia: SeriePrecipitacion | null;
  initialUnidadId: number;
}) {
  const [unidadId, setUnidadId] = useState<number>(initialUnidadId);
  const [ficha, setFicha] = useState<FichaUnidad | null>(null);
  const [params, setParams] = useState<ParametrosAlerta | null>(null);
  const rangos = params?.rangos ?? PARAMETROS_INICIALES;

  const [lluvia24, setLluvia24] = useState(5);
  const [lluvia30, setLluvia30] = useState(78);
  const [cobertura, setCobertura] = useState<number | null>(null);

  const [suscept, setSuscept] = useState<SimulacionOut | null>(null);
  const [lluvia, setLluvia] = useState<SimulacionLluviaOut | null>(null);

  useEffect(() => {
    getParametrosAlerta().then(setParams).catch(() => setParams(null));
  }, []);

  useEffect(() => {
    let activo = true;
    getFichaUnidad(unidadId).then((f) => {
      if (!activo) return;
      setFicha(f);
      setCobertura(f.ambientales.cobertura_boscosa_pct);
    });
    return () => {
      activo = false;
    };
  }, [unidadId]);

  // Susceptibilidad: solo cambia la cobertura; el terreno queda como está.
  useEffect(() => {
    if (cobertura === null) return;
    let activo = true;
    simularEscenario({ id_unidad: unidadId, atributos: { cobertura_boscosa_pct: cobertura } }).then((r) => {
      if (activo) setSuscept(r);
    });
    return () => {
      activo = false;
    };
  }, [unidadId, cobertura]);

  // Lluvia: modelo de alerta (lluvia antecedente) + matriz con la clase del escenario.
  const clase = suscept?.escenario.clase_predicha ?? null;
  useEffect(() => {
    let activo = true;
    const t = setTimeout(() => {
      simularLluvia({ lluvia_24h_mm: lluvia24, lluvia_30d_mm: Math.max(lluvia30, lluvia24), clase_susceptibilidad: clase })
        .then((r) => activo && setLluvia(r))
        .catch(() => activo && setLluvia(null));
    }, 120);
    return () => {
      activo = false;
      clearTimeout(t);
    };
  }, [lluvia24, lluvia30, clase]);

  const restablecer = () => {
    setLluvia24(5);
    setLluvia30(78);
    if (ficha) setCobertura(ficha.ambientales.cobertura_boscosa_pct);
  };

  const final = lluvia?.alerta_final ?? null;
  const maxRain = Math.max(...(serieLluvia?.serie.map((p) => p.valor_mm) ?? [1]), 1);

  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
      <section className="space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-bento lg:col-span-6">
        <div className="flex items-end gap-3">
          <div className="flex-1">
            <label className="block text-xs font-bold text-slate-700">Unidad</label>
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
          <button
            onClick={restablecer}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Restablecer
          </button>
        </div>

        {/* Terreno: solo lectura */}
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
          <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
            <Lock className="h-3 w-3" /> Terreno de la unidad (fijo)
          </p>
          <div className="mt-3 grid grid-cols-3 gap-3 text-center">
            {[
              ["Pendiente media", ficha?.atributos.pendiente_media, "%"],
              ["Índice de Melton", ficha?.atributos.melton, ""],
              ["Densidad de drenaje", ficha?.atributos.densidad_drenaje, "km/km²"],
            ].map(([texto, valor, unidad]) => (
              <div key={texto as string}>
                <p className="text-lg font-extrabold tabular-nums text-slate-900">
                  {typeof valor === "number" ? valor.toFixed(2) : "—"}
                  <span className="ml-0.5 text-[10px] font-semibold text-slate-400">{unidad}</span>
                </p>
                <p className="text-[10px] font-medium text-slate-500">{texto}</p>
              </div>
            ))}
          </div>
          <p className="mt-3 text-[10px] leading-relaxed text-slate-500">
            La morfometría no cambia de un día para otro, por eso no se simula. Solo se mueven las variables
            que sí cambian: la lluvia y la cobertura.
          </p>
        </div>

        <ControlConMarcas
          titulo="Lluvia del día (24 h)"
          unidad="mm"
          valor={lluvia24}
          min={0}
          max={rangos.lluvia_24h_mm.max}
          paso={0.5}
          onCambio={(v) => {
            setLluvia24(v);
            if (lluvia30 < v) setLluvia30(v);
          }}
          marcas={[
            { valor: rangos.lluvia_24h_mm.promedio_dia_lluvioso ?? 5, texto: "Promedio día lluvioso" },
            { valor: rangos.lluvia_24h_mm.p99, texto: "1 % de los días" },
            { valor: rangos.lluvia_24h_mm.maximo_registrado, texto: "Máximo registrado" },
          ]}
        />
        <ControlConMarcas
          titulo="Lluvia acumulada 30 días"
          unidad="mm"
          valor={lluvia30}
          min={0}
          max={rangos.lluvia_30d_mm.max}
          paso={1}
          onCambio={(v) => setLluvia30(Math.max(v, lluvia24))}
          marcas={[
            { valor: rangos.lluvia_30d_mm.promedio ?? 78, texto: "Promedio" },
            { valor: rangos.lluvia_30d_mm.p99, texto: "1 % de los meses" },
            { valor: rangos.lluvia_30d_mm.maximo_registrado, texto: "Máximo registrado" },
          ]}
        />
        <ControlConMarcas
          titulo="Cobertura boscosa"
          unidad="%"
          valor={cobertura ?? 0}
          min={0}
          max={100}
          paso={1}
          onCambio={setCobertura}
          marcas={[
            { valor: 50, texto: "Promedio de las 160 unidades" },
            ...(ficha ? [{ valor: ficha.ambientales.cobertura_boscosa_pct, texto: "Valor actual" }] : []),
          ]}
        />
        <p className="text-[10px] leading-relaxed text-slate-400">
          Rangos y marcas: estación IDEAM ISER Pamplona, 1981-2026. No se permite lluvia por encima del máximo
          registrado porque el modelo nunca vio esos valores y extrapolaría mal.
        </p>
      </section>

      <div className="space-y-5 lg:col-span-6">
        {/* Alerta final */}
        <section
          className={`rounded-2xl border border-slate-200 p-6 shadow-bento ${final ? NIVEL_ESTILO[final].bg : "bg-white"}`}
        >
          <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">Alerta del escenario</p>
          <p className={`mt-1 text-4xl font-extrabold ${final ? NIVEL_ESTILO[final].text : "text-slate-400"}`}>
            {final ?? "—"}
          </p>
          <p className="mt-1 text-xs text-slate-600">
            Susceptibilidad <b>{clase ?? "—"}</b> × lluvia <b>{lluvia?.lluvia.nivel ?? "—"}</b>
          </p>
          {params && <MatrizAlerta params={params} clase={clase} nivel={lluvia?.lluvia.nivel ?? null} />}
        </section>

        {/* Dónde: susceptibilidad */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-bento">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                Dónde · susceptibilidad (Random Forest)
              </p>
              {suscept && (
                <p className={`mt-1 text-2xl font-extrabold ${RISK_STYLES[suscept.escenario.clase_predicha].text}`}>
                  {suscept.escenario.clase_predicha}
                </p>
              )}
            </div>
            {suscept?.base && (
              <div className="text-right">
                <p className="text-[11px] font-semibold text-slate-400">Cobertura actual</p>
                <div className="mt-1">
                  <RiskBadge clase={suscept.base.clase_predicha} size="md" />
                </div>
              </div>
            )}
          </div>
          {suscept && (
            <div className="mt-4 space-y-2.5">
              {(["Baja", "Media", "Alta"] as const).map((c) => {
                const pct = Math.round(suscept.escenario.probabilidades[c] * 100);
                const delta = suscept.diferencia_puntos?.[c] ?? 0;
                return (
                  <div key={c} className="grid grid-cols-12 items-center gap-2 text-xs">
                    <span className="col-span-2 font-semibold text-slate-600">{c}</span>
                    <div className="col-span-6 h-2.5 overflow-hidden rounded-full bg-slate-100">
                      <div
                        className={`h-full rounded-full ${RISK_STYLES[c].bar} transition-all duration-200`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                    <span className="col-span-2 text-right font-bold tabular-nums text-slate-900">{pct} %</span>
                    <span
                      className={`col-span-2 text-right font-bold tabular-nums ${
                        delta > 0 ? "text-red-600" : delta < 0 ? "text-emerald-600" : "text-slate-400"
                      }`}
                    >
                      {delta > 0 ? `+${delta}` : delta} pp
                    </span>
                  </div>
                );
              })}
            </div>
          )}
        </section>

        {/* Cuándo: lluvia */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-bento">
          <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
            Cuándo · lluvia antecedente (regresión logística)
          </p>
          {lluvia && (
            <div className="mt-2 grid grid-cols-4 gap-3 text-center">
              <div className={`rounded-xl px-2 py-2 ${NIVEL_ESTILO[lluvia.lluvia.nivel].bg}`}>
                <p className={`text-lg font-extrabold ${NIVEL_ESTILO[lluvia.lluvia.nivel].text}`}>
                  {lluvia.lluvia.nivel}
                </p>
                <p className="text-[10px] text-slate-500">Nivel por lluvia</p>
              </div>
              <Dato valor={`${lluvia.lluvia.lluvia_72h_mm}`} unidad="mm" texto="Lluvia 72 h" />
              <Dato valor={`${lluvia.lluvia.lluvia_30d_mm}`} unidad="mm" texto="Lluvia 30 días" />
              <Dato valor={lluvia.lluvia.humedad_suelo_estimada.toFixed(2)} unidad="" texto="Humedad suelo (est.)" />
            </div>
          )}
          {params && (
            <p className="mt-3 text-[10px] leading-relaxed text-slate-400">
              Umbrales sacados de 45 años de días: Amarillo lo superan el 10 % de los días, Naranja el 3 %, Rojo el
              1 %. De los
              89 días con evento, el {Math.round(params.eventos_sobre_umbral.Amarillo * 100)} % estuvo en Amarillo o
              más.
            </p>
          )}
        </section>

        <SignificadoNiveles compacto />

        {serieLluvia && (
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-bento">
            <div className="flex items-center gap-2">
              <CloudRain className="h-4 w-4 text-sky-600" />
              <div>
                <h3 className="text-xs font-bold text-slate-900">
                  Referencia climática · Estación {serieLluvia.estacion.nombre}
                </h3>
                <p className="text-[11px] text-slate-500">
                  {serieLluvia.estacion.fuente} · Máx. mensual: {serieLluvia.resumen.maximo_mm} mm
                </p>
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
                  <span className="text-[9px] font-medium text-slate-400">{pt.fecha.slice(5)}</span>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}

function Dato({ valor, unidad, texto }: { valor: string; unidad: string; texto: string }) {
  return (
    <div className="rounded-xl bg-slate-50 px-2 py-2">
      <p className="text-lg font-extrabold tabular-nums text-slate-900">
        {valor}
        <span className="ml-0.5 text-[10px] font-semibold text-slate-400">{unidad}</span>
      </p>
      <p className="text-[10px] text-slate-500">{texto}</p>
    </div>
  );
}

function ControlConMarcas({
  titulo,
  unidad,
  valor,
  min,
  max,
  paso,
  onCambio,
  marcas,
}: {
  titulo: string;
  unidad: string;
  valor: number;
  min: number;
  max: number;
  paso: number;
  onCambio: (v: number) => void;
  marcas: Array<{ valor: number; texto: string }>;
}) {
  const pos = (v: number) => `${((v - min) / (max - min)) * 100}%`;
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs">
        <span className="font-semibold text-slate-700">{titulo}</span>
        <span className="rounded-lg bg-slate-100 px-2 py-0.5 font-bold tabular-nums text-slate-900">
          {valor} {unidad}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={paso}
        value={valor}
        onChange={(e) => onCambio(Number(e.target.value))}
        className="siat-slider w-full"
      />
      <div className="relative h-7">
        {marcas.map((m, i) => (
          <button
            key={m.texto}
            type="button"
            onClick={() => onCambio(m.valor)}
            title={`${m.texto}: ${m.valor} ${unidad} (clic para usarlo)`}
            className="group absolute top-0 -translate-x-1/2 text-center"
            style={{ left: pos(m.valor) }}
          >
            <span className="mx-auto block h-2 w-px bg-slate-400" />
            <span
              className={`block whitespace-nowrap text-[9px] font-semibold text-slate-500 group-hover:text-emerald-700 ${
                i % 2 ? "mt-2.5" : ""
              }`}
            >
              {m.texto}
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}

function MatrizAlerta({
  params,
  clase,
  nivel,
}: {
  params: ParametrosAlerta;
  clase: Clase | null;
  nivel: NivelAlerta | null;
}) {
  return (
    <div className="mt-4 overflow-hidden rounded-xl border border-slate-200 bg-white/70 text-[10px]">
      <div className="grid grid-cols-5 border-b border-slate-200 font-bold text-slate-500">
        <span className="px-2 py-1">Suscept. \ lluvia</span>
        {params.niveles.map((n) => (
          <span key={n} className="px-2 py-1 text-center">
            {n}
          </span>
        ))}
      </div>
      {(["Alta", "Media", "Baja"] as const).map((c) => (
        <div key={c} className="grid grid-cols-5">
          <span className="px-2 py-1 font-bold text-slate-600">{c}</span>
          {params.matriz[c].map((celda, j) => {
            const activa = c === clase && params.niveles[j] === nivel;
            return (
              <span
                key={j}
                className={`m-0.5 rounded px-1 py-1 text-center font-semibold text-white ${NIVEL_ESTILO[celda].chip} ${
                  activa ? "ring-2 ring-slate-900 ring-offset-1" : "opacity-60"
                }`}
              >
                {celda}
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
}

// ------------------------------------------------------------------ Monitoreo (Open-Meteo)

const SIN_EVENTOS = { type: "FeatureCollection", features: [] } as const;

function ModoMonitoreo({ unidades }: { unidades: ColeccionUnidades }) {
  const [datos, setDatos] = useState<MonitoreoOut | null>(null);
  // Día que pinta el mapa: 0 = hoy, 1..7 = pronóstico, -1 = peor alerta de la semana.
  const [dia, setDia] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState(false);
  const [elegida, setElegida] = useState<number | null>(null);

  const cargar = (forzar = false) => {
    setCargando(true);
    setError(null);
    getMonitoreo(forzar)
      .then(setDatos)
      .catch((e: Error) => setError(e.message))
      .finally(() => setCargando(false));
  };

  useEffect(() => cargar(), []);

  const ordenadas = useMemo(
    () =>
      [...(datos?.unidades ?? [])].sort(
        (a, b) =>
          ORDEN_NIVEL.indexOf(b.peor_alerta_7d) - ORDEN_NIVEL.indexOf(a.peor_alerta_7d) ||
          ORDEN_NIVEL.indexOf(b.alerta) - ORDEN_NIVEL.indexOf(a.alerta) ||
          b.lluvia_72h_mm - a.lluvia_72h_mm,
      ),
    [datos],
  );
  const detalle = ordenadas.find((u) => u.id_unidad === elegida) ?? ordenadas[0];

  const dias = datos?.unidades[0]?.pronostico.map((d) => d.fecha) ?? [];
  const alertaDe = (u: MonitoreoOut["unidades"][number]): NivelAlerta =>
    dia === -1 ? u.peor_alerta_7d : dia === 0 ? u.alerta : (u.pronostico[dia]?.alerta ?? u.alerta);
  const colores = useMemo(
    () => Object.fromEntries((datos?.unidades ?? []).map((u) => [u.id_unidad, NIVEL_ESTILO[alertaDe(u)].hex])),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [datos, dia],
  );
  const detalleHover = useMemo(
    () =>
      Object.fromEntries(
        (datos?.unidades ?? []).map((u) => {
          const lluvia = dia > 0 ? `${u.pronostico[dia]?.lluvia_mm ?? 0} mm ese día` : `${u.lluvia_72h_mm} mm en 72 h`;
          return [u.id_unidad, `Alerta ${alertaDe(u)} · ${lluvia}`];
        }),
      ),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [datos, dia],
  );
  const conteoDia = ORDEN_NIVEL.map((n) => [n, (datos?.unidades ?? []).filter((u) => alertaDe(u) === n).length] as const);

  return (
    <div className="space-y-5">
      <section className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-bento">
        <div>
          <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Alerta de hoy por unidad</p>
          <p className="mt-0.5 text-xs text-slate-500">
            Lluvia real (30 días) y pronóstico (7 días) en el centroide de cada unidad. Sin controles: el modelo se
            alimenta solo.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {datos &&
            ORDEN_NIVEL.map((n) => (
              <span
                key={n}
                className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-bold ${NIVEL_ESTILO[n].bg} ${NIVEL_ESTILO[n].text}`}
              >
                <span className={`h-2 w-2 rounded-full ${NIVEL_ESTILO[n].chip}`} />
                {datos.conteo_alerta_hoy[n]} {n}
              </span>
            ))}
          <button
            onClick={() => cargar(true)}
            disabled={cargando}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${cargando ? "animate-spin" : ""}`} />
            Actualizar
          </button>
        </div>
      </section>

      {cargando && !datos && (
        <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-500">
          Consultando Open-Meteo para las 160 unidades (puede tardar unos segundos)…
        </p>
      )}
      {error && <p className="rounded-xl bg-red-50 p-4 text-sm font-medium text-red-700">{error}</p>}

      {datos && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-bento">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-bold text-slate-900">Mapa de alerta</h3>
              <p className="text-xs text-slate-500">
                Cada unidad pintada con su alerta (susceptibilidad × lluvia). Pasa el cursor para ver el código y la
                lluvia; haz clic para ver el detalle.
              </p>
            </div>
            <div className="flex flex-wrap gap-1">
              {[
                [-1, "Peor de la semana"],
                ...dias.map((f, i) => [i, i === 0 ? "Hoy" : f.slice(8) + "/" + f.slice(5, 7)] as const),
              ].map(([valor, texto]) => (
                <button
                  key={valor}
                  onClick={() => setDia(valor as number)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${
                    dia === valor ? "bg-emerald-700 text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                  }`}
                >
                  {texto}
                </button>
              ))}
            </div>
          </div>
          <div className="mt-3">
            <SusceptibilityMap
              unidades={unidades}
              eventos={SIN_EVENTOS as unknown as ColeccionEventos}
              clusters={null}
              mode="predicha"
              showDrainage
              showEvents={false}
              selectedId={detalle?.id_unidad ?? null}
              onSelectUnidad={setElegida}
              colores={colores}
              detalleHover={detalleHover}
              leyenda={conteoDia.map(([n, c]) => ({ texto: `${n} (${c})`, color: NIVEL_ESTILO[n].hex }))}
            />
          </div>
        </section>
      )}

      {datos && <SignificadoNiveles />}

      {datos && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-bento lg:col-span-7">
            <h3 className="text-sm font-bold text-slate-900">Unidades ordenadas por la peor alerta de la semana</h3>
            <div className="mt-3 max-h-[520px] overflow-y-auto">
              <table className="w-full text-xs">
                <thead className="sticky top-0 bg-white text-[10px] uppercase tracking-wider text-slate-400">
                  <tr>
                    <th className="py-2 text-left">Unidad</th>
                    <th className="text-left">Suscept.</th>
                    <th className="text-right">72 h</th>
                    <th className="text-center">Hoy</th>
                    <th className="text-left pl-3">Próximos 7 días</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {ordenadas.map((u) => (
                    <tr
                      key={u.id_unidad}
                      onClick={() => setElegida(u.id_unidad)}
                      className={`cursor-pointer hover:bg-slate-50 ${detalle?.id_unidad === u.id_unidad ? "bg-emerald-50/60" : ""}`}
                    >
                      <td className="py-2 font-bold text-slate-800">{u.codigo}</td>
                      <td>
                        <RiskBadge clase={u.clase_susceptibilidad} />
                      </td>
                      <td className="text-right tabular-nums text-slate-700">{u.lluvia_72h_mm} mm</td>
                      <td className="text-center">
                        <span className={`inline-block h-3 w-3 rounded-full ${NIVEL_ESTILO[u.alerta].chip}`} title={u.alerta} />
                      </td>
                      <td className="pl-3">
                        <div className="flex gap-1">
                          {u.pronostico.slice(1).map((d) => (
                            <span
                              key={d.fecha}
                              title={`${d.fecha}: ${d.lluvia_mm} mm · ${d.alerta}`}
                              className={`h-3 w-4 rounded-sm ${NIVEL_ESTILO[d.alerta].chip}`}
                            />
                          ))}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {detalle && (
            <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-bento lg:col-span-5">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-slate-900">{detalle.codigo}</h3>
                <span
                  className={`rounded-lg px-2.5 py-1 text-xs font-bold ${NIVEL_ESTILO[detalle.alerta].bg} ${NIVEL_ESTILO[detalle.alerta].text}`}
                >
                  Hoy: {detalle.alerta}
                </span>
              </div>
              <div className="grid grid-cols-3 gap-2 text-center">
                <Dato valor={`${detalle.lluvia_24h_mm}`} unidad="mm" texto="Lluvia 24 h" />
                <Dato valor={`${detalle.lluvia_72h_mm}`} unidad="mm" texto="Lluvia 72 h" />
                <Dato valor={`${detalle.lluvia_30d_mm}`} unidad="mm" texto="Lluvia 30 días" />
              </div>
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Pronóstico</p>
                <div className="mt-2 flex h-28 items-end gap-2">
                  {detalle.pronostico.map((d) => {
                    const maxP = Math.max(5, ...detalle.pronostico.map((x) => x.lluvia_mm));
                    return (
                      <div key={d.fecha} className="flex flex-1 flex-col items-center gap-1">
                        <span className="text-[9px] tabular-nums text-slate-500">{d.lluvia_mm}</span>
                        <div
                          className="w-full rounded-t-md"
                          style={{
                            height: `${Math.max(4, (d.lluvia_mm / maxP) * 70)}px`,
                            backgroundColor: NIVEL_ESTILO[d.alerta].hex,
                          }}
                          title={`${d.fecha}: ${d.lluvia_mm} mm · alerta ${d.alerta}`}
                        />
                        <span className="text-[9px] font-medium text-slate-400">{d.fecha.slice(5)}</span>
                      </div>
                    );
                  })}
                </div>
              </div>
              <p className="text-[10px] leading-relaxed text-slate-400">
                Fuente: {datos.fuente}. Centroides: {datos.centroides}. Actualizado {datos.actualizado.replace("T", " ")}.
                El pronóstico es de modelos meteorológicos globales, no de una estación en el sitio.
              </p>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
