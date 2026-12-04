import { useCallback, useEffect, useState } from "react";
import {
  activarModelo,
  entrenarModelos,
  getCargas,
  getClusters,
  getEventos,
  getFichaUnidad,
  getImportanciaVariables,
  getModelos,
  getSeriePrecipitacion,
  getStoredToken,
  getUnidades,
  setStoredToken,
  subirArchivo,
} from "./api/client";
import { Sidebar, type ViewId } from "./components/Sidebar";
import { DatosPage } from "./pages/DatosPage";
import { FichaUnidadPage } from "./pages/FichaUnidadPage";
import { LoginPage } from "./pages/LoginPage";
import { MapaPage } from "./pages/MapaPage";
import { ModelosPage } from "./pages/ModelosPage";
import { SimuladorPage } from "./pages/SimuladorPage";
import type {
  CargaOut,
  ClustersOut,
  ColeccionEventos,
  ColeccionUnidades,
  EntrenamientoIn,
  FichaUnidad,
  ImportanciaVariable,
  ModeloOut,
  SeriePrecipitacion,
  TipoCarga,
  TokenOut,
} from "./types/api";

export function App() {
  const [session, setSession] = useState<TokenOut | null>(() => getStoredToken());
  const [view, setView] = useState<ViewId>("mapa");
  const [mobileMenu, setMobileMenu] = useState(false);

  const [unidades, setUnidades] = useState<ColeccionUnidades | null>(null);
  const [eventos, setEventos] = useState<ColeccionEventos | null>(null);
  const [clusters, setClusters] = useState<ClustersOut | null>(null);
  const [selectedUnidadId, setSelectedUnidadId] = useState<number>(2);
  const [ficha, setFicha] = useState<FichaUnidad | null>(null);
  const [modelos, setModelos] = useState<ModeloOut[]>([]);
  const [importancia, setImportancia] = useState<ImportanciaVariable[]>([]);
  const [cargas, setCargas] = useState<CargaOut[]>([]);
  const [serieLluvia, setSerieLluvia] = useState<SeriePrecipitacion | null>(null);

// Dentro de App() en frontend/src/App.tsx:
  const loadCore = useCallback(async () => {
    if (!session) return;
    const [u, ev, ser] = await Promise.all([
      getUnidades(),
      getEventos(),
      getSeriePrecipitacion("16015020"),
    ]);
    setUnidades(u);
    setEventos(ev);
    setSerieLluvia(ser);

    if (session.rol === "analista") {
      const [cl, mods] = await Promise.all([getClusters(), getModelos()]);
      setClusters(cl);
      setModelos(mods);
      const activo = mods.find((m) => m.activo) ?? mods[0];
      if (activo) {
        setImportancia(await getImportanciaVariables(activo.id));
      }
    }
  }, [session]);

  useEffect(() => {
    if (session) {
      loadCore();
    }
  }, [session, loadCore]);

  useEffect(() => {
    if (session) {
      getFichaUnidad(selectedUnidadId).then(setFicha);
    }
  }, [session, selectedUnidadId]);

  const handleLogout = () => {
    setStoredToken(null);
    setSession(null);
    setView("mapa");
  };

  if (!session) {
    return <LoginPage onSuccess={(tok) => setSession(tok)} />;
  }

  if (!unidades || !eventos) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#F4F7F5]">
        <div className="rounded-2xl border border-slate-200 bg-white px-6 py-4 text-sm font-semibold text-slate-700 shadow-bento">
          Cargando cartografía y modelos de SIAT-Pamplona...
        </div>
      </div>
    );
  }

  const canManage = session.rol === "admin" || session.rol === "analista";
  const safeView: ViewId =
    !canManage && (view === "modelos" || view === "datos" || view === "simulador") ? "mapa" : view;

  return (
    <div className="flex min-h-screen bg-[#F4F7F5]">
      <Sidebar
        activeView={safeView}
        onSelect={setView}
        rol={session.rol}
        nombre={session.nombre}
        onLogout={handleLogout}
        openMobile={mobileMenu}
        onCloseMobile={() => setMobileMenu(false)}
      />

      <div className="min-w-0 flex-1">
        {safeView === "mapa" && (
          <MapaPage
            unidades={unidades}
            eventos={eventos}
            clusters={clusters}
            onOpenMenu={() => setMobileMenu(true)}
            onOpenFicha={(id) => {
              setSelectedUnidadId(id);
              setView("ficha");
            }}
          />
        )}

        {safeView === "ficha" && (
          <FichaUnidadPage
            ficha={ficha}
            unidades={unidades}
            onChangeUnidad={setSelectedUnidadId}
            onOpenMenu={() => setMobileMenu(true)}
            canSimulate={canManage}
            onSimular={(id) => {
              setSelectedUnidadId(id);
              setView("simulador");
            }}
          />
        )}

        {safeView === "modelos" && canManage && (
          <ModelosPage
            modelos={modelos}
            importancia={importancia}
            clusters={clusters}
            onOpenMenu={() => setMobileMenu(true)}
            onActivar={async (id) => {
              await activarModelo(id);
              await loadCore();
            }}
            onEntrenar={async (payload: EntrenamientoIn) => {
              await entrenarModelos(payload);
              await loadCore();
            }}
          />
        )}

        {safeView === "datos" && canManage && (
          <DatosPage
            cargas={cargas}
            onOpenMenu={() => setMobileMenu(true)}
            onSubir={async (tipo: TipoCarga, file: File) => {
              const iniciada = await subirArchivo(tipo, file);
              const resultado = await esperarValidacionCarga(iniciada.id_tarea, (parcial) => {
                setCargas((prev) => [parcial, ...prev.filter((c) => c.id !== parcial.id)]);
              });
              setCargas((prev) => [resultado, ...prev.filter((c) => c.id !== resultado.id)]);
            }}
          />
        )}

        {safeView === "simulador" && canManage && (
          <SimuladorPage
            unidades={unidades}
            serieLluvia={serieLluvia}
            initialUnidadId={selectedUnidadId}
            onOpenMenu={() => setMobileMenu(true)}
          />
        )}
      </div>
    </div>
  );
}

export default App;