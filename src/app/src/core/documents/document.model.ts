type SubmissionStatus = "NOT_SUBMITTED" | "SUBMITTED" | "FAILED";

export interface DocumentRecord {
  id: string;
  relative_path: string;
  filename: string;
  extension: string;
  content_hash: string;
  size_bytes: number;
  file_created_at: string | null;
  file_modified_at: string | null;
  file_accessed_at: string | null;
  is_present: boolean;
  is_parsed: boolean;
  parsing_submission_status?: SubmissionStatus;
  parsing_submission_error?: string | null;
  graph_submission_status?: SubmissionStatus;
  graph_submission_error?: string | null;
  is_ingested?: boolean;
  created_at: string | null;
  updated_at: string | null;
}
export interface DocumentsResponse {
  documents: DocumentRecord[];
}
export function isDocumentsResponse(
  value: unknown,
): value is DocumentsResponse {
  if (
    !value ||
    typeof value !== "object" ||
    !("documents" in value) ||
    !Array.isArray(value.documents)
  )
    return false;
  return value.documents.every((doc: unknown) => {
    if (!doc || typeof doc !== "object") return false;
    const row = doc as Record<string, unknown>;
    const strings = [
      "id",
      "relative_path",
      "filename",
      "extension",
      "content_hash",
    ];
    const dates = [
      "file_created_at",
      "file_modified_at",
      "file_accessed_at",
      "created_at",
      "updated_at",
    ];
    return (
      strings.every((key) => typeof row[key] === "string") &&
      typeof row["size_bytes"] === "number" &&
      Number.isFinite(row["size_bytes"]) &&
      row["size_bytes"] >= 0 &&
      typeof row["is_present"] === "boolean" &&
      typeof row["is_parsed"] === "boolean" &&
      (row["is_ingested"] === undefined ||
        typeof row["is_ingested"] === "boolean") &&
      ["parsing", "graph"].every((stage) => {
        const status = row[stage + "_submission_status"];
        const error = row[stage + "_submission_error"];
        return (
          (status === undefined ||
            ["NOT_SUBMITTED", "SUBMITTED", "FAILED"].includes(
              status as string,
            )) &&
          (error === undefined || error === null || typeof error === "string")
        );
      }) &&
      dates.every(
        (key) =>
          row[key] === null ||
          (typeof row[key] === "string" &&
            Number.isFinite(Date.parse(row[key]))),
      )
    );
  });
}
