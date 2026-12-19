import { HttpClient } from "@angular/common/http";
import { inject, Injectable } from "@angular/core";

@Injectable({ providedIn: "root" })
export class GraphService {
  private readonly http = inject(HttpClient);

  visualize() {
    return this.http.post("/visualize_graph", null, { responseType: "blob" });
  }
}
