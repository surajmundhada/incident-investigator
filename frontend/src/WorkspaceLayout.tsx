import { useRef, useState, type ReactNode } from "react";
import {
  Activity,
  Boxes,
  ChartNoAxesCombined,
  Database,
  FileText,
  LayoutDashboard,
  Layers,
  Menu,
  Plus,
  ShieldCheck,
  X,
} from "lucide-react";
import { Badge } from "./components/ui/badge";
import { Button } from "./components/ui/button";
import type { Item } from "./types";
import "./design-system.css";
import { Search } from "lucide-react";

export function WorkspaceLayout({
  items,
  online,
  loaded,
  select,
  create,
  children,
  route = "",
  creating = false,
}: {
  route?: string;
  creating?: boolean;
  items: Item[];
  online: boolean;
  loaded: boolean;
  select: (route: string) => void;
  create: () => void;
  children: (searchHost: HTMLDivElement | null) => ReactNode;
}) {
  const [searchHost, setSearchHost] = useState<HTMLDivElement | null>(null);
  const menu = useRef<HTMLDialogElement>(null);
  function navigate(route: string) {
    menu.current?.close();
    select(route);
  }
  function navigation() {
    return (
      <>
        <a
          className="stripe-brand"
          href="#"
          onClick={() => menu.current?.close()}
        >
          <span className="stripe-brand-icon">
            <Activity size={16} />
          </span>
          <span title="Incident Investigator">Incident Investigator</span>
        </a>
        <div className="stripe-workspace-name">
          <span className="stripe-workspace-avatar">W</span>
          <div>
            <strong>My workspace</strong>
          </div>
          <Badge>Local</Badge>
        </div>
        <div className="stripe-nav-scroll">
          <p className="stripe-nav-label">Workspace</p>
          <nav className="stripe-nav" aria-label="Workspace navigation">
            <button
              className={!route ? "is-active" : ""}
              onClick={() => navigate("")}
              aria-current={!route ? "page" : undefined}
            >
              <LayoutDashboard size={16} />
              Overview
            </button>
            <button
              className={
                route === "investigations" ||
                (!!route &&
                  ![
                    "applications",
                    "operations",
                    "evaluation",
                    "cache",
                    "investigations",
                  ].includes(route))
                  ? "is-active"
                  : ""
              }
              onClick={() => navigate("investigations")}
            >
              <Layers size={16} />
              Investigations
              {loaded && (
                <Badge className="stripe-nav-count">{items.length}</Badge>
              )}
            </button>
            <button
              className={route === "applications" ? "is-active" : ""}
              onClick={() => navigate("applications")}
            >
              <Boxes size={16} />
              Applications
            </button>
          </nav>
          <p className="stripe-nav-label">Insights</p>
          <nav className="stripe-nav" aria-label="Evaluation navigation">
            <button
              className={route === "operations" ? "is-active" : ""}
              onClick={() => navigate("operations")}
            >
              <Activity size={16} />
              Operations
            </button>
            <button
              className={route === "evaluation" ? "is-active" : ""}
              onClick={() => navigate("evaluation")}
            >
              <ChartNoAxesCombined size={16} />
              Evaluation
            </button>
            <button
              className={route === "cache" ? "is-active" : ""}
              onClick={() => navigate("cache")}
            >
              <Database size={16} />
              Cache status
            </button>
          </nav>
          <p className="stripe-nav-label">Recent investigations</p>
          <div className="stripe-recent-nav">
            {items.slice(0, 3).map((item) => (
              <button
                key={item.investigation_id}
                title={item.title}
                onClick={() => navigate(item.investigation_id)}
              >
                <FileText size={16} />
                <span>{item.title}</span>
              </button>
            ))}
            {loaded && !items.length && <p>Your saved cases appear here.</p>}
          </div>
        </div>
        <div className="stripe-sidebar-footer">
          <ShieldCheck size={16} />
          <div>
            <strong>Evidence first</strong>
            <small>Read-only investigation tools</small>
          </div>
        </div>
      </>
    );
  }
  return (
    <div className="stripe-overview">
      <aside className="stripe-sidebar">{navigation()}</aside>
      <dialog
        ref={menu}
        className="stripe-mobile-menu"
        aria-label="Workspace menu"
        onClick={(event) => {
          if (event.target === event.currentTarget) menu.current?.close();
        }}
      >
        <Button
          className="stripe-close-menu"
          variant="ghost"
          size="icon"
          aria-label="Close navigation"
          onClick={() => menu.current?.close()}
        >
          <X size={16} />
        </Button>
        {navigation()}
      </dialog>
      <div className="stripe-main">
        <header className="stripe-topbar">
          <Button
            className="stripe-menu-toggle ov:hidden ov:max-[800px]:inline-flex"
            variant="ghost"
            size="icon"
            aria-label="Open navigation"
            onClick={() => menu.current?.showModal()}
          >
            <Menu size={16} />
          </Button>
          <div className="stripe-search-host" ref={setSearchHost} />
          {route && route !== "investigations" && (
            <button
              className="ds-search-link"
              onClick={() => navigate("investigations")}
            >
              <Search size={16} />
              Search investigations
            </button>
          )}
          <div className="stripe-topbar-actions">
            <Badge
              variant={online ? "success" : "destructive"}
              className="connection ov:max-[800px]:hidden"
            >
              {online ? "API connected" : "API unavailable"}
            </Badge>
            <Button
              className="stripe-new-button"
              variant={
                creating || route === "applications" ? "outline" : "default"
              }
              aria-label="+ New investigation"
              onClick={create}
            >
              <Plus size={16} />
              <span>New investigation</span>
            </Button>
          </div>
        </header>
        <main className="stripe-content">{children(searchHost)}</main>
      </div>
    </div>
  );
}
