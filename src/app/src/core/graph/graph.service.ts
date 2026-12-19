import { HttpClient } from "@angular/common/http";
import { inject, Injectable, signal } from "@angular/core";
import { finalize } from "rxjs";

@Injectable({ providedIn: "root" })
export class GraphService {
  private readonly http = inject(HttpClient);
  readonly snapshot = signal<Blob | null>(null);
  readonly loading = signal(false);
  readonly message = signal(
    "Select Refresh graph to load the latest connections.",
  );

  refresh() {
    if (this.loading()) return;
    this.loading.set(true);
    this.message.set("Building the graph…");
    this.http
      .post("/visualize_graph", null, { responseType: "blob" })
      .pipe(finalize(() => this.loading.set(false)))
      .subscribe({
        next: (html) => {
          if (!html?.size) {
            this.snapshot.set(null);
            this.message.set(
              "No graph yet. Refresh after documents have been ingested.",
            );
            return;
          }
          this.snapshot.set(html);
          this.message.set(
            "Last refreshed at " + new Date().toLocaleTimeString(),
          );
        },
        error: () =>
          this.message.set("Could not refresh the graph. Please try again."),
      });
  }
}
