import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { environment } from '../environments/environment';

export interface ResultDoc<T = Row> {
  schema_version: number;
  experiment: string;
  meta: { git_commit: string; seed: number | null; modelled: boolean; notes: string; hardware?: Record<string, unknown>; libraries?: Record<string, string> };
  params: Record<string, unknown>;
  rows: T[];
}
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type Row = Record<string, any>;

export interface RunRequest {
  scheme: string;
  mode: string;
  n_aircraft: number;
  base_loss: number;
  burst_len: number;
  budget_fraction: number;
  redundancy: number;
  merkle_leaves: number;
  trials: number;
}

@Injectable({ providedIn: 'root' })
export class DataService {
  private http = inject(HttpClient);
  private cache = new Map<string, Promise<ResultDoc>>();

  /** True when the Django API answered its health check (live mode). */
  readonly live = signal(false);
  readonly ready: Promise<void>;

  constructor() {
    this.ready = this.detect();
  }

  private async detect(): Promise<void> {
    if (environment.staticMode) return;
    try {
      await firstValueFrom(this.http.get(`${environment.apiBase}/health`));
      this.live.set(true);
    } catch {
      this.live.set(false);
    }
  }

  /** Load results/<experiment>.json: from the API in live mode, from assets otherwise. */
  result(experiment: string): Promise<ResultDoc> {
    let p = this.cache.get(experiment);
    if (!p) {
      p = this.ready.then(() =>
        firstValueFrom(
          this.http.get<ResultDoc>(
            this.live() ? `${environment.apiBase}/results/${experiment}` : `results/${experiment}.json`,
          ),
        ),
      );
      p.catch(() => this.cache.delete(experiment));
      this.cache.set(experiment, p);
    }
    return p;
  }

  runSimulation(req: RunRequest): Promise<Row> {
    return firstValueFrom(this.http.post<Row>(`${environment.apiBase}/runs`, req));
  }
}

export function fmtSeconds(s: number | null | undefined): string {
  if (s === null || s === undefined) return '—';
  if (s < 90) return `${s.toFixed(1)} s`;
  if (s < 5400) return `${(s / 60).toFixed(1)} min`;
  return `${(s / 3600).toFixed(1)} h`;
}
