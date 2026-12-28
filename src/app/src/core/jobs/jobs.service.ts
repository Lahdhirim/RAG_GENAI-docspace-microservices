import { HttpClient } from "@angular/common/http";
import { inject, Injectable } from "@angular/core";
import { map, timeout } from "rxjs";
import { parseStatusesResponse } from "./job.model";
@Injectable({ providedIn: "root" })
export class JobsService {
  private readonly http = inject(HttpClient);
  list(graph = false) {
    return this.http
      .get<unknown>(graph ? "/graph_statuses" : "/parsing_statuses")
      .pipe(
        timeout(15000),
        map((response) => parseStatusesResponse(response, graph)),
      );
  }
}
