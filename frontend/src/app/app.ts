import { Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { DataService } from './data.service';

@Component({
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  selector: 'app-root',
  template: `
    <a class="skip" href="#main">Skip to content</a>
    <header class="top">
      <div class="top-inner">
        <a class="brand" routerLink="/overview">PQ-TESLA-ADSB</a>
        <nav aria-label="Main">
          @for (l of links; track l.path) {
            <a [routerLink]="l.path" routerLinkActive="active">{{ l.label }}</a>
          }
        </nav>
        <span class="mode" [class.live]="data.live()" role="status">
          {{ data.live() ? 'Live: API connected' : 'Static: precomputed results' }}
        </span>
      </div>
    </header>
    <main id="main"><router-outlet /></main>
    <footer class="foot">
      Simulation only: never transmit on 1090 MHz. ·
      <a href="https://github.com/raysaycodes/pq-tesla-adsb" target="_blank" rel="noopener">GitHub</a>
    </footer>
  `,
})
export class App {
  protected data = inject(DataService);
  protected links = [
    { path: '/overview', label: 'Overview' },
    { path: '/schemes', label: 'Schemes' },
    { path: '/simulator', label: 'Simulator' },
    { path: '/experiments', label: 'Experiments' },
    { path: '/methodology', label: 'Methodology' },
  ];
}
