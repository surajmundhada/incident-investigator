import { useEffect, useState, type ReactNode } from "react";
import { api } from "./api";
import { Overview } from "./Overview";
import { Applications } from "./Applications";
import { Evaluation } from "./Evaluation";
import { CacheStatus } from "./CacheStatus";
import { Operations } from "./Operations";
import { WorkspaceLayout } from "./WorkspaceLayout";
import { ErrorState, PageBoundary } from "./components/workspace";
import type { Item } from "./types";

export function App({
  renderDetail,
  renderNewIncident,
}: {
  renderDetail: (id: string) => ReactNode;
  renderNewIncident: (
    close: () => void,
    created: (id: string) => void,
  ) => ReactNode;
}) {
  const [items, setItems] = useState<Item[]>([]);
  const [error, setError] = useState("");
  const [online, setOnline] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [creating, setCreating] = useState(false);
  const [route, setRoute] = useState(location.hash.slice(1));
  const selected = [
    "investigations",
    "applications",
    "evaluation",
    "cache",
    "operations",
  ].includes(route)
    ? ""
    : route;
  useEffect(() => {
    const change = () => setRoute(location.hash.slice(1));
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    const controller = new AbortController();
    async function refresh() {
      try {
        const [result] = await Promise.all([
          api<{ items: Item[] }>("/api/incidents?limit=100", {
            signal: controller.signal,
          }),
          api("/readyz", { signal: controller.signal }),
        ]);
        if (active) {
          setItems(result.items);
          setLoaded(true);
          setOnline(true);
          setError("");
        }
      } catch (e) {
        if (active) {
          setOnline(false);
          setError((e as Error).message);
        }
      }
      if (active) timer = setTimeout(refresh, 5000);
    }
    void refresh();
    return () => {
      active = false;
      controller.abort();
      clearTimeout(timer);
    };
  }, []);
  function select(value: string) {
    location.hash = value;
    setRoute(value);
  }
  return (
    <WorkspaceLayout
      items={items}
      online={online}
      loaded={loaded}
      select={select}
      create={() => setCreating(true)}
      route={route}
      creating={creating}
    >
      {(searchHost) => (
        <>
          {error && <ErrorState message={error} />}
          <PageBoundary key={route}>
            {route === "operations" ? (
              <Operations />
            ) : route === "cache" ? (
              <CacheStatus />
            ) : route === "evaluation" ? (
              <Evaluation />
            ) : route === "applications" ? (
              <Applications />
            ) : selected ? (
              <div key={selected}>{renderDetail(selected)}</div>
            ) : (
              <Overview
                key={route}
                items={items}
                online={online}
                loaded={loaded}
                all={route === "investigations"}
                failed={!!error}
                create={() => setCreating(true)}
                select={select}
                viewAll={() => select("investigations")}
                searchHost={searchHost}
              />
            )}
          </PageBoundary>
          {creating &&
            renderNewIncident(
              () => setCreating(false),
              (id) => {
                setCreating(false);
                select(id);
              },
            )}
        </>
      )}
    </WorkspaceLayout>
  );
}
