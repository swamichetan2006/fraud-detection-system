import { useState, useCallback } from 'react';
import { Send } from 'lucide-react';
import { predict, mergeTransactionRows, type TransactionInput, type TransactionRow } from '../api/predict';

type SimulationFormProps = {
  onSuccess: (rows: TransactionRow[]) => void;
  loading: boolean;
  error: string | null;
  setLoading: (v: boolean) => void;
  setError: (v: string | null) => void;
};

const defaultValues: TransactionInput = {
  user_id: 1,
  signup_time: '2023-01-01 00:00:00',
  purchase_time: new Date().toISOString().slice(0, 19).replace('T', ' '),
  purchase_value: 99.99,
  device_id: 'device_1',
  source: 'SEO',
  browser: 'Chrome',
  sex: 'M',
  age: 30,
  ip_address: 732758368,
  country: 'US',
};

export function SimulationForm({ onSuccess, loading, error, setLoading, setError }: SimulationFormProps) {
  const [form, setForm] = useState<TransactionInput>(defaultValues);

  const update = useCallback(<K extends keyof TransactionInput>(key: K, value: TransactionInput[K]) => {
    setForm((prev) => ({ ...prev, [key]: value }));
  }, []);

  const handleSubmit = useCallback(
    async (e: React.FormEvent) => {
      e.preventDefault();
      setError(null);
      setLoading(true);
      try {
        const payload: TransactionInput[] = [{ ...form }];
        const res = await predict(payload);
        const rows = mergeTransactionRows(payload, res);
        onSuccess(rows);
        setForm((prev) => ({
          ...prev,
          purchase_time: new Date().toISOString().slice(0, 19).replace('T', ' '),
        }));
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Request failed');
      } finally {
        setLoading(false);
      }
    },
    [form, onSuccess, setError, setLoading]
  );

  return (
    <form className="sim-form" onSubmit={handleSubmit}>
      <div className="sim-form__grid">
        <label>
          <span>User ID</span>
          <input
            type="number"
            value={form.user_id}
            onChange={(e) => update('user_id', Number(e.target.value))}
            min={1}
          />
        </label>
        <label>
          <span>Signup time</span>
          <input
            type="text"
            value={form.signup_time}
            onChange={(e) => update('signup_time', e.target.value)}
            placeholder="YYYY-MM-DD HH:MM:SS"
          />
        </label>
        <label>
          <span>Purchase time</span>
          <input
            type="text"
            value={form.purchase_time}
            onChange={(e) => update('purchase_time', e.target.value)}
            placeholder="YYYY-MM-DD HH:MM:SS"
          />
        </label>
        <label>
          <span>Amount (USD)</span>
          <input
            type="number"
            step={0.01}
            value={form.purchase_value}
            onChange={(e) => update('purchase_value', Number(e.target.value))}
          />
        </label>
        <label>
          <span>Device ID</span>
          <input
            value={form.device_id}
            onChange={(e) => update('device_id', e.target.value)}
            placeholder="device_1"
          />
        </label>
        <label>
          <span>Source</span>
          <select value={form.source} onChange={(e) => update('source', e.target.value)}>
            <option value="SEO">SEO</option>
            <option value="Direct">Direct</option>
            <option value="Ads">Ads</option>
          </select>
        </label>
        <label>
          <span>Browser</span>
          <select value={form.browser} onChange={(e) => update('browser', e.target.value)}>
            <option value="Chrome">Chrome</option>
            <option value="Firefox">Firefox</option>
            <option value="Safari">Safari</option>
          </select>
        </label>
        <label>
          <span>Sex</span>
          <select value={form.sex} onChange={(e) => update('sex', e.target.value)}>
            <option value="M">M</option>
            <option value="F">F</option>
          </select>
        </label>
        <label>
          <span>Age</span>
          <input
            type="number"
            value={form.age}
            onChange={(e) => update('age', Number(e.target.value))}
            min={1}
            max={120}
          />
        </label>
        <label>
          <span>IP (numeric)</span>
          <input
            type="number"
            value={form.ip_address}
            onChange={(e) => update('ip_address', Number(e.target.value))}
          />
        </label>
        <label>
          <span>Country</span>
          <input
            value={form.country}
            onChange={(e) => update('country', e.target.value)}
            placeholder="US"
          />
        </label>
      </div>
      {error && <p className="sim-form__error">{error}</p>}
      <button type="submit" className="sim-form__submit" disabled={loading}>
        {loading ? 'Submitting…' : (
          <>
            <Send size={18} />
            Simulate transaction
          </>
        )}
      </button>
      <style>{`
        .sim-form__grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
          gap: 1rem;
          margin-bottom: 1rem;
        }
        .sim-form label {
          display: flex;
          flex-direction: column;
          gap: 0.25rem;
          font-size: 0.8125rem;
          font-weight: 500;
          color: var(--color-text-muted);
        }
        .sim-form input, .sim-form select {
          padding: 0.5rem 0.6rem;
          border: 1px solid var(--color-border);
          border-radius: 6px;
          font-size: 0.875rem;
          transition: border-color var(--transition-fast);
        }
        .sim-form input:focus, .sim-form select:focus {
          outline: none;
          border-color: var(--color-approved);
        }
        .sim-form__error {
          margin: 0 0 1rem 0;
          color: var(--color-block);
          font-size: 0.875rem;
        }
        .sim-form__submit {
          display: inline-flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0.6rem 1.25rem;
          background: var(--color-approved);
          color: white;
          border: none;
          border-radius: 6px;
          font-weight: 600;
          font-size: 0.875rem;
          cursor: pointer;
          transition: opacity var(--transition-fast), background-color var(--transition-fast);
        }
        .sim-form__submit:hover:not(:disabled) {
          opacity: 0.9;
        }
        .sim-form__submit:disabled {
          opacity: 0.7;
          cursor: not-allowed;
        }
      `}</style>
    </form>
  );
}
