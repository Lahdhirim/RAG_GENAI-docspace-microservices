import {
  afterRenderEffect,
  Component,
  computed,
  ElementRef,
  inject,
  viewChild,
} from "@angular/core";
import { DatePipe } from "@angular/common";
import { AgentService, Session } from "../../core/agent/agent.service";
import { renderMarkdown } from "../../core/documents/markdown";

@Component({
  selector: "app-agent",
  imports: [DatePipe],
  templateUrl: "./agent.component.html",
  styleUrl: "./agent.component.css",
})
export class AgentComponent {
  readonly chat = inject(AgentService);
  readonly active = this.chat.active;
  readonly transcript = viewChild<ElementRef<HTMLElement>>("transcript");
  readonly input = viewChild<ElementRef<HTMLTextAreaElement>>("input");
  readonly suggestions = [
    "How many documents are in my workspace?",
    "Which parsing jobs failed?",
    "What are the most connected entities?",
  ];
  readonly messages = computed(() =>
    this.active()?.messages?.map((m) => ({
      ...m,
      html: m.role === "assistant" ? renderMarkdown(m.text) : "",
    })),
  );
  deleting?: Session;

  constructor() {
    afterRenderEffect(() => {
      const panel = this.transcript()?.nativeElement;
      if (this.messages() && panel) panel.scrollTop = panel.scrollHeight;
    });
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
