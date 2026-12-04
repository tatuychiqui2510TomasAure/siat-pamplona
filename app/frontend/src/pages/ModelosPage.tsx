import { useState } from "react";
import { AlertTriangle, CheckCircle2, Play, Sparkles, X } from "lucide-react";
import { ConfusionMatrix } from "../components/ConfusionMatrix";
import { FeatureImportanceChart } from "../components/FeatureImportanceChart";
import { TopBar } from "../components/TopBar";
import type {
  Algoritmo,
  Balanceo,
  ClustersOut,
  EntrenamientoIn,
  ImportanciaVariable,
  ModeloOut,
} from "../types/api";

interface Props {
  modelos: ModeloOut[];
  importancia: ImportanciaVariable[];
  clusters: ClustersOut | null;
  onOpenMenu: () => void;
  onActivar: (id: number) => Promise<void>;
  onEntrenar: (payload: EntrenamientoIn) => Promise<void>;
}

export function ModelosPage({
  modelos,
  importancia,
  clusters,
  onOpenMenu,
  onActivar,
  onEntrenar,
}: Props) {
  const [selectedId, setSelectedId] = useState<number>(
    modelos.find((m) => m.activo)?.id ?? modelos[0]?.id ?? 1
  );
  const [showTrainModal, setShowTrainModal] = useState(false);
  const [training, setTraining] = useState(false);
  const [algs, setAlgs] = useState<Algoritmo[]>([
    "regresion_logistica",
    "random_forest",
    "xgboost",
  ]);
  const [balanceo, setBalanceo] = useState<Balanceo>("pesos_clase");
  const [particiones, setParticiones] = useState(5);
  const [semilla, setSemilla] = useState(42);
  const [feedback, setFeedback] = useState<string | null>(null);

  const selectedModel = modelos.find((m) => m.id === selectedId) ?? modelos[0];

  const handleActivate = async () => {
    if (!selectedModel) return;
    await onActivar(selectedModel.id);
    setFeedback(`Modelo ${selectedModel.nombre} ${selectedModel.version} activado y predicciones recalculadas.`);
    setTimeout(() => setFeedback(null), 4000);
  };

  const handleTrain = async () => {
    if (algs.length === 0) return;
    setTraining(true);
    try {
      await onEntrenar({
        algoritmos: algs,
        semilla,
        balanceo,
        n_particiones: particiones,
      });
      setShowTrainModal(false);
      setFeedback("Entrenamiento con GroupKFold completado. Nuevos modelos disponibles.");
      setTimeout(() => setFeedback(null), 4000);
    } finally {
      setTraining(false);
    }
  };

  const toggleAlg = (alg: Algoritmo) => {
    setAlgs((prev) =>
      prev.includes(alg) ? prev.filter((a) => a !== alg) : [...prev, alg]
    );
  };

  return (
    <div className="min-h-screen">
      <TopBar
        eyebrow="Entrenamiento y evaluación · GroupKFold espacial"
        title="Modelos y agrupamiento"
        onOpenMenu={onOpenMenu}
        actions={
          <>
            <button
              onClick={handleActivate}
              disabled={!selectedModel || selectedModel.activo}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:opacity-50"
            >
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
              Activar seleccionado
            </button>
            <button
              onClick={() => setShowTrainModal(true)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-forest-800"
            >
              <Play className="h-3.5 w-3.5" />
              Entrenar nuevo modelo
            </button>
          </>
        }
      />

      <main className="mx-auto max-w-7xl space-y-5 p-4 sm:p-6">
        {feedback && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-800">
            {feedback}
          </div>
        )}

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Tabla comparativa */}
          <div className="space-y-5 lg:col-span-7">
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-bento">
              <h3 className="text-sm font-bold text-slate-900">
                Comparación con validación cruzada espacial
              </h3>
              <p className="mt-0.5 text-xs text-slate-500">
                Haz clic en una fila para inspeccionar su matriz de confusión o activarlo.
              </p>

              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-400">
                      <th className="py-2 pr-3">Modelo</th>
                      <th className="py-2 px-2">Versión</th>
                      <th className="py-2 px-2 text-right">F1 Baja</th>
                      <th className="py-2 px-2 text-right">F1 Media</th>
                      <th className="py-2 px-2 text-right">F1 Alta</th>
                      <th className="py-2 px-2 text-right">F1 Macro</th>
                      <th className="py-2 pl-2 text-right">AUC</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {modelos.map((m) => {
                      const isSel = m.id === selectedModel?.id;
                      return (
                        <tr
                          key={m.id}
                          onClick={() => setSelectedId(m.id)}
                          className={`cursor-pointer transition ${
                            isSel ? "bg-emerald-50/70" : "hover:bg-slate-50"
                          }`}
                        >
                          <td className="py-3 pr-3 font-bold text-slate-900">
                            <div className="flex items-center gap-2">
                              <span>{m.nombre}</span>
                              {m.activo && (
                                <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">
                                  activo
                                </span>
                              )}
                            </div>
                          </td>
                          <td className="px-2 font-mono text-slate-500">{m.version}</td>
                          <td className="px-2 text-right tabular-nums">{m.f1_por_clase.Baja.toFixed(2)}</td>
                          <td className="px-2 text-right tabular-nums">{m.f1_por_clase.Media.toFixed(2)}</td>
                          <td className="px-2 text-right font-semibold tabular-nums text-red-600">
                            {m.f1_por_clase.Alta.toFixed(2)}
                          </td>
                          <td className="px-2 text-right font-extrabold tabular-nums text-emerald-700">
                            {m.f1_macro.toFixed(2)}
                          </td>
                          <td className="pl-2 text-right font-bold tabular-nums text-slate-700">
                            {m.auc.toFixed(2)}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </section>

            {selectedModel && (
              <ConfusionMatrix
                matrix={selectedModel.matriz_confusion}
                modelLabel={`${selectedModel.nombre} ${selectedModel.version}`}
              />
            )}
          </div>

          {/* Importancia global + Agrupamiento k-means */}
          <div className="space-y-5 lg:col-span-5">
            <FeatureImportanceChart items={importancia} />

            {clusters && (
              <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-bento">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-sm font-bold text-slate-900">
                      Agrupamiento no supervisado ({clusters.algoritmo})
                    </h3>
                    <p className="text-xs text-slate-500">
                      k = {clusters.k} grupos · Coeficiente de silueta: {clusters.silueta.toFixed(2)}
                    </p>
                  </div>
                  <Sparkles className="h-4 w-4 text-emerald-600" />
                </div>

                <div className="mt-4 space-y-2">
                  {clusters.grupos.map((g) => (
                    <div
                      key={g.grupo}
                      className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3 py-2 text-xs"
                    >
                      <span className="font-bold text-slate-800">
                        Grupo {g.grupo} ({g.n_unidades} uds.)
                      </span>
                      <span className="tabular-nums text-slate-600">
                        Pend. {g.pendiente_media.toFixed(1)}% · Prob. Alta{" "}
                        {(g.prob_alta_media * 100).toFixed(0)}%
                      </span>
                    </div>
                  ))}
                </div>

                <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                  <div className="flex items-center gap-1.5 font-bold">
                    <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                    Anomalías priorizadas para revisión:
                  </div>
                  <p className="mt-1 text-[11px]">
                    Unidades con perfil morfométrico de menor susceptibilidad e historial de eventos:{" "}
                    <strong>
                      {clusters.unidades
                        .filter((u) => u.es_anomalia)
                        .map((u) => `Microcuenca ${u.id_unidad}`)
                        .join(", ") || "Ninguna"}
                    </strong>
                  </p>
                </div>
              </section>
            )}
          </div>
        </div>
      </main>

      {/* Modal de entrenamiento (EntrenamientoIn) */}
      {showTrainModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">Lanzar nuevo entrenamiento</h3>
              <button
                onClick={() => setShowTrainModal(false)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-4 space-y-4 text-xs">
              <div>
                <p className="mb-2 font-bold text-slate-700">Algoritmos supervisados</p>
                <div className="space-y-1.5">
                  {(
                    [
                      ["regresion_logistica", "Regresión Logística"],
                      ["random_forest", "Random Forest"],
                      ["xgboost", "XGBoost"],
                    ] as const
                  ).map(([id, label]) => (
                    <label key={id} className="flex cursor-pointer items-center gap-2">
                      <input
                        type="checkbox"
                        checked={algs.includes(id)}
                        onChange={() => toggleAlg(id)}
                        className="h-4 w-4 rounded border-slate-300 text-emerald-700"
                      />
                      <span className="font-medium text-slate-700">{label}</span>
                    </label>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-bold text-slate-700">Balanceo de clases</label>
                  <select
                    value={balanceo}
                    onChange={(e) => setBalanceo(e.target.value as Balanceo)}
                    className="mt-1 w-full rounded-xl border border-slate-200 px-2.5 py-2 font-medium"
                  >
                    <option value="pesos_clase">Pesos de clase</option>
                    <option value="smote">SMOTE (por partición)</option>
                  </select>
                </div>
                <div>
                  <label className="block font-bold text-slate-700">Particiones GroupKFold</label>
                  <input
                    type="number"
                    min={2}
                    max={10}
                    value={particiones}
                    onChange={(e) => setParticiones(Number(e.target.value))}
                    className="mt-1 w-full rounded-xl border border-slate-200 px-2.5 py-2 font-medium"
                  />
                </div>
              </div>

              <div>
                <label className="block font-bold text-slate-700">Semilla aleatoria</label>
                <input
                  type="number"
                  value={semilla}
                  onChange={(e) => setSemilla(Number(e.target.value))}
                  className="mt-1 w-full rounded-xl border border-slate-200 px-2.5 py-2 font-medium"
                />
              </div>
            </div>

            <div className="mt-6 flex justify-end gap-2">
              <button
                onClick={() => setShowTrainModal(false)}
                className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
              >
                Cancelar
              </button>
              <button
                onClick={handleTrain}
                disabled={training || algs.length === 0}
                className="rounded-xl bg-forest-900 px-4 py-2 text-xs font-bold text-white hover:bg-forest-800 disabled:opacity-50"
              >
                {training ? "Entrenando..." : "Iniciar entrenamiento"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}