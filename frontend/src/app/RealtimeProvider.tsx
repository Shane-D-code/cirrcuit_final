import { useEffect, useState, type ReactNode } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { 
  initializeRealtimeService, 
  getRealtimeService,
  type CircuitEvent,
  type CircuitEventType
} from '@/services/realtime.service';
import { useAuthStore } from '@/stores/authStore';

interface RealtimeProviderProps {
  children: ReactNode;
}

/**
 * RealtimeProvider initializes and manages the SSE connection for real-time updates.
 * 
 * It automatically:
 * - Connects when user is authenticated
 * - Disconnects when user logs out
 * - Reconnects on connection loss
 * - Integrates with TanStack Query for automatic UI updates
 */
export function RealtimeProvider({ children }: RealtimeProviderProps) {
  const queryClient = useQueryClient();
  const accessToken = useAuthStore((state) => state.accessToken);
  const authStatus = useAuthStore((state) => state.status);
  const [connectionStatus, setConnectionStatus] = useState<'disconnected' | 'connecting' | 'connected'>('disconnected');

  useEffect(() => {
    // Get token from authStore (in-memory, secure)
    const getToken = (): string | null => {
      return useAuthStore.getState().accessToken;
    };

    // Only connect if authenticated
    if (authStatus !== 'authenticated' || !accessToken) {
      console.log('[Realtime] Not authenticated, skipping SSE connection');
      return;
    }

    // Skip in test environment (jsdom doesn't support EventSource)
    if (typeof EventSource === 'undefined') {
      console.log('[Realtime] EventSource not available, skipping SSE connection');
      return;
    }

    console.log('[Realtime] Initializing real-time service...');
    setConnectionStatus('connecting');

    const realtimeService = initializeRealtimeService({
      queryClient,
      getToken,
      onConnect: () => {
        console.log('[Realtime] Connected successfully');
        setConnectionStatus('connected');
      },
      onDisconnect: () => {
        console.log('[Realtime] Disconnected');
        setConnectionStatus('disconnected');
      },
      onError: (error) => {
        console.error('[Realtime] Connection error', error);
        setConnectionStatus('disconnected');
      },
    });

    realtimeService.connect();

    // Cleanup on unmount
    return () => {
      console.log('[Realtime] Cleaning up connection...');
      realtimeService.disconnect();
    };
  }, [queryClient, accessToken, authStatus]); // Re-connect when auth changes

  // Optional: Display connection status indicator in development
  useEffect(() => {
    if (import.meta.env.DEV) {
      console.log(`[Realtime] Connection status: ${connectionStatus}`);
    }
  }, [connectionStatus]);

  return <>{children}</>;
}

/**
 * Hook to access the realtime service for custom event subscriptions.
 */
// eslint-disable-next-line react-refresh/only-export-components
export function useRealtimeService() {
  return getRealtimeService();
}

/**
 * Hook to subscribe to specific event types.
 * 
 * Example:
 * ```tsx
 * useRealtimeEvent('facility.updated', (event) => {
 *   console.log('Facility updated:', event.payload);
 * });
 * ```
 */
// eslint-disable-next-line react-refresh/only-export-components
export function useRealtimeEvent(
  eventType: string,
  handler: (event: CircuitEvent) => void
) {
  useEffect(() => {
    const service = getRealtimeService();
    if (!service) return;

    // Type assertion is safe here as we're just passing through to the service
    const unsubscribe = service.on(eventType as CircuitEventType, handler);
    return unsubscribe;
  }, [eventType, handler]);
}
