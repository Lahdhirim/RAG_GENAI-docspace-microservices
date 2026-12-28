import { HttpClient, HttpErrorResponse } from "@angular/common/http";
import { computed, inject, Injectable, signal } from "@angular/core";
import { firstValueFrom } from "rxjs";

interface Message {
  role: "user" | "assistant";
  text: string;
  error?: string;
  stopped?: boolean;
  steps?: {
    label: string;
    status:
      | "pending"
      | "running"
      | "completed"
      | "error"
      | "waiting for answer"
      | "dismissed";
    duration?: number;
    query?: string;
  }[];
}

interface History {
  messages: Message[];
  busy: boolean;
}

export interface Question {
  question: string;
  options: { label: string; description: string }[];
  multiple?: boolean;
  custom?: boolean;
  selected: string[];
  text: string;
}

interface QuestionRequest {
  id: string;
  questions: Question[];
  submitting?: boolean;
  error?: string;
}

export interface Session {
  question?: QuestionRequest;
  id: string;
  title: string;
  updated: number;
  messages?: Message[];
  busy?: boolean;
  activity?: string;
  startedAt?: number;
  stopping?: boolean;
  loading?: boolean;
  error?: string;
}

const endpoint = "/api/agent/sessions";
const selection = "docspace.activeSession";

@Injectable({ providedIn: "root" })
export class AgentService {
  private readonly http = inject(HttpClient);
  private readonly streams = new Map<string, EventSource>();
  private readonly selected = signal(sessionStorage.getItem(selection));
  readonly sessions = signal<Session[]>([]);
  readonly active = computed(() =>
    this.sessions().find((s) => s.id === this.selected()),
  );
  readonly loading = signal(false);
  readonly changing = signal(false);
  readonly error = signal("");
  readonly drafts = new Map<string, string>();

  constructor() {
    this.load();
  }

  async load() {
    this.loading.set(true);
    this.error.set("");
    try {
      const sessions = await firstValueFrom(this.http.get<Session[]>(endpoint));
      for (const stream of this.streams.values()) stream.close();
      this.streams.clear();
      this.sessions.set(sessions.sort((a, b) => b.updated - a.updated));
      this.select(this.active() ?? sessions[0]);
    } catch {
      this.error.set(
        "Could not load sessions. Check the agent service and try again.",
      );
    } finally {
      this.loading.set(false);
    }
  }

  select(session?: Session) {
    this.selected.set(session?.id ?? null);
    if (!session) {
      sessionStorage.removeItem(selection);
      return;
    }
    sessionStorage.setItem(selection, session.id);
    if (!session.messages && !session.loading) this.history(session.id);
  }

  private update(id: string, changes: Partial<Session>) {
    this.sessions.update((list) =>
      list.map((s) => (s.id === id ? { ...s, ...changes } : s)),
    );
  }

  async history(id: string) {
    this.update(id, { loading: true, error: "", question: undefined });
    try {
      const history = await firstValueFrom(
        this.http.get<History>(`${endpoint}/${id}/message`),
      );
      this.update(id, {
        ...history,
        loading: false,
        activity: "",
        stopping: false,
      });
      if (history.busy) this.watch(id, history.messages);
    } catch {
      this.update(id, {
        loading: false,
        busy: false,
        error: "Could not load this conversation.",
      });
    }
  }

  private watch(id: string, messages: Message[]) {
    const source = new EventSource(`${endpoint}/${id}/events`);
    this.streams.set(id, source);
    const previous =
      messages.at(-1)?.role === "assistant" ? messages.slice(0, -1) : messages;
    const finish = () => {
      source.close();
      this.streams.delete(id);
      this.history(id);
    };
    let pending: QuestionRequest | undefined;
    source.onmessage = (event) => {
      const { done, answer, activity, startedAt, question } = JSON.parse(
        event.data,
      );
      if (done) return finish();
      // Keep choices intact when a new activity snapshot repeats the same request.
      if (pending?.id !== question?.id) {
        pending = question;
        for (const q of pending?.questions ?? []) {
          q.selected = [];
          q.text = "";
        }
      }
      this.update(id, {
        question: pending,
        activity,
        startedAt,
        messages: answer ? [...previous, answer] : messages,
      });
    };
    source.onerror = () => {
      source.close();
      this.update(id, { activity: "Reconnecting…" });
      setTimeout(() => {
        if (this.streams.get(id) === source) finish();
      }, 2500);
    };
  }

  async respond(session: Session, dismiss = false) {
    const { id, question } = session;
    if (!question || question.submitting) return;
    const action = dismiss ? "reject" : "reply";
    const answers = question.questions.map((q) =>
      q.text.trim() ? [...q.selected, q.text.trim()] : q.selected,
    );
    question.submitting = true;
    question.error = "";
    try {
      await firstValueFrom(
        this.http.post(
          `${endpoint}/${id}/question/${question.id}/${action}`,
          dismiss ? {} : { answers },
        ),
      );
      // The stream removes this request and continues the same turn.
    } catch (error) {
      if (this.sessions().find((s) => s.id === id)?.question !== question)
        return;
      if (error instanceof HttpErrorResponse && error.status === 404) {
        this.streams.get(id)?.close();
        this.streams.delete(id);
        return this.history(id);
      }
      question.submitting = false;
      question.error = "Could not send your response. Please try again.";
      this.update(id, { question });
    }
  }

  async stop(id: string) {
    this.update(id, { stopping: true });
    try {
      await firstValueFrom(this.http.post(`${endpoint}/${id}/abort`, {}));
    } catch {
      this.update(id, { stopping: false });
      this.error.set("Could not stop the agent. Please try again.");
    }
  }

  async create() {
    if (this.changing()) return;
    this.changing.set(true);
    this.error.set("");
    try {
      const session = await firstValueFrom(
        this.http.post<Session>(endpoint, {}),
      );
      session.messages = [];
      this.sessions.update((list) => [session, ...list]);
      this.select(session);
      return session;
    } catch {
      this.error.set("Could not create a session. Please try again.");
      return;
    } finally {
      this.changing.set(false);
    }
  }

  async remove(id: string) {
    if (this.changing()) return;
    this.changing.set(true);
    this.error.set("");
    try {
      await firstValueFrom(this.http.delete(`${endpoint}/${id}`));
      this.drafts.delete(id);
      this.sessions.update((list) => list.filter((s) => s.id !== id));
      if (this.selected() === id) this.select(this.sessions()[0]);
    } catch {
      this.error.set(
        "Could not delete the session. Try again when the agent is idle.",
      );
    } finally {
      this.changing.set(false);
    }
  }

  async send(text: string) {
    text = text.trim();
    if (!text || this.loading() || this.changing()) return;
    const session = this.active() ?? (await this.create());
    if (!session?.messages || session.busy || session.loading || session.error)
      return;
    const { id } = session;
    const messages: Message[] = [...session.messages, { role: "user", text }];
    this.drafts.delete(id);
    this.drafts.delete("");
    this.update(id, {
      messages,
      busy: true,
      startedAt: Date.now(),
      updated: Date.now(),
      title: session.title || text.replace(/\s+/g, " ").slice(0, 80),
    });
    this.sessions.update((list) =>
      [...list].sort((a, b) => b.updated - a.updated),
    );
    try {
      await firstValueFrom(this.http.post(`${endpoint}/${id}/message`, text));
      this.watch(id, messages);
    } catch {
      this.drafts.set(id, text);
      this.update(id, {
        messages: session.messages,
        busy: false,
        error:
          "Could not confirm delivery. Reload the conversation before retrying.",
      });
    }
  }
}
