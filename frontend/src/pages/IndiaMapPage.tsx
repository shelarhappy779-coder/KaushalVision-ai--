import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { GraduationCap, MapPin, Sparkles, Star } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { DistrictMapPoint } from '../types';

export const IndiaMapPage: React.FC = () => {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);

  const [districts, setDistricts] = useState<DistrictMapPoint[]>([]);
  const [statesSummary, setStatesSummary] = useState<any[]>([]);
  const [selected, setSelected] = useState<DistrictMapPoint | null>(null);
  const [stateFilter, setStateFilter] = useState('All');

  useEffect(() => {
    apiRequest('/intelligence/map')
      .then((res) => {
        setDistricts(res.districts || []);
        setStatesSummary(res.states_summary || []);
        const ahmedabad = (res.districts || []).find((d: DistrictMapPoint) => d.district === 'Ahmedabad');
        setSelected(ahmedabad || res.districts?.[0] || null);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;

    const map = L.map(mapContainerRef.current, {
      center: [22.3, 74.5],
      zoom: 5,
      zoomControl: true,
    });

    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
      attribution: '&copy; OpenStreetMap &copy; CARTO',
      maxZoom: 18,
    }).addTo(map);

    layerGroupRef.current = L.layerGroup().addTo(map);
    mapInstanceRef.current = map;

    return () => {
      map.remove();
      mapInstanceRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapInstanceRef.current;
    const lg = layerGroupRef.current;
    if (!map || !lg) return;
    lg.clearLayers();

    const filtered = stateFilter === 'All' ? districts : districts.filter((d) => d.state === stateFilter);

    filtered.forEach((d) => {
      const color =
        d.severity === 'Critical' ? '#f43f5e'
        : d.severity === 'High' ? '#f59e0b'
        : d.severity === 'Moderate' ? '#22d3ee'
        : '#10b981';

      const radius = d.is_featured ? 13 : 9;
      const marker = L.circleMarker([d.latitude, d.longitude], {
        radius,
        color: d.is_featured ? '#ffffff' : color,
        weight: d.is_featured ? 2.5 : 1.5,
        fillColor: color,
        fillOpacity: 0.78,
      });

      marker.bindTooltip(
        `<div style="font-size:12px;"><strong>${d.district}, ${d.state}</strong><br/>Shortage: ${d.skill_shortage.toLocaleString()}</div>`,
        { direction: 'top' }
      );
      marker.on('click', () => {
        setSelected(d);
        map.flyTo([d.latitude, d.longitude], 7, { duration: 0.7 });
      });
      marker.addTo(lg);
    });
  }, [districts, stateFilter]);

  const focusDistrict = (name: string) => {
    const found = districts.find((d) => d.district === name);
    if (found && mapInstanceRef.current) {
      setSelected(found);
      mapInstanceRef.current.flyTo([found.latitude, found.longitude], 8, { duration: 0.8 });
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">India Hyperlocal Intelligence Map</h1>
          <p className="text-sm text-slate-400 mt-1">
            Interactive Leaflet GIS map featuring <strong className="text-cyan-300">Gujarat (Ahmedabad, Surat, Vadodara, Rajkot)</strong> and pan-India workforce clusters.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {['Ahmedabad', 'Surat', 'Vadodara', 'Rajkot'].map((city) => (
            <button
              key={city}
              onClick={() => focusDistrict(city)}
              className={`rounded-xl px-3 py-1.5 text-xs font-semibold border transition ${
                selected?.district === city
                  ? 'bg-cyan-500 text-slate-950 border-cyan-400'
                  : 'bg-[#071124] text-cyan-300 border-cyan-500/30 hover:border-cyan-400'
              }`}
            >
              <Star className="inline h-3 w-3 mr-1" /> {city}
            </button>
          ))}
          <select
            value={stateFilter}
            onChange={(e) => {
              setStateFilter(e.target.value);
              if (e.target.value === 'Gujarat' && mapInstanceRef.current) {
                mapInstanceRef.current.flyTo([22.4, 71.9], 7);
              } else if (e.target.value === 'All' && mapInstanceRef.current) {
                mapInstanceRef.current.flyTo([22.3, 77.5], 5);
              }
            }}
            className="kv-input w-40 py-1.5"
          >
            <option value="All">All India States</option>
            {statesSummary.map((s) => (
              <option key={s.state} value={s.state}>{s.state}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-2 text-xs text-amber-200">
        <strong>Notice:</strong> Regional demand, supply, and shortage estimates are clearly labelled sample/modelled demonstration data unless connected to verified institutional feeds.
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Leaflet Map */}
        <div className="lg:col-span-7 kv-card p-3 overflow-hidden">
          <div ref={mapContainerRef} className="h-[460px] w-full rounded-xl z-10" />
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 px-2 text-[11px] text-slate-400">
            <div className="flex items-center gap-4">
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-rose-500" /> Critical Shortage</span>
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-amber-500" /> High Shortage</span>
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-cyan-400" /> Moderate</span>
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-emerald-400" /> Balanced / Surplus</span>
            </div>
            <span>White ring = Featured Gujarat District</span>
          </div>
        </div>

        {/* Selected District Detail Drawer */}
        <div className="lg:col-span-5 kv-card p-5 space-y-4">
          {selected ? (
            <>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <MapPin className="h-4 w-4 text-cyan-400" />
                    <h2 className="font-display text-xl font-bold text-white">{selected.district}</h2>
                    {selected.is_featured && (
                      <span className="rounded bg-cyan-500/20 border border-cyan-400/40 px-2 py-0.5 text-[10px] font-bold text-cyan-300">
                        FEATURED HUB
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-slate-400 mt-0.5">{selected.state} • {selected.region} India</div>
                </div>
                <span className="rounded-full bg-rose-500/15 border border-rose-400/30 px-2.5 py-0.5 text-xs font-semibold text-rose-300">
                  {selected.severity}
                </span>
              </div>

              <div className="text-xs text-slate-300 rounded-xl bg-[#071124] border border-slate-800 p-3">
                <strong>Cluster Focus:</strong> {selected.industrial_cluster}
              </div>

              <div className="grid grid-cols-3 gap-2.5">
                <div className="rounded-xl bg-[#071124] border border-slate-800 p-3">
                  <div className="text-[10px] text-slate-400">Job Demand</div>
                  <div className="text-lg font-bold text-white">{selected.job_demand.toLocaleString()}</div>
                </div>
                <div className="rounded-xl bg-[#071124] border border-slate-800 p-3">
                  <div className="text-[10px] text-slate-400">Workforce Supply</div>
                  <div className="text-lg font-bold text-cyan-300">{selected.workforce_supply.toLocaleString()}</div>
                </div>
                <div className="rounded-xl bg-[#071124] border border-slate-800 p-3">
                  <div className="text-[10px] text-slate-400">Skill Shortage</div>
                  <div className="text-lg font-bold text-rose-400">{selected.skill_shortage.toLocaleString()}</div>
                </div>
              </div>

              <div>
                <div className="text-xs font-bold uppercase tracking-wider text-cyan-400 mb-2 flex items-center gap-1.5">
                  <Sparkles className="h-3.5 w-3.5" /> Top Emerging & Deficit Skills
                </div>
                <div className="space-y-1.5">
                  {selected.top_emerging_skills.length === 0 ? (
                    <div className="text-xs text-slate-500">General cross-sector workforce demand tracked.</div>
                  ) : (
                    selected.top_emerging_skills.map((sk) => (
                      <div key={sk.name} className="flex items-center justify-between rounded-lg bg-[#071124] border border-slate-800 px-3 py-2 text-xs">
                        <span className="font-medium text-white">{sk.name}</span>
                        <span className="text-rose-300 font-semibold">Gap: {sk.gap.toLocaleString()}</span>
                      </div>
                    ))
                  )}
                </div>
              </div>

              <div>
                <div className="text-xs font-bold uppercase tracking-wider text-blue-300 mb-2 flex items-center gap-1.5">
                  <GraduationCap className="h-3.5 w-3.5" /> Recommended Training Programs
                </div>
                <div className="space-y-1.5">
                  {selected.recommended_training.length === 0 ? (
                    <div className="text-xs text-slate-500">Refer to State Capacity Optimizer for new centre plans.</div>
                  ) : (
                    selected.recommended_training.map((prog) => (
                      <div key={prog.id} className="rounded-lg bg-[#071124] border border-slate-800 px-3 py-2 text-xs">
                        <div className="font-semibold text-white">{prog.title}</div>
                        <div className="text-[11px] text-slate-400 mt-0.5">
                          {prog.sector} • Capacity: {prog.capacity} seats • Priority: <span className="text-cyan-300">{prog.priority}</span>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>

              <div className="text-[10px] text-slate-500">Source: {selected.provenance}</div>
            </>
          ) : (
            <div className="text-sm text-slate-400 py-16 text-center">Click any district marker on the map to inspect details.</div>
          )}
        </div>
      </div>
    </div>
  );
};
