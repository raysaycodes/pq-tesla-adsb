import { Routes } from '@angular/router';
import { ExperimentsPage } from './pages/experiments.page';
import { MethodologyPage } from './pages/methodology.page';
import { OverviewPage } from './pages/overview.page';
import { SchemesPage } from './pages/schemes.page';
import { SimulatorPage } from './pages/simulator.page';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'overview' },
  { path: 'overview', component: OverviewPage, title: 'Overview · PQ-TESLA-ADSB' },
  { path: 'schemes', component: SchemesPage, title: 'Schemes · PQ-TESLA-ADSB' },
  { path: 'simulator', component: SimulatorPage, title: 'Simulator · PQ-TESLA-ADSB' },
  { path: 'experiments', component: ExperimentsPage, title: 'Experiments · PQ-TESLA-ADSB' },
  { path: 'methodology', component: MethodologyPage, title: 'Methodology · PQ-TESLA-ADSB' },
  { path: '**', redirectTo: 'overview' },
];
