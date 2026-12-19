import { takeUntilDestroyed } from "@angular/core/rxjs-interop";
import { Component, inject, signal } from "@angular/core";
import {
  NavigationEnd,
  Router,
  RouterLink,
  RouterLinkActive,
  RouterOutlet,
} from "@angular/router";
@Component({
  selector: "app-root",
  imports: [RouterLink, RouterLinkActive, RouterOutlet],
  template: `
    <a class="skip-link" href="#main">Skip to content</a>
    <aside class="sidebar" aria-label="Main navigation">
      <a class="brand" routerLink="/documents"
        ><span class="brand-mark">d.</span> docspace<span class="brand-dot"
          >●</span
        ></a
      >
      <div class="workspace">
        <span class="workspace-icon">D</span>
        <div>Document workspace<small>Intelligent management</small></div>
      </div>
      <p class="nav-label">WORKSPACE</p>
      <nav>
        <a
          routerLink="/documents"
          routerLinkActive="active"
          ariaCurrentWhenActive="page"
          ><span aria-hidden="true">▤</span> Documents</a
        >
        <a
          routerLink="/parsing"
          routerLinkActive="active"
          ariaCurrentWhenActive="page"
          ><span aria-hidden="true">⇄</span> Parsing</a
        >
        <a
          routerLink="/graph-jobs"
          routerLinkActive="active"
          ariaCurrentWhenActive="page"
          ><span aria-hidden="true">☷</span> Graph jobs</a
        >
        <a
          routerLink="/graph"
          routerLinkActive="active"
          ariaCurrentWhenActive="page"
          ><span aria-hidden="true">⚯</span> Graph</a
        >
        <a
          routerLink="/agent"
          routerLinkActive="active"
          ariaCurrentWhenActive="page"
          ><span aria-hidden="true">✧</span> AI agent</a
        >
      </nav>
      <div class="sidebar-footer">
        <span class="status-dot"></span> Document platform<small
          >Document Manager · Read-only workspace</small
        >
      </div>
    </aside>
    <div class="main-shell">
      <header class="topbar">
        <span
          >Workspace <span class="breadcrumb">/</span>
          <strong>{{ pageTitle() }}</strong></span
        ><span class="avatar" aria-label="Document workspace">D</span>
      </header>
      <main id="main" tabindex="-1"><router-outlet /></main>
    </div>
  `,
})
export class AppComponent {
  readonly pageTitle = signal("Documents");
  private readonly router = inject(Router);
  constructor() {
    this.router.events.pipe(takeUntilDestroyed()).subscribe((event) => {
      if (event instanceof NavigationEnd) {
        const path = event.urlAfterRedirects.split(/[?#]/)[0];
        const titles: Record<string, string> = {
          "/parsing": "Parsing",
          "/agent": "AI agent",
          "/graph": "Graph",
          "/graph-jobs": "Graph jobs",
        };
        this.pageTitle.set(titles[path] ?? "Documents");
        globalThis.document.title = `Docspace · ${this.pageTitle()}`;
      }
    });
  }
}
