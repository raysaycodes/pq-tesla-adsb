import { Component, ElementRef, OnDestroy, effect, input, viewChild } from '@angular/core';
import { Chart, ChartConfiguration, registerables } from 'chart.js';

Chart.register(...registerables);

export const PALETTE = ['#2a6fdb', '#e8590c', '#2f9e44', '#9c36b5', '#c2255c', '#0b7285', '#868e96'];

/** Thin Chart.js wrapper. Callers also render the same data as a table for accessibility. */
@Component({
  selector: 'app-chart',
  template: `<div class="chart-wrap"><canvas #canvas role="img" [attr.aria-label]="label()"></canvas></div>`,
  styles: `.chart-wrap { position: relative; height: 340px; }`,
})
export class ChartComponent implements OnDestroy {
  config = input.required<ChartConfiguration>();
  label = input('Chart');
  private canvas = viewChild.required<ElementRef<HTMLCanvasElement>>('canvas');
  private chart?: Chart;

  constructor() {
    effect(() => {
      const cfg = this.config();
      this.chart?.destroy();
      const style = getComputedStyle(document.documentElement);
      Chart.defaults.color = style.getPropertyValue('--text').trim() || '#222';
      Chart.defaults.borderColor = style.getPropertyValue('--border').trim() || '#ddd';
      try {
        this.chart = new Chart(this.canvas().nativeElement, {
          ...cfg,
          options: { responsive: true, maintainAspectRatio: false, ...(cfg.options ?? {}) },
        });
      } catch {
        // canvas unavailable (e.g. test environment) — the data table remains.
      }
    });
  }

  ngOnDestroy(): void {
    this.chart?.destroy();
  }
}
