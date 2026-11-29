import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';
import { AOIPreset, GloFASStation, HLZSite, RoadCorridor, Settlement } from '../types';
import { computeWeightedPriority, PriorityWeights } from './scoring';

export interface SitrepExportPayload {
  aoi: AOIPreset;
  settlements: Settlement[];
  roads: RoadCorridor[];
  hlzs: HLZSite[];
  glofasStations: GloFASStation[];
  weights: PriorityWeights;
  scenarioRiseM: number;
  submergedSqKm: number;
  recommendations: string[];
}

export function generateSitrepPDF(payload: SitrepExportPayload): string {
  const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' });
  const nowStr = new Date().toISOString().slice(0, 19).replace('T', ' ') + ' UTC';
  const sorted = [...payload.settlements].sort(
    (a, b) => computeWeightedPriority(b, payload.weights) - computeWeightedPriority(a, payload.weights)
  );

  // Header Banner
  doc.setFillColor(6, 11, 22);
  doc.rect(0, 0, 210, 34, 'F');
  doc.setTextColor(0, 229, 255);
  doc.setFontSize(16);
  doc.setFont('helvetica', 'bold');
  doc.text('VARSHA // SITUATION REPORT (SITREP)', 14, 14);

  doc.setTextColor(226, 232, 240);
  doc.setFontSize(9);
  doc.setFont('helvetica', 'normal');
  doc.text('Visual Analytics & Response System for Hazard Assessment', 14, 20);
  doc.setTextColor(245, 158, 11);
  doc.setFont('helvetica', 'bold');
  doc.text('DEMONSTRATION MODE — HARDCODED DATA — NOT LIVE OPERATIONAL INTELLIGENCE', 14, 27);

  doc.setTextColor(148, 163, 184);
  doc.setFontSize(8);
  doc.setFont('helvetica', 'normal');
  doc.text(`Generated: ${nowStr}`, 148, 14);
  doc.text(`AOI: ${payload.aoi.shortName}`, 148, 20);

  // Section 1: Situation Summary KPIs
  let y = 42;
  doc.setTextColor(15, 23, 42);
  doc.setFontSize(11);
  doc.setFont('helvetica', 'bold');
  doc.text(`1. Executive Situation Summary (${payload.aoi.name})`, 14, y);
  y += 6;

  const isolatedCount = sorted.filter((s) => s.isolationStatus === 'ISOLATED').length;
  const criticalCount = sorted.filter((s) => computeWeightedPriority(s, payload.weights) >= 78).length;
  const severedRoads = payload.roads.filter((r) => r.status === 'SEVERED').length;
  const peakGauge = payload.glofasStations.reduce(
    (max, g) => (g.peakForecastM3s > max.peakForecastM3s ? g : max),
    payload.glofasStations[0]
  );

  autoTable(doc, {
    startY: y,
    head: [['Monitored Settlements', 'Critical Priority', 'Isolated Settlements', 'Severed Corridors', 'Sim. Surge / Area']],
    body: [[
      String(sorted.length),
      String(criticalCount),
      String(isolatedCount),
      `${severedRoads} of ${payload.roads.length}`,
      `+${payload.scenarioRiseM}m (${payload.submergedSqKm.toFixed(1)} km²)`,
    ]],
    theme: 'grid',
    headStyles: { fillColor: [15, 23, 42], textColor: [0, 229, 255], fontSize: 8 },
    bodyStyles: { fontSize: 9, halign: 'center' },
  });

  y = (doc as unknown as { lastAutoTable: { finalY: number } }).lastAutoTable.finalY + 8;

  // Section 2: Priority Settlements Table
  doc.setFontSize(11);
  doc.setFont('helvetica', 'bold');
  doc.text('2. Priority Settlement Triage Ranking (Demo Weighted Model)', 14, y);
  y += 4;

  autoTable(doc, {
    startY: y,
    head: [['Rank', 'Settlement', 'Pop.', 'Elev (m)', 'Flood %', 'Score', 'Status', 'Nearest HLZ']],
    body: sorted.slice(0, 8).map((s, idx) => [
      `#${idx + 1}`,
      s.name,
      s.population.toLocaleString(),
      `${s.elevationM}m`,
      `${s.inundatedPct}%`,
      `${computeWeightedPriority(s, payload.weights)}/100`,
      s.isolationStatus,
      s.nearestHLZId.replace('hlz_', '').toUpperCase(),
    ]),
    theme: 'striped',
    headStyles: { fillColor: [15, 23, 42], textColor: [255, 255, 255], fontSize: 8 },
    bodyStyles: { fontSize: 8 },
  });

  y = (doc as unknown as { lastAutoTable: { finalY: number } }).lastAutoTable.finalY + 8;

  // Section 3: Road Isolation & GloFAS
  doc.setFontSize(11);
  doc.setFont('helvetica', 'bold');
  doc.text('3. Corridor Isolation & GloFAS River Forecast Summary', 14, y);
  y += 4;

  autoTable(doc, {
    startY: y,
    head: [['Corridor', 'Status', 'Detour', 'Impact Summary']],
    body: payload.roads.map((r) => [r.name, r.status, `+${r.detourRequiredKm} km`, r.reason]),
    theme: 'grid',
    headStyles: { fillColor: [30, 41, 59], fontSize: 8 },
    bodyStyles: { fontSize: 7.5 },
  });

  y = (doc as unknown as { lastAutoTable: { finalY: number } }).lastAutoTable.finalY + 7;
  if (peakGauge) {
    doc.setFontSize(9);
    doc.setFont('helvetica', 'normal');
    doc.text(
      `Peak Simulated GloFAS Forecast: ${peakGauge.name} — ${peakGauge.peakForecastM3s} m³/s (5-Yr Threshold: ${peakGauge.threshold5Yr} m³/s, Alert: ${peakGauge.alertLevel}).`,
      14,
      y
    );
    y += 7;
  }

  // Section 4: HLZ & Recommendations
  if (y > 240) {
    doc.addPage();
    y = 20;
  }
  doc.setFontSize(11);
  doc.setFont('helvetica', 'bold');
  doc.text('4. Candidate Helicopter Landing Zones (HLZ) & Recommendations', 14, y);
  y += 4;

  autoTable(doc, {
    startY: y,
    head: [['HLZ Site', 'Elev (m)', 'Slope', 'Suitability', 'Status']],
    body: payload.hlzs.slice(0, 5).map((h) => [
      h.name,
      `${h.elevationM}m`,
      `${h.slopeDeg}°`,
      `${h.suitabilityScore}/100`,
      h.status,
    ]),
    theme: 'grid',
    headStyles: { fillColor: [30, 41, 59], fontSize: 8 },
    bodyStyles: { fontSize: 8 },
  });

  y = (doc as unknown as { lastAutoTable: { finalY: number } }).lastAutoTable.finalY + 7;
  doc.setFontSize(10);
  doc.setFont('helvetica', 'bold');
  doc.text('Simulated Operational Recommendations:', 14, y);
  y += 5;
  doc.setFontSize(8.5);
  doc.setFont('helvetica', 'normal');
  payload.recommendations.forEach((rec, i) => {
    if (y > 280) {
      doc.addPage();
      y = 20;
    }
    doc.text(`${i + 1}. ${rec}`, 16, y, { maxWidth: 178 });
    y += 6;
  });

  const fileName = `VARSHA_SITREP_${payload.aoi.id.toUpperCase()}_DEMO.pdf`;
  doc.save(fileName);
  return fileName;
}
