import { useState } from "react";
import { OverviewDashboard } from "./OverviewDashboard";
import type { Item } from "./types";

export function Overview({
  items,
  online,
  loaded,
  all,
  create,
  select,
  viewAll,
  searchHost = null,
  failed = false,
}: {
  items: Item[];
  online: boolean;
  loaded: boolean;
  all: boolean;
  create: () => void;
  select: (id: string) => void;
  viewAll: () => void;
  searchHost?: HTMLDivElement | null;
  failed?: boolean;
}) {
  const [filter, setFilter] = useState("");
  const [status, setStatus] = useState("all");
  const [page, setPage] = useState(0);
  const active = items.filter((item) =>
    ["queued", "running"].includes(item.status),
  ).length;
  const completed = items.filter((item) => item.status === "complete").length;
  const visible = items.filter(
    (item) =>
      `${item.application || "shopping-demo"} ${item.title} ${item.service} ${item.status}`
        .toLowerCase()
        .includes(filter.toLowerCase()) &&
      (status === "all" ||
        (status === "active"
          ? ["queued", "running"].includes(item.status)
          : item.status === status)),
  );
  const size = all ? 10 : 6;
  const maxPage = Math.max(0, Math.ceil(visible.length / size) - 1);
  const currentPage = Math.min(page, maxPage);
  const rows = visible.slice(currentPage * size, (currentPage + 1) * size);
  return (
    <OverviewDashboard
      failed={failed}
      all={all}
      currentPage={currentPage}
      maxPage={maxPage}
      setPage={setPage}
      items={items}
      rows={rows}
      online={online}
      loaded={loaded}
      active={active}
      completed={completed}
      filter={filter}
      status={status}
      visibleCount={visible.length}
      searchHost={searchHost}
      setFilter={(value) => {
        setFilter(value);
        setPage(0);
      }}
      setStatus={(value) => {
        setStatus(value);
        setPage(0);
      }}
      create={create}
      select={select}
      viewAll={viewAll}
    />
  );
}
