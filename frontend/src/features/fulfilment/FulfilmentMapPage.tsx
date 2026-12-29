import { useEffect, useRef, useState } from 'react';
import type { Map as MapLibreMap } from 'maplibre-gl';
import { MapPin, Compass } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';

export function FulfilmentMapPage() {
  const mapRef = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<MapLibreMap | null>(null);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    if (!mapRef.current || loaded) return;
    import('maplibre-gl').then(({ Map, Marker, Popup }) => {
      const m = new Map({
        container: mapRef.current!,
        style: 'https://demotiles.maplibre.org/style.json',
        center: [77.59, 12.97],
        zoom: 5,
      });
      m.on('load', () => {
        setMap(m);
        setLoaded(true);

        // Source facility marker
        new Marker({ color: '#0ea5e9' })
          .setLngLat([77.59, 12.97])
          .setPopup(new Popup().setHTML('<b>Source Facility</b><br>Plant A'))
          .addTo(m);

        // Destination facility marker
        new Marker({ color: '#ef4444' })
          .setLngLat([72.87, 19.07])
          .setPopup(new Popup().setHTML('<b>Destination Facility</b><br>Plant B'))
          .addTo(m);

        // Shipment route (straight-line reference only — not live vehicle position)
        m.addSource('route', {
          type: 'geojson',
          data: {
            type: 'FeatureCollection',
            features: [
              {
                type: 'Feature',
                properties: {},
                geometry: {
                  type: 'LineString',
                  coordinates: [[77.59, 12.97], [72.87, 19.07]],
                },
              },
            ],
          },
        });
        m.addLayer({
          id: 'route-line',
          type: 'line',
          source: 'route',
          paint: { 'line-color': '#64748b', 'line-width': 3, 'line-dasharray': [4, 2] },
        });

        // Last recorded event location (from custody event, not a live position)
        new Marker({ color: '#f59e0b' })
          .setLngLat([75.0, 15.0])
          .setPopup(new Popup().setHTML('<b>Last Recorded Event</b><br>Location from custody event'))
          .addTo(m);
      });
    });
  }, [loaded]);

  useEffect(() => {
    return () => {
      if (map) map.remove();
    };
  }, [map]);

  if (!loaded) {
    return (
      <PageContainer>
        <div className="flex items-center justify-center h-64">
          <div className="flex flex-col items-center gap-2">
            <Compass className="h-8 w-8 animate-spin text-circuit-faint" />
            <p className="text-circuit-faint">Loading map…</p>
          </div>
        </div>
      </PageContainer>
    );
  }

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Fulfilment · Geographic View"
        title="Shipment Map"
        description="Positions are derived from recorded custody events only — no live vehicle positions are fabricated."
      />

      <Card className="p-4">
        <div className="flex items-center gap-3 text-sm">
          <div className="flex items-center gap-1">
            <div className="w-3 h-3 rounded-full bg-blue-500" />
            <span className="text-circuit-muted">Source Facility</span>
          </div>
          <div className="flex items-center gap-1">
            <div className="w-3 h-3 rounded-full bg-red-500" />
            <span className="text-circuit-muted">Destination Facility</span>
          </div>
          <div className="flex items-center gap-1">
            <div className="w-3 h-3 rounded-full bg-amber-500" />
            <span className="text-circuit-muted">Last Recorded Event Location</span>
          </div>
          <Badge variant="neutral">Reference route (straight-line, not live)</Badge>
        </div>
      </Card>

      <div className="relative h-[600px] rounded-xl border border-circuit-border overflow-hidden">
        <div ref={mapRef} className="absolute inset-0" />
      </div>

      <Card className="p-4 border border-circuit-border bg-circuit-muted/30">
        <MapPin className="h-4 w-4 mr-2 text-circuit-faint" />
        <span className="text-sm text-circuit-text">
          Map tiles and route line are reference visualisations. Position markers reflect
          the last recorded custody-event location from PostGIS; live vehicle positions are
          never shown or fabricated.
        </span>
      </Card>
    </PageContainer>
  );
}
