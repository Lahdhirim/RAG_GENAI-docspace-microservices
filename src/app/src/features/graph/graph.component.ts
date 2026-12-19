import { Component, effect, inject, signal } from "@angular/core";
import { DomSanitizer, SafeResourceUrl } from "@angular/platform-browser";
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
    .graph-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
    }
    iframe {
      display: block;
      width: 100%;
      height: max(540px, 100dvh - 260px);
      border: 0;
    }
  `,
})
export class GraphComponent {
  readonly graph = inject(GraphService);
  private readonly sanitizer = inject(DomSanitizer);
  readonly graphUrl = signal<SafeResourceUrl | null>(null);

  constructor() {
    effect((onCleanup) => {
      const html = this.graph.snapshot();
      if (!html) {
        this.graphUrl.set(null);
        return;
      }
      const blob = new Blob([html, graphStyles], { type: "text/html" });
      const url = URL.createObjectURL(blob);
      this.graphUrl.set(this.sanitizer.bypassSecurityTrustResourceUrl(url));
      onCleanup(() => URL.revokeObjectURL(url));
    });
  }

  downloadGraph() {
    const html = this.graph.snapshot();
    if (!html) return;

    const link = document.createElement("a");
    const url = URL.createObjectURL(html);
    link.href = url;
    link.download = "docspace-graph.html";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 0);
  }
}
