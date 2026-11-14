import { useEffect, useState } from "react";
import { AdapterProvider, modeFromQuery } from "./services/adapterContext";
import { NavContext } from "./app/state";
import type { NavCtx, Page } from "./app/state";
import { Nav, Footer } from "./components/ui";
import { LandingPage, PlanetSelectPage, ExplorerPage } from "./pages/pagesA";
import { TargetProfilePage, RankingPage, FidelityPage } from "./pages/pagesB";
import { PortfolioPage, ComparisonPage, ProvenancePage, AboutPage } from "./pages/pagesC";

// central app state: page routing, planet track, target selection, comparison set
function useAppState() {
  const [page, setPage] = useState<Page>("landing");
  const [planet, setPlanet] = useState<"moon" | "mars" | null>(null);
  const [targetId, setTargetId] = useState<string | null>("L018");
  const [selectedAnalog, setSelectedAnalog] = useState<string | null>(null);
  const [compareList, setCompareList] = useState<string[]>([]);

  // cross-page target changes from the Comparison page selector
  useEffect(() => {
    const h = (e: Event) => {
      const id = (e as CustomEvent<string>).detail;
      setTargetId(id);
      setSelectedAnalog(null);
    };
    window.addEventListener("analogatlas:target", h);
    return () => window.removeEventListener("analogatlas:target", h);
  }, []);

  const nav: NavCtx = {
    page, go: (p) => { setPage(p); window.scrollTo({ top: 0, behavior: "smooth" }); },
    planet, setPlanet,
    targetId, setTargetId,
    selectedAnalog, setSelectedAnalog,
    compareList,
    toggleCompare: (id) =>
      setCompareList((cur) => (cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id].slice(0, 6))),
    clearCompare: () => setCompareList([]),
  };
  return nav;
}

export default function App() {
  const nav = useAppState();
  const [mode] = useState(() => modeFromQuery());
  return (
    <AdapterProvider mode={mode}>
      <NavContext.Provider value={nav}>
        <Nav />
        {nav.page === "landing" && <LandingPage />}
        {nav.page === "planets" && <PlanetSelectPage />}
        {nav.page === "explorer" && <ExplorerPage />}
        {nav.page === "profile" && <TargetProfilePage />}
        {nav.page === "ranking" && <RankingPage />}
        {nav.page === "fidelity" && <FidelityPage />}
        {nav.page === "portfolio" && <PortfolioPage />}
        {nav.page === "comparison" && <ComparisonPage />}
        {nav.page === "provenance" && <ProvenancePage />}
        {nav.page === "about" && <AboutPage />}
        <Footer />
      </NavContext.Provider>
    </AdapterProvider>
  );
}
