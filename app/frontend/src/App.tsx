import { useCallback, useEffect, useState } from "react";
import {
  activarModelo,
  entrenarModelos,
  esperarValidacionCarga,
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
import { Asistente } from "./components/Asistente";
import { Sidebar, type ViewId } from "./components/Sidebar";
import { DatosPage } from "./pages/DatosPage";
import { FichaUnidadPage } from "./pages/FichaUnidadPage";
import { LoginPage } from "./pages/LoginPage";
import { MapaPage } from "./pages/MapaPage";
import { ModelosPage } from "./pages/ModelosPage";
import { ReportarPage } from "./pages/ReportarPage";
import { RevisionPage } from "./pages/RevisionPage";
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
  const [showLogin, setShowLogin] = useState(false);
  const [mobileMenu, setMobileMenu] = useState(false);

  const [unidades, setUnidades] = useState<ColeccionUnidades | null>(null);
  const [eventos, setEventos] = useState<ColeccionEventos | null>(null);
  const [clusters, setClusters] = useState<ClustersOut | null>(null);
  const [selectedUnidadId, setSelectedUnidadId] = useState<number | null>(null);
  const [ficha, setFicha] = useState<FichaUnidad | null>(null);
  const [modelos, setModelos] = useState<ModeloOut[]>([]);
  const [importancia, setImportancia] = useState<ImportanciaVariable[]>([]);
  const [cargas, setCargas] = useState<CargaOut[]>([]);
  const [serieLluvia, setSerieLluvia] = useState<SeriePrecipitacion | null>(null);

  // Las consultas son públicas: se cargan con o sin sesión.
  const loadCore = useCallback(async () => {
    const [u, ev, ser, cl, mods] = await Promise.all([
      getUnidades(),
      getEventos(),
      getSeriePrecipitacion("16015020"),
      getClusters(),
      getModelos(),
    ]);
    setUnidades(u);
    setEventos(ev);
    setSerieLluvia(ser);
    setClusters(cl);
    setModelos(mods);
    // Por defecto, la unidad con mayor probabilidad de clase Alta
    const masAlta = [...u.features].sort((x, y) => y.properties.prob_alta - x.properties.prob_alta)[0];
    setSelectedUnidadId((actual) => actual ?? masAlta?.properties.id ?? null);
    const activo = mods.find((m) => m.activo) ?? mods[0];
    if (activo) {
      setImportancia(await getImportanciaVariables(activo.id));
    }
  }, []);

  useEffect(() => {
    loadCore();
  }, [loadCore]);

  useEffect(() => {
    if (selectedUnidadId !== null) {
      getFichaUnidad(selectedUnidadId).then(setFicha);
    }
  }, [selectedUnidadId, unidades]); // unidades cambia al activar otro modelo

  // Entrenar, activar y cargar datos piden sesión de analista.
  const esAnalista = session?.rol === "analista";

  const handleLogout = () => {
    setStoredToken(null);
    setSession(null);
    setView("mapa");
  };

  if (showLogin) {
    return (
      <LoginPage
        onSuccess={(tok) => {
          setSession(tok);
          setShowLogin(false);
        }}
        onCancel={() => setShowLogin(false)}
      />
    );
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

  const safeView: ViewId = !esAnalista && (view === "datos" || view === "revision") ? "mapa" : view;

  return (
    <div className="flex min-h-screen bg-[#F4F7F5]">
      <Sidebar
        activeView={safeView}
        onSelect={setView}
        rol={session?.rol ?? null}
        nombre={session?.nombre ?? null}
        onLogout={handleLogout}
        onLogin={() => setShowLogin(true)}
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
            canSimulate
            onSimular={(id) => {
              setSelectedUnidadId(id);
              setView("simulador");
            }}
          />
        )}

        {safeView === "modelos" && (
          <ModelosPage
            modelos={modelos}
            importancia={importancia}
            clusters={clusters}
            onOpenMenu={() => setMobileMenu(true)}
            onActivar={async (id) => {
              if (!esAnalista) {
                setShowLogin(true);
                return;
              }
              await activarModelo(id);
              await loadCore();
            }}
            onEntrenar={async (payload: EntrenamientoIn) => {
              if (!esAnalista) {
                setShowLogin(true);
                return;
              }
              await entrenarModelos(payload);
              await loadCore();
            }}
          />
        )}

        {safeView === "datos" && esAnalista && (
          <DatosPage
            cargas={cargas}
            onOpenMenu={() => setMobileMenu(true)}
            onSubir={async (tipo: TipoCarga, file: File) => {
              const iniciada = await subirArchivo(tipo, file);
              const resultado = await esperarValidacionCarga(iniciada.id_tarea, (parcial: CargaOut) => {
                setCargas((prev) => [parcial, ...prev.filter((c) => c.id !== parcial.id)]);
              });
              setCargas((prev) => [resultado, ...prev.filter((c) => c.id !== resultado.id)]);
            }}
          />
        )}

        {safeView === "reportar" && (
          <ReportarPage unidades={unidades} eventos={eventos} onOpenMenu={() => setMobileMenu(true)} />
        )}

        {safeView === "revision" && esAnalista && (
          <RevisionPage
            unidades={unidades}
            eventos={eventos}
            onOpenMenu={() => setMobileMenu(true)}
            onModelosCambiados={loadCore}
          />
        )}

        {safeView === "simulador" && (
          <SimuladorPage
            unidades={unidades}
            serieLluvia={serieLluvia}
            initialUnidadId={selectedUnidadId ?? unidades.features[0]?.properties.id}
            onOpenMenu={() => setMobileMenu(true)}
          />
        )}
      </div>
      <Asistente idUnidad={selectedUnidadId} />
    </div>
  );
}

export default App;