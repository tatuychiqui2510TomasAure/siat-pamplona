import { useRef, useState } from "react";
import { AlertCircle, CheckCircle2, FileUp, Info, Tag } from "lucide-react";
import { TopBar } from "../components/TopBar";
import type { CargaOut, TipoCarga } from "../types/api";

interface Props {
  cargas: CargaOut[];
  onOpenMenu: () => void;
  onSubir: (tipo: TipoCarga, file: File) => Promise<void>;
}

const TIPO_LABELS: Record<TipoCarga, string> = {
  unidades: "Unidades (GeoJSON / SHP)",
  dem: "DEM 5 m (GeoTIFF)",
  eventos: "Eventos históricos (CSV / GeoJSON)",
  lluvia: "Series de precipitación (CSV)",
};

export function DatosPage({ cargas, onOpenMenu, onSubir }: Props) {
  const [tipo, setTipo] = useState<TipoCarga>("eventos");
  const [selectedCargaId, setSelectedCargaId] = useState<number>(cargas[2]?.id ?? cargas[0]?.id ?? 0);
  const [uploading, setUploading] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const selected = cargas.find((c) => c.id === selectedCargaId) ?? cargas[0];

  const handleFile = async (file: File | undefined) => {
    if (!file) return;
    setUploading(true);
    try {
      await onSubir(tipo, file);
    } finally {
      setUploading(false);
    }
  };

  const formatBytes = (b: number) =>
    b > 1_000_000 ? `${(b / 1_000_000).toFixed(1)} MB` : `${Math.round(b / 1024)} KB`;

  return (
    <div className="min-h-screen">
      <TopBar
        eyebrow="Carga y validación espacial · EPSG:9377"
        title="Datos de entrada"
        onOpenMenu={onOpenMenu}
      />

      <main className="mx-auto max-w-7xl space-y-5 p-4 sm:p-6">
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Zona de carga y lista de archivos */}
          <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-bento lg:col-span-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-slate-900">Subir insumo geográfico o tabular</h3>
              <select
                value={tipo}
                onChange={(e) => setTipo(e.target.value as TipoCarga)}
                className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700"
              >
                {(Object.keys(TIPO_LABELS) as TipoCarga[]).map((k) => (
                  <option key={k} value={k}>
                    {TIPO_LABELS[k]}
                  </option>
                ))}
              </select>
            </div>

            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                handleFile(e.dataTransfer.files[0]);
              }}
              onClick={() => inputRef.current?.click()}
              className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50/70 px-6 py-8 text-center transition hover:border-emerald-500 hover:bg-emerald-50/30"
            >
              <FileUp className="h-8 w-8 text-emerald-700" />
              <p className="mt-2 text-sm font-bold text-slate-800">
                {uploading ? "Validando y reproyectando..." : "Arrastra aquí tus archivos"}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                GeoJSON, Shapefile (.zip), GeoTIFF o CSV · Máx. 200 MB
              </p>
              <input
                ref={inputRef}
                type="file"
                className="hidden"
                onChange={(e) => handleFile(e.target.files?.[0])}
              />
            </div>

            {/* Lista de archivos cargados */}
            <div className="divide-y divide-slate-100">
              {cargas.map((c) => {
                const ok = c.estado === "completada";
                return (
                  <button
                    key={c.id}
                    onClick={() => setSelectedCargaId(c.id)}
                    className={`flex w-full items-center justify-between gap-3 py-3 text-left transition ${
                      selected?.id === c.id ? "bg-emerald-50/60 px-2 rounded-xl" : "hover:bg-slate-50 px-2"
                    }`}
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-bold uppercase text-slate-600">
                          {c.tipo}
                        </span>
                        <span className="truncate text-xs font-bold text-slate-900">{c.archivo}</span>
                      </div>
                      <p className="mt-0.5 text-[11px] text-slate-500">
                        {formatBytes(c.tamano_bytes)} · CRS destino {c.informe?.crs_destino ?? "EPSG:9377"}
                      </p>
                    </div>
                    <span
                      className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-bold ${
                        ok
                          ? "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200"
                          : "bg-amber-50 text-amber-800 ring-1 ring-amber-200"
                      }`}
                    >
                      {ok ? <CheckCircle2 className="h-3.5 w-3.5" /> : <AlertCircle className="h-3.5 w-3.5" />}
                      {ok ? "Válido" : "Revisar"}
                    </span>
                  </button>
                );
              })}
            </div>
          </section>

          {/* Informe de validación */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-bento lg:col-span-6">
            {selected ? (
              <>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                      Informe de validación
                    </p>
                    <h3 className="mt-0.5 text-base font-bold text-slate-900">{selected.archivo}</h3>
                  </div>
                  <span className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700">
                    {selected.informe?.crs_destino ?? "EPSG:9377"}
                  </span>
                </div>

                <div className="mt-5 space-y-4">
                  {/* Errores */}
                  <div>
                    <p className="mb-2 text-xs font-bold text-red-700">
                      Errores detectados ({selected.informe?.errores.length ?? 0})
                    </p>
                    {selected.informe?.errores.length ? (
                      <div className="space-y-2">
                        {selected.informe.errores.map((err, i) => (
                          <div
                            key={i}
                            className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50/70 p-3 text-xs text-red-900"
                          >
                            <span className="rounded bg-red-600 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white">
                              {err.codigo}
                            </span>
                            <span>{err.mensaje}</span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="rounded-xl bg-emerald-50 p-3 text-xs font-medium text-emerald-800">
                        Sin errores de integridad ni geometría.
                      </p>
                    )}
                  </div>

                  {/* Advertencias */}
                  <div>
                    <p className="mb-2 text-xs font-bold text-amber-800">
                      Advertencias ({selected.informe?.advertencias.length ?? 0})
                    </p>
                    {selected.informe?.advertencias.length ? (
                      <div className="space-y-2">
                        {selected.informe.advertencias.map((adv, i) => (
                          <div
                            key={i}
                            className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50/70 p-3 text-xs text-amber-900"
                          >
                            <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                            <div>
                              <span className="font-mono font-bold">{adv.codigo}: </span>
                              {adv.mensaje}
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-400">Ninguna advertencia registrada.</p>
                    )}
                  </div>
                </div>

                <div className="mt-6 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
                  <button className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-4 py-2 text-xs font-bold text-white hover:bg-forest-800">
                    <Tag className="h-3.5 w-3.5" />
                    Ejecutar cruce espacial y etiquetar unidades
                  </button>
                </div>
              </>
            ) : (
              <p className="text-xs text-slate-500">Selecciona un archivo para ver su informe.</p>
            )}
          </section>
        </div>
      </main>
    </div>
  );
}