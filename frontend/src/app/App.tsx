import { Providers } from '@/app/providers';
import { AppRouter } from '@/app/router';
import { AuthBootstrap } from '@/features/auth/AuthBootstrap';
import { RealtimeProvider } from '@/app/RealtimeProvider';

export default function App() {
  return (
    <Providers>
      <AuthBootstrap />
      <RealtimeProvider>
        <AppRouter />
      </RealtimeProvider>
    </Providers>
  );
}
