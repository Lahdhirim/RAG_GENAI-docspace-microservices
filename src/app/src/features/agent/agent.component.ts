import {
  afterRenderEffect,
  ChangeDetectorRef,
  Component,
  computed,
  ElementRef,
  inject,
  Pipe,
  viewChild,
} from "@angular/core";
import { map, timer } from "rxjs";
import { AsyncPipe, DatePipe } from "@angular/common";
import {
  AgentService,
  Question,
  Session,
} from "../../core/agent/agent.service";
import { renderMarkdown } from "../../core/documents/markdown";

@Pipe({ name: "markdown" })
class MarkdownPipe {
  transform(text: string) {
    return renderMarkdown(text);
  }
}

@Component({
  selector: "app-agent",
  imports: [AsyncPipe, DatePipe, MarkdownPipe],
  templateUrl: "./agent.component.html",
  styleUrl: "./agent.component.css",
})
export class AgentComponent {
  private readonly changes = inject(ChangeDetectorRef);
  readonly chat = inject(AgentService);
  readonly active = this.chat.active;
  readonly transcript = viewChild<ElementRef<HTMLElement>>("transcript");
  readonly input = viewChild<ElementRef<HTMLTextAreaElement>>("input");
  readonly prompt = viewChild<ElementRef<HTMLElement>>("prompt");
  readonly suggestions = [
    "How many documents are in my workspace?",
    "Which parsing jobs failed?",
    "What are the most connected entities?",
  ];
  readonly messages = computed(() => this.active()?.messages);
  readonly elapsed = timer(0, 1000).pipe(
    map(() =>
      Math.max(
        0,
        Math.floor(
          (Date.now() - (this.active()?.startedAt ?? Date.now())) / 1000,
        ),
      ),
    ),
  );
  follow = true;
  deleting?: Session;

  constructor() {
    let session: string | undefined;
    let question: string | undefined;
    afterRenderEffect(() => {
      const panel = this.transcript()?.nativeElement;
      const active = this.active();
      if (session !== active?.id || question !== active?.question?.id)
        this.follow = true;
      session = active?.id;
      question = active?.question?.id;
      if (this.messages() && panel && this.follow)
        panel.scrollTop =
          this.prompt()?.nativeElement.offsetTop ?? panel.scrollHeight;
    });
  }

  choose(q: Question, label: string, checked: boolean) {
    if (!q.multiple) {
      q.selected = [label];
      q.text = "";
      // Sync the native radio before a custom answer can replace it.
      this.changes.detectChanges();
    } else {
      q.selected = checked
        ? [...q.selected, label]
        : q.selected.filter((s) => s !== label);
    }
  }

  writeAnswer(q: Question, text: string) {
    q.text = text;
    if (text.trim() && !q.multiple) q.selected = [];
  }

  answered(questions: Question[]) {
    return questions.every((q) => q.selected.length || q.text.trim());
  }

  get draft() {
    return this.chat.drafts.get(this.active()?.id ?? "") ?? "";
  }

  set draft(value: string) {
    this.chat.drafts.set(this.active()?.id ?? "", value);
  }

  suggest(text: string) {
    this.draft = text;
    this.input()?.nativeElement.focus();
  }

  async newSession() {
    if (await this.chat.create()) this.input()?.nativeElement.focus();
  }

  send() {
    this.follow = true;
    this.chat.send(this.draft);
    this.input()?.nativeElement.focus();
  }

  keydown(event: KeyboardEvent) {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      this.send();
    }
  }
}
