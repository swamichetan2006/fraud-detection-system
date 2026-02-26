import { useState, useCallback } from 'react';
import { PageLayout } from './components/Layout/PageLayout';
import { Card } from './components/Layout/Card';
import { AlertBanners } from './components/AlertBanners';
import { SimulationForm } from './components/SimulationForm';
import { TransactionTable } from './components/TransactionTable';
import type { TransactionRow } from './api/predict';

function App() {
  const [transactions, setTransactions] = useState<TransactionRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSuccess = useCallback((rows: TransactionRow[]) => {
    setTransactions((prev) => [...prev, ...rows]);
    setError(null);
  }, []);

  return (
    <PageLayout>
      <AlertBanners transactions={transactions} />
      <Card title="Simulate transaction" className="app-card">
        <SimulationForm
          onSuccess={handleSuccess}
          loading={loading}
          error={error}
          setLoading={setLoading}
          setError={setError}
        />
      </Card>
      <Card title="Transaction history" className="app-card app-card--table">
        <TransactionTable transactions={transactions} />
      </Card>
    </PageLayout>
  );
}

export default App;
