import {
  Component,
  computed,
  DestroyRef,
  ElementRef,
  inject,
  signal,
  viewChild,
} from "@angular/core";
import { takeUntilDestroyed } from "@angular/core/rxjs-interop";
import { HttpErrorResponse } from "@angular/common/http";
import { ActivatedRoute, RouterLink } from "@angular/router";
import { FormsModule } from "@angular/forms";
import {
  Subject,
  catchError,
  of,
  exhaustMap,
  tap,
  forkJoin,
  interval,
  merge,
  map,
} from "rxjs";
import { DocumentPreviewComponent } from "../documents/document-preview.component";
import { DocumentsService } from "../../core/documents/documents.service";
import { DocumentRecord } from "../../core/documents/document.model";
import { JobsService } from "../../core/jobs/jobs.service";
import {
  JOB_STATUSES,
  JobRecord,
  statusLabel,
} from "../../core/jobs/job.model";
@Component({
  selector: "app-jobs",
  imports: [FormsModule, RouterLink, DocumentPreviewComponent],
  templateUrl: "./jobs.component.html",
  styleUrls: ["../documents/documents.component.css", "./jobs.component.css"],
})
export class JobsComponent {
  private readonly api = inject(JobsService);
  private readonly documentApi = inject(DocumentsService);
  readonly documents = signal<DocumentRecord[]>([]);
  readonly metadataUnavailable = signal(false);
  private readonly route = inject(ActivatedRoute);
  private readonly destroyRef = inject(DestroyRef);
  readonly graph = this.route.snapshot.routeConfig?.path === "graph-jobs";
  readonly kind = this.graph ? "Graph" : "Parsing";
  private readonly refresh = new Subject<void>();
  readonly jobs = signal<JobRecord[]>([]);
  readonly loading = signal(false);
  readonly loaded = signal(false);
  readonly error = signal("");
  readonly refreshedAt = signal("");
  readonly documentId = signal<string | null>(null);
  readonly query = signal("");
  readonly status = signal("all");
  readonly page = signal(1);
  readonly pageSize = 10;
  readonly statuses = JOB_STATUSES;
  readonly end = computed(() =>
    Math.min(this.page() * this.pageSize, this.filtered().length),
  );
  readonly label = statusLabel;
  readonly preview = signal<{
    document: DocumentRecord;
    kind: "original" | "markdown";
    jobId?: string;
  } | null>(null);
  openPreview(job: JobRecord, kind: "original" | "markdown"): void {
    const document = this.documentFor(job.document_id);
    if (document) {
      this.closeDetails();
      this.preview.set({
        document,
        kind,
        jobId: this.graph ? undefined : job.job_id,
      });
    }
  }
  readonly selected = signal<JobRecord | null>(null);
  readonly dialog = viewChild<ElementRef<HTMLDialogElement>>("details");
  readonly scoped = computed(() =>
    this.jobs().filter(
      (j) => !this.documentId() || j.document_id === this.documentId(),
    ),
  );
  documentFor(id: string): DocumentRecord | undefined {
    return this.documents().find((d) => d.id === id);
  }
  parsedState(id: string): string {
    const document = this.documentFor(id);
    return document
      ? document.is_parsed
        ? "Parsed"
        : "Not parsed"
      : "Not available";
  }
  private countJobs(statuses: string[]): number {
    const rows = this.scoped().filter((job) => statuses.includes(job.status));
    return new Set(rows.map((job) => job.job_id)).size;
  }
  readonly active = computed(() => this.countJobs(["QUEUED", "RUNNING"]));
  readonly completed = computed(() => this.countJobs(["COMPLETED"]));
  readonly attention = computed(() =>
    this.countJobs(["FAILED", "NOT_FOUND", "UNKNOWN"]),
  );
  readonly filtered = computed(() =>
    this.jobs().filter(
      (j) =>
        (!this.documentId() || j.document_id === this.documentId()) &&
        (this.status() === "all" || j.status === this.status()) &&
        `${j.filename} ${this.documentFor(j.document_id)?.relative_path ?? ""} ${j.job_id} ${j.document_id}`
          .toLowerCase()
          .includes(this.query().trim().toLowerCase()),
    ),
  );
  readonly pageCount = computed(() =>
    Math.max(1, Math.ceil(this.filtered().length / this.pageSize)),
  );
  readonly visible = computed(() =>
    this.filtered().slice(
      (this.page() - 1) * this.pageSize,
      this.page() * this.pageSize,
    ),
  );
  constructor() {
    merge(
      this.refresh.pipe(map(() => true)),
      interval(10_000).pipe(map(() => false)),
    )
      .pipe(
        exhaustMap((manual) => {
          this.loading.set(manual);
          return forkJoin({
            jobs: this.api.list(this.graph),
            documents: this.documentApi.list().pipe(catchError(() => of(null))),
          }).pipe(
            tap(({ jobs, documents }) => {
              this.error.set("");
              if (documents) this.documents.set(documents);
              this.metadataUnavailable.set(documents === null);
              this.jobs.set(jobs);
              this.loaded.set(true);
              this.page.set(Math.min(this.page(), this.pageCount()));
              const selected = this.selected();
              if (selected) {
                this.selected.set(
                  jobs.find(
                    (job) =>
                      job.job_id === selected.job_id &&
                      job.document_id === selected.document_id,
                  ) ?? selected,
                );
              }
              this.refreshedAt.set(
                new Intl.DateTimeFormat("en-US", { timeStyle: "short" }).format(
                  new Date(),
                ),
              );
            }),
            catchError((error: unknown) => {
              this.error.set(
                error instanceof HttpErrorResponse
                  ? error.status === 0
                    ? "Document Manager is unreachable. Check the service and try again."
                    : `Document Manager returned an error (HTTP ${error.status}).`
                  : error instanceof Error &&
                      error.message ===
                        "The job statuses response format is invalid."
                    ? error.message
                    : "The request timed out. Please try again.",
              );
              return of(null);
            }),
          );
        }),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe(() => this.loading.set(false));
    this.route.queryParamMap
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((params) => {
        this.documentId.set(params.get("document"));
        this.page.set(1);
        this.jobs.set([]);
        this.loaded.set(false);
        this.refresh.next();
      });
  }
  load(): void {
    if (!this.loading()) this.refresh.next();
  }
  filter(field: "query" | "status", value: string): void {
    this[field].set(value);
    this.page.set(1);
  }
  reset(): void {
    this.query.set("");
    this.status.set("all");
    this.page.set(1);
  }
  timestamp(value: string | null): string {
    return value
      ? new Intl.DateTimeFormat("en-US", {
          dateStyle: "medium",
          timeStyle: "medium",
        }).format(new Date(value))
      : "—";
  }
  duration(value: number | null): string {
    return value === null
      ? "—"
      : `${new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 }).format(value)} s`;
  }
  openDetails(job: JobRecord): void {
    this.selected.set(job);
    this.dialog()?.nativeElement.showModal();
  }
  closeDetails(): void {
    this.dialog()?.nativeElement.close();
    this.selected.set(null);
  }
}
