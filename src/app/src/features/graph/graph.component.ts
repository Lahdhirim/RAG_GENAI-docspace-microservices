import { Component, DestroyRef, inject, signal } from "@angular/core";
import { takeUntilDestroyed } from "@angular/core/rxjs-interop";
import { DomSanitizer, SafeResourceUrl } from "@angular/platform-browser";
import { finalize } from "rxjs";
import { GraphService } from "../../core/graph/graph.service";

// Cognee positions its toolbars for a full window. Keep them inside the frame.
const graphStyles = `<style>
  #stats { position: fixed; top: 36px; left: 16px; right: 16px;
    overflow-x: auto; white-space: nowrap; }
  #controls { max-width: 95%; overflow-x: auto; }
  #legend { bottom: 70px; }
  @media (max-width: 760px) {
    #header .logo, #legend { display: none; }
    #view-tabs { left: 6px !important; transform: none !important; }
    .tab-btn, #theme-toggle { padding: 6px 3px !important; font-size: 10px !important; }
    #theme-toggle { top: 3px !important; right: 6px !important; }
    #search-box, #info-panel { max-width: calc(100% - 40px); }
  }
</style>`;

@Component({
  selector: "app-graph",
  templateUrl: "./graph.component.html",
  styleUrls: ["../documents/documents.component.css"],
  styles: `
    iframe {
      display: block;
      width: 100%;
      height: max(540px, 100dvh - 260px);
      border: 0;
    }
  `,
})
export class GraphComponent {
  private readonly api = inject(GraphService);
  private readonly sanitizer = inject(DomSanitizer);
  private readonly destroyRef = inject(DestroyRef);
  private objectUrl = "";
  readonly graphUrl = signal<SafeResourceUrl | null>(null);
  readonly loading = signal(false);
  readonly message = signal(
    "Select Refresh graph to load the latest connections.",
  );

  constructor() {
    this.destroyRef.onDestroy(() => URL.revokeObjectURL(this.objectUrl));
  }

  refresh() {
    if (this.loading()) return;
    this.loading.set(true);
    this.message.set("Building the graph…");
    this.api
      .visualize()
      .pipe(
        takeUntilDestroyed(this.destroyRef),
        finalize(() => this.loading.set(false)),
      )
      .subscribe({
        next: (html) => {
          URL.revokeObjectURL(this.objectUrl);
          if (!html?.size) {
            this.graphUrl.set(null);
            this.message.set(
              "No graph yet. Refresh after documents have been ingested.",
            );
            return;
          }
          const graph = new Blob([html, graphStyles], { type: "text/html" });
          this.objectUrl = URL.createObjectURL(graph);
          this.graphUrl.set(
            this.sanitizer.bypassSecurityTrustResourceUrl(this.objectUrl),
          );
          this.message.set(
            "Last refreshed at " + new Date().toLocaleTimeString(),
          );
        },
        error: () =>
          this.message.set("Could not refresh the graph. Please try again."),
      });
  }
}
