import { useEffect, useState } from 'react';
import { api } from './api';

type HealthSnapshot = Awaited<ReturnType<typeof api.healthDiagnostics>>;
type HealthKey = 'database' | 'schema' | 'storage' | 'backup_destination';

const labels:Record<HealthKey,string> = {
  database:'قاعدة البيانات PostgreSQL',
  schema:'مخطط قاعدة البيانات',
  storage:'تخزين المرفقات والملفات',
  backup_destination:'وجهة النسخ الاحتياطي',
};

function statusLabel(key:HealthKey,value:string):string {
  const values:Record<string,string> = {
    reachable:'متصلة',
    unavailable:'غير متاحة',
    current:'محدّث',
    unknown:'غير معروف',
    writable:'قابل للكتابة',
    not_configured:'لم يتم إعدادها',
    available:'متاحة',
    read_only:'للقراءة فقط',
    same_volume:'على نفس وسيط بيانات العيادة',
  };
  return values[value] || value;
}

function statusTone(value:string):string {
  if (['reachable','current','writable','available'].includes(value)) return 'health-good';
  if (['not_configured','unknown','read_only','same_volume'].includes(value)) return 'health-warning';
  return 'health-bad';
}

function StatusRow({label,value}:{label:string;value:string}) {
  return <div className="server-health-row">
    <span>{label}</span>
    <strong className={statusTone(value)} role="status">{statusLabel(label==='قاعدة البيانات PostgreSQL'?'database':label==='مخطط قاعدة البيانات'?'schema':label==='تخزين المرفقات والملفات'?'storage':'backup_destination',value)}</strong>
  </div>;
}

export default function ServerStatusPage() {
  const [snapshot,setSnapshot] = useState<HealthSnapshot|null>(null);
  const [error,setError] = useState('');
  const [refreshKey,setRefreshKey] = useState(0);
  const [refreshing,setRefreshing] = useState(false);
  const [checkedAt,setCheckedAt] = useState<string|null>(null);

  useEffect(() => {
    let active = true;
    const check = async () => {
      if (active) setRefreshing(true);
      try {
        const result = await api.healthDiagnostics();
        if (active) { setSnapshot(result); setError(''); }
      } catch (cause) {
        if (active) setError((cause as Error).message || 'تعذر الاتصال بخادم العيادة.');
      } finally {
        if (active) { setCheckedAt(new Date().toISOString()); setRefreshing(false); }
      }
    };
    void check();
    const timer = window.setInterval(() => { void check(); },15000);
    return () => { active = false; window.clearInterval(timer); };
  },[refreshKey]);

  const rows:HealthKey[] = ['database','schema','storage','backup_destination'];

  return <section className="server-health-page" aria-labelledby="server-health-title">
    <div className="page-heading">
      <div>
        <p className="eyebrow">LOCAL SERVER MONITOR</p>
        <h1 id="server-health-title">حالة الخادم والاتصال</h1>
        <p className="muted">مراقبة استجابة API وقاعدة البيانات والتخزين المحلي ووجهة النسخ الاحتياطي.</p>
      </div>
      <button type="button" className="secondary" onClick={()=>setRefreshKey(value=>value+1)} disabled={refreshing}>
        {refreshing?'جارٍ الفحص…':'فحص الآن ↻'}
      </button>
    </div>

    {error && <div className="notice error" role="alert">تعذر جلب حالة مكونات الخادم: {error}</div>}

    <div className="stats-grid">
      <div className="stat-card">
        <span>واجهة API</span>
        <strong className={snapshot?.status==='ready'?'online-text':'offline-text'}>{snapshot ? (snapshot.status==='ready'?'تعمل':'تعمل مع أعطال') : 'غير متاحة'}</strong>
        <small>{snapshot?.service || 'لم يصل رد من الخادم'}</small>
      </div>
      <div className="stat-card">
        <span>إصدار الخادم</span>
        <strong>{snapshot?.version || '—'}</strong>
        <small>نسخة API المتصلة حاليًا</small>
      </div>
      <div className="stat-card">
        <span>آخر فحص</span>
        <strong>{checkedAt?new Date(checkedAt).toLocaleTimeString('ar-EG'):'—'}</strong>
        <small>{checkedAt?new Date(checkedAt).toLocaleDateString('ar-EG'):'لم يتم الفحص بعد'}</small>
      </div>
    </div>

    <section className="panel">
      <div className="panel-heading">
        <div><h2>مكونات الخادم</h2><p className="muted">يتم تحديث الحالة تلقائيًا كل 15 ثانية.</p></div>
        <span className={snapshot?.status==='ready'?'health-pill health-good':'health-pill health-warning'}>
          {snapshot?.status==='ready'?'جميع فحوص الجاهزية ناجحة':'يوجد مكوّن يحتاج المراجعة'}
        </span>
      </div>
      <div className="server-health-list">
        {rows.map(key=><StatusRow key={key} label={labels[key]} value={snapshot?.[key] || 'unknown'}/>)}
      </div>
    </section>

    <div className="notice">
      هذه الشاشة تعرض حالة المكونات التي يستطيع الخادم فحصها محليًا. ظهور قاعدة البيانات «متصلة» لا يثبت وحده أن كل أجهزة العيادة متصلة بالشبكة؛ فحص كل عميل يتم من جهازه.
    </div>
  </section>;
}
