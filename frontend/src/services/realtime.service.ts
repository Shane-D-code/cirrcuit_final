/**
 * Real-time event subscription service using Server-Sent Events (SSE).
 * 
 * Connects to the backend SSE endpoint and provides:
 * - Automatic reconnection on disconnect
 * - Authentication with Bearer token
 * - Type-safe event handlers
 * - TanStack Query integration for automatic UI updates
 */

import { QueryClient } from '@tanstack/react-query';

export type CircuitEventType =
  | 'connected'
  | 'document.uploaded'
  | 'document.completed'
  | 'document.extraction.completed'
  | 'evidence.created'
  | 'material.profile.updated'
  | 'material.profile.created'
  | 'standard.created'
  | 'standard.updated'
  | 'obligation.created'
  | 'obligation.updated'
  | 'authority.created'
  | 'authority.updated'
  | 'source.created'
  | 'source.updated'
  | 'facility.created'
  | 'facility.updated'
  | 'organisation.created'
  | 'organisation.updated'
  | 'listing.created'
  | 'listing.updated'
  | 'match.created'
  | 'order.created'
  | 'order.updated'
  | 'shipment.updated';

export interface CircuitEvent {
  event_id: string;
  event_type: CircuitEventType;
  event_version: string;
  tenant_id: string;
  aggregate_type: string;
  aggregate_id: string;
  payload: Record<string, unknown>;
  occurred_at: string;
}

export type EventHandler = (event: CircuitEvent) => void;

interface RealtimeServiceConfig {
  queryClient: QueryClient;
  baseUrl?: string;
  getToken: () => string | null;
  onConnect?: () => void;
  onDisconnect?: () => void;
  onError?: (error: Event) => void;
}

export class RealtimeService {
  private eventSource: EventSource | null = null;
  private queryClient: QueryClient;
  private baseUrl: string;
  private getToken: () => string | null;
  private reconnectTimeout: NodeJS.Timeout | null = null;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 10;
  private onConnect?: () => void;
  private onDisconnect?: () => void;
  private onError?: (error: Event) => void;
  private customHandlers: Map<CircuitEventType, EventHandler[]> = new Map();

  constructor(config: RealtimeServiceConfig) {
    this.queryClient = config.queryClient;
    this.baseUrl = config.baseUrl || import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';
    this.getToken = config.getToken;
    this.onConnect = config.onConnect;
    this.onDisconnect = config.onDisconnect;
    this.onError = config.onError;
  }

  /**
   * Connect to the SSE endpoint and start receiving events.
   */
  connect(): void {
    const token = this.getToken();
    if (!token) {
      console.warn('[Realtime] No authentication token available, skipping SSE connection');
      return;
    }

    if (this.eventSource) {
      console.warn('[Realtime] Already connected');
      return;
    }

    // EventSource doesn't support custom headers, so we pass token as query param
    const url = `${this.baseUrl}/events/stream?token=${encodeURIComponent(token)}`;
    
    console.log('[Realtime] Connecting to SSE endpoint...');
    this.eventSource = new EventSource(url);

    // Handle connection established
    this.eventSource.addEventListener('connected', (event) => {
      console.log('[Realtime] Connected', event.data);
      this.reconnectAttempts = 0;
      this.onConnect?.();
    });

    // Handle generic messages
    this.eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data) as CircuitEvent;
        this.handleEvent(data);
      } catch (error) {
        console.error('[Realtime] Failed to parse event', error);
      }
    };

    // Handle errors and disconnections
    this.eventSource.onerror = (error) => {
      console.error('[Realtime] Connection error', error);
      this.onError?.(error);
      this.handleDisconnect();
    };

    // Register handlers for specific event types
    this.registerDefaultEventHandlers();
  }

  /**
   * Disconnect from the SSE endpoint.
   */
  disconnect(): void {
    if (this.eventSource) {
      console.log('[Realtime] Disconnecting...');
      this.eventSource.close();
      this.eventSource = null;
    }

    if (this.reconnectTimeout) {
      clearTimeout(this.reconnectTimeout);
      this.reconnectTimeout = null;
    }
  }

  /**
   * Register a custom event handler for a specific event type.
   */
  on(eventType: CircuitEventType, handler: EventHandler): () => void {
    if (!this.customHandlers.has(eventType)) {
      this.customHandlers.set(eventType, []);
    }
    this.customHandlers.get(eventType)!.push(handler);

    // Return unsubscribe function
    return () => {
      const handlers = this.customHandlers.get(eventType);
      if (handlers) {
        const index = handlers.indexOf(handler);
        if (index > -1) {
          handlers.splice(index, 1);
        }
      }
    };
  }

  /**
   * Handle incoming events and route to appropriate handlers.
   */
  private handleEvent(event: CircuitEvent): void {
    console.log('[Realtime] Event received:', event.event_type, event);

    // Call custom handlers
    const handlers = this.customHandlers.get(event.event_type as CircuitEventType);
    if (handlers) {
      handlers.forEach(handler => {
        try {
          handler(event);
        } catch (error) {
          console.error('[Realtime] Handler error', error);
        }
      });
    }

    // Default query invalidation based on event type
    this.invalidateQueriesForEvent(event);
  }

  /**
   * Handle disconnection and attempt reconnection.
   */
  private handleDisconnect(): void {
    this.eventSource = null;
    this.onDisconnect?.();

    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 30000);
      this.reconnectAttempts++;
      
      console.log(`[Realtime] Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts})...`);
      
      this.reconnectTimeout = setTimeout(() => {
        this.connect();
      }, delay);
    } else {
      console.error('[Realtime] Max reconnection attempts reached');
    }
  }

  /**
   * Register default event handlers that invalidate TanStack Query caches.
   */
  private registerDefaultEventHandlers(): void {
    if (!this.eventSource) return;

    // Document events
    this.eventSource.addEventListener('document.uploaded', () => {
      this.queryClient.invalidateQueries({ queryKey: ['ingestion', 'documents'] });
    });

    this.eventSource.addEventListener('document.completed', (event) => {
      try {
        const data = JSON.parse(event.data) as CircuitEvent;
        this.queryClient.invalidateQueries({ queryKey: ['ingestion', 'documents'] });
        this.queryClient.invalidateQueries({ queryKey: ['ingestion', 'jobs'] });
        this.queryClient.invalidateQueries({ queryKey: ['evidence'] });
        this.queryClient.invalidateQueries({ queryKey: ['materials'] });
        
        // Invalidate specific document and job
        if (data.payload.document_id) {
          this.queryClient.invalidateQueries({ queryKey: ['ingestion', 'documents', data.payload.document_id] });
        }
        if (data.payload.job_id) {
          this.queryClient.invalidateQueries({ queryKey: ['ingestion', 'jobs', data.payload.job_id] });
        }
      } catch (error) {
        console.error('[Realtime] Failed to handle document.completed event', error);
      }
    });

    this.eventSource.addEventListener('document.extraction.completed', (event) => {
      try {
        const data = JSON.parse(event.data) as CircuitEvent;
        this.queryClient.invalidateQueries({ queryKey: ['ingestion', 'documents'] });
        this.queryClient.invalidateQueries({ queryKey: ['ingestion', 'jobs'] });
        this.queryClient.invalidateQueries({ queryKey: ['evidence'] });
        this.queryClient.invalidateQueries({ queryKey: ['materials'] });
        
        // Invalidate specific job
        if (data.payload.job_id) {
          this.queryClient.invalidateQueries({ queryKey: ['ingestion', 'jobs', data.payload.job_id] });
        }
      } catch (error) {
        console.error('[Realtime] Failed to handle extraction event', error);
      }
    });

    // Evidence events
    this.eventSource.addEventListener('evidence.created', () => {
      this.queryClient.invalidateQueries({ queryKey: ['evidence'] });
      this.queryClient.invalidateQueries({ queryKey: ['materials'] });
    });

    // Material events
    this.eventSource.addEventListener('material.profile.created', () => {
      this.queryClient.invalidateQueries({ queryKey: ['materials'] });
      this.queryClient.invalidateQueries({ queryKey: ['material-intelligence'] });
    });

    this.eventSource.addEventListener('material.profile.updated', (event) => {
      try {
        const data = JSON.parse(event.data) as CircuitEvent;
        this.queryClient.invalidateQueries({ queryKey: ['materials'] });
        this.queryClient.invalidateQueries({ queryKey: ['material-intelligence'] });
        
        // Invalidate specific material
        if (data.aggregate_id) {
          this.queryClient.invalidateQueries({ queryKey: ['materials', data.aggregate_id] });
        }
      } catch (error) {
        console.error('[Realtime] Failed to handle material event', error);
      }
    });

    // Standards events
    this.eventSource.addEventListener('standard.created', () => {
      this.queryClient.invalidateQueries({ queryKey: ['standards'] });
    });

    this.eventSource.addEventListener('standard.updated', (event) => {
      try {
        const data = JSON.parse(event.data) as CircuitEvent;
        this.queryClient.invalidateQueries({ queryKey: ['standards'] });
        
        if (data.aggregate_id) {
          this.queryClient.invalidateQueries({ queryKey: ['standards', data.aggregate_id] });
        }
      } catch (error) {
        console.error('[Realtime] Failed to handle standard event', error);
      }
    });

    // Policy events
    this.eventSource.addEventListener('obligation.created', () => {
      this.queryClient.invalidateQueries({ queryKey: ['policy', 'obligations'] });
    });

    this.eventSource.addEventListener('obligation.updated', (event) => {
      try {
        const data = JSON.parse(event.data) as CircuitEvent;
        this.queryClient.invalidateQueries({ queryKey: ['policy', 'obligations'] });
        
        if (data.aggregate_id) {
          this.queryClient.invalidateQueries({ queryKey: ['policy', 'obligations', data.aggregate_id] });
        }
      } catch (error) {
        console.error('[Realtime] Failed to handle obligation event', error);
      }
    });

    this.eventSource.addEventListener('authority.created', () => {
      this.queryClient.invalidateQueries({ queryKey: ['policy', 'authorities'] });
    });

    this.eventSource.addEventListener('authority.updated', () => {
      this.queryClient.invalidateQueries({ queryKey: ['policy', 'authorities'] });
    });

    this.eventSource.addEventListener('source.created', () => {
      this.queryClient.invalidateQueries({ queryKey: ['policy', 'sources'] });
    });

    this.eventSource.addEventListener('source.updated', () => {
      this.queryClient.invalidateQueries({ queryKey: ['policy', 'sources'] });
    });

    // Network/Knowledge Graph events
    this.eventSource.addEventListener('facility.created', () => {
      this.queryClient.invalidateQueries({ queryKey: ['facilities'] });
      this.queryClient.invalidateQueries({ queryKey: ['knowledge-graph'] });
    });

    this.eventSource.addEventListener('facility.updated', (event) => {
      try {
        const data = JSON.parse(event.data) as CircuitEvent;
        this.queryClient.invalidateQueries({ queryKey: ['facilities'] });
        this.queryClient.invalidateQueries({ queryKey: ['knowledge-graph'] });
        
        if (data.aggregate_id) {
          this.queryClient.invalidateQueries({ queryKey: ['facilities', data.aggregate_id] });
        }
      } catch (error) {
        console.error('[Realtime] Failed to handle facility event', error);
      }
    });

    this.eventSource.addEventListener('organisation.created', () => {
      this.queryClient.invalidateQueries({ queryKey: ['organisations'] });
    });

    this.eventSource.addEventListener('organisation.updated', () => {
      this.queryClient.invalidateQueries({ queryKey: ['organisations'] });
    });

    // Exchange events
    this.eventSource.addEventListener('listing.created', () => {
      this.queryClient.invalidateQueries({ queryKey: ['listings'] });
      this.queryClient.invalidateQueries({ queryKey: ['exchange'] });
    });

    this.eventSource.addEventListener('listing.updated', () => {
      this.queryClient.invalidateQueries({ queryKey: ['listings'] });
      this.queryClient.invalidateQueries({ queryKey: ['exchange'] });
    });

    this.eventSource.addEventListener('match.created', () => {
      this.queryClient.invalidateQueries({ queryKey: ['matches'] });
      this.queryClient.invalidateQueries({ queryKey: ['exchange'] });
    });

    this.eventSource.addEventListener('order.created', () => {
      this.queryClient.invalidateQueries({ queryKey: ['orders'] });
      this.queryClient.invalidateQueries({ queryKey: ['transactions'] });
    });

    this.eventSource.addEventListener('order.updated', (event) => {
      try {
        const data = JSON.parse(event.data) as CircuitEvent;
        this.queryClient.invalidateQueries({ queryKey: ['orders'] });
        this.queryClient.invalidateQueries({ queryKey: ['transactions'] });
        
        if (data.aggregate_id) {
          this.queryClient.invalidateQueries({ queryKey: ['orders', data.aggregate_id] });
        }
      } catch (error) {
        console.error('[Realtime] Failed to handle order event', error);
      }
    });

    this.eventSource.addEventListener('shipment.updated', () => {
      this.queryClient.invalidateQueries({ queryKey: ['shipments'] });
      this.queryClient.invalidateQueries({ queryKey: ['fulfilment'] });
    });
  }

  /**
   * Invalidate queries based on event type (fallback for events without specific handlers).
   */
  private invalidateQueriesForEvent(event: CircuitEvent): void {
    // Extract the base entity type from aggregate_type
    const entityType = event.aggregate_type;
    
    // Generic invalidation based on entity type
    switch (entityType) {
      case 'standard':
        this.queryClient.invalidateQueries({ queryKey: ['standards'] });
        break;
      case 'obligation':
      case 'authority':
      case 'source':
        this.queryClient.invalidateQueries({ queryKey: ['policy'] });
        break;
      case 'facility':
      case 'organisation':
        this.queryClient.invalidateQueries({ queryKey: [entityType + 's'] });
        this.queryClient.invalidateQueries({ queryKey: ['knowledge-graph'] });
        break;
      case 'material_profile':
        this.queryClient.invalidateQueries({ queryKey: ['materials'] });
        break;
      case 'evidence_record':
        this.queryClient.invalidateQueries({ queryKey: ['evidence'] });
        break;
      case 'document':
        this.queryClient.invalidateQueries({ queryKey: ['ingestion', 'documents'] });
        break;
    }
  }
}

// Singleton instance (will be initialized in App.tsx)
let realtimeServiceInstance: RealtimeService | null = null;

export function initializeRealtimeService(config: RealtimeServiceConfig): RealtimeService {
  if (realtimeServiceInstance) {
    realtimeServiceInstance.disconnect();
  }
  realtimeServiceInstance = new RealtimeService(config);
  return realtimeServiceInstance;
}

export function getRealtimeService(): RealtimeService | null {
  return realtimeServiceInstance;
}
