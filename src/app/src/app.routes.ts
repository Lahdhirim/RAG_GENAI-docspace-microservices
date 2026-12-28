import { Routes } from "@angular/router";
export const routes: Routes = [
  {
    path: "documents",
    loadComponent: () =>
      import("./features/documents/documents.component").then(
        (m) => m.DocumentsComponent,
      ),
  },
  {
    path: "parsing",
    loadComponent: () =>
      import("./features/jobs/jobs.component").then((m) => m.JobsComponent),
  },
  {
    path: "graph-jobs",
    loadComponent: () =>
      import("./features/jobs/jobs.component").then((m) => m.JobsComponent),
  },
  {
    path: "graph",
    loadComponent: () =>
      import("./features/graph/graph.component").then((m) => m.GraphComponent),
  },
  {
    path: "agent",
    loadComponent: () =>
      import("./features/agent/agent.component").then((m) => m.AgentComponent),
  },
  { path: "", pathMatch: "full", redirectTo: "documents" },
  { path: "**", redirectTo: "documents" },
];
