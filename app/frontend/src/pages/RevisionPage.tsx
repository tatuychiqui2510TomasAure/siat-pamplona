import { useCallback, useEffect, useMemo, useState } from "react";
import { Check, CloudDownload, Cpu, X } from "lucide-react";
import { getReportesCiudadanos, importarAmbee, reentrenarConReportes, revisarReporte } from "../api/client";
import { RiskBadge } from "../components/RiskBadge";
import { SusceptibilityMap } from "../components/SusceptibilityMap";
import { TopBar } from "../components/TopBar";
import type {
  ColeccionEventos,
  ColeccionUnidades,
  EstadoReporte,
  ListaReportes,
  ReentrenamientoOut,
} from "../types/api";
import { NIVEL_ESTILO } from "./SimuladorPage";

interface Props {
  unidades: ColeccionUnidades;
  eventos: ColeccionEventos;
  onOpenMenu: () => void;
  onModelosCambiados: () => void;
}

const COLOR: Record<EstadoReporte, string> = {
  pendiente_revision: "#F59E0B",
  aprobado: "#16A34A",
  rechazado: "#94A3B8",
};
const TEXTO: Record<EstadoReporte, string> = {
  pendiente_revision: "Pendientes",
  aprobado: "Aprobados",
  rechazado: "Rechazados",
};
const fmt = (v: number | string | undefined, decimales: number) =>
  typeof v === "number" ? v.toFixed(decimales) : (v ?? "—");

const TIPO: Record<string, string> = { remocion: "Derrumbe", avenida: "Avenida torrencial", creciente: "Creciente" };

export function RevisionPage({ unidades, eventos, onOpenMenu, onModelosCambiados }: Props) {
  const [filtro, setFiltro] = useState<EstadoReporte>("pendiente_revision");
  const [datos, setDatos] = useState<ListaReportes | null>(null);
  const [elegido, setElegido] = useState<number | null>(null);
  const [nota, setNota] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const [reentreno, setReentreno] = useState<ReentrenamientoOut | null>(null);
  const [avisoAmbee, setAvisoAmbee] = useState<string | null>(null);

  const traerAmbee = async () => {
    setOcupado(true);
    setError(null);
    try {
      const r = await importarAmbee();
      setAvisoAmbee(
        `Ambee: ${r.recibidos} eventos recibidos, ${r.nuevos} nuevos pendientes, ${r.ya_importados} ya estaban, ` +
          `${r.fuera_del_area} fuera del área, ${r.tipo_no_aplica} de otro tipo (sismo, incendio...).`,
      );
      cargar();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setOcupado(false);
    }
  };

  const cargar = useCallback(() => {
    getReportesCiudadanos()
      .then(setDatos)
      .catch((e: Error) => setError(e.message));
  }, []);
  useEffect(cargar, [cargar]);

  const visibles = useMemo(() => (datos?.reportes ?? []).filter((r) => r.estado === filtro), [datos, filtro]);
  const actual = visibles.find((r) => r.id === elegido) ?? visibles[0];

  const revisar = async (aprobar: boolean) => {
    if (!actual) return;
    setOcupado(true);
    setError(null);
    try {
      await revisarReporte(actual.id, aprobar, nota);
      setNota("");
      cargar();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setOcupado(false);
    }
  };

  const reentrenar = async () => {
    setOcupado(true);
    setError(null);
    try {
      setReentreno(await reentrenarConReportes());
      onModelosCambiados();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setOcupado(false);
    }
  };

  return (
    <div className="min-h-screen">
      <TopBar
        eyebrow="Panel del analista"
        title="Revisión de reportes ciudadanos"
        onOpenMenu={onOpenMenu}
        actions={
          <div className="flex gap-2">
          <button
            onClick={traerAmbee}
            disabled={ocupado}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50 disabled:opacity-40"
          >
            <CloudDownload className="h-3.5 w-3.5" />
            Traer eventos de Ambee
          </button>
          <button
            onClick={reentrenar}
            disabled={ocupado || !datos?.conteo.aprobado}
            title={datos?.conteo.aprobado ? "" : "Primero aprueba al menos un reporte"}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-700 px-3.5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-emerald-800 disabled:opacity-40"
          >
            <Cpu className="h-3.5 w-3.5" />
            Reentrenar con aprobados ({datos?.conteo.aprobado ?? 0})
          </button>
          </div>
        }
      />
      <main className="mx-auto max-w-7xl space-y-5 p-4 sm:p-6">
        {error && <p className="rounded-xl bg-red-50 p-3 text-sm font-medium text-red-700">{error}</p>}

        {avisoAmbee && <p className="rounded-xl bg-sky-50 p-3 text-xs font-medium text-sky-800">{avisoAmbee}</p>}

        {reentreno && (
          <section className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5 text-sm text-slate-700">
            <p className="font-bold text-emerald-800">
              Versión {reentreno.version} guardada (inactiva) con {reentreno.reportes_incluidos} eventos de reportes.
            </p>
            <p className="mt-1">
              F1 macro {reentreno.f1_macro.toFixed(3)} frente a {reentreno.modelo_base.f1_macro.toFixed(3)} del modelo{" "}
              {reentreno.modelo_base.version} · AUC {reentreno.auc?.toFixed(3) ?? "—"} frente a{" "}
              {reentreno.modelo_base.auc.toFixed(3)} · recall Alta {reentreno.recall_alta.toFixed(2)}. Etiquetas: Baja{" "}
              {reentreno.etiquetas.Baja}, Media {reentreno.etiquetas.Media}, Alta {reentreno.etiquetas.Alta}.
            </p>
            <p className="mt-1 text-xs text-slate-500">
              El modelo activo no cambió. Compáralos en la vista Modelos antes de decidir.
            </p>
          </section>
        )}

        <div className="flex flex-wrap gap-2">
          {(Object.keys(TEXTO) as EstadoReporte[]).map((e) => (
            <button
              key={e}
              onClick={() => {
                setFiltro(e);
                setElegido(null);
              }}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold ${
                filtro === e ? "border-slate-900 bg-slate-900 text-white" : "border-slate-200 bg-white text-slate-700"
              }`}
            >
              <span className="h-2 w-2 rounded-full" style={{ backgroundColor: COLOR[e] }} />
              {TEXTO[e]} ({datos?.conteo[e] ?? 0})
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <section className="lg:col-span-7">
            <SusceptibilityMap
              unidades={unidades}
              eventos={eventos}
              clusters={null}
              mode="predicha"
              showDrainage={false}
              showEvents
              selectedId={actual?.unidad_id ?? null}
              onSelectUnidad={() => undefined}
              marcadores={visibles.map((r) => ({
                id: r.id,
                lon: r.lon,
                lat: r.lat,
                color: COLOR[r.estado],
                titulo: `#${r.id} · ${TIPO[r.tipo]} · ${r.fecha_evento}`,
                resaltado: r.id === actual?.id,
              }))}
              onSelectMarcador={setElegido}
            />
          </section>

          <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-bento lg:col-span-5">
            {!actual ? (
              <p className="text-sm text-slate-500">No hay reportes en esta lista.</p>
            ) : (
              <>
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                      {actual.fuente === "ambee" ? "Ambee" : "Ciudadano"} · #{actual.id} ·{" "}
                      {actual.fecha_reporte.slice(0, 16).replace("T", " ")}
                    </p>
                    <h3 className="text-base font-bold text-slate-900">
                      {TIPO[actual.tipo]} el {actual.fecha_evento}
                    </h3>
                  </div>
                  {actual.cruce && <RiskBadge clase={actual.cruce.unidad.clase_predicha} size="md" />}
                </div>
                {actual.descripcion && <p className="text-sm text-slate-700">“{actual.descripcion}”</p>}
                {actual.contacto && <p className="text-xs text-slate-500">Contacto: {actual.contacto}</p>}

                <div className="rounded-xl bg-slate-50 p-3 text-xs text-slate-600">
                  <p className="font-bold text-slate-700">Cruce automático</p>
                  <p className="mt-1">
                    Unidad <b>{actual.cruce?.unidad.codigo}</b> · pendiente{" "}
                    {fmt(actual.cruce?.unidad.atributos.pendiente_media_pct, 1)} % · Melton{" "}
                    {fmt(actual.cruce?.unidad.atributos.melton, 2)} · bosque{" "}
                    {fmt(actual.cruce?.unidad.atributos.pct_bosque, 0)} %
                  </p>
                  {actual.cruce?.lluvia ? (
                    <p className="mt-1">
                      Lluvia: {actual.cruce.lluvia.lluvia_24h_mm} mm ese día, {actual.cruce.lluvia.lluvia_72h_mm} mm en 72 h,{" "}
                      {actual.cruce.lluvia.lluvia_30d_mm} mm en 30 días ·{" "}
                      <span className={`font-bold ${NIVEL_ESTILO[actual.cruce.lluvia.nivel].text}`}>
                        nivel {actual.cruce.lluvia.nivel}
                      </span>{" "}
                      <span className="text-slate-400">({actual.cruce.lluvia.fuente})</span>
                    </p>
                  ) : (
                    <p className="mt-1 text-amber-700">{actual.cruce?.nota ?? "Sin datos de lluvia."}</p>
                  )}
                </div>

                {actual.estado === "pendiente_revision" ? (
                  <>
                    <textarea
                      value={nota}
                      onChange={(e) => setNota(e.target.value)}
                      rows={2}
                      maxLength={500}
                      placeholder="Nota de revisión (opcional)"
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm outline-none focus:border-emerald-600"
                    />
                    <div className="flex gap-2">
                      <button
                        onClick={() => revisar(true)}
                        disabled={ocupado}
                        className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-emerald-700 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
                      >
                        <Check className="h-4 w-4" /> Aprobar
                      </button>
                      <button
                        onClick={() => revisar(false)}
                        disabled={ocupado}
                        className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                      >
                        <X className="h-4 w-4" /> Rechazar
                      </button>
                    </div>
                    <p className="text-[10px] leading-relaxed text-slate-400">
                      Al aprobar, el reporte se vuelve un evento histórico y la etiqueta de la unidad se recalcula (0 eventos
                      = Baja, 1 = Media, 2 o más = Alta). No entra al modelo hasta que reentrenes.
                    </p>
                  </>
                ) : (
                  <p className="text-xs text-slate-500">
                    {actual.estado === "aprobado" ? "Aprobado" : "Rechazado"} el{" "}
                    {actual.fecha_revision?.slice(0, 16).replace("T", " ")}
                    {actual.nota_revision ? ` · “${actual.nota_revision}”` : ""}
                  </p>
                )}

                {visibles.length > 1 && (
                  <div className="max-h-48 divide-y divide-slate-100 overflow-y-auto border-t border-slate-100 pt-2">
                    {visibles.map((r) => (
                      <button
                        key={r.id}
                        onClick={() => setElegido(r.id)}
                        className={`flex w-full items-center justify-between px-1 py-1.5 text-left text-xs hover:bg-slate-50 ${
                          r.id === actual.id ? "font-bold text-slate-900" : "text-slate-600"
                        }`}
                      >
                        <span>
                          #{r.id} · {TIPO[r.tipo]}
                        </span>
                        <span>{r.fecha_evento}</span>
                      </button>
                    ))}
                  </div>
                )}
              </>
            )}
          </section>
        </div>
      </main>
    </div>
  );
}
