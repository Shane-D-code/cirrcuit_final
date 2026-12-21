import { Providers } from '@/app/providers';
import { AppRouter } from '@/app/router';
import { AuthBootstrap } from '@/features/auth/AuthBootstrap';

export default function App() {
  return (
    <Providers>
      <AuthBootstrap />
      <AppRouter />
    </Providers>
  );
}
