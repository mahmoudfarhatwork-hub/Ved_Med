import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { api } from './api';
import type {
  EntityMergeDetail,
  EntityMergePreview,
  EntityMergeSummary,
  ReconciliationCandidate,
  ReconciliationEntityType,
} from './types';

type Props = {
  canManageOwners: boolean;
  canManagePets: boolean;
};

function displayName(row: ReconciliationCandidate['first'], type: ReconciliationEntityType) {
  return type === 'owner'
    ? row.full_name || row.owner_code || `Owner #${row.id}`
    : row.name || row.pet_code || `Pet #${row.id}`;
}

function recordMeta(row: ReconciliationCandidate['first'], type: ReconciliationEntityType) {
  if (type === 'owner') {
    return [row.owner_code, row.phone, row.email].filter(Boolean).join(' · ');
  }
  return [row.pet_code, row.species, row.date_of_birth, row.microchip_id].filter(Boolean).join(' · ');
}

function reasonLabel(reason: string) {
  const labels: Record<string, string> = {
    same_normalised_phone: 'رقم الهاتف متطابق بعد توحيد الصيغة',
    same_email: 'البريد الإلكتروني متطابق',
    same_normalised_microchip: 'رقم الشريحة متطابق بعد التوحيد',
    same_owner_name_species_and_birth_date: 'الاسم والنوع وتاريخ الميلاد متطابقة لنفس المالك',
  };
  return labels[reason] || reason;
}

function tableLabel(key: string) {
  const labels: Record<string, string> = {
    'pets.owner_id': 'الحيوانات التابعة للمالك',
    'profile_photos.owner_id': 'صور المالك',
    'visits.pet_id': 'الزيارات',
    'vaccinations.pet_id': 'التطعيمات',
    'followups.pet_id': 'المتابعات',
    'hospitalizations.pet_id': 'الإقامة بالمستشفى',
    'attachments.pet_id': 'المرفقات',
    'profile_photos.pet_id': 'صور الحيوان',
  };
  return labels[key] || key;
}

export default function ReconciliationPage({ canManageOwners, canManagePets }: Props) {
  const [entityType, setEntityType] = useState<ReconciliationEntityType>('owner');
  const [candidates, setCandidates] = useState<ReconciliationCandidate[]>([]);
  const [candidateCount, setCandidateCount] = useState(0);
  const [candidateOffset, setCandidateOffset] = useState(0);
  const [candidateHasMore, setCandidateHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [history, setHistory] = useState<EntityMergeSummary[]>([]);
  const [selectedCandidate, setSelectedCandidate] = useState<ReconciliationCandidate | null>(null);
  const [sourceId, setSourceId] = useState<number | null>(null);
  const [targetId, setTargetId] = useState<number | null>(null);
  const [preview, setPreview] = useState<EntityMergePreview | null>(null);
  const [mergeReason, setMergeReason] = useState('');
  const [mergeConfirmed, setMergeConfirmed] = useState(false);
  const [selectedMerge, setSelectedMerge] = useState<EntityMergeDetail | null>(null);
  const [reverseReason, setReverseReason] = useState('');
  const [reverseConfirmed, setReverseConfirmed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  const canManage = entityType === 'owner'
    ? canManageOwners && canManagePets
    : canManagePets;

  const refresh = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [candidateResult, mergeResult] = await Promise.all([
        api.reconciliationCandidates(entityType, 100, 0),
        api.entityMerges(entityType, 100),
      ]);
      setCandidates(candidateResult.candidates);
      setCandidateCount(candidateResult.candidate_count);
      setCandidateOffset(candidateResult.offset + candidateResult.candidates.length);
      setCandidateHasMore(candidateResult.has_more);
      setHistory(mergeResult);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, [entityType]);

  async function loadMoreCandidates() {
    if (!candidateHasMore || loadingMore || loading || busy) return;
    setLoadingMore(true);
    setError('');
    try {
      const result = await api.reconciliationCandidates(entityType, 100, candidateOffset);
      setCandidates(current => [...current, ...result.candidates]);
      setCandidateCount(result.candidate_count);
      setCandidateOffset(result.offset + result.candidates.length);
      setCandidateHasMore(result.has_more);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoadingMore(false);
    }
  }

  useEffect(() => {
    setCandidates([]);
    setCandidateCount(0);
    setCandidateOffset(0);
    setCandidateHasMore(false);
    setSelectedCandidate(null);
    setPreview(null);
    setSelectedMerge(null);
    setMergeReason('');
    setMergeConfirmed(false);
    setMessage('');
    void refresh();
  }, [entityType, refresh]);

  async function loadPreview(
    candidate: ReconciliationCandidate,
    nextSourceId: number,
    nextTargetId: number,
  ) {
    setPreviewLoading(true);
    setError('');
    setMessage('');
    try {
      const result = await api.previewEntityMerge(entityType, nextSourceId, nextTargetId);
      setSelectedCandidate(candidate);
      setSourceId(nextSourceId);
      setTargetId(nextTargetId);
      setPreview(result);
      setMergeReason('');
      setMergeConfirmed(false);
    } catch (e) {
      setError((e as Error).message);
      setPreview(null);
    } finally {
      setPreviewLoading(false);
    }
  }

  async function submitMerge(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedCandidate || sourceId === null || targetId === null || !preview || !canManage) return;
    if (!mergeConfirmed || mergeReason.trim().length < 3) return;
    setBusy(true);
    setError('');
    setMessage('');
    try {
      const result = await api.createEntityMerge(entityType, sourceId, {
        target_id: targetId,
        reason: mergeReason.trim(),
        idempotency_key: crypto.randomUUID(),
      });
      setMessage(`تم الدمج رقم ${result.id}. تم نقل ${result.moved_record_count} سجلًا مع الاحتفاظ بسجل المصدر.`);
      setSelectedCandidate(null);
      setPreview(null);
      setMergeReason('');
      setMergeConfirmed(false);
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function openMergeHistory(row: EntityMergeSummary) {
    setBusy(true);
    setError('');
    setMessage('');
    try {
      setSelectedMerge(await api.entityMerge(row.id));
      setReverseReason('');
      setReverseConfirmed(false);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function submitReverse(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedMerge || selectedMerge.reversed || !reverseConfirmed || reverseReason.trim().length < 3) return;
    const allowed = selectedMerge.entity_type === 'owner'
      ? canManageOwners && canManagePets
      : canManagePets;
    if (!allowed) return;
    setBusy(true);
    setError('');
    setMessage('');
    try {
      await api.reverseEntityMerge(selectedMerge.id, {
        reason: reverseReason.trim(),
        idempotency_key: crypto.randomUUID(),
      });
      setMessage(`تم التراجع عن الدمج رقم ${selectedMerge.id} وإرجاع العلاقات التي لم تتغير منذ الدمج.`);
      const refreshed = await api.entityMerge(selectedMerge.id);
      setSelectedMerge(refreshed);
      setReverseReason('');
      setReverseConfirmed(false);
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const selectedSource = selectedCandidate && sourceId !== null
    ? [selectedCandidate.first, selectedCandidate.second].find(row => row.id === sourceId)
    : null;
  const selectedTarget = selectedCandidate && targetId !== null
    ? [selectedCandidate.first, selectedCandidate.second].find(row => row.id === targetId)
    : null;
  const moveCounts = preview ? Object.entries(preview.movable_records) : [];

  return (
    <div className="reconciliation-page" dir="rtl">
      <section className="panel reconciliation-intro">
        <div>
          <h2>مراجعة السجلات المتكررة</h2>
          <p className="muted">
            النظام يقترح سجلات قد تكون مكررة فقط. لا يحدث دمج تلقائي، ويجب مراجعة البيانات ومعاينة أثر الدمج قبل تنفيذه.
          </p>
        </div>
        <div className="reconciliation-tabs" role="group" aria-label="نوع السجلات">
          <button type="button" className={entityType === 'owner' ? 'primary' : 'secondary'} onClick={() => setEntityType('owner')} disabled={loading || loadingMore}>المالكون</button>
          <button type="button" className={entityType === 'pet' ? 'primary' : 'secondary'} onClick={() => setEntityType('pet')} disabled={loading || loadingMore}>الحيوانات</button>
        </div>
      </section>

      {error && <div className="notice notice-error" role="alert">{error}</div>}
      {message && <div className="notice notice-success" role="status">{message}</div>}

      <div className="reconciliation-layout">
        <section className="panel">
          <div className="panel-heading">
            <div>
              <h2>المرشحون للمراجعة</h2>
              <p className="muted">{candidateCount} تطابق محتمل · تم عرض {candidates.length} · لا يوجد دمج تلقائي</p>
            </div>
            <button type="button" className="secondary" onClick={() => void refresh()} disabled={loading || loadingMore || busy}>
              {loading ? 'جارٍ الفحص…' : 'تحديث ↻'}
            </button>
          </div>
          {loading ? <div className="timeline-loading">جارٍ تحميل المرشحين…</div> :
            candidates.length === 0 ? <div className="empty-state"><h3>لا توجد تطابقات مقترحة</h3><p>لم يتم العثور على سجلات متشابهة وفق قواعد المطابقة الحالية.</p></div> :
            <div className="reconciliation-candidates">
              {candidates.map((candidate, index) => (
                <article className={selectedCandidate === candidate ? 'reconciliation-candidate selected' : 'reconciliation-candidate'} key={`${candidate.first.id}-${candidate.second.id}`}>
                  <div className="reconciliation-records">
                    {[candidate.first, candidate.second].map((row, side) => (
                      <div className="reconciliation-record" key={row.id}>
                        <span className="reconciliation-record-label">{side === 0 ? 'السجل الأول' : 'السجل الثاني'}</span>
                        <b>{displayName(row, entityType)}</b>
                        <small>{recordMeta(row, entityType) || `رقم السجل: ${row.id}`}</small>
                      </div>
                    ))}
                  </div>
                  <div className="reconciliation-reasons">
                    {candidate.reasons.map(reason => <span className="reconciliation-reason" key={reason}>{reasonLabel(reason)}</span>)}
                    {candidate.requires_same_owner && <span className="reconciliation-warning">المالكان مختلفان؛ وحّد المالك أولًا أو راجع السجلين يدويًا.</span>}
                  </div>
                  <div className="reconciliation-card-actions">
                    <button
                      type="button"
                      className="secondary"
                      disabled={previewLoading || busy}
                      onClick={() => void loadPreview(candidate, candidate.first.id, candidate.second.id)}
                    >
                      معاينة الدمج
                    </button>
                  </div>
                </article>
              ))}
            </div>
          }
          {candidateHasMore && (
            <div className="reconciliation-card-actions">
              <button
                type="button"
                className="secondary"
                onClick={() => void loadMoreCandidates()}
                disabled={loadingMore || loading || busy}
              >
                {loadingMore ? 'جارٍ تحميل المزيد…' : 'تحميل المزيد'}
              </button>
            </div>
          )}
        </section>

        <section className="panel reconciliation-preview-panel">
          <div className="panel-heading">
            <div><h2>المعاينة قبل الدمج</h2><p className="muted">اختر أي سجل سيبقى، ثم راجع عدد العلاقات التي ستنتقل.</p></div>
          </div>
          {!preview || !selectedSource || !selectedTarget ? (
            <div className="empty-state"><h3>لم يتم اختيار سجلين</h3><p>اختر «معاينة الدمج» من قائمة المرشحين لعرض أثر العملية.</p></div>
          ) : (
            <>
              <div className="reconciliation-direction">
                <div className="reconciliation-direction-record">
                  <span>سيتم أرشفة المصدر</span>
                  <b>{displayName(selectedSource, entityType)}</b>
                  <small>#{selectedSource.id}</small>
                </div>
                <span className="reconciliation-arrow">←</span>
                <div className="reconciliation-direction-record target">
                  <span>سيبقى هذا السجل</span>
                  <b>{displayName(selectedTarget, entityType)}</b>
                  <small>#{selectedTarget.id}</small>
                </div>
              </div>
              <button
                type="button"
                className="text-button"
                onClick={() => void loadPreview(selectedCandidate!, targetId!, sourceId!)}
                disabled={previewLoading || busy}
              >
                عكس اتجاه الدمج
              </button>
              {previewLoading && <p className="muted">جارٍ تحديث المعاينة…</p>}
              <div className="reconciliation-counts">
                {moveCounts.map(([key, count]) => (
                  <div className="reconciliation-count" key={key}><span>{tableLabel(key)}</span><b>{count}</b></div>
                ))}
                {preview.invoices_retained_on_source !== undefined && (
                  <div className="reconciliation-count warning"><span>فواتير ستظل مرتبطة بالمالك الأصلي</span><b>{preview.invoices_retained_on_source}</b></div>
                )}
              </div>
              {preview.warnings.length > 0 && <div className="reconciliation-warning-list"><b>تنبيهات مهمة</b><ul>{preview.warnings.map((warning, index) => <li key={index}>{warning}</li>)}</ul></div>}
              {preview.automatic_merge === false && <p className="muted">لن يتم حذف السجل المصدر. سيظل مؤرشفًا ويمكن التراجع عن نقل العلاقات ما دامت لم تتغير.</p>}
              {!canManage ? (
                <div className="notice notice-warning">حسابك يملك صلاحية المراجعة فقط، ولا يملك صلاحية تنفيذ دمج هذا النوع من السجلات.</div>
              ) : (
                <form className="reconciliation-merge-form" onSubmit={submitMerge}>
                  <label>سبب الدمج
                    <textarea value={mergeReason} onChange={event => setMergeReason(event.target.value)} minLength={3} maxLength={500} rows={3} required disabled={busy}/>
                  </label>
                  <label className="reconciliation-check">
                    <input type="checkbox" checked={mergeConfirmed} onChange={event => setMergeConfirmed(event.target.checked)} disabled={busy}/>
                    <span>راجعت السجلين والمعاينة وأؤكد أنهما يعودان لنفس المالك أو الحيوان.</span>
                  </label>
                  <button type="submit" className="danger-button" disabled={busy || previewLoading || !mergeConfirmed || mergeReason.trim().length < 3}>
                    {busy ? 'جارٍ التنفيذ…' : 'تنفيذ الدمج وأرشفة المصدر'}
                  </button>
                </form>
              )}
            </>
          )}
        </section>
      </div>

      <section className="panel reconciliation-history">
        <div className="panel-heading"><div><h2>سجل عمليات الدمج</h2><p className="muted">كل عملية محفوظة مع سجل العلاقات المنقولة والتراجع.</p></div></div>
        {history.length === 0 ? <div className="empty-state"><p>لا توجد عمليات دمج مسجلة.</p></div> : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>النوع</th><th>المصدر</th><th>السجل الباقي</th><th>العلاقات المنقولة</th><th>الحالة</th><th>التاريخ</th><th></th></tr></thead>
              <tbody>
                {history.map(row => (
                  <tr key={row.id}>
                    <td>{row.entity_type === 'owner' ? 'مالك' : 'حيوان'}</td>
                    <td>#{row.source_id}</td>
                    <td>#{row.target_id}</td>
                    <td>{row.moved_record_count}</td>
                    <td><span className={row.reversed ? 'status-pill status-muted' : 'status-pill status-warning'}>{row.reversed ? 'تم التراجع' : 'نشط'}</span></td>
                    <td>{new Date(row.created_at).toLocaleString('ar-EG')}</td>
                    <td><button type="button" className="text-button" onClick={() => void openMergeHistory(row)} disabled={busy}>التفاصيل</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {selectedMerge && (
          <div className="reconciliation-history-detail">
            <div className="panel-heading">
              <div><h3>تفاصيل الدمج #{selectedMerge.id}</h3><p className="muted">{selectedMerge.reason}</p></div>
              <button type="button" className="text-button" onClick={() => setSelectedMerge(null)}>إغلاق</button>
            </div>
            <div className="reconciliation-counts">
              {Object.entries(selectedMerge.moved_record_counts).map(([key,count]) => <div className="reconciliation-count" key={key}><span>{tableLabel(key)}</span><b>{count}</b></div>)}
            </div>
            <p className="muted">المصدر #{selectedMerge.source_id} ← السجل الباقي #{selectedMerge.target_id}</p>
            {selectedMerge.source_medical_history && Object.keys(selectedMerge.source_medical_history).length > 0 && <section className="reconciliation-source-history"><h4>التاريخ الطبي المحفوظ على سجل المصدر المؤرشف</h4><pre dir="auto">{JSON.stringify(selectedMerge.source_medical_history, null, 2)}</pre></section>}
            {selectedMerge.reversed ? (
              <div className="notice notice-success">تم التراجع عن هذه العملية: {selectedMerge.reversal?.reason}</div>
            ) : (
              selectedMerge.entity_type === 'owner' ? canManageOwners && canManagePets : canManagePets
            ) && (
              <form className="reconciliation-merge-form" onSubmit={submitReverse}>
                <label>سبب التراجع
                  <textarea value={reverseReason} onChange={event => setReverseReason(event.target.value)} minLength={3} maxLength={500} rows={3} required disabled={busy}/>
                </label>
                <label className="reconciliation-check">
                  <input type="checkbox" checked={reverseConfirmed} onChange={event => setReverseConfirmed(event.target.checked)} disabled={busy}/>
                  <span>أؤكد أن العلاقات المنقولة ما زالت مرتبطة بالسجل الباقي كما كانت وقت الدمج.</span>
                </label>
                <button type="submit" className="secondary" disabled={busy || !reverseConfirmed || reverseReason.trim().length < 3}>
                  {busy ? 'جارٍ التراجع…' : 'التراجع عن الدمج'}
                </button>
              </form>
            )}
            {selectedMerge.moves.length > 0 && <details className="reconciliation-move-details"><summary>عرض العلاقات المنقولة ({selectedMerge.moves.length})</summary><ul>{selectedMerge.moves.map(move => <li key={`${move.table_key}-${move.record_id}`}>{tableLabel(move.table_key)} · السجل #{move.record_id}</li>)}</ul></details>}
          </div>
        )}
      </section>
    </div>
  );
}
