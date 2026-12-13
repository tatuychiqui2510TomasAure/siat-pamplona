import { useState } from "react";
import { CheckCircle2, LocateFixed, MapPin, Send } from "lucide-react";
import { enviarReporteCiudadano } from "../api/client";
import { SusceptibilityMap } from "../components/SusceptibilityMap";
import { TopBar } from "../components/TopBar";
import type { ColeccionEventos, ColeccionUnidades, ReporteCiudadano, TipoReporteCiudadano } from "../types/api";

interface Props {
  unidades: ColeccionUnidades;
  eventos: ColeccionEventos;
  onOpenMenu: () => void;
}

const TIPOS: Array<[TipoReporteCiudadano, string]> = [
  ["remocion", "Derrumbe o deslizamiento"],
  ["avenida", "Avenida torrencial"],
  ["creciente", "Creciente de quebrada o río"],
];

const hoy = () => new Date().toLocaleDateString("en-CA"); // AAAA-MM-DD en hora local

export function ReportarPage({ unidades, eventos, onOpenMenu }: Props) {
  const [tipo, setTipo] = useState<TipoReporteCiudadano>("remocion");
  const [fecha, setFecha] = useState(hoy());
  const [punto, setPunto] = useState<{ lon: number; lat: number } | null>(null);
  const [descripcion, setDescripcion] = useState("");
  const [contacto, setContacto] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [enviado, setEnviado] = useState<ReporteCiudadano | null>(null);

  const usarUbicacion = () => {
    setError(null);
    navigator.geolocation?.getCurrentPosition(
      (p) => setPunto({ lat: +p.coords.latitude.toFixed(6), lon: +p.coords.longitude.toFixed(6) }),
      () => setError("No se pudo leer tu ubicación. Marca el punto en el mapa."),
    );
  };

  const enviar = async () => {
    if (!punto) {
      setError("Marca en el mapa dónde ocurrió.");
      return;
    }
    setEnviando(true);
    setError(null);
    try {
      const r = await enviarReporteCiudadano({
        tipo,
        fecha_evento: fecha,
        lat: punto.lat,
        lon: punto.lon,
        descripcion: descripcion || null,
        contacto: contacto || null,
      });
      setEnviado(r);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setEnviando(false);
    }
  };

  const nuevo = () => {
    setEnviado(null);
    setPunto(null);
    setDescripcion("");
    setContacto("");
    setFecha(hoy());
  };

  return (
    <div className="min-h-screen">
      <TopBar eyebrow="Participación ciudadana" title="Reportar un evento" onOpenMenu={onOpenMenu} />
      <main className="mx-auto grid max-w-7xl grid-cols-1 gap-5 p-4 sm:p-6 lg:grid-cols-12">
        <section className="lg:col-span-8">
          <SusceptibilityMap
            unidades={unidades}
            eventos={eventos}
            clusters={null}
            mode="predicha"
            showDrainage={false}
            showEvents={false}
            selectedId={null}
            onSelectUnidad={() => undefined}
            onPickPoint={(lon, lat) => setPunto({ lon, lat })}
            marcadores={punto ? [{ id: 0, ...punto, color: "#2563EB", titulo: "Punto del reporte", resaltado: true }] : []}
          />
        </section>

        <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-bento lg:col-span-4">
          {enviado ? (
            <div className="space-y-3">
              <CheckCircle2 className="h-8 w-8 text-emerald-600" />
              <h3 className="text-base font-bold text-slate-900">Gracias, recibimos tu reporte</h3>
              <p className="text-sm text-slate-600">
                Quedó con el número <b>#{enviado.id}</b> en la unidad <b>{enviado.cruce?.unidad.codigo}</b>, pendiente de
                revisión. Un analista lo verificará antes de usarlo para mejorar el modelo.
              </p>
              <button
                onClick={nuevo}
                className="rounded-xl border border-slate-200 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                Hacer otro reporte
              </button>
            </div>
          ) : (
            <>
              <p className="text-xs leading-relaxed text-slate-500">
                ¿Viste un derrumbe o una creciente en la cuenca alta del río Pamplonita? Marca el punto en el mapa (o usa
                tu ubicación) y cuéntanos qué pasó.
              </p>

              <div>
                <label className="block text-xs font-bold text-slate-700">Qué pasó</label>
                <select
                  value={tipo}
                  onChange={(e) => setTipo(e.target.value as TipoReporteCiudadano)}
                  className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm font-semibold text-slate-900 outline-none focus:border-emerald-600"
                >
                  {TIPOS.map(([v, t]) => (
                    <option key={v} value={v}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700">Fecha</label>
                <input
                  type="date"
                  value={fecha}
                  max={hoy()}
                  onChange={(e) => setFecha(e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 outline-none focus:border-emerald-600"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700">Lugar</label>
                <div className="mt-1.5 flex items-center gap-2">
                  <span className="flex flex-1 items-center gap-1.5 rounded-xl bg-slate-50 px-3 py-2 text-xs text-slate-600">
                    <MapPin className="h-3.5 w-3.5 text-blue-600" />
                    {punto ? `${punto.lat}, ${punto.lon}` : "Haz clic en el mapa"}
                  </span>
                  <button
                    onClick={usarUbicacion}
                    title="Usar mi ubicación"
                    className="rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-slate-50"
                  >
                    <LocateFixed className="h-4 w-4" />
                  </button>
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700">Descripción (opcional)</label>
                <textarea
                  value={descripcion}
                  onChange={(e) => setDescripcion(e.target.value)}
                  maxLength={1000}
                  rows={3}
                  placeholder="Ej.: se cayó parte del talud sobre la vía, después de dos días de lluvia"
                  className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 outline-none focus:border-emerald-600"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700">Contacto (opcional)</label>
                <input
                  value={contacto}
                  onChange={(e) => setContacto(e.target.value)}
                  maxLength={120}
                  placeholder="Teléfono o correo, por si hay que confirmar algo"
                  className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 outline-none focus:border-emerald-600"
                />
                <p className="mt-1 text-[10px] text-slate-400">Solo lo ve el analista. No se publica.</p>
              </div>

              {error && <p className="rounded-xl bg-red-50 px-3 py-2 text-xs font-medium text-red-700">{error}</p>}

              <button
                onClick={enviar}
                disabled={enviando}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
              >
                <Send className="h-4 w-4" />
                {enviando ? "Enviando…" : "Enviar reporte"}
              </button>
            </>
          )}
        </section>
      </main>
    </div>
  );
}
